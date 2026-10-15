"""Shared entity base: one device per alarm, plus a hub device."""

from __future__ import annotations

from homeassistant.core import callback
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.entity import Entity

from .const import DOMAIN, SIGNAL_UPDATE
from .manager import AlarmManager


class AlarmEntity(Entity):
    _attr_has_entity_name = True
    _attr_should_poll = False

    def __init__(self, manager: AlarmManager, alarm_id: str | None, key: str) -> None:
        self.manager = manager
        self.alarm_id = alarm_id
        self._attr_translation_key = key
        if alarm_id:
            self._attr_unique_id = f"{alarm_id}_{key}"
            self._attr_device_info = DeviceInfo(
                identifiers={(DOMAIN, alarm_id)},
                name=f"Wecker {manager.alarms[alarm_id]['name']}",
                manufacturer="Music Alarm",
                model="Alarm",
                via_device=(DOMAIN, "hub"),
            )
        else:
            self._attr_unique_id = f"hub_{key}"
            self._attr_device_info = DeviceInfo(identifiers={(DOMAIN, "hub")}, name="Music Alarm", manufacturer="Music Alarm", model="Hub")

    @property
    def alarm(self) -> dict:
        return self.manager.alarms.get(self.alarm_id, {})

    async def async_added_to_hass(self) -> None:
        self.async_on_remove(async_dispatcher_connect(self.hass, SIGNAL_UPDATE, self._update))

    @callback
    def _update(self) -> None:
        self.async_write_ha_state()
