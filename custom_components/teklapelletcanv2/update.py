"""Aktualizacja firmware modulu: encja `update` (powiadomienie o nowym wydaniu + instalacja z poziomu HA)."""
from __future__ import annotations

import asyncio
from datetime import timedelta
from typing import Any

from homeassistant.components.update import UpdateEntity, UpdateEntityFeature
from homeassistant.exceptions import HomeAssistantError

from .api import TeklaError
from .const import CONF_WRITE, DOMAIN
from .entity import TeklaEntity

SCAN_INTERVAL = timedelta(minutes=30)


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities([TeklaFirmwareUpdate(hass.data[DOMAIN][entry.entry_id])], True)


class TeklaFirmwareUpdate(TeklaEntity, UpdateEntity):
    _attr_name = "Firmware modułu"
    _attr_title = "TeklaPellet"
    _attr_release_url = "https://github.com/GieOeRZet/TeklaPelletCANv2/releases/latest"

    def __init__(self, coordinator) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{self._dev}_update"
        self._latest: str | None = None
        self._attr_in_progress = False
        # instalacja wymaga tokenu z zapisem (zgodnie z uprawnieniem nadanym przy dodawaniu integracji)
        if coordinator.entry.data.get(CONF_WRITE):
            self._attr_supported_features = UpdateEntityFeature.INSTALL | UpdateEntityFeature.PROGRESS

    @property
    def should_poll(self) -> bool:
        return True

    @property
    def installed_version(self) -> str | None:
        return (self.coordinator.info or {}).get("fw")

    @property
    def latest_version(self) -> str | None:
        return self._latest or self.installed_version

    async def async_update(self) -> None:
        try:
            j = await self.coordinator.api.update_info()
        except TeklaError:   # modul bez internetu albo starsze firmware - zostaje ostatnia znana wartosc
            return
        self._latest = j.get("latest") if j.get("available") else self.installed_version

    async def async_install(self, version: str | None, backup: bool, **kwargs: Any) -> None:
        api = self.coordinator.api
        try:
            await api.update_start()
        except TeklaError as e:
            raise HomeAssistantError("Moduł odrzucił aktualizację" + (" (token tylko do odczytu)" if e.code == "read_only_client" else f": {e.code}")) from e
        self._attr_in_progress = True
        self.async_write_ha_state()
        try:
            for _ in range(180):   # do ok. 6 min; po zakonczeniu modul sie restartuje (brak odpowiedzi = restart)
                await asyncio.sleep(2)
                try:
                    st = await api.update_status()
                except TeklaError:
                    break
                if st.get("state") in (4, 5):
                    if st.get("state") == 5:
                        raise HomeAssistantError(f"Aktualizacja nie powiodła się: {st.get('msg')}")
                    break
        finally:
            self._attr_in_progress = False
            self.async_write_ha_state()
        await self.coordinator.async_request_refresh()
