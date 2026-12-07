"""Klient REST modulu TeklaPellet (docs/API_ESP.md, api = 2)."""
from __future__ import annotations

import asyncio
import math
import re
from typing import Any

import aiohttp


_PID_RE = re.compile(r"0[xX][0-9A-Fa-f]{1,4}")


def norm_pid(pid: object) -> str | None:
    """Numer rejestru w postaci '0xABCD' albo None (chroni sciezke/zapytanie URL przed dowolnym tekstem)."""
    s = str(pid).strip()
    return f"0x{int(s, 16):04X}" if _PID_RE.fullmatch(s) else None


def _absent_list(j: dict) -> list[str] | None:
    """Pole 'absent' odpowiedzi modulu jako znormalizowana lista PID (None, gdy modul go nie zwraca)."""
    a = j.get("absent")
    if not isinstance(a, list):
        return None
    return [p for p in (norm_pid(x) for x in a) if p]


class TeklaError(Exception):
    """Blad komunikacji lub odpowiedzi modulu."""

    def __init__(self, code: str, msg: str = "") -> None:
        super().__init__(msg or code)
        self.code = code


class TeklaApi:
    def __init__(self, session: aiohttp.ClientSession, host: str, token: str | None = None) -> None:
        self._s = session
        self.host = host
        self.token = token

    @property
    def base(self) -> str:
        return (self.host if self.host.startswith("http") else f"http://{self.host}").rstrip("/")

    async def call(self, method: str, path: str, body: dict | None = None, timeout: float = 8) -> dict[str, Any]:
        headers = {"Authorization": f"Bearer {self.token}"} if self.token else {}
        try:
            async with asyncio.timeout(timeout):
                async with self._s.request(method, self.base + path, json=body, headers=headers) as r:
                    try:
                        j = await r.json(content_type=None)
                    except Exception:  # noqa: BLE001
                        raise TeklaError("bad_response") from None
        except (aiohttp.ClientError, TimeoutError) as e:
            raise TeklaError("network", str(e)) from e
        if not isinstance(j, dict) or not j.get("ok"):
            raise TeklaError((j or {}).get("code", "error") if isinstance(j, dict) else "error")
        return j

    async def identity(self) -> dict[str, Any]:
        return await self.call("GET", "/api/identity")

    async def pair(self, password: str, name: str, write: bool = False) -> dict[str, Any]:
        return await self.call("POST", "/api/pair", {"password": password, "name": name, "write": write})

    async def state_ex(self) -> tuple[dict[str, float], list[str] | None]:
        """Stan zestawu 'na zywo' + lista PID uznanych przez modul za nieobecne w kotle (None = starszy modul bez pola 'absent')."""
        j = await self.call("GET", "/api/state?all=1")
        return {k: float(v) for k, v in (j.get("v") or {}).items()}, _absent_list(j)

    async def state(self) -> dict[str, float]:
        return (await self.state_ex())[0]

    async def info(self) -> dict[str, Any]:
        return await self.call("GET", "/api/info")

    async def params_ex(self, pids: list[str]) -> tuple[dict[str, float], list[str] | None]:
        """Odczyt PID-ow + lista 'absent' (PID-y nieobecne w kotle wg modulu; None = starszy modul bez tego pola).
        PID bez wartosci i bez wpisu w absent = jeszcze nie odczytany (PENDING)."""
        out: dict[str, float] = {}
        absent: list[str] | None = None
        pids = [p for p in (norm_pid(x) for x in pids) if p]
        for i in range(0, len(pids), 30):
            j = await self.call("GET", "/api/params?pids=" + ",".join(pids[i : i + 30]), timeout=15)
            out.update({k: float(v) for k, v in (j.get("values") or {}).items()})
            a = _absent_list(j)
            if a is not None:
                absent = (absent or []) + a
        return out, absent

    async def params(self, pids: list[str]) -> dict[str, float]:
        return (await self.params_ex(pids))[0]

    async def write(self, pid: str, value: float) -> float:
        """Zapis parametru (tylko token z uprawnieniem zapisu); zwraca wartosc po odczycie zwrotnym."""
        p = norm_pid(pid)
        if p is None or not math.isfinite(float(value)):
            raise TeklaError("bad_request", "niepoprawny PID albo wartosc")
        return float((await self.call("PUT", f"/api/param/{p}", {"value": float(value)}, timeout=12)).get("v", value))

    async def alarms(self, n: int = 1) -> dict[str, Any]:
        """Najnowsze alarmy z pierscienia historii kotla (GET /api/alarms?n=N): {pos, count, alarms:[{n, code, active, acked, ts}]}."""
        return await self.call("GET", f"/api/alarms?n={n}")

    async def diag(self) -> dict[str, Any]:
        """Diagnostyka modulu (wersje, reset, pamiec, Wi-Fi, CAN) - GET /api/diag."""
        return await self.call("GET", "/api/diag")

    async def log(self) -> list[str]:
        """Dziennik modulu (ostatnie linie w RAM) - GET /api/log."""
        return [str(x) for x in (await self.call("GET", "/api/log")).get("lines", [])]

    async def update_info(self) -> dict[str, Any]:
        """Ostatnie wydanie firmware (modul sam pyta GitHub) - GET /api/update."""
        return await self.call("GET", "/api/update", timeout=25)

    async def update_start(self) -> None:
        """Start aktualizacji firmware (token z zapisem) - POST /api/update."""
        await self.call("POST", "/api/update", timeout=12)

    async def update_status(self) -> dict[str, Any]:
        return await self.call("GET", "/api/update/status")

    async def ota_push(self, password: str, image: bytes, timeout: float = 240) -> None:
        """Wgranie obrazu firmware z HA (jak tools/ota_upload.py): login haslem urzadzenia -> odblokowanie serwisowe (5 min) -> POST /api/ota/fw."""
        async def _json(method: str, path: str, body: dict, token: str | None = None) -> dict:
            h = {"Authorization": f"Bearer {token}"} if token else {}
            try:
                async with asyncio.timeout(15):
                    async with self._s.request(method, self.base + path, json=body, headers=h) as r:
                        j = await r.json(content_type=None)
            except (aiohttp.ClientError, TimeoutError) as e:
                raise TeklaError("network", str(e)) from e
            if not isinstance(j, dict) or not j.get("ok"):
                raise TeklaError((j or {}).get("code", "error") if isinstance(j, dict) else "error")
            return j
        tok = (await _json("POST", "/api/login", {"password": password}))["token"]
        await _json("POST", "/api/service/unlock", {"password": password}, tok)
        try:
            async with asyncio.timeout(timeout):
                async with self._s.post(self.base + "/api/ota/fw", data=image, headers={"Authorization": f"Bearer {tok}", "Content-Type": "application/octet-stream"}) as r:
                    txt = await r.text()
                    if r.status != 200:
                        raise TeklaError(f"ota_http_{r.status}", txt[:200])
        except (aiohttp.ClientError, TimeoutError) as e:
            raise TeklaError("network", str(e)) from e

    async def alarm_ack(self, n: int) -> dict[str, Any]:
        """Potwierdzenie alarmu jak w panelu (POST /api/alarms/ack {n}); token z zapisem; modul zeruje bit 17 rejestru 0x4010+n i sprawdza odczytem."""
        return await self.call("POST", "/api/alarms/ack", {"n": int(n)}, timeout=12)
