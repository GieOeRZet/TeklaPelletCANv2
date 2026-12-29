"""Encje zapisu (wybor z listy): parametry typu enum/przelacznik z etykietami z panelu."""
from __future__ import annotations

import asyncio

from homeassistant.components.select import SelectEntity
from homeassistant.const import EntityCategory
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.restore_state import RestoreEntity

from .api import TeklaError
from .catalog import CATALOG, is_writable
from .const import CONF_KEYS, CONF_WRITE, DOMAIN
from .entity import TeklaEntity, TeklaParamEntity


async def async_setup_entry(hass, entry, async_add_entities):
    c = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([TeklaChannelSelect(c)] + ([TeklaAntennaSelect(c)] if entry.data.get(CONF_WRITE) else []))
    async_add_entities([TeklaSelect(c, p) for p in entry.options.get(CONF_KEYS, []) if is_writable(entry.data, entry.options, p) and CATALOG[p]["kind"] in ("enum", "switch") and CATALOG[p].get("options")])


class TeklaSelect(TeklaParamEntity, SelectEntity):
    def __init__(self, coordinator, key: str) -> None:
        super().__init__(coordinator, key)
        e = CATALOG[key]
        self._map = {int(k): v for k, v in e["options"].items()}
        self._attr_options = list(self._map.values())

    @property
    def current_option(self):
        v = self.coordinator.values.get(self._key)
        return self._map.get(int(v)) if v is not None else None

    async def async_select_option(self, option: str) -> None:
        raw = next((k for k, v in self._map.items() if v == option), None)
        if raw is None:
            return
        try:
            await self.coordinator.async_write(self._key, raw)
        except TeklaError as e:
            raise HomeAssistantError(f"Zapis {self._key} nieudany: {e.code}") from e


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


class TeklaAntennaSelect(TeklaEntity, SelectEntity):
    """Antena Wi-Fi modulu. Modul sam sprawdza nowa antene i wraca do poprzedniej, gdy traci siec albo zewnetrzna jest wyraznie slabsza; tu czekamy na wynik proby. Starszy firmware (bez pola `antenna` w diag) = niedostepna."""
    _attr_name = "Antena Wi-Fi modułu"
    _attr_icon = "mdi:antenna"
    _attr_entity_category = EntityCategory.CONFIG
    _attr_options = ["wbudowana", "zewnętrzna"]
    _poll, _tries = 3, 40   # s, liczba odczytow: proba (45 s) i powrot na poprzednia antene

    def __init__(self, coordinator) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{self._dev}_antenna"
        self._last: dict = {}

    @property
    def available(self) -> bool:
        return super().available and bool((self.coordinator.diag or {}).get("antenna"))

    @property
    def current_option(self) -> str | None:
        a = (self.coordinator.diag or {}).get("antenna")
        return self._attr_options[a == "external"] if a else None

    @property
    def extra_state_attributes(self):
        return {"sygnal_przed": self._last.get("rssi_before") or None, "sygnal_po": self._last.get("rssi_after") or None}

    async def async_select_option(self, option: str) -> None:
        want = "external" if option == "zewnętrzna" else "internal"
        api = self.coordinator.api
        try:
            await api.antenna_set(want == "external")
        except TeklaError as e:
            raise HomeAssistantError(f"Moduł nie przyjął zmiany anteny: {e.code}") from e
        j: dict = {}
        for _ in range(self._tries):   # w trakcie proby modul moze na chwile zniknac z sieci
            await asyncio.sleep(self._poll)
            try:
                j = await api.antenna()
            except TeklaError:
                continue
            if not j.get("trial"):
                break
        if not j or j.get("trial"):
            raise HomeAssistantError("Moduł nie podał wyniku zmiany anteny. Sprawdź za chwilę jego stan.")
        self._last = j
        self.coordinator.diag = {**(self.coordinator.diag or {}), "antenna": j.get("active"), "rssi": j.get("rssi")}
        self.async_write_ha_state()
        if j.get("active") != want:
            why = f"sygnał był słabszy ({j.get('rssi_after')} dBm zamiast {j.get('rssi_before')} dBm), sprawdź podłączenie anteny" if j.get("result") == "weaker" else "nie było na niej połączenia z siecią"
            raise HomeAssistantError(f"Moduł wrócił do poprzedniej anteny: {why}.")
