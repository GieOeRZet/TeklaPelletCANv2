"""Czujnik polaczenia z modulem - jedyna encja tworzona domyslnie."""
from __future__ import annotations

from homeassistant.components.binary_sensor import BinarySensorDeviceClass, BinarySensorEntity

import json
from pathlib import Path

from .const import DOMAIN
from .entity import TeklaEntity


async def async_setup_entry(hass, entry, async_add_entities):
    c = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([TeklaConnected(c), TeklaBoilerCan(c), TeklaAlarm(c)])


class TeklaConnected(TeklaEntity, BinarySensorEntity):
    _attr_device_class = BinarySensorDeviceClass.CONNECTIVITY
    _attr_name = "Połączenie"

    def __init__(self, coordinator):
        super().__init__(coordinator)
        self._attr_unique_id = f"{self._dev}_connected"

    @property
    def available(self) -> bool:   # offline = "wylaczony", nie "niedostepny"
        return True

    @property
    def is_on(self) -> bool:
        return bool(self.coordinator.last_update_success)

    @property
    def extra_state_attributes(self):
        i = self.coordinator.info or {}
        a = {k: i.get(k) for k in ("fw", "api", "can", "uptime", "id") if i.get(k) is not None}
        a["zapis"] = bool(self.coordinator.entry.data.get("write"))
        return a


class TeklaBoilerCan(TeklaEntity, BinarySensorEntity):
    """Kociol (CAN): wlaczony, gdy modul odbiera ramki z magistrali CAN (diag.can); wylaczony = modul zyje, ale kociol/magistrala nie odpowiada."""
    _attr_device_class = BinarySensorDeviceClass.CONNECTIVITY
    _attr_name = "Kocioł (CAN)"

    def __init__(self, coordinator):
        super().__init__(coordinator)
        self._attr_unique_id = f"{self._dev}_can"

    @property
    def available(self) -> bool:
        return self.coordinator.last_update_success

    @property
    def is_on(self) -> bool | None:
        d = self.coordinator.diag or {}
        if "can" in d:
            return bool(d.get("can"))
        i = self.coordinator.info or {}
        return (i.get("can") == "ok") if "can" in i else None

    @property
    def extra_state_attributes(self):
        d = self.coordinator.diag or {}
        return {k: d.get(k) for k in ("can_age_ms",) if d.get(k) is not None}


ALARM_TEXTS: dict[str, str] = json.loads((Path(__file__).parent / "alarm_codes.json").read_text(encoding="utf-8"))   # kod -> tekst panelu (PL)


def alarm_text(code) -> str:
    return ALARM_TEXTS.get(str(int(code)), f"kod {int(code)}") if code else ""


class TeklaAlarm(TeklaEntity, BinarySensorEntity):
    """Alarm kotla: wlaczony, gdy ktorykolwiek z 8 ostatnich wpisow historii alarmow jest aktywny (bit 16 rejestru alarmu)."""
    _attr_device_class = BinarySensorDeviceClass.PROBLEM
    _attr_name = "Alarm"

    def __init__(self, coordinator):
        super().__init__(coordinator)
        self._attr_unique_id = f"{self._dev}_alarm"

    @property
    def available(self) -> bool:
        return self.coordinator.last_update_success and self.coordinator.boiler_ok and self.coordinator.alarm is not None

    @property
    def is_on(self) -> bool | None:
        return self.coordinator.alarm_active is not None if self.coordinator.alarm is not None else None

    @property
    def extra_state_attributes(self):
        a = self.coordinator.alarm_active or self.coordinator.alarm or {}
        return {"kod": a.get("code"), "opis": alarm_text(a.get("code")), "potwierdzony": a.get("acked"), "czas_modulu": a.get("ts"), "zapisanych_alarmow": (self.coordinator.alarm or {}).get("count")}
