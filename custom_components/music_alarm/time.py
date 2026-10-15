"""Alarm time, editable from dashboards."""

from datetime import time

from homeassistant.components.time import TimeEntity

from .entity import AlarmEntity


async def async_setup_entry(hass, entry, async_add_entities):
    m = entry.runtime_data
    m.adders["time"] = (async_add_entities, lambda a: [AlarmTime(m, a, "alarm_time")])
    async_add_entities([AlarmTime(m, a, "alarm_time") for a in m.alarms])


class AlarmTime(AlarmEntity, TimeEntity):
    _attr_icon = "mdi:clock-outline"

    @property
    def native_value(self) -> time | None:
        h, m = (int(x) for x in self.alarm.get("time", "07:00").split(":")[:2])
        return time(h, m)

    async def async_set_value(self, value: time) -> None:
        await self.manager.async_update(self.alarm_id, {"time": value.strftime("%H:%M")})
