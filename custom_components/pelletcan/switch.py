"""Encje zapisu (przelacznik wl/wyl): parametry typu switch bez nazwanych opcji."""
from __future__ import annotations

from homeassistant.components.switch import SwitchEntity
from homeassistant.exceptions import HomeAssistantError

from .api import TeklaError
from .catalog import CATALOG, NAMES, is_writable
from .const import CONF_PIDS, DOMAIN
from .entity import TeklaPidEntity


async def async_setup_entry(hass, entry, async_add_entities):
    c = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([TeklaSwitch(c, p) for p in entry.options.get(CONF_PIDS, []) if is_writable(entry.data, entry.options, p) and CATALOG[p]["kind"] == "switch" and not CATALOG[p].get("options")])


class TeklaSwitch(TeklaPidEntity, SwitchEntity):
    def __init__(self, coordinator, pid: str) -> None:
        super().__init__(coordinator)
        e = CATALOG[pid]
        self._pid = pid
        self._attr_unique_id = f"{self._dev}_{pid}"
        self._attr_name = NAMES[pid]
        self._attr_extra_state_attributes = {"pid": pid}

    @property
    def is_on(self):
        v = self.coordinator.values.get(self._pid)
        return None if v is None else bool(v)

    async def _set(self, on: bool) -> None:
        try:
            await self.coordinator.async_write(self._pid, 1 if on else 0)
        except TeklaError as e:
            raise HomeAssistantError(f"Zapis {self._pid} nieudany: {e.code}") from e

    async def async_turn_on(self, **kwargs) -> None:
        await self._set(True)

    async def async_turn_off(self, **kwargs) -> None:
        await self._set(False)
