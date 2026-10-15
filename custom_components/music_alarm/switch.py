"""Alarm on/off."""

from homeassistant.components.switch import SwitchEntity

from .entity import AlarmEntity


async def async_setup_entry(hass, entry, async_add_entities):
    m = entry.runtime_data
    m.adders["switch"] = (async_add_entities, lambda a: [AlarmSwitch(m, a, "enabled")])
    async_add_entities([AlarmSwitch(m, a, "enabled") for a in m.alarms])


class AlarmSwitch(AlarmEntity, SwitchEntity):
    _attr_icon = "mdi:alarm"

    @property
    def is_on(self) -> bool:
        return bool(self.alarm.get("enabled"))

    @property
    def extra_state_attributes(self):
        a = self.alarm
        return {"time": a.get("time"), "days": a.get("days"), "players": a.get("players"),
                "calendar_mode": a.get("calendar_mode"), "keywords": a.get("keywords")}

    async def async_turn_on(self, **kwargs) -> None:
        await self.manager.async_update(self.alarm_id, {"enabled": True})

    async def async_turn_off(self, **kwargs) -> None:
        await self.manager.async_stop(self.alarm_id, reason="disabled")
        await self.manager.async_update(self.alarm_id, {"enabled": False})
