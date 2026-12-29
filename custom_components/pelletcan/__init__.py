"""PelletCAN: integracja modulu ESP (most CAN <-> API) z kotlem pelletowym Estyma igneoTouch.

Domyslnie tworzy tylko to, co niezbedne (czujnik polaczenia). Pozostale encje wybierasz w konfiguratorze (Opcje). Karta `custom:pelletcan-classic-card`
(panel 1:1) dziala na danych koordynatora i nie wymaga tworzenia encji."""
from __future__ import annotations

import json
import logging
import asyncio
import math
import time
from pathlib import Path

import homeassistant.helpers.config_validation as cv
import voluptuous as vol
from homeassistant.components import websocket_api
from homeassistant.components.frontend import add_extra_js_url
from homeassistant.components.http import StaticPathConfig
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, ServiceCall, SupportsResponse, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.restore_state import async_get as restore_states
from homeassistant.helpers.typing import ConfigType

from .api import TeklaApi, TeklaError
from .catalog import platform_for
from .const import CHANNELS, CONF_CHANNEL, CONF_ID, CONF_KEYS, CONF_PIDS, CONF_TOKEN, DOMAIN, ENTRY_VERSION, URL_BASE, VERSION
from .coordinator import TeklaCoordinator
from .diag_sensor import DIAG_KEYS
from .keymap import key_of, norm_pid, pid_of

_LOGGER = logging.getLogger(__name__)
_PID = vol.All(str, vol.Match(r"^0[xX][0-9A-Fa-f]{1,4}$"))


def _finite(v: float) -> float:
    if not math.isfinite(v):
        raise vol.Invalid("wartosc musi byc skonczona")
    return v


PLATFORMS = ["binary_sensor", "button", "sensor", "number", "select", "switch", "update"]
CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    hass.data.setdefault(DOMAIN, {})
    www = Path(__file__).parent / "www"
    await hass.http.async_register_static_paths([
        StaticPathConfig(URL_BASE, str(www), False),
        StaticPathConfig(f"{URL_BASE}/v{VERSION}", str(www), True),   # adres wersjonowany: dane i grafiki kart z naglowkami cache (kazde wydanie = nowy adres)
    ])
    add_extra_js_url(hass, f"{URL_BASE}/pelletcan-classic-card.js?v={VERSION}")   # karta ladowana automatycznie (bez recznego dodawania zasobu)
    add_extra_js_url(hass, f"{URL_BASE}/pelletcan-modern-card.js?v={VERSION}")   # karta "Modern Glass" (poziomo)
    websocket_api.async_register_command(hass, ws_subscribe)
    websocket_api.async_register_command(hass, ws_read)
    websocket_api.async_register_command(hass, ws_write)
    websocket_api.async_register_command(hass, ws_alarms)
    websocket_api.async_register_command(hass, ws_alarm_ack)
    websocket_api.async_register_command(hass, ws_devices)
    websocket_api.async_register_command(hass, ws_network)
    hass.services.async_register(DOMAIN, "probe", _probe, supports_response=SupportsResponse.ONLY)
    hass.services.async_register(DOMAIN, "confirm_alarm", _confirm_alarm, supports_response=SupportsResponse.OPTIONAL)
    return True


async def async_migrate_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Wersja 1 -> 2: numery rejestrow w unique_id encji i w opcjach zamienione na klucze. Encje zostaja te same (entity_id, nazwa, obszar, historia): zmienia sie tylko unique_id w rejestrze.
    Dziala bez modulu (tabela keymap.json) i mozna ja przerwac: przy ponowieniu przeniesione encje sa pomijane. Starsza integracja nie uruchomi wpisu w wersji 2, wiec po cofnieciu wersji nic nie usunie."""
    if entry.version > ENTRY_VERSION:
        return False
    if entry.version == 1:
        reg = er.async_get(hass)
        dev = entry.data[CONF_ID]
        for e in er.async_entries_for_config_entry(reg, entry.entry_id):
            if not e.unique_id.startswith(f"{dev}_0x") or (key := key_of(e.unique_id[len(dev) + 1:])) is None:
                continue
            new = f"{dev}_{key}"
            if (other := reg.async_get_entity_id(e.domain, DOMAIN, new)) is not None:
                _LOGGER.warning("%s: parametr %s ma juz encje %s - pomijam", e.entity_id, key, other)
                continue
            reg.async_update_entity(e.entity_id, new_unique_id=new)
        old = entry.options.get(CONF_PIDS, [])
        keys = list(dict.fromkeys(k for p in old if (k := key_of(p))))
        hass.config_entries.async_update_entry(entry, options={**{k: v for k, v in entry.options.items() if k != CONF_PIDS}, CONF_KEYS: keys}, version=2)
        _LOGGER.info("Wpis %s przeniesiony na nazwy parametrow: %d", entry.title, len(keys))
    return True


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    api = TeklaApi(async_get_clientsession(hass), entry.data[CONF_HOST_KEY], entry.data[CONF_TOKEN])
    coord = TeklaCoordinator(hass, entry, api)
    await coord.async_config_entry_first_refresh()
    hass.data[DOMAIN][entry.entry_id] = coord
    _subs_attach(hass, entry.entry_id)   # otwarte karty: po przeladowaniu integracji przepnij je na nowy koordynator
    # usun encje, ktorych nie wybrano w konfiguratorze (zostaje czujnik polaczenia)
    params = {f"{entry.data[CONF_ID]}_{k}": k for k in entry.options.get(CONF_KEYS, [])}
    keep = set(params) | {f"{entry.data[CONF_ID]}_{x}" for x in ("antenna", "restart")} | {f"{entry.data[CONF_ID]}_connected", f"{entry.data[CONF_ID]}_update", f"{entry.data[CONF_ID]}_alarm"} | {f"{entry.data[CONF_ID]}_diag_{k}" for k in DIAG_KEYS}
    reg = er.async_get(hass)
    if CONF_CHANNEL not in entry.options and (sel := reg.async_get_entity_id("select", DOMAIN, f"{entry.data[CONF_ID]}_fw_channel")):   # do 0.5.62 kanal byl encja: przenies wybor do opcji, zanim encja zniknie
        rd = restore_states(hass)
        old = rd.async_get_stored_state(sel) if hasattr(rd, "async_get_stored_state") else getattr(rd, "last_states", {}).get(sel)   # HA 2026.11 zmienil budowe tego magazynu
        if old and old.state and old.state.state in CHANNELS:
            hass.config_entries.async_update_entry(entry, options={**entry.options, CONF_CHANNEL: old.state.state})
    for e in er.async_entries_for_config_entry(reg, entry.entry_id):
        if e.unique_id not in keep:
            reg.async_remove(e.entity_id)
        elif e.unique_id in params and platform_for(entry.data, entry.options, params[e.unique_id]) != e.domain:
            reg.async_remove(e.entity_id)   # parametr zmienil platforme (np. zmiana uprawnienia odczyt <-> zapis albo poprawka katalogu): stara encja zostalaby osierocona
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(_reload))
    return True


async def _reload(hass: HomeAssistant, entry: ConfigEntry) -> None:
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if ok:
        c = hass.data[DOMAIN].pop(entry.entry_id, None)
        if c is not None:
            _subs_detach(hass, c)
    return ok


CONF_HOST_KEY = "host"
_PROBE_KEYS = ["kociol.temp", "kociol.program", "konfiguracja.heating_configuration", "konfiguracja.hot_water_configuration", "konfiguracja.buffer_configuration", "konfiguracja.solar_configuration", "system.is_summer_time"]


async def _timed(name: str, coro) -> dict:
    t0 = time.monotonic()
    try:
        r = await coro
        return {"ok": True, "ms": round((time.monotonic() - t0) * 1000), "data": r}
    except TeklaError as e:
        return {"ok": False, "ms": round((time.monotonic() - t0) * 1000), "code": e.code, "msg": str(e)}
    except Exception as e:  # noqa: BLE001 - narzedzie diagnostyczne ma nie wyrzucac wyjatkow
        return {"ok": False, "ms": round((time.monotonic() - t0) * 1000), "code": type(e).__name__, "msg": str(e)}


async def _values(coro) -> dict:
    return (await coro)[0]


async def _probe(call: ServiceCall) -> dict:
    """Narzedzie diagnostyczne: odpytuje modul (czas i wynik kazdego punktu API), pokazuje stan koordynatora. Tylko odczyt; nic nie zapisuje do kotla."""
    out: dict = {"integration": VERSION, "modules": {}}
    for eid, c in call.hass.data.get(DOMAIN, {}).items():
        a = c.api
        state = await _timed("state", a.state())
        info = await _timed("info", a.info())
        diag = await _timed("diag", a.diag())
        ask = [str(k) for k in (call.data.get("keys") or [])] + [key_of(p) for p in (call.data.get("pids") or [])]   # `pids` = dawna postac (numery), tlumaczona na klucze
        extra = [k for k in dict.fromkeys(ask) if k and pid_of(k)][:40]   # opcjonalnie: dowolne parametry do odczytu (tylko odczyt, modul czyta je w tle i odpowiada przy kolejnym zapytaniu)
        params = await _timed("params", _values(a.read_ex(extra or _PROBE_KEYS)))
        if extra:
            await asyncio.sleep(4)
            params = await _timed("params", _values(a.read_ex(extra)))
        log = await _timed("log", a.log())
        upd = await _timed("update", a.update_info())
        alm = await _timed("alarms", a.alarms(3))
        if log.get("ok"):
            log["data"] = (log["data"] or [])[-40:]
        out["modules"][eid] = {
            "title": c.entry.title, "host": a.host, "write_token": bool(c.entry.data.get("write")),
            "coordinator": {"last_update_success": c.last_update_success, "interval_s": c.update_interval.total_seconds() if c.update_interval else None,
                            "values": len(c.values), "stats": c.stats, "by_name": a.use_keys, "params": {k: c.values[k] for k in sorted(c.values)}},
            "api": {"state": {**state, "data": (len(state["data"]) if state.get("ok") else None)}, "info": info, "diag": diag, "params": params, "update": upd, "alarms": alm, "log": log},
        }
    return out


def _coord(hass: HomeAssistant, entry_id: str | None) -> TeklaCoordinator | None:
    items = hass.data.get(DOMAIN, {})
    if entry_id and entry_id in items:
        return items[entry_id]
    return next(iter(items.values()), None) if items else None


def _snapshot(c: TeklaCoordinator, names: bool) -> dict:
    return {"values": c.values if names else c.pid_values, "connected": bool(c.last_update_success), "level": 0, "name": c.entry.title,
            "fw": (c.info or {}).get("fw"), "can": (c.info or {}).get("can"), "boiler": c.boiler_ok, "absent": sorted(c.absent if names else c.absent_pids)}


_SUBS = f"{DOMAIN}_subs"   # aktywne subskrypcje kart (osobny klucz: hass.data[DOMAIN] zawiera wylacznie koordynatory)


class _Sub:
    """Subskrypcja karty. Koordynator zmienia sie przy kazdym przeladowaniu integracji, wiec subskrypcja nie moze byc przywiazana do jednego obiektu."""

    def __init__(self, connection, msg_id: int, entry_id: str | None, names: bool) -> None:
        self.connection, self.msg_id, self.entry_id = connection, msg_id, entry_id
        self.names = names   # False = karta sprzed etapu 3 (z pamieci przegladarki): wartosci po numerach
        self.coord: TeklaCoordinator | None = None
        self._off = None

    @callback
    def push(self) -> None:
        if self.coord is not None:
            self.connection.send_message(websocket_api.event_message(self.msg_id, _snapshot(self.coord, self.names)))

    @callback
    def attach(self, c: TeklaCoordinator) -> None:
        self.detach()
        self.coord, self.entry_id = c, c.entry.entry_id
        self._off = c.async_add_listener(self.push)

    @callback
    def detach(self) -> None:
        if self._off is not None:
            self._off()
        self._off = self.coord = None


@callback
def _subs_detach(hass: HomeAssistant, c: TeklaCoordinator) -> None:
    for s in [s for s in hass.data.get(_SUBS, ()) if s.coord is c]:
        s.connection.send_message(websocket_api.event_message(s.msg_id, {**_snapshot(c, s.names), "connected": False}))   # karta pokazuje "offline" do czasu powrotu
        s.detach()


@callback
def _subs_attach(hass: HomeAssistant, entry_id: str) -> None:
    c = hass.data[DOMAIN][entry_id]
    for s in list(hass.data.get(_SUBS, ())):
        if s.coord is None and (s.entry_id == entry_id or hass.config_entries.async_get_entry(s.entry_id) is None):   # ten sam wpis albo wpis usuniety i dodany od nowa
            s.attach(c)
            s.push()


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/devices"})
@callback
def ws_devices(hass, connection, msg):
    connection.send_result(msg["id"], [{"entry_id": i, "name": c.entry.title} for i, c in hass.data.get(DOMAIN, {}).items()])


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/subscribe", vol.Optional("entry_id"): str, vol.Optional("names"): bool})
@callback
def ws_subscribe(hass, connection, msg):
    c = _coord(hass, msg.get("entry_id"))
    if c is None:
        connection.send_error(msg["id"], "not_found", "Brak skonfigurowanego modułu")
        return

    sub = _Sub(connection, msg["id"], c.entry.entry_id, msg.get("names", False))
    subs = hass.data.setdefault(_SUBS, set())
    subs.add(sub)
    sub.attach(c)

    @callback
    def unsubscribe() -> None:
        subs.discard(sub)
        sub.detach()

    connection.subscriptions[msg["id"]] = unsubscribe
    connection.send_result(msg["id"])
    sub.push()


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/read", vol.Exclusive("keys", "co"): [str], vol.Exclusive("pids", "co"): [_PID], vol.Optional("entry_id"): str})
@websocket_api.async_response
async def ws_read(hass, connection, msg):
    c = _coord(hass, msg.get("entry_id"))
    if c is None:
        connection.send_error(msg["id"], "not_found", "Brak skonfigurowanego modułu")
        return
    if "keys" in msg:
        keys = [k for k in msg["keys"] if pid_of(k)][:40]   # nieznana nazwa = brak wartosci, jak parametr jeszcze nieodczytany
        vals = await c.read_keys(keys)
        connection.send_result(msg["id"], {**vals, "_absent": sorted(set(keys) & c.absent)})   # '_absent': parametry z zapytania, ktorych kociol nie ma (karty je ukrywaja)
        return
    pids = msg.get("pids", [])[:40]
    vals = await c.read_now(pids)
    # plaski slownik pid->wartosc (jak dotad) + '_absent': PID-y z zapytania, ktorych kociol nie ma (karty je ukrywaja)
    connection.send_result(msg["id"], {**vals, "_absent": sorted({p for p in (norm_pid(x) for x in pids) if p} & c.absent_pids)})


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/write", vol.Exclusive("key", "co"): str, vol.Exclusive("pid", "co"): _PID, vol.Required("value"): vol.All(vol.Coerce(float), _finite), vol.Optional("entry_id"): str})
@websocket_api.async_response
async def ws_write(hass, connection, msg):
    """Zapis parametru z karty: dostępny dla każdego użytkownika HA, o ile konfiguracja integracji ma włączony zapis (Rekonfiguruj). Moduł sam waliduje parametr wg modelu i robi odczyt zwrotny."""
    c = _coord(hass, msg.get("entry_id"))
    if c is None:
        connection.send_error(msg["id"], "not_found", "Brak skonfigurowanego modułu")
        return
    if not c.entry.data.get("write"):
        connection.send_error(msg["id"], "read_only", "Zapis jest wyłączony w konfiguracji integracji (Ustawienia → Urządzenia → PelletCAN → Rekonfiguruj → uprawnienie).")
        return
    if "key" not in msg and "pid" not in msg:
        connection.send_error(msg["id"], "bad_request", "Brak nazwy parametru.")
        return
    try:
        v = await (c.async_write(msg["key"], msg["value"]) if "key" in msg else c.async_write_pid(msg["pid"], msg["value"]))
    except TeklaError as e:
        connection.send_error(msg["id"], e.code or "error", str(e))
        return
    connection.send_result(msg["id"], {"value": v})


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/alarms", vol.Optional("entry_id"): str, vol.Optional("n"): vol.All(int, vol.Range(min=1, max=8))})
@websocket_api.async_response
async def ws_alarms(hass, connection, msg):
    """Lista alarmow z modułu (GET /api/alarms?n=N, domyślnie 1 = najnowszy) dla karty; do wpisów dodaje tekst alarmu (alarm_codes.json)."""
    c = _coord(hass, msg.get("entry_id"))
    if c is None:
        connection.send_error(msg["id"], "not_found", "Brak skonfigurowanego modułu")
        return
    try:
        j = await c.api.alarms(msg.get("n", 1))
    except TeklaError as e:
        connection.send_error(msg["id"], e.code or "error", str(e))
        return
    texts = await hass.async_add_executor_job(_alarm_texts)
    connection.send_result(msg["id"], {"alarms": [{**a, "text": texts.get(str(a.get("code")), "")} for a in (j.get("alarms") or j.get("list") or [])]})


def _alarm_texts() -> dict[str, str]:
    """Kod alarmu -> tekst panelu (PL) z alarm_codes.json."""
    return json.loads((Path(__file__).parent / "alarm_codes.json").read_text(encoding="utf-8"))


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/network", vol.Optional("entry_id"): str})
@websocket_api.async_response
async def ws_network(hass, connection, msg):
    """Węzły CAN znane modułowi (GET /api/network: kocioł i ten moduł) dla ekranu SIEĆ karty."""
    c = _coord(hass, msg.get("entry_id"))
    if c is None:
        connection.send_error(msg["id"], "not_found", "Brak skonfigurowanego modułu")
        return
    try:
        j = await c.api.call("GET", "/api/network")
    except TeklaError as e:
        connection.send_error(msg["id"], e.code or "error", str(e))
        return
    connection.send_result(msg["id"], {"nodes": j.get("nodes") or []})

@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/alarm_ack", vol.Optional("entry_id"): str, vol.Required("n"): vol.All(int, vol.Range(min=0, max=19))})
@websocket_api.async_response
async def ws_alarm_ack(hass, connection, msg):
    """Potwierdzenie alarmu z karty (jak przycisk POTWIERDZ w panelu); wymaga wlaczonego zapisu w konfiguracji integracji."""
    c = _coord(hass, msg.get("entry_id"))
    if c is None:
        connection.send_error(msg["id"], "not_found", "Brak skonfigurowanego modułu")
        return
    if not c.entry.data.get("write"):
        connection.send_error(msg["id"], "read_only", "Zapis jest wyłączony w konfiguracji integracji (Ustawienia → Urządzenia → PelletCAN → Rekonfiguruj → uprawnienie).")
        return
    try:
        j = await c.api.alarm_ack(msg["n"])
    except TeklaError as e:
        connection.send_error(msg["id"], e.code or "error", str(e))
        return
    await c.async_request_refresh()
    connection.send_result(msg["id"], {k: v for k, v in j.items() if k != "ok"})


async def _confirm_alarm(call: ServiceCall) -> dict:
    """Usluga `pelletcan.confirm_alarm`: potwierdza alarm zdalnie (bez pola `n` - najnowszy niepotwierdzony). Wymaga zapisu w konfiguracji integracji i modulu >= 0.5.38."""
    out: dict = {}
    for eid, c in call.hass.data.get(DOMAIN, {}).items():
        if not c.entry.data.get("write"):
            raise HomeAssistantError("Zapis jest wyłączony w konfiguracji integracji")
        n = call.data.get("n")
        if n is None:
            try:
                lst = (await c.api.alarms(8)).get("alarms") or []
            except TeklaError as e:
                raise HomeAssistantError(f"Nie udało się odczytać alarmów z modułu: {e.code}") from e
            un = next((a for a in lst if a.get("unconfirmed", not a.get("acked", True))), None)
            if un is None:
                out[eid] = {"ok": True, "info": "brak niepotwierdzonych alarmów"}
                continue
            n = un["n"]
        try:
            out[eid] = await c.api.alarm_ack(int(n))
        except TeklaError as e:
            raise HomeAssistantError(f"Moduł nie potwierdził alarmu: {e.code}") from e
        await c.async_request_refresh()
    return out
