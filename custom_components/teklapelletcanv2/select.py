"""Encje zapisu (wybor z listy): parametry typu enum/przelacznik z etykietami z panelu."""
from __future__ import annotations

from homeassistant.components.select import SelectEntity
from homeassistant.exceptions import HomeAssistantError

from .api import TeklaError
from .catalog import CATALOG, NAMES, is_writable
from .const import CONF_PIDS, DOMAIN
from .entity import TeklaPidEntity


async def async_setup_entry(hass, entry, async_add_entities):
    c = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([TeklaSelect(c, p) for p in entry.options.get(CONF_PIDS, []) if is_writable(entry.data, entry.options, p) and CATALOG[p]["kind"] in ("enum", "switch") and CATALOG[p].get("options")])


class TeklaSelect(TeklaPidEntity, SelectEntity):
    def __init__(self, coordinator, pid: str) -> None:
        super().__init__(coordinator)
        e = CATALOG[pid]
        self._pid = pid
        self._map = {int(k): v for k, v in e["options"].items()}
        self._attr_unique_id = f"{self._dev}_{pid}"
        self._attr_name = NAMES[pid]
        self._attr_extra_state_attributes = {"pid": pid}
        self._attr_options = list(self._map.values())

    @property
    def current_option(self):
        v = self.coordinator.values.get(self._pid)
        return self._map.get(int(v)) if v is not None else None

    async def async_select_option(self, option: str) -> None:
        raw = next((k for k, v in self._map.items() if v == option), None)
        if raw is None:
            return
        try:
            await self.coordinator.async_write(self._pid, raw)
        except TeklaError as e:
            raise HomeAssistantError(f"Zapis {self._pid} nieudany: {e.code}") from e
