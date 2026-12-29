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
from custom_components.pelletcan import coordinator as cm, keymap   # noqa: E402
from custom_components.pelletcan.api import TeklaApi, TeklaError   # noqa: E402
from custom_components.pelletcan.const import CONF_ID, CONF_KEYS, CONF_TOKEN, DOMAIN   # noqa: E402


K = keymap.key_of


class Api(TeklaApi):
    """Prawdziwy TeklaApi, podmienione tylko HTTP: modul w dwoch odmianach (`slownik` = wartosc identity.keys; None = firmware bez API kluczy). Wspolny stan modulu, wartosci zapisane jak w /api/state i /api/params (po numerach)."""
    can = True
    slownik: int | None = 2
    vals = {"0x2001": 61.5}
    params_ = {"0x2003": 66.0, "0x2032": 20.0}
    asked: list = []
    paths: list = []

    async def call(self, method, path, body=None, timeout=8):
        Api.paths.append(f"{method} {path}")
        url, _, q = path.partition("?")
        if url == "/api/identity": return {"ok": True, "api": 2, **({"keys": self.slownik} if self.slownik else {})}
        if url == "/api/info": return {"ok": True, "fw": f"0.0.{self.slownik or 0}", "can": "ok" if self.can else "brak odpowiedzi"}
        if url == "/api/diag": return {"ok": True, "can": self.can}
        if url == "/api/alarms": return {"ok": True, "count": 0, "alarms": []}
        if url == "/api/state": return {"ok": True, "v": dict(self.vals), "absent": []}
        if url == "/api/params":
            p = q.split("=")[1].split(","); Api.asked.append(p); return {"ok": True, "values": {x: self.params_[x] for x in p if x in self.params_}, "absent": []}
        if url.startswith("/api/param/"): self.params_[url[11:]] = body["value"]; return {"ok": True, "v": body["value"]}
        if self.slownik:
            if url == "/api/v": return {"ok": True, "v": {K(p): v for p, v in self.vals.items()}, "absent": []}
            if url == "/api/p":
                p = [keymap.pid_of(k) for k in q.split("=")[1].split(",")]; Api.asked.append(p)
                return {"ok": True, "values": {K(x): keymap.from_params(K(x), self.params_[x]) for x in p if x in self.params_}, "absent": []}
            if url.startswith("/api/p/"): self.params_[keymap.pid_of(url[7:])] = body["value"]; return {"ok": True, "v": body["value"]}
        raise TeklaError("not_found")


@pytest.fixture(autouse=True)
def _custom(enable_custom_integrations):
    Api.can = True; Api.asked = []; Api.paths = []; Api.slownik = 2; Api.vals = {"0x2001": 61.5}; Api.params_ = {"0x2003": 66.0, "0x2032": 20.0}
    yield


async def _setup(hass, przed=None):
    with patch("homeassistant.components.frontend.add_extra_js_url"):
        assert await async_setup_component(hass, "http", {})
        assert await async_setup_component(hass, "websocket_api", {})
        hass.config.components.add("frontend")
        e = MockConfigEntry(domain=DOMAIN, title="Kociol", unique_id="tp-1", data={"host": "x", CONF_TOKEN: "t", CONF_ID: "tp-1", "write": True, "name": "Kociol"}, options={CONF_KEYS: ["kociol.temp"]}, version=2)
        e.add_to_hass(hass)
        if przed:
            przed(e)
        assert await hass.config_entries.async_setup(e.entry_id)
        await hass.async_block_till_done()
    return e


@pytest.fixture(autouse=True)
def _api():
    with patch("custom_components.pelletcan.TeklaApi", Api), patch("custom_components.pelletcan.add_extra_js_url"):
        yield


@pytest.mark.parametrize("slownik", [2, 1, None])
async def test_reload_i_zapis(hass, hass_ws_client, slownik):
    Api.slownik = slownik   # 2 = zapytania po nazwach; 1 (stary slownik) i brak = po numerach; karta i encje maja widziec to samo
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

    assert c.api.use_keys is (slownik == 2)
    await c.async_write("co1.comf_temp_set", 25.0)
    assert c.values["co1.comf_temp_set"] == 25.0 and c.pid_values["0x2032"] == 25.0 and Api.params_["0x2032"] == 25.0
    Api.params_["0x2032"] = 30.0   # zmiana na panelu kotla po zapisie z HA
    for _ in range(cm.EXTRA_EVERY):
        await c.async_refresh()
    assert c.values["co1.comf_temp_set"] == 30.0
    c._written["co1.comf_temp_set"] -= cm.WRITTEN_TTL + 1
    for _ in range(2):
        await c.async_refresh()
    assert "co1.comf_temp_set" not in c.values and c.values["kociol.set_manual_temp"] == 66.0
    assert all("0x2001" not in q for q in Api.asked)

    if slownik == 2:
        assert not any("0x" in p for p in Api.paths)   # nowy modul: zadnego numeru w zapytaniach integracji
    await ws.send_json({"id": 5, "type": "pelletcan/write", "pid": "0x2032", "value": 22.0})   # karta sprzed etapu 3 (z pamieci przegladarki): po numerach
    while (m := await ws.receive_json()).get("id") != 5:
        pass
    assert m["success"] and m["result"] == {"value": 22.0} and c.values["co1.comf_temp_set"] == 22.0
    Api.params_["0x2016"] = 234.0
    await ws.send_json({"id": 6, "type": "pelletcan/read", "pids": ["0x2016", "0x2032"]})
    while (m := await ws.receive_json()).get("id") != 6:
        pass
    assert m["result"] == {"0x2016": 234.0, "0x2032": 22.0, "_absent": []}   # karta dostaje wartosc surowa, jak dotad

    # karta na nazwach: te same dane, wartosci w jednostkach z ekranu, na nowym i na starym module
    async def ask(i, **msg):
        await ws.send_json({"id": i, **msg})
        while (m := await ws.receive_json()).get("id") != i:
            pass
        return m
    assert (await ask(7, type="pelletcan/subscribe", names=True))["success"]
    ev = (await ws.receive_json())["event"]
    assert ev["values"] == c.values and ev["values"]["kociol.temp"] == 70.0 and "0x" not in str(ev)
    assert (await ask(8, type="pelletcan/read", keys=["co1.room_measured_temp", "co1.comf_temp_set", "nie.ma"]))["result"] == {"co1.room_measured_temp": 23.4, "co1.comf_temp_set": 22.0, "_absent": []}
    assert (await ask(9, type="pelletcan/write", key="co1.comf_temp_set", value=23.5))["result"] == {"value": 23.5} and Api.params_["0x2032"] == 23.5
    assert not (await ask(10, type="pelletcan/write", key="nie.ma", value=1))["success"] and not (await ask(11, type="pelletcan/write", value=1))["success"]
    await ask(13, type="unsubscribe_events", subscription=7)

    await ws.send_json({"id": 14, "type": "unsubscribe_events", "subscription": 1})
    while (await ws.receive_json()).get("id") != 14:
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


async def test_zmiana_firmware_w_locie(hass):
    """Aktualizacja albo cofniecie firmware modulu bez restartu HA: integracja sama przechodzi miedzy nazwami i numerami."""
    Api.slownik = 1
    e = await _setup(hass)
    c = hass.data[DOMAIN][e.entry_id]
    assert not c.api.use_keys
    Api.slownik = 2
    for _ in range(13):
        await c.async_refresh()
    assert c.last_update_success and c.api.use_keys and c.values["kociol.temp"] == 61.5
    Api.slownik = None   # cofniecie: /api/v znika, pierwszy odczyt sie nie uda, nastepny rozpoznaje modul od nowa
    await c.async_refresh()
    await c.async_refresh()
    assert c.last_update_success and not c.api.use_keys and c.values["kociol.temp"] == 61.5


async def test_skala_wartosci_spoza_zestawu(hass):
    """Sredni tlen: modul po numerze oddaje 127, encja ma pokazac 12.7 na nowym i starym module, a karta nadal dostac 127."""
    for slownik in (2, None):
        Api.slownik = slownik; Api.params_["0x3613"] = 127.0
        e = await _setup(hass)
        hass.config_entries.async_update_entry(e, options={CONF_KEYS: ["statystyki.average_oxygen_for_30pct_pwr"]})
        await hass.async_block_till_done()
        c = hass.data[DOMAIN][e.entry_id]
        assert c.values["statystyki.average_oxygen_for_30pct_pwr"] == 12.7 and c.pid_values["0x3613"] == 127.0
        assert [s.attributes["klucz"] for s in hass.states.async_all("sensor") if s.state == "12.7"] == ["statystyki.average_oxygen_for_30pct_pwr"]
        assert await hass.config_entries.async_remove(e.entry_id)
        await hass.async_block_till_done()


async def test_opcje_i_zapis_encja(hass):
    """Okno Opcji oddaje klucze, a encja number zapisuje po nazwie; numerow nie widac w stanie ani w bledzie."""
    e = await _setup(hass)
    f = await hass.config_entries.options.async_init(e.entry_id)
    assert "0x" not in str(f["data_schema"].schema[CONF_KEYS].config)
    f = await hass.config_entries.options.async_configure(f["flow_id"], {"scan_interval": 5, CONF_KEYS: ["co1.comf_temp_set", "kociol.temp"]})
    await hass.async_block_till_done()
    assert f["type"] == "create_entry" and e.options[CONF_KEYS] == ["co1.comf_temp_set", "kociol.temp"]
    n = hass.states.async_all("number")[0]
    assert n.attributes["klucz"] == "co1.comf_temp_set" and n.attributes["min"] == 15 and n.attributes["max"] == 30 and "pid" not in n.attributes
    await hass.services.async_call("number", "set_value", {"entity_id": n.entity_id, "value": 21.5}, blocking=True)
    assert "PUT /api/p/co1.comf_temp_set" in Api.paths and hass.states.get(n.entity_id).state == "21.5"
    r = await hass.services.async_call(DOMAIN, "probe", {}, blocking=True, return_response=True)
    assert r["modules"][e.entry_id]["coordinator"]["by_name"] and r["modules"][e.entry_id]["api"]["params"]["ok"]


async def test_aktualizacja_bez_hasla(hass):
    """Bez hasla urzadzenia: wskazowka w oknie i przy Zainstaluj, modul nie dostaje zadnego polecenia; z haslem HA wgrywa plik, a zle haslo mowi, gdzie je poprawic."""
    from homeassistant.exceptions import HomeAssistantError
    from custom_components.pelletcan.update import TeklaFirmwareUpdate
    from custom_components.pelletcan.const import CONF_OTA_PW
    with patch.object(TeklaFirmwareUpdate, "_github_latest", return_value=("9.9.9", "http://gh/tekla_pellet.bin")):
        e = await _setup(hass)
    eid = next(s.entity_id for s in hass.states.async_all("update"))
    assert hass.states.get(eid).state == "on"
    s = hass.states.get(eid).attributes["release_summary"]
    assert "Hasło urządzenia" in s and s.endswith("”.")   # cala wskazowka, nieobcieta do 255 znakow
    async def zainstaluj():
        await hass.services.async_call("update", "install", {"entity_id": eid}, blocking=True)
    Api.paths = []
    with pytest.raises(HomeAssistantError, match="Brakuje hasła urządzenia.*Konfiguruj"):
        await zainstaluj()
    assert not any(p.startswith("POST") for p in Api.paths) and not hass.states.get(eid).attributes["in_progress"]

    with patch.object(TeklaFirmwareUpdate, "_github_latest", return_value=("9.9.9", "http://gh/tekla_pellet.bin")):
        hass.config_entries.async_update_entry(e, options={**e.options, CONF_OTA_PW: "zle"})
        await hass.async_block_till_done()   # zmiana opcji przeladowuje integracje
    assert hass.states.get(eid).state == "on" and not hass.states.get(eid).attributes["release_summary"]

    class Plik:
        status = 200
        async def read(self): return b"\xe9" + bytes(200000)
        async def __aenter__(self): return self
        async def __aexit__(self, *a): return None
    with patch("custom_components.pelletcan.update.async_get_clientsession") as ses, patch.object(Api, "ota_push", side_effect=TeklaError("bad_password")) as push:
        ses.return_value.get = lambda url: Plik()
        with pytest.raises(HomeAssistantError, match="nieprawidłowe hasło.*Konfiguruj"):
            await zainstaluj()
    assert push.call_args.args[0] == "zle"


async def test_antena(hass, monkeypatch):
    """Wybor anteny modulu: stary firmware = encja niedostepna; proba udana, chwilowy zanik sieci i powrot modulu na poprzednia antene (blad z powodem)."""
    from homeassistant.exceptions import HomeAssistantError
    st = {"ant": None, "wynik": "ok", "proby": 0}
    old = Api.call

    async def call(self, method, path, body=None, timeout=8):
        if path == "/api/diag" and st["ant"]: return {"ok": True, "can": True, "antenna": st["ant"], "rssi": -76}
        if path == "/api/antenna" and method == "POST":
            st["proby"] = 0
            if st["wynik"] == "ok": st["ant"] = body["antenna"]
            return {"ok": True, "apply_s": 45}
        if path == "/api/antenna":
            st["proby"] += 1
            if st["proby"] == 1: raise TeklaError("network")
            return {"ok": True, "trial": st["proby"] < 3, "active": st["ant"], "saved": st["ant"], "result": st["wynik"], "rssi": -60, "rssi_before": -76, "rssi_after": -60 if st["wynik"] == "ok" else -91}
        return await old(self, method, path, body, timeout)

    monkeypatch.setattr(Api, "call", call)
    monkeypatch.setattr("custom_components.pelletcan.select.TeklaAntennaSelect._poll", 0)
    e = await _setup(hass)
    from homeassistant.helpers import entity_registry as er
    eid = er.async_get(hass).async_get_entity_id("select", DOMAIN, "tp-1_antenna")
    assert hass.states.get(eid).state == "unavailable"
    st["ant"] = "internal"
    c = hass.data[DOMAIN][e.entry_id]
    c._n = 0
    await c.async_refresh(); await hass.async_block_till_done()
    assert hass.states.get(eid).state == "wbudowana"
    sel = lambda o: hass.services.async_call("select", "select_option", {"entity_id": eid, "option": o}, blocking=True)   # noqa: E731
    await sel("zewnętrzna")
    s = hass.states.get(eid)
    assert s.state == "zewnętrzna" and s.attributes["sygnal_przed"] == -76 and s.attributes["sygnal_po"] == -60
    await sel("wbudowana")
    st["wynik"] = "weaker"
    with pytest.raises(HomeAssistantError, match="słabszy"):
        await sel("zewnętrzna")
    assert hass.states.get(eid).state == "wbudowana"
    assert await hass.config_entries.async_reload(e.entry_id)   # sprzatanie rejestru przy starcie nie usuwa encji
    assert er.async_get(hass).async_get(eid)


async def test_restart_modulu(hass, monkeypatch):
    """Przycisk restartu: bez hasla i ze zlym haslem modul nie dostaje polecenia; po restarcie czekamy na wyzerowany czas pracy; modul, ktory nie wraca, to blad."""
    from homeassistant.exceptions import HomeAssistantError
    from homeassistant.helpers import entity_registry as er
    from custom_components.pelletcan.const import CONF_OTA_PW
    st = {"up": 5000, "wraca": True, "restarty": 0, "odczyty": 0}
    old = Api.call

    async def call(self, method, path, body=None, timeout=8):
        if path == "/api/info":
            st["odczyty"] += 1
            if st["restarty"] and st["odczyty"] % 2: raise TeklaError("network")
            return {"ok": True, "fw": "0.5.59", "can": "ok", "uptime": st["up"]}
        return await old(self, method, path, body, timeout)

    async def pw_json(self, method, path, body, token=None):
        if path != "/api/restart" and body["password"] != "dobre": raise TeklaError("bad_password")
        if path == "/api/restart":
            assert token == "T"
            st["restarty"] += 1; st["odczyty"] = 0
            if st["wraca"]: st["up"] = 3
        return {"ok": True, "token": "T"}

    monkeypatch.setattr(Api, "call", call); monkeypatch.setattr(Api, "_pw_json", pw_json)
    monkeypatch.setattr("custom_components.pelletcan.button.TeklaRestartButton._poll", 0)
    e = await _setup(hass)
    eid = er.async_get(hass).async_get_entity_id("button", DOMAIN, "tp-1_restart")
    press = lambda: hass.services.async_call("button", "press", {"entity_id": eid}, blocking=True)   # noqa: E731
    with pytest.raises(HomeAssistantError, match="Brakuje hasła"):
        await press()
    for pw, blad in (("zle", "nieprawidłowe hasło"), ("dobre", None)):
        hass.config_entries.async_update_entry(e, options={**e.options, CONF_OTA_PW: pw}); await hass.async_block_till_done()
        assert st["restarty"] == 0
        if blad:
            with pytest.raises(HomeAssistantError, match=blad): await press()
        else:
            await press()
    assert st["restarty"] == 1
    st.update(up=5000, wraca=False, restarty=0)
    with pytest.raises(HomeAssistantError, match="nie wrócił"):
        await press()


@pytest.mark.parametrize("nowy_ha", [False, True])
@pytest.mark.parametrize("stan,kanal", [("beta", "beta"), ("unavailable", None)])
async def test_mniej_encji_i_kanal_z_encji(hass, stan, kanal, nowy_ha):
    """0.5.63: piec zbednych encji znika z rejestru, wybor kanalu (dotad encja select) przechodzi do opcji, CAN zostaje w atrybucie Polaczenia."""
    from homeassistant.core import State
    from homeassistant.helpers import entity_registry as er
    from pytest_homeassistant_custom_component.common import mock_restore_cache
    reg = er.async_get(hass)
    dom = {"can": "binary_sensor", "version_fw": "sensor", "version_integration": "sensor", "last_alarm": "sensor", "fw_channel": "select"}
    mock_restore_cache(hass, [State("select.kanal", stan)])
    if nowy_ha:   # HA >= 2026.11: bez `last_states`, odczyt przez async_get_stored_state (pakiet testowy ma jeszcze starszy rdzen)
        from homeassistant.helpers.restore_state import async_get as restore_get
        stany = dict(restore_get(hass).last_states)

        class NowyMagazyn:
            async_get_stored_state = staticmethod(stany.get)
        api = patch("custom_components.pelletcan.restore_states", lambda h: NowyMagazyn())
        api.start()

    def przed(entry):
        for k, d in dom.items():
            reg.async_get_or_create(d, DOMAIN, f"{entry.data[CONF_ID]}_{k}", config_entry=entry, suggested_object_id="kanal" if k == "fw_channel" else k)
    e = await _setup(hass, przed)
    if nowy_ha:
        api.stop()
    assert not {x.unique_id.removeprefix(f"{e.data[CONF_ID]}_") for x in er.async_entries_for_config_entry(reg, e.entry_id)} & set(dom)
    assert e.options.get("fw_channel") == kanal
    con = next(s for s in hass.states.async_all("binary_sensor") if "zapis" in s.attributes)
    assert con.attributes["can"] == "ok"
    Api.can = False
    for _ in range(3):
        await hass.data[DOMAIN][e.entry_id].async_refresh()
    await hass.async_block_till_done()
    assert hass.states.get(con.entity_id).attributes["can"] == "brak odpowiedzi" and hass.states.get(con.entity_id).state == "on"
    f = await hass.config_entries.options.async_init(e.entry_id)
    await hass.config_entries.options.async_configure(f["flow_id"], {"scan_interval": 5, CONF_KEYS: [], "fw_channel": "stabilny"})
    await hass.async_block_till_done()
    assert e.options["fw_channel"] == "stabilny"
