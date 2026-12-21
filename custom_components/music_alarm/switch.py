"""Alarm on/off, and one switch per alarm group."""

from homeassistant.components.switch import SwitchEntity
from homeassistant.core import callback
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.dispatcher import async_dispatcher_connect

from .const import DOMAIN, SIGNAL_UPDATE
from .entity import AlarmEntity


async def async_setup_entry(hass, entry, async_add_entities):
    m = entry.runtime_data
    m.adders["switch"] = (async_add_entities, lambda a: [AlarmSwitch(m, a, "enabled")])
    m.group_adders["switch"] = (async_add_entities, lambda g: [GroupSwitch(m, g)])
    async_add_entities([AlarmSwitch(m, a, "enabled") for a in m.alarms])
    async_add_entities([GroupSwitch(m, g) for g in m.groups])


class AlarmSwitch(AlarmEntity, SwitchEntity):
    _attr_icon = "mdi:alarm"

    @property
    def is_on(self) -> bool:
        return bool(self.alarm.get("enabled"))

    @property
    def extra_state_attributes(self):
        a = self.manager.effective(self.alarm)
        group = self.manager.group_of(self.alarm)
        return {"time": a.get("time"), "days": a.get("days"), "players": a.get("players"),
                "calendar_mode": a.get("calendar_mode"), "keywords": a.get("keywords"),
                "group": group.get("name") if group else None, "active": self.manager.is_active(self.alarm)}

    async def async_turn_on(self, **kwargs) -> None:
        await self.manager.async_update(self.alarm_id, {"enabled": True})

    async def async_turn_off(self, **kwargs) -> None:
        await self.manager.async_stop(self.alarm_id, reason="disabled")
        await self.manager.async_update(self.alarm_id, {"enabled": False})


class GroupSwitch(SwitchEntity):
    """Switches all alarms of a group on or off at once (their own switches are kept)."""

    _attr_has_entity_name = True
    _attr_name = None
    _attr_should_poll = False
    _attr_icon = "mdi:alarm-multiple"

    def __init__(self, manager, group_id: str) -> None:
        self.manager = manager
        self.group_id = group_id
        self._attr_unique_id = f"group_{group_id}_enabled"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, f"group_{group_id}")},
            name=manager.group_name(manager.groups[group_id]),
            manufacturer="Music Alarm",
            model="Alarm group",
        )

    @property
    def group(self) -> dict:
        return self.manager.groups.get(self.group_id, {})

    @property
    def available(self) -> bool:
        return self.group_id in self.manager.groups

    @property
    def is_on(self) -> bool:
        return bool(self.group.get("enabled", True))

    @property
    def extra_state_attributes(self):
        members = [a["name"] for a in self.manager.alarms.values() if a.get("group") == self.group_id]
        g = self.group
        return {"alarms": members, "calendar_override": g.get("calendar_override"),
                "calendar_mode": g.get("calendar_mode"), "keywords": g.get("keywords")}

    async def async_added_to_hass(self) -> None:
        self.async_on_remove(async_dispatcher_connect(self.hass, SIGNAL_UPDATE, self._update))

    @callback
    def _update(self) -> None:
        if self.hass and self.entity_id:
            self.async_write_ha_state()

    async def async_turn_on(self, **kwargs) -> None:
        await self.manager.async_set_group_enabled(self.group_id, True)

    async def async_turn_off(self, **kwargs) -> None:
        await self.manager.async_set_group_enabled(self.group_id, False)
