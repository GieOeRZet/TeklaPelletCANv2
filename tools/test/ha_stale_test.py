"""Test integracji pelletcan w prawdziwym rdzeniu Home Assistant (pytest-homeassistant-custom-component), z podstawionym klientem API (bez modulu i kotla):
subskrypcja karty przezywa przeladowanie, zapisany PID nie zamarza, 0x2003 zawsze czytane, PID "na zywo" nie idzie przez /api/params, milczacy kociol = encje niedostepne.
Uruchomienie (z korzenia repo): python3 -m venv V && V/bin/pip install pytest-homeassistant-custom-component && V/bin/python -m pytest -q -p no:cacheprovider -o asyncio_mode=auto tools/test/ha_stale_test.py"""
import sys
from pathlib import Path
from unittest.mock import patch

import pytest
from homeassistant.setup import async_setup_component
from pytest_homeassistant_custom_component.common import MockConfigEntry

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from custom_components.pelletcan import coordinator as cm   # noqa: E402
from custom_components.pelletcan.const import CONF_ID, CONF_PIDS, CONF_TOKEN, DOMAIN   # noqa: E402


class Api:
    """Atrapa TeklaApi: wspolny stan modulu."""
    can = True
    vals = {"0x2001": 61.5}
    params = {"0x2003": 66.0, "0x2032": 20.0}
    asked: list = []

    base = "http://x"

    def __init__(self, *a): pass
    async def state_ex(self): return dict(self.vals), []
    async def info(self): return {"ok": True, "fw": "0.0.0", "can": "ok" if self.can else "brak odpowiedzi"}
    async def diag(self): return {"can": self.can}
    async def alarms(self, n=8): return {"count": 0, "alarms": []}
    async def update_info(self): return {}
    async def write(self, pid, v): self.params[pid] = v; return v

    async def params_ex(self, pids):
        Api.asked.append(list(pids))
        return {p: self.params[p] for p in pids if p in self.params}, []


@pytest.fixture(autouse=True)
def _custom(enable_custom_integrations):
    Api.can = True; Api.asked = []
    yield


async def _setup(hass):
    with patch("homeassistant.components.frontend.add_extra_js_url"):
        assert await async_setup_component(hass, "http", {})
        assert await async_setup_component(hass, "websocket_api", {})
        hass.config.components.add("frontend")
        e = MockConfigEntry(domain=DOMAIN, title="Kociol", unique_id="tp-1", data={"host": "x", CONF_TOKEN: "t", CONF_ID: "tp-1", "write": True, "name": "Kociol"}, options={CONF_PIDS: ["0x2001"]})
        e.add_to_hass(hass)
        assert await hass.config_entries.async_setup(e.entry_id)
        await hass.async_block_till_done()
    return e


@pytest.fixture(autouse=True)
def _api():
    with patch("custom_components.pelletcan.TeklaApi", Api), patch("custom_components.pelletcan.add_extra_js_url"):
        yield


async def test_reload_i_zapis(hass, hass_ws_client):
    e = await _setup(hass)
    ws = await hass_ws_client(hass)
    await ws.send_json({"id": 1, "type": "pelletcan/subscribe"})
    assert (await ws.receive_json())["success"]
    ev = (await ws.receive_json())["event"]
    assert ev["connected"] and ev["boiler"] and ev["values"]["0x2003"] == 66.0

    assert await hass.config_entries.async_reload(e.entry_id)
    await hass.async_block_till_done()
    assert (await ws.receive_json())["event"]["connected"] is False
    assert (await ws.receive_json())["event"]["connected"] is True
    c = hass.data[DOMAIN][e.entry_id]
    Api.vals = {"0x2001": 70.0}
    await c.async_refresh()
    while (ev := (await ws.receive_json())["event"])["values"]["0x2001"] != 70.0:
        pass   # karta dostaje dane nowego koordynatora

    await c.async_write("0x2032", 25.0)
    assert c.values["0x2032"] == 25.0
    Api.params["0x2032"] = 30.0   # zmiana na panelu kotla po zapisie z HA
    for _ in range(cm.EXTRA_EVERY):
        await c.async_refresh()
    assert c.values["0x2032"] == 30.0
    c._written["0x2032"] -= cm.WRITTEN_TTL + 1
    for _ in range(2):
        await c.async_refresh()
    assert "0x2032" not in c.values and c.values["0x2003"] == 66.0
    assert all("0x2001" not in q for q in Api.asked)

    await ws.send_json({"id": 2, "type": "unsubscribe_events", "subscription": 1})
    while (await ws.receive_json()).get("id") != 2:
        pass
    assert not hass.data[f"{DOMAIN}_subs"]


async def test_kociol_milczy(hass):
    e = await _setup(hass)
    c = hass.data[DOMAIN][e.entry_id]
    ent = next(s for s in hass.states.async_all("sensor") if s.state == str(Api.vals["0x2001"]))
    Api.can = False
    for _ in range(3):
        await c.async_refresh()
    await hass.async_block_till_done()
    assert c.boiler_ok and hass.states.get(ent.entity_id).state != "unavailable"   # jeden zly odczyt nie wystarcza
    for _ in range(3):
        await c.async_refresh()
    await hass.async_block_till_done()
    assert not c.boiler_ok and hass.states.get(ent.entity_id).state == "unavailable"
    Api.can = True
    for _ in range(3):
        await c.async_refresh()
    await hass.async_block_till_done()
    assert hass.states.get(ent.entity_id).state != "unavailable"
