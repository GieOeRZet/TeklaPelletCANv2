"""Czujniki wybrane w konfiguratorze (Opcje -> Encje). Wartosci w jednostkach wyswietlanych, jak w panelu."""
from __future__ import annotations

from homeassistant.components.sensor import SensorEntity, SensorStateClass

from .catalog import CATALOG, is_writable
from .const import CONF_KEYS, DOMAIN
from .diag_sensor import DiagSensor, DIAG_KEYS
from .entity import TeklaParamEntity


async def async_setup_entry(hass, entry, async_add_entities):
    c = hass.data[DOMAIN][entry.entry_id]
    # zapisywalne parametry (token z zapisem + poziom) tworza number/select/switch zamiast czujnika
    async_add_entities([DiagSensor(c, k) for k in DIAG_KEYS])   # diagnostyka modulu (domyslnie wylaczone w rejestrze encji)
    async_add_entities([TeklaSensor(c, p) for p in entry.options.get(CONF_KEYS, []) if p in CATALOG and not is_writable(entry.data, entry.options, p)])


class TeklaSensor(TeklaParamEntity, SensorEntity):
    def __init__(self, coordinator, key: str) -> None:
        super().__init__(coordinator, key)
        e = CATALOG[key]
        unit = e.get("unit")
        self._attr_native_unit_of_measurement = unit
        if unit:
            self._attr_state_class = SensorStateClass.MEASUREMENT

    @property
    def native_value(self):
        return self.coordinator.values.get(self._key)

    @property
    def available(self) -> bool:
        return super().available and self._key in self.coordinator.values
