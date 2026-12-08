"""Czujniki diagnostyczne modulu (z /api/diag), domyslnie WYLACZONE w rejestrze encji - wlaczasz w razie potrzeby."""
from __future__ import annotations

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity, SensorStateClass
from homeassistant.const import EntityCategory, UnitOfTime

from .const import VERSION
from .entity import TeklaEntity

# klucz /api/diag -> (nazwa, jednostka, klasa urzadzenia)
_META = {
    "uptime": ("Czas pracy modułu", UnitOfTime.SECONDS, SensorDeviceClass.DURATION),
    "heap_free": ("Wolna pamięć RAM modułu", "B", None),
    "heap_min": ("Minimalna wolna pamięć RAM modułu", "B", None),
    "rssi": ("Sygnał Wi-Fi modułu", "dBm", SensorDeviceClass.SIGNAL_STRENGTH),
    "reset": ("Przyczyna ostatniego restartu (kod ESP-IDF)", None, None),
    "slot": ("Aktywna partycja firmware", None, None),
    "can_age_ms": ("Wiek ostatniej odpowiedzi kotła (CAN)", "ms", None),
}
DIAG_KEYS = tuple(_META)


class DiagSensor(TeklaEntity, SensorEntity):
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_entity_registry_enabled_default = False

    def __init__(self, coordinator, key: str) -> None:
        super().__init__(coordinator)
        name, unit, dc = _META[key]
        self._key = key
        self._attr_unique_id = f"{self._dev}_diag_{key}"
        self._attr_name = name
        self._attr_native_unit_of_measurement = unit
        self._attr_device_class = dc
        if unit and key != "uptime":
            self._attr_state_class = SensorStateClass.MEASUREMENT

    @property
    def native_value(self):
        return (self.coordinator.diag or {}).get(self._key)


class VersionSensor(TeklaEntity, SensorEntity):
    """Wersje oprogramowania: firmware modulu (z /api/identity) i integracji (z manifestu). Wlaczone domyslnie - widac od razu, czy moduł i integracja sa zgodne."""
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, coordinator, kind: str) -> None:
        super().__init__(coordinator)
        self._kind = kind
        self._attr_unique_id = f"{self._dev}_version_{kind}"
        self._attr_name = "Wersja firmware" if kind == "fw" else "Wersja integracji"
        self._attr_icon = "mdi:chip" if kind == "fw" else "mdi:package-variant"

    @property
    def native_value(self):
        if self._kind == "fw":
            return (self.coordinator.info or {}).get("fw")
        return VERSION
