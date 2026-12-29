"""Migracja wpisu 1 -> 2 (numery rejestrow -> klucze) w prawdziwym rdzeniu Home Assistant: encje zachowuja entity_id, nazwy i ustawienia uzytkownika.
Zmienna PELLETCAN_OLD=<katalog z custom_components starej wersji> wlacza dodatkowo pelna probe: stara integracja tworzy encje, nowa je przejmuje, a powrot do starej niczego nie usuwa.
  git archive v... custom_components/pelletcan | tar x -C /tmp/stara    # np. commit 6f8000f = HA 0.5.58
Uruchomienie: jak ha_stale_test.py"""
import importlib
import json
import os
import sys
import types
from pathlib import Path
from unittest.mock import patch

import pytest
from homeassistant.config_entries import ConfigEntryState
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant_custom_component.common import MockConfigEntry

ROOT = str(Path(__file__).resolve().parents[2])
OLD = os.environ.get("PELLETCAN_OLD")
MAP = {v[0]: (k, v[1]) for k, v in json.loads((Path(ROOT) / "custom_components/pelletcan/keymap.json").read_text(encoding="utf-8"))["keys"].items()}
USUNIETE = {f"tp-1_{x}" for x in ("can", "version_fw", "version_integration", "last_alarm", "fw_channel")}   # encje do 0.5.62
ROZNE = USUNIETE | {"tp-1_antenna", "tp-1_restart"}   # nowe od 0.5.61 i 0.5.62
LIVE = {e["key"] for e in json.loads((Path(ROOT) / "custom_components/pelletcan/catalog.json").read_text(encoding="utf-8"))["params"] if e["live"]}
ALL = [p for p, (k, _) in sorted(MAP.items()) if k in {e["key"] for e in json.loads((Path(ROOT) / "custom_components/pelletcan/catalog.json").read_text(encoding="utf-8"))["params"]}]
VAL = {p: float(i % 97) for i, p in enumerate(sorted(MAP))}   # wartosc "po numerze"


async def _http(self, method, path, body=None, timeout=8):
    """Modul 0.5.55 (oba API) dla starej i nowej integracji."""
    url, _, q = path.partition("?")
    if url == "/api/identity": return {"ok": True, "api": 2, "keys": 2}
    if url == "/api/info": return {"ok": True, "fw": "0.5.55", "can": "ok"}
    if url == "/api/diag": return {"ok": True, "can": True}
    if url == "/api/alarms": return {"ok": True, "count": 0, "alarms": []}
    if url == "/api/update": return {"ok": True}
    if url == "/api/state": return {"ok": True, "v": {p: v for p, v in VAL.items() if MAP[p][0] in LIVE}, "absent": []}
    if url == "/api/params": return {"ok": True, "values": {p: VAL[p] for p in q.split("=")[1].split(",") if p in VAL}, "absent": []}
    if url == "/api/v": return {"ok": True, "v": {MAP[p][0]: v for p, v in VAL.items() if MAP[p][0] in LIVE}, "absent": []}
    if url == "/api/p": return {"ok": True, "values": {k: VAL[p] / d for p, (k, d) in MAP.items() if k in q.split("=")[1].split(",")}, "absent": []}
    raise AssertionError(path)


def _use(hass, root):
    """Podmiana kodu integracji w dzialajacym HA (jak aktualizacja plikow + restart)."""
    for m in [m for m in sys.modules if m == "custom_components" or m.startswith("custom_components.")]:
        del sys.modules[m]
    ns = types.ModuleType("custom_components"); ns.__path__ = [f"{root}/custom_components"]; sys.modules["custom_components"] = ns
    hass.data.pop("custom_components", None)   # lista znalezionych integracji uzytkownika
    from homeassistant.config_entries import HANDLERS
    HANDLERS.pop("pelletcan", None)
    for v in hass.data.values():   # slady poprzedniego uruchomienia skladnika (setup_tasks, setup_done, ...)
        if isinstance(v, dict) and v is not hass.data.get("pelletcan"):
            for k in [k for k in v if isinstance(k, str) and k.split(".")[0] == "pelletcan"]:
                del v[k]
    hass.config.components -= {c for c in hass.config.components if "pelletcan" in c}
    return importlib.import_module("custom_components.pelletcan")


@pytest.fixture(autouse=True)
def _custom(enable_custom_integrations):
    yield


async def _run(hass, entry, root):
    mod = _use(hass, root)
    entry._integration_for_domain = entry.supports_unload = None   # wpis pamieta integracje z poprzedniego "uruchomienia HA"
    api = importlib.import_module("custom_components.pelletcan.api")
    hass.config.components.add("frontend")
    with patch.object(mod, "add_extra_js_url"), patch.object(api.TeklaApi, "call", _http):
        if entry.state is ConfigEntryState.NOT_LOADED:
            await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
    return mod


async def _stop(hass, entry):
    if entry.state is ConfigEntryState.LOADED:
        assert await hass.config_entries.async_unload(entry.entry_id)
        await hass.async_block_till_done()
    else:
        entry._async_set_state(hass, ConfigEntryState.NOT_LOADED, None)   # restart HA


def _snap(hass, entry):
    reg = er.async_get(hass)
    return {e.entity_id: (e.id, e.name, e.disabled_by, e.original_name) for e in er.async_entries_for_config_entry(reg, entry.entry_id) if e.unique_id not in ROZNE}   # bez encji, ktore ma tylko nowa albo tylko stara wersja


def _states(hass, ids):
    return {i: (s.state, s.attributes.get("unit_of_measurement"), s.attributes.get("friendly_name")) for i in ids if (s := hass.states.get(i))}


def _card(hass, entry):
    snap = sys.modules["custom_components.pelletcan"]._snapshot; args = (hass.data["pelletcan"][entry.entry_id], False)
    s = snap(*args[: snap.__code__.co_argcount])   # stara wersja integracji nie ma wyboru nazwy/numery
    assert len(s["values"]) >= len(ALL)
    return s


def _entry(write):
    return MockConfigEntry(domain="pelletcan", title="PelletCAN", unique_id="tp-1", version=1, data={"host": "x", "token": "t", "device_id": "tp-1", "write": write}, options={"pids": [*ALL, "0x9999"], "scan_interval": 7})


async def test_migracja_rejestru(hass):
    """Bez starej wersji: rejestr w postaci v1 zbudowany recznie, z encja nazwana, wylaczona i osierocona."""
    e = _entry(False); e.add_to_hass(hass)
    reg = er.async_get(hass)
    ids = {p: reg.async_get_or_create("sensor", "pelletcan", f"tp-1_{p}", config_entry=e, suggested_object_id=f"stara_{p[2:]}").entity_id for p in ALL}
    reg.async_update_entity(ids["0x2001"], name="Moja nazwa", new_entity_id="sensor.kociol_salon")
    reg.async_update_entity(ids["0x2110"], disabled_by=er.RegistryEntryDisabler.USER)
    before = _snap(hass, e)
    await _run(hass, e, ROOT)
    assert e.state is ConfigEntryState.LOADED and e.version == 2
    assert e.options == {"scan_interval": 7, "keys": [MAP[p][0] for p in ALL]}
    after = _snap(hass, e)
    assert {k: v[:3] for k, v in before.items()} == {k: v[:3] for k, v in after.items() if k in before}
    assert reg.async_get("sensor.kociol_salon").unique_id == "tp-1_kociol.temp" and hass.states.get("sensor.kociol_salon").state == str(VAL["0x2001"])
    assert not any("0x" in x.unique_id for x in er.async_entries_for_config_entry(reg, e.entry_id))
    own = {x.unique_id for x in er.async_entries_for_config_entry(reg, e.entry_id)}
    assert not own & USUNIETE and {"tp-1_connected", "tp-1_alarm", "tp-1_update"} <= own
    await _stop(hass, e)


async def test_przerwana_migracja(hass):
    """Czesc encji juz przeniesiona (HA padl przed zapisem wpisu): ponowienie konczy prace, bez duplikatow."""
    e = _entry(False); e.add_to_hass(hass)
    reg = er.async_get(hass)
    a = reg.async_get_or_create("sensor", "pelletcan", "tp-1_kociol.temp", config_entry=e, suggested_object_id="a").entity_id
    b = reg.async_get_or_create("sensor", "pelletcan", "tp-1_0x2110", config_entry=e, suggested_object_id="b").entity_id
    await _run(hass, e, ROOT)
    assert reg.async_get(a).unique_id == "tp-1_kociol.temp" and reg.async_get(b).unique_id == "tp-1_cwu.measured_temperature"
    await _stop(hass, e)


@pytest.mark.skipif(not OLD, reason="brak PELLETCAN_OLD")
@pytest.mark.parametrize("write", [False, True])
async def test_stara_nowa_stara_nowa(hass, write):
    e = _entry(write); e.add_to_hass(hass)
    await _run(hass, e, OLD)
    assert e.state is ConfigEntryState.LOADED and e.version == 1
    reg = er.async_get(hass)
    before = _snap(hass, e); st = _states(hass, before); karta = _card(hass, e)
    assert len(before) > 268 and sum("0x" in x.unique_id for x in er.async_entries_for_config_entry(reg, e.entry_id)) == len(ALL)
    await _stop(hass, e)
    await _run(hass, e, ROOT)
    assert e.state is ConfigEntryState.LOADED and e.version == 2
    assert _snap(hass, e) == before   # te same encje: entity_id, id w rejestrze, nazwa
    assert _card(hass, e) == karta   # karty (nadal po numerach) dostaja dokladnie te same dane
    now = _states(hass, before)
    assert now == st   # te same wartosci, jednostki i nazwy
    await _stop(hass, e)
    await _run(hass, e, OLD)   # cofniecie integracji: wpis w wersji 2 nie startuje, ale rejestr zostaje nietkniety
    assert e.state is ConfigEntryState.MIGRATION_ERROR and _snap(hass, e) == before
    await _stop(hass, e)
    await _run(hass, e, ROOT)
    assert e.state is ConfigEntryState.LOADED and _snap(hass, e) == before
    await _stop(hass, e)
