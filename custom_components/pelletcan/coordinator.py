"""Koordynator danych: jeden odczyt zestawow 'na zywo' + rzadszy odczyt wybranych parametrow spoza tego zestawu. Wszystko pod kluczami (np. `kociol.temp`); po numerach pytaja juz tylko karty sprzed etapu 3 (pid_values, read_now, async_write_pid)."""
from __future__ import annotations

import logging
import time
from datetime import timedelta
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.util import dt as dt_util
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import TeklaApi, TeklaError
from .catalog import CATALOG
from .const import CONF_KEYS, CONF_SCAN, DEFAULT_SCAN, DOMAIN, EXTRA_EVERY
from .keymap import from_params, key_of, pid_of, to_params

_LOGGER = logging.getLogger(__name__)
ALWAYS = ("kociol.set_manual_temp",)   # zadana reczna kotla: karty pokazuja ja na postoju (kociol.set_result_temp < 60), a nie ma jej w zestawie "na zywo"
WRITTEN_TTL = 300      # s: parametr zapisany z HA, spoza zestawu "na zywo" i opcji, jest tyle czasu doczytywany; potem znika z wartosci (zamiast wisiec zamrozony)


class TeklaCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    def __init__(self, hass: HomeAssistant, entry: ConfigEntry, api: TeklaApi) -> None:
        super().__init__(hass, _LOGGER, name=DOMAIN, update_interval=timedelta(seconds=int(entry.options.get(CONF_SCAN, DEFAULT_SCAN))))
        self.api = api
        self.entry = entry
        self.extra: dict[str, float] = {}
        self.info: dict[str, Any] = {}
        self.diag: dict[str, Any] = {}
        self.alarm: dict[str, Any] | None = None   # najnowszy wpis historii alarmow (None = brak danych / starsze firmware)
        self.alarm_active: dict[str, Any] | None = None
        self._fw: str | None = None   # firmware, dla ktorego rozpoznano slownik kluczy (None = rozpoznaj przy najblizszym odczycie)
        self._abs_state: set[str] = set()   # klucze zestawu 'na zywo' nieobecne w kotle (z /api/state; tylko w pamieci, nie zapisywane)
        self._abs_extra: set[str] = set()   # j.w. dla parametrow z opcji
        self._abs_read: set[str] = set()    # j.w. dla odczytow z kart (ws read)
        self._written: dict[str, float] = {}   # klucz zapisany z HA -> czas (monotonic)
        self._can_bad = 0   # kolejne odczyty diag z can=false
        self._n = 0
        self.stats: dict[str, Any] = {"updates": 0, "failures": 0, "last_error": None, "last_ms": None, "last_ok": None, "last_fail": None}

    @property
    def values(self) -> dict[str, float]:
        return (self.data or {}).get("v", {})

    @property
    def absent(self) -> set[str]:
        """Klucze, ktorych kociol realnie nie ma (modul: >= 3 nieudane proby przy zywej magistrali). Parametr z wartoscia nie jest nieobecny."""
        return (self._abs_state | self._abs_extra | self._abs_read) - set(self.values)

    # ---- widok po numerach: tylko dla kart sprzed etapu 3, ktore przegladarka trzyma jeszcze w pamieci (znika w etapie 5)
    @property
    def pid_values(self) -> dict[str, float]:
        return {pid_of(k): v if CATALOG.get(k, {}).get("live") else to_params(k, v) for k, v in self.values.items() if pid_of(k)}

    @property
    def absent_pids(self) -> set[str]:
        return {p for k in self.absent if (p := pid_of(k))}

    @property
    def boiler_ok(self) -> bool:
        """False = modul zyje, ale kociol nie odpowiada na magistrali CAN (dwa kolejne odczyty diagnostyki, ok. 30 s): wartosci sa nieaktualne."""
        return self._can_bad < 2

    def _extra_keys(self, live: dict[str, float]) -> list[str]:
        """Parametry doczytywane osobno: z opcji, stale i ostatnio zapisane; bez zestawu 'na zywo' (przychodzi w calosci w kazdym odczycie)."""
        now = time.monotonic()
        for p in [p for p, t in self._written.items() if now - t > WRITTEN_TTL]:
            del self._written[p]
        want = dict.fromkeys([*self.entry.options.get(CONF_KEYS, []), *ALWAYS, *self._written])
        for p in set(self.extra) - set(want):
            del self.extra[p]
        return [p for p in want if p not in live and not CATALOG.get(p, {}).get("live")]

    @staticmethod
    def _merge_absent(prev: set[str], queried: list[str], got: list[str] | None) -> set[str]:
        """Odpowiedz z polem 'absent': klucze zapytane wychodza ze zbioru, wchodza te z listy. Bez pola (starszy modul) bez zmian."""
        if got is None:
            return prev
        return (prev - set(queried)) | set(got)

    async def read_keys(self, keys: list[str]) -> dict[str, float]:
        """Odczyt wskazanych parametrow z kotla (dla karty: ekrany list); aktualizuje zbior nieobecnych."""
        try:
            vals, ab = await self.api.read_ex(keys)
        except TeklaError:
            return {}
        self._abs_read = self._merge_absent(self._abs_read, keys, ab) - set(vals)
        self._forget(set(ab or []) - set(vals))
        return vals

    async def read_now(self, pids: list[str]) -> dict[str, float]:
        """Jak read_keys, ale po numerach (karta sprzed etapu 3)."""
        try:
            vals, ab = await self.api.params_ex(pids)
        except TeklaError:
            return {}
        keys = lambda x: [k for p in x if (k := key_of(p))]   # noqa: E731
        ab = None if ab is None else keys(ab)
        self._abs_read = self._merge_absent(self._abs_read, keys(pids), ab) - set(keys(vals))
        self._forget(set(ab or []) - set(keys(vals)))
        return vals

    def _forget(self, keys: set[str]) -> None:
        """Nieobecny parametr nie zachowuje starej wartosci (ani w 'extra', ani w biezacych danych)."""
        for p in keys:
            self.extra.pop(p, None)
        if self.data is not None and keys & set(self.data.get("v", {})):
            self.data = {**self.data, "v": {k: x for k, x in self.data["v"].items() if k not in keys}}

    async def async_write(self, key: str, value: float) -> float:
        """Zapis do kotla przez modul (odczyt zwrotny po stronie ESP); aktualizuje dane od razu."""
        v = await self.api.write_key(key, value)
        self._stored(key, v)
        return v

    async def async_write_pid(self, pid: str, value: float) -> float:
        """Zapis z karty sprzed etapu 3 (po numerze)."""
        v = await self.api.write(pid, value)
        if (key := key_of(pid)) is not None:
            self._stored(key, from_params(key, v))
        return v

    def _stored(self, key: str, v: float) -> None:
        if not CATALOG.get(key, {}).get("live"):
            self.extra[key] = v
            self._written[key] = time.monotonic()
        if self.data is not None:
            self.async_set_updated_data({"v": {**self.data["v"], key: v}})

    async def _async_update_data(self) -> dict[str, Any]:
        t0 = time.monotonic()
        try:
            if self._n % 12 == 0 or self._fw is None:
                self.info = await self.api.info()
            if self._fw is None or self.info.get("fw") != self._fw:   # start, blad w poprzednim cyklu albo inny firmware: modul mogl zmienic slownik kluczy
                await self.api.detect()
                self._fw = self.info.get("fw")
            v, ab = await self.api.state_ex()
            if ab is not None:   # lista dla calego zestawu 'na zywo' jest kompletna: zastepuje poprzednia
                self._abs_state = set(ab) - set(v)
            if self._n % 3 == 0:   # diagnostyka (m.in. stan CAN dla czujnika "Kociol (CAN)") co ok. 15 s
                try:
                    self.diag = await self.api.diag()
                    self._can_bad = self._can_bad + 1 if self.diag.get("can") is False else 0
                except TeklaError:   # starsze firmware bez /api/diag
                    pass
            if self._n % 6 == 0:   # co ok. 30 s (przy odswiezaniu 5 s): najnowszy alarm z historii kotla
                try:
                    aj = await self.api.alarms(8)
                    lst = aj.get("alarms") or []
                    self.alarm_active = next((a for a in lst if a.get("active")), None)   # najnowszy AKTYWNY wpis (moze byc starszy niz ostatni zapis historii)
                    self.alarm = {**lst[0], "count": aj.get("count", 0)} if lst else {"code": 0, "active": False, "acked": False, "ts": 0, "count": aj.get("count", 0)}
                except TeklaError:
                    pass
            sel = self._extra_keys(v)
            if sel and self._n % EXTRA_EVERY == 0:
                got, ab = await self.api.read_ex(sel)
                self.extra.update(got)
                self._abs_extra = self._merge_absent(self._abs_extra, sel, ab) - set(got)
                self._forget(self._abs_extra)
            self._n += 1
        except TeklaError as e:
            self._fw = None
            self.stats["failures"] += 1; self.stats["last_error"] = f"{e.code}: {e}"; self.stats["last_fail"] = dt_util.utcnow().isoformat()
            _LOGGER.warning("Modul %s: odczyt nieudany (%s: %s)", self.entry.title, e.code, e)
            if e.code in ("unauthorized", "bad_password"):
                raise ConfigEntryAuthFailed("Token odwolany - sparuj ponownie") from e
            raise UpdateFailed(f"{e.code}: {e}") from e
        self.stats["updates"] += 1; self.stats["last_ms"] = round((time.monotonic() - t0) * 1000); self.stats["last_ok"] = dt_util.utcnow().isoformat()
        return {"v": {**self.extra, **v}}
