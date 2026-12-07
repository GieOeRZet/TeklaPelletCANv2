"""Pobieranie diagnostyki z HA (Ustawienia -> Urzadzenia -> TeklaPelletCANv2 -> Pobierz diagnostykę): tozsamosc, /api/diag i dziennik modulu."""
from __future__ import annotations

from typing import Any

from .api import TeklaError
from .const import CONF_ID, DOMAIN

_HIDE = {"token", "ssid", "ota_password", "password", "host"}   # sekrety i dane sieci (ota_password = haslo urzadzenia z opcji integracji)


async def async_get_config_entry_diagnostics(hass, entry) -> dict[str, Any]:
    coord = hass.data[DOMAIN][entry.entry_id]
    out: dict[str, Any] = {"entry": {"title": entry.title, "id": entry.data.get(CONF_ID), "write": bool(entry.data.get("write")), "options": dict(entry.options)},
                           "last_update_success": coord.last_update_success, "info": coord.info, "diag": coord.diag, "values": len(coord.values),
                           "absent": sorted(coord.absent)}   # PID-y nieobecne w kotle (encje "unavailable"; dane tylko z pamieci)
    try:
        out["diag"] = await coord.api.diag()
        out["log"] = await coord.api.log()
    except TeklaError as e:
        out["error"] = e.code
    return _scrub(out)


def _scrub(o: Any) -> Any:
    if isinstance(o, dict):
        return {k: ("***" if k in _HIDE else _scrub(v)) for k, v in o.items()}
    if isinstance(o, list):
        return [_scrub(x) for x in o]
    return o
