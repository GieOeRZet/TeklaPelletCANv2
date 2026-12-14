"""Encje zapisu (wybor z listy): parametry typu enum/przelacznik z etykietami z panelu."""
from __future__ import annotations

from homeassistant.components.select import SelectEntity
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.restore_state import RestoreEntity

from .api import TeklaError
from .catalog import CATALOG, NAMES, is_writable
from .const import CONF_PIDS, DOMAIN
from .entity import TeklaEntity, TeklaPidEntity


async def async_setup_entry(hass, entry, async_add_entities):
    c = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([TeklaChannelSelect(c)])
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


class TeklaChannelSelect(TeklaEntity, SelectEntity, RestoreEntity):
    """Kanal aktualizacji firmware modulu: stabilny (domyslnie) albo beta (przedwydanie 'beta' w repo publicznym). Wybor zapamietany po restarcie; encja `update` czyta go przy sprawdzaniu."""
    _attr_name = "Kanał aktualizacji firmware"
    _attr_options = ["stabilny", "beta"]

    def __init__(self, coordinator) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{self._dev}_fw_channel"
        coordinator.fw_channel = getattr(coordinator, "fw_channel", "stabilny")

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        last = await self.async_get_last_state()
        if last and last.state in self._attr_options:
            self.coordinator.fw_channel = last.state

    @property
    def current_option(self) -> str:
        return getattr(self.coordinator, "fw_channel", "stabilny")

    async def async_select_option(self, option: str) -> None:
        if option in self._attr_options:
            self.coordinator.fw_channel = option
            self.async_write_ha_state()
