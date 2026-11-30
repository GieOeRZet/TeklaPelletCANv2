"""Katalog PID-ow (catalog.json): wspolny dla platform i konfiguratora."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

_D = Path(__file__).parent
CATALOG: dict[str, dict[str, Any]] = {e["pid"]: e for e in json.loads((_D / "catalog.json").read_text(encoding="utf-8"))["pids"]}


def is_writable(entry_data: dict, entry_options: dict, pid: str) -> bool:
    """Encja zapisu tylko gdy token ma zapis i PID jest zapisywalny wg modelu panelu (poziomy PIN obsluguje karta)."""
    e = CATALOG.get(pid)
    return bool(e and e.get("write") and entry_data.get("write"))
