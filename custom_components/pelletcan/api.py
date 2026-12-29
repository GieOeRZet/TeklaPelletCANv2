"""Klient REST modulu PelletCAN (docs/API_ESP.md, api = 2)."""
from __future__ import annotations

import asyncio
import math
from typing import Any

import aiohttp

from .keymap import VERSION as KEYS_VERSION, from_params, key_of, norm_pid, pid_of


def _absent_list(j: dict) -> list[str] | None:
    """Pole 'absent' odpowiedzi modulu jako znormalizowana lista PID (None, gdy modul go nie zwraca)."""
    a = j.get("absent")
    if not isinstance(a, list):
        return None
    return [p for p in (norm_pid(x) for x in a) if p]


def _absent_keys(j: dict) -> list[str] | None:
    a = j.get("absent")
    return [str(k) for k in a] if isinstance(a, list) else None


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
        self.use_keys = False   # modul ma ten sam slownik kluczy co integracja (ustawia koordynator przez detect); inaczej zapytania ida po numerach i sa tlumaczone tutaj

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

    async def detect(self) -> None:
        """Slownik musi miec DOKLADNIE te sama wersje: 1 = stare nazwy i skale, nowsza = nazwy, ktorych integracja moze nie znac."""
        self.use_keys = (await self.identity()).get("keys") == KEYS_VERSION

    async def pair(self, password: str, name: str, write: bool = False) -> dict[str, Any]:
        return await self.call("POST", "/api/pair", {"password": password, "name": name, "write": write})

    async def state_ex(self) -> tuple[dict[str, float], list[str] | None]:
        """Stan zestawu 'na zywo' (klucz -> wartosc) + lista kluczy uznanych przez modul za nieobecne w kotle (None = starszy modul bez pola 'absent')."""
        if self.use_keys:
            j = await self.call("GET", "/api/v")
            return {k: float(v) for k, v in (j.get("v") or {}).items()}, _absent_keys(j)
        j = await self.call("GET", "/api/state?all=1")   # w /api/state wartosci sa juz przeliczone (inaczej niz w /api/params)
        ab = _absent_list(j)
        return {k: float(v) for p, v in (j.get("v") or {}).items() if (k := key_of(p))}, None if ab is None else [k for p in ab if (k := key_of(p))]

    async def state(self) -> dict[str, float]:
        return (await self.state_ex())[0]

    async def info(self) -> dict[str, Any]:
        return await self.call("GET", "/api/info")

    async def read_ex(self, keys: list[str]) -> tuple[dict[str, float], list[str] | None]:
        """Odczyt parametrow po kluczach + lista 'absent' (klucze nieobecne w kotle; None = starszy modul bez tego pola)."""
        if not self.use_keys:
            vals, ab = await self.params_ex([p for k in keys if (p := pid_of(k))])
            return {k: from_params(k, v) for p, v in vals.items() if (k := key_of(p))}, None if ab is None else [k for p in ab if (k := key_of(p))]
        out: dict[str, float] = {}
        absent: list[str] = []
        for i in range(0, len(keys), 12):   # 12 kluczy po maks. 63 znaki miesci sie w limicie zapytania modulu (960 znakow)
            j = await self.call("GET", "/api/p?keys=" + ",".join(keys[i : i + 12]), timeout=15)
            out.update({k: float(v) for k, v in (j.get("values") or {}).items()})
            absent += _absent_keys(j) or []
        return out, absent

    async def write_key(self, key: str, value: float) -> float:
        """Zapis parametru po kluczu (tylko token z uprawnieniem zapisu); zwraca wartosc po odczycie zwrotnym."""
        if not self.use_keys:
            return await self.write(pid_of(key), value)   # parametry zapisywalne maja po numerze i po kluczu te same jednostki (sprawdza to generator)
        if pid_of(key) is None or not math.isfinite(float(value)):
            raise TeklaError("bad_request", "niepoprawny klucz albo wartosc")
        return float((await self.call("PUT", f"/api/p/{key}", {"value": float(value)}, timeout=12)).get("v", value))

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

    async def antenna(self) -> dict[str, Any]:
        """Antena Wi-Fi modulu (firmware >= 0.5.59): zapisana, uzywana, wynik ostatniej proby i sygnal przed/po - GET /api/antenna."""
        return await self.call("GET", "/api/antenna")

    async def antenna_set(self, external: bool) -> None:
        """Zmiana anteny (token z zapisem). Modul probuje do 45 s i sam wraca, gdy nie ma sieci albo zewnetrzna jest wyraznie slabsza."""
        await self.call("POST", "/api/antenna", {"antenna": "external" if external else "internal"})

    async def log(self) -> list[str]:
        """Dziennik modulu (ostatnie linie w RAM) - GET /api/log."""
        return [str(x) for x in (await self.call("GET", "/api/log")).get("lines", [])]

    async def update_info(self) -> dict[str, Any]:
        """Ostatnie wydanie firmware (modul sam pyta GitHub) - GET /api/update."""
        return await self.call("GET", "/api/update", timeout=25)

    async def _pw_json(self, method: str, path: str, body: dict, token: str | None = None) -> dict:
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

    async def _service_token(self, password: str) -> str:
        """Login haslem urzadzenia -> odblokowanie serwisowe (5 min); zwraca token tej sesji."""
        tok = (await self._pw_json("POST", "/api/login", {"password": password}))["token"]
        await self._pw_json("POST", "/api/service/unlock", {"password": password}, tok)
        return tok

    async def restart(self, password: str) -> None:
        """Restart modulu (nie kotla) - POST /api/restart, wymaga hasla urzadzenia."""
        await self._pw_json("POST", "/api/restart", {}, await self._service_token(password))

    async def ota_push(self, password: str, image: bytes, timeout: float = 240) -> None:
        """Wgranie obrazu firmware z HA (jak tools/ota_upload.py): odblokowanie serwisowe haslem -> POST /api/ota/fw."""
        tok = await self._service_token(password)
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
