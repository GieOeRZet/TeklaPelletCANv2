"""Encje zapisu (przelacznik wl/wyl): parametry typu switch bez nazwanych opcji."""
from __future__ import annotations

from homeassistant.components.switch import SwitchEntity
from homeassistant.exceptions import HomeAssistantError

from .api import TeklaError
from .catalog import CATALOG, is_writable
from .const import CONF_KEYS, DOMAIN
from .entity import TeklaParamEntity


async def async_setup_entry(hass, entry, async_add_entities):
    c = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([TeklaSwitch(c, p) for p in entry.options.get(CONF_KEYS, []) if is_writable(entry.data, entry.options, p) and CATALOG[p]["kind"] == "switch" and not CATALOG[p].get("options")])


class TeklaSwitch(TeklaParamEntity, SwitchEntity):
    @property
    def is_on(self):
        v = self.coordinator.values.get(self._key)
        return None if v is None else bool(v)

    async def _set(self, on: bool) -> None:
        try:
            await self.coordinator.async_write(self._key, 1 if on else 0)
        except TeklaError as e:
            raise HomeAssistantError(f"Zapis {self._key} nieudany: {e.code}") from e

    async def async_turn_on(self, **kwargs) -> None:
        await self._set(True)

    async def async_turn_off(self, **kwargs) -> None:
        await self._set(False)
