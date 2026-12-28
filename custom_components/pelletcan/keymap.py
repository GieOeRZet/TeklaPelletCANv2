"""Klucz <-> numer rejestru (keymap.json). Przejsciowe: potrzebne modulom bez zgodnego slownika kluczy (firmware do 0.5.54), kartom (do etapu 3) i migracji encji z wersji 1.
Znika razem z obsluga numerow w module (docs/KLUCZE_ZAMIAST_PID.md, etap 5)."""
from __future__ import annotations

import json
import re
from pathlib import Path

_J = json.loads((Path(__file__).parent / "keymap.json").read_text(encoding="utf-8"))
VERSION: int = _J["version"]   # wersja slownika, z ktora wygenerowano katalog; modul z inna wersja (identity.keys) jest obslugiwany po numerach
_MAP: dict[str, list] = _J["keys"]
_KEY = {v[0]: k for k, v in _MAP.items()}
_PID_RE = re.compile(r"0[xX][0-9A-Fa-f]{1,4}")


def norm_pid(pid: object) -> str | None:
    """Numer rejestru w postaci '0xABCD' albo None (chroni sciezke/zapytanie URL przed dowolnym tekstem)."""
    s = str(pid).strip()
    return f"0x{int(s, 16):04X}" if _PID_RE.fullmatch(s) else None


def key_of(pid: object) -> str | None:
    return _KEY.get(norm_pid(pid) or "")


def pid_of(key: str) -> str | None:
    return _MAP[key][0] if key in _MAP else None


def from_params(key: str, v: float) -> float:
    """Wartosc z /api/params (po numerze, miejscami surowa) -> jednostki klucza."""
    d = _MAP[key][1]
    return v / d if d > 1 else v


def to_params(key: str, v: float) -> float:
    """Odwrotnie: wartosc klucza -> taka, jaka oddaje /api/params (karty przeliczaja ja same)."""
    d = _MAP[key][1]
    return float(f"{v * d:.10g}") if d > 1 else v
