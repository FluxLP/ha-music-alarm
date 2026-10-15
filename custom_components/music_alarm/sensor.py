"""Next ring time, per alarm and overall."""

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity

from .entity import AlarmEntity


async def async_setup_entry(hass, entry, async_add_entities):
    m = entry.runtime_data
    m.adders["sensor"] = (async_add_entities, lambda a: [NextAlarm(m, a, "next_ring")])
    async_add_entities([NextAlarm(m, a, "next_ring") for a in m.alarms] + [NextAlarm(m, None, "next_alarm")])


class NextAlarm(AlarmEntity, SensorEntity):
    _attr_device_class = SensorDeviceClass.TIMESTAMP
    _attr_icon = "mdi:alarm-check"

    @property
    def native_value(self):
        if self.alarm_id:
            snooze = self.manager.snoozed_until.get(self.alarm_id)
            nxt = self.manager.next_ring.get(self.alarm_id)
            return min(x for x in (snooze, nxt) if x) if (snooze or nxt) else None
        return self.manager.next_alarm()[1]

    @property
    def extra_state_attributes(self):
        if self.alarm_id:
            return {
                "skipped": self.manager.skip_reason.get(self.alarm_id),
                "snoozed_until": self.manager.snoozed_until.get(self.alarm_id),
                "skip_next": self.alarm.get("skip_next"),
            }
        aid, _ = self.manager.next_alarm()
        return {"alarm": self.manager.alarms.get(aid, {}).get("name") if aid else None, "alarm_id": aid}
