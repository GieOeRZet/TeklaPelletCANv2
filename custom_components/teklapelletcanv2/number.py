"""Encje zapisu (liczby): tylko dla tokenu z uprawnieniem zapisu, PID wybrany w konfiguratorze i poziom >= wymaganego."""
from __future__ import annotations

from homeassistant.components.number import NumberEntity, NumberMode
from homeassistant.exceptions import HomeAssistantError

from .api import TeklaError
from .catalog import CATALOG, NAMES, is_writable
from .const import CONF_PIDS, DOMAIN
from .entity import TeklaPidEntity


async def async_setup_entry(hass, entry, async_add_entities):
    c = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([TeklaNumber(c, p) for p in entry.options.get(CONF_PIDS, []) if is_writable(entry.data, entry.options, p) and CATALOG[p]["kind"] == "number"])


class TeklaNumber(TeklaPidEntity, NumberEntity):
    _attr_mode = NumberMode.BOX

    def __init__(self, coordinator, pid: str) -> None:
        super().__init__(coordinator)
        e = CATALOG[pid]
        self._pid = pid
        self._attr_unique_id = f"{self._dev}_{pid}"
        self._attr_name = NAMES[pid]
        self._attr_extra_state_attributes = {"pid": pid}
        self._attr_native_min_value, self._attr_native_max_value, self._attr_native_step = e["min"], e["max"], e["step"]
        self._attr_native_unit_of_measurement = e.get("unit")

    @property
    def native_value(self):
        return self.coordinator.values.get(self._pid)

    async def async_set_native_value(self, value: float) -> None:
        try:
            await self.coordinator.async_write(self._pid, value)
        except TeklaError as e:
            raise HomeAssistantError(f"Zapis {self._pid} nieudany: {e.code}") from e
