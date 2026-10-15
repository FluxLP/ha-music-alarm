"""Is an alarm ringing right now?"""

from homeassistant.components.binary_sensor import BinarySensorEntity

from .entity import AlarmEntity


async def async_setup_entry(hass, entry, async_add_entities):
    m = entry.runtime_data
    m.adders["binary_sensor"] = (async_add_entities, lambda a: [Ringing(m, a, "ringing")])
    async_add_entities([Ringing(m, a, "ringing") for a in m.alarms] + [Ringing(m, None, "any_ringing")])


class Ringing(AlarmEntity, BinarySensorEntity):
    _attr_icon = "mdi:alarm-light"

    @property
    def is_on(self) -> bool:
        if self.alarm_id:
            return bool(self.manager.ringing.get(self.alarm_id))
        return self.manager.any_ringing()

    @property
    def extra_state_attributes(self):
        if self.alarm_id:
            return None
        return {"alarms": [self.manager.alarms[a]["name"] for a, r in self.manager.ringing.items() if r and a in self.manager.alarms]}
