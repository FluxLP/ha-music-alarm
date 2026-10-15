"""Stop / snooze / skip buttons – easy targets for automations, Siri shortcuts and physical buttons."""

from homeassistant.components.button import ButtonEntity

from .entity import AlarmEntity


async def async_setup_entry(hass, entry, async_add_entities):
    m = entry.runtime_data
    m.adders["button"] = (async_add_entities, lambda a: [AlarmButton(m, a, k) for k in ("stop", "snooze", "skip_next", "test")])
    entities = [AlarmButton(m, None, k) for k in ("stop_all", "snooze_all")]
    for a in m.alarms:
        entities += [AlarmButton(m, a, k) for k in ("stop", "snooze", "skip_next", "test")]
    async_add_entities(entities)


ICONS = {"stop": "mdi:alarm-off", "stop_all": "mdi:alarm-off", "snooze": "mdi:alarm-snooze",
         "snooze_all": "mdi:alarm-snooze", "skip_next": "mdi:debug-step-over", "test": "mdi:play-circle-outline"}


class AlarmButton(AlarmEntity, ButtonEntity):
    def __init__(self, manager, alarm_id, key):
        super().__init__(manager, alarm_id, key)
        self._key = key
        self._attr_icon = ICONS[key]

    async def async_press(self) -> None:
        m = self.manager
        if self._key == "stop_all":
            await m.async_stop(None)
        elif self._key == "snooze_all":
            await m.async_snooze(None)
        elif self._key == "stop":
            await m.async_stop(self.alarm_id)
        elif self._key == "snooze":
            await m.async_snooze(self.alarm_id)
        elif self._key == "skip_next":
            await m.async_skip_next(self.alarm_id, not self.alarm.get("skip_next"))
        elif self._key == "test":
            await m.async_ring(self.alarm_id)
