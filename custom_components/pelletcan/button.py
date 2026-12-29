"""Przycisk restartu modulu ESP (kociol pracuje dalej: steruje nim panel). Haslo urzadzenia z opcji integracji, jak przy aktualizacji firmware."""
from __future__ import annotations

import asyncio

from homeassistant.components.button import ButtonDeviceClass, ButtonEntity
from homeassistant.const import EntityCategory
from homeassistant.exceptions import HomeAssistantError

from .api import TeklaError
from .const import CONF_OTA_PW, CONF_WRITE, DOMAIN
from .entity import TeklaEntity
from .update import GDZIE_HASLO


async def async_setup_entry(hass, entry, async_add_entities):
    if entry.data.get(CONF_WRITE):
        async_add_entities([TeklaRestartButton(hass.data[DOMAIN][entry.entry_id])])


class TeklaRestartButton(TeklaEntity, ButtonEntity):
    _attr_name = "Restart modułu"
    _attr_device_class = ButtonDeviceClass.RESTART
    _attr_entity_category = EntityCategory.CONFIG
    _poll, _tries = 2, 45   # s, liczba odczytow: do ok. 90 s na powrot modulu

    def __init__(self, coordinator) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{self._dev}_restart"

    async def async_press(self) -> None:
        api = self.coordinator.api
        pw = self.coordinator.entry.options.get(CONF_OTA_PW)
        if not pw:
            raise HomeAssistantError(f"Brakuje hasła urządzenia, więc moduł nie został zrestartowany. Wpisz je tutaj: {GDZIE_HASLO}.")
        try:
            before = (await api.info()).get("uptime", 0)
            await api.restart(pw)
        except TeklaError as e:
            raise HomeAssistantError(f"Moduł nie przyjął restartu: {e.code}" + (f" (nieprawidłowe hasło urządzenia). Popraw je tutaj: {GDZIE_HASLO}" if e.code in ("bad_password", "unauthorized") else "")) from e
        for n in range(1, self._tries + 1):   # potwierdzenie = czas pracy liczony od nowa
            await asyncio.sleep(self._poll)
            try:
                up = (await api.info()).get("uptime", 0)
            except TeklaError:
                continue
            if up < before + n * self._poll - 1:
                await self.coordinator.async_request_refresh()
                return
        raise HomeAssistantError("Moduł przyjął restart, ale nie wrócił do sieci w 90 s. Sprawdź jego zasilanie i Wi-Fi.")
