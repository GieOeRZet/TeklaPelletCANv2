"""Katalog PID-ow (catalog.json): wspolny dla platform i konfiguratora."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

_D = Path(__file__).parent
CATALOG: dict[str, dict[str, Any]] = {e["pid"]: e for e in json.loads((_D / "catalog.json").read_text(encoding="utf-8"))["pids"]}


# Nazwy encji bez numeru rejestru (PID trafia do atrybutu `pid`); powtarzajace sie nazwy dostaja kolejny numer (jak w liscie wyboru konfiguratora)
NAMES: dict[str, str] = {}
_seen: dict[str, int] = {}
for _e in CATALOG.values():
    _seen[_e["name"]] = _seen.get(_e["name"], 0) + 1
    NAMES[_e["pid"]] = _e["name"] if _seen[_e["name"]] == 1 else f"{_e['name']} #{_seen[_e['name']]}"


def platform_for(entry_data: dict, entry_options: dict, pid: str) -> str | None:
    """Platforma encji dla PID-u (ta sama regula co w platformach sensor/number/select/switch); None = PID spoza katalogu."""
    e = CATALOG.get(pid)
    if e is None:
        return None
    if not is_writable(entry_data, entry_options, pid):
        return "sensor"
    if e.get("kind") == "number":
        return "number"
    if e.get("kind") in ("enum", "switch") and e.get("options"):
        return "select"
    if e.get("kind") == "switch":
        return "switch"
    return "sensor"


def is_writable(entry_data: dict, entry_options: dict, pid: str) -> bool:
    """Encja zapisu tylko gdy token ma zapis i PID jest zapisywalny wg modelu panelu (poziomy PIN obsluguje karta)."""
    e = CATALOG.get(pid)
    return bool(e and e.get("write") and entry_data.get("write"))
