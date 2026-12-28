from __future__ import annotations

from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .catalog import NAMES
from .const import CONF_ID, DOMAIN
from .coordinator import TeklaCoordinator


class TeklaEntity(CoordinatorEntity[TeklaCoordinator]):
    _attr_has_entity_name = True

    def __init__(self, coordinator: TeklaCoordinator) -> None:
        super().__init__(coordinator)
        e = coordinator.entry
        self._dev = e.data[CONF_ID]
        self._attr_device_info = DeviceInfo(identifiers={(DOMAIN, self._dev)}, name=e.title, manufacturer="PelletCAN", model="Moduł CAN ESP32-C6 (Estyma igneoTouch)",
                                            sw_version=(coordinator.info or {}).get("fw"), configuration_url=coordinator.api.base + "/")


class TeklaParamEntity(TeklaEntity):
    """Encja jednego parametru (klucz w atrybucie `klucz`): gdy kociol go nie ma (zbior 'absent' koordynatora) - stan 'unavailable' z atrybutem powodu; tak samo, gdy modul zyje, a kociol milczy na CAN (stara wartosc nie udaje biezacej); po odpowiedzi wraca. Encji nie usuwamy z rejestru."""
    _key: str

    def __init__(self, coordinator: TeklaCoordinator, key: str) -> None:
        super().__init__(coordinator)
        self._key = key
        self._attr_unique_id = f"{self._dev}_{key}"
        self._attr_name = NAMES[key]

    @property
    def param_absent(self) -> bool:
        return self._key in self.coordinator.absent

    @property
    def available(self) -> bool:
        return self.coordinator.last_update_success and self.coordinator.boiler_ok and not self.param_absent

    @property
    def extra_state_attributes(self):
        a = {"klucz": self._key}
        if self.param_absent:
            a["powod"] = "parametr nieobecny w kotle (starszy firmware sterownika?) - ukryty do czasu odpowiedzi"
        elif not self.coordinator.boiler_ok:
            a["powod"] = "kocioł nie odpowiada na magistrali CAN"
        return a
