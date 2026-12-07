from __future__ import annotations

from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import CONF_ID, DOMAIN
from .coordinator import TeklaCoordinator


class TeklaEntity(CoordinatorEntity[TeklaCoordinator]):
    _attr_has_entity_name = True

    def __init__(self, coordinator: TeklaCoordinator) -> None:
        super().__init__(coordinator)
        e = coordinator.entry
        self._dev = e.data[CONF_ID]
        self._attr_device_info = DeviceInfo(identifiers={(DOMAIN, self._dev)}, name=e.title, manufacturer="TeklaPellet", model="Moduł CAN ESP32-C6 (Estyma igneoTouch)",
                                            sw_version=(coordinator.info or {}).get("fw"), configuration_url=coordinator.api.base + "/")


class TeklaPidEntity(TeklaEntity):
    """Encja jednego PID: gdy kociol go nie ma (zbior 'absent' koordynatora) - stan 'unavailable' z atrybutem powodu; po odpowiedzi PID wraca. Encji nie usuwamy z rejestru."""
    _pid: str

    @property
    def pid_absent(self) -> bool:
        return self._pid in self.coordinator.absent

    @property
    def available(self) -> bool:
        return self.coordinator.last_update_success and not self.pid_absent

    @property
    def extra_state_attributes(self):
        a = {"pid": self._pid}
        if self.pid_absent:
            a["powod"] = "parametr nieobecny w kotle (starszy firmware sterownika?) - ukryty do czasu odpowiedzi"
        return a
