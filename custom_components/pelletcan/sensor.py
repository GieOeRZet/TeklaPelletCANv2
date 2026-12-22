"""Czujniki wybrane w konfiguratorze (Opcje -> Encje). Wartosci w jednostkach wyswietlanych, jak w panelu."""
from __future__ import annotations

from homeassistant.components.sensor import SensorEntity, SensorStateClass

from .catalog import CATALOG, NAMES, is_writable
from .const import CONF_PIDS, DOMAIN
from .diag_sensor import DiagSensor, DIAG_KEYS, VersionSensor
from .binary_sensor import alarm_text
from .entity import TeklaEntity, TeklaPidEntity


async def async_setup_entry(hass, entry, async_add_entities):
    c = hass.data[DOMAIN][entry.entry_id]
    # zapisywalne PID-y (token z zapisem + poziom) tworza number/select/switch zamiast czujnika
    async_add_entities([VersionSensor(c, "fw"), VersionSensor(c, "integration")])   # wersja firmware modulu i integracji
    async_add_entities([LastAlarm(c)])   # ostatni alarm z historii kotla (tekst panelu)
    async_add_entities([DiagSensor(c, k) for k in DIAG_KEYS])   # diagnostyka modulu (domyslnie wylaczone w rejestrze encji)
    async_add_entities([TeklaSensor(c, p) for p in entry.options.get(CONF_PIDS, []) if p in CATALOG and not is_writable(entry.data, entry.options, p)])


class TeklaSensor(TeklaPidEntity, SensorEntity):
    def __init__(self, coordinator, pid: str) -> None:
        super().__init__(coordinator)
        e = CATALOG[pid]
        self._pid = pid
        self._attr_unique_id = f"{self._dev}_{pid}"
        self._attr_name = NAMES[pid]
        self._attr_extra_state_attributes = {"pid": pid}
        unit = e.get("unit")
        self._attr_native_unit_of_measurement = unit
        if unit:
            self._attr_state_class = SensorStateClass.MEASUREMENT

    @property
    def native_value(self):
        v = self.coordinator.values.get(self._pid)
        f = CATALOG[self._pid].get("factor")
        return round(v * f, 2) if v is not None and f else v

    @property
    def available(self) -> bool:
        return super().available and self._pid in self.coordinator.values


class LastAlarm(TeklaEntity, SensorEntity):
    """Tekst ostatniego alarmu z historii kotla (pusty, gdy brak wpisow)."""
    _attr_name = "Ostatni alarm"

    def __init__(self, coordinator) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{self._dev}_last_alarm"

    @property
    def available(self) -> bool:
        return self.coordinator.last_update_success and self.coordinator.alarm is not None

    @property
    def native_value(self):
        a = self.coordinator.alarm or {}
        return alarm_text(a.get("code")) or "brak"

    @property
    def extra_state_attributes(self):
        a = self.coordinator.alarm or {}
        return {"kod": a.get("code"), "aktywny": a.get("active"), "potwierdzony": a.get("acked"), "czas_modulu": a.get("ts")}
