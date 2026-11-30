"""Katalog PID-ow (catalog.json) i fabryczne poziomy dostepu (access_levels.json): wspolne dla platform i konfiguratora."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

_D = Path(__file__).parent
CATALOG: dict[str, dict[str, Any]] = {e["pid"]: e for e in json.loads((_D / "catalog.json").read_text(encoding="utf-8"))["pids"]}
_ACC = json.loads((_D / "access_levels.json").read_text(encoding="utf-8"))
_LEVELS = {str(int(x["pin"])): int(x["level"]) for x in _ACC["levels"]}


def level_for_pin(pin: str) -> int | None:
    """Poziom wg fabrycznego PIN-u panelu (900/999/7153); None = nieznany PIN. PIN nie jest zapisywany."""
    p = (pin or "").strip().lstrip("0") or "0"
    return _LEVELS.get(p)


def is_writable(entry_data: dict, entry_options: dict, pid: str) -> bool:
    """Encja zapisu tylko gdy token ma zapis, PID jest na liscie panelu (jednoznaczny) i poziom wystarcza."""
    e = CATALOG.get(pid)
    return bool(e and e.get("write") and entry_data.get("write") and e.get("level_min", 0) <= int(entry_options.get("level", 0)))
