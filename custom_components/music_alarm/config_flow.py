"""Config and options flow: alarms are added, edited and removed here."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigEntry, ConfigFlow, ConfigFlowResult, OptionsFlow
from homeassistant.core import callback
from homeassistant.helpers import selector as sel

from .const import (
    CONF_LOOKAHEAD,
    CONF_SOUND_DIRS,
    DEFAULT_ALARM,
    DEFAULT_LOOKAHEAD,
    DEFAULT_SOUND_DIRS,
    DOMAIN,
    MODE_OFF,
    MODE_ONLY,
    MODE_SKIP,
)

WEEKDAYS = ["0", "1", "2", "3", "4", "5", "6"]


class MusicAlarmConfigFlow(ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if self._async_current_entries():
            return self.async_abort(reason="single_instance_allowed")
        if user_input is not None:
            return self.async_create_entry(
                title="Music Alarm",
                data={},
                options={CONF_SOUND_DIRS: DEFAULT_SOUND_DIRS, CONF_LOOKAHEAD: DEFAULT_LOOKAHEAD},
            )
        return self.async_show_form(step_id="user")

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        return MusicAlarmOptionsFlow()


def _alarm_schema(sounds: dict[str, str], alarm: dict[str, Any]) -> vol.Schema:
    sound_options = [sel.SelectOptionDict(value=k, label=v) for k, v in sounds.items()]
    if alarm["sound"] not in sounds:
        sound_options.insert(0, sel.SelectOptionDict(value=alarm["sound"], label=alarm["sound"]))
    return vol.Schema({
        vol.Required("name", default=alarm["name"]): sel.TextSelector(),
        vol.Required("time", default=alarm["time"] + (":00" if alarm["time"].count(":") == 1 else "")): sel.TimeSelector(),
        vol.Optional("days", default=[str(d) for d in alarm["days"]]): sel.SelectSelector(
            sel.SelectSelectorConfig(options=WEEKDAYS, multiple=True, mode=sel.SelectSelectorMode.LIST, translation_key="weekday")
        ),
        vol.Required("players", default=alarm["players"]): sel.EntitySelector(
            sel.EntitySelectorConfig(domain=["media_player", "assist_satellite"], multiple=True)
        ),
        vol.Required("sound", default=alarm["sound"]): sel.SelectSelector(
            sel.SelectSelectorConfig(options=sound_options, mode=sel.SelectSelectorMode.DROPDOWN)
        ),
        vol.Optional("media", description={"suggested_value": alarm["media"]}): sel.TextSelector(),
        vol.Required("volume", default=alarm["volume"]): sel.NumberSelector(
            sel.NumberSelectorConfig(min=1, max=100, step=1, unit_of_measurement="%", mode=sel.NumberSelectorMode.SLIDER)
        ),
        vol.Required("fade_in", default=alarm["fade_in"]): sel.NumberSelector(
            sel.NumberSelectorConfig(min=0, max=600, step=5, unit_of_measurement="s", mode=sel.NumberSelectorMode.BOX)
        ),
        vol.Required("snooze", default=alarm["snooze"]): sel.NumberSelector(
            sel.NumberSelectorConfig(min=1, max=60, step=1, unit_of_measurement="min", mode=sel.NumberSelectorMode.BOX)
        ),
        vol.Required("max_minutes", default=alarm["max_minutes"]): sel.NumberSelector(
            sel.NumberSelectorConfig(min=0, max=120, step=1, unit_of_measurement="min", mode=sel.NumberSelectorMode.BOX)
        ),
        vol.Required("calendar_mode", default=alarm["calendar_mode"]): sel.SelectSelector(
            sel.SelectSelectorConfig(options=[MODE_OFF, MODE_SKIP, MODE_ONLY], translation_key="calendar_mode")
        ),
        vol.Optional("calendars", default=alarm["calendars"]): sel.EntitySelector(
            sel.EntitySelectorConfig(domain="calendar", multiple=True)
        ),
        vol.Optional("keywords", description={"suggested_value": alarm["keywords"]}): sel.TextSelector(),
        vol.Required("enabled", default=alarm["enabled"]): sel.BooleanSelector(),
    })


def _clean(user_input: dict[str, Any]) -> dict[str, Any]:
    data = dict(user_input)
    data["time"] = data["time"][:5]
    data["days"] = sorted(int(d) for d in data.get("days", []))
    for key in ("volume", "fade_in", "snooze", "max_minutes"):
        data[key] = int(data[key])
    data["media"] = (data.get("media") or "").strip()
    data["keywords"] = (data.get("keywords") or "").strip()
    data.setdefault("calendars", [])
    return data


class MusicAlarmOptionsFlow(OptionsFlow):
    def __init__(self) -> None:
        self._alarm_id: str | None = None

    @property
    def _manager(self):
        return self.config_entry.runtime_data

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        options = ["add_alarm", "settings"]
        if self._manager.alarms:
            options[1:1] = ["edit_alarm", "remove_alarm"]
        return self.async_show_menu(step_id="init", menu_options=options)

    # ---- add
    async def async_step_add_alarm(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        errors = {}
        if user_input is not None:
            data = _clean(user_input)
            if not data["players"]:
                errors["players"] = "no_players"
            else:
                await self._manager.async_add(data)
                return self._done()
        alarm = {**DEFAULT_ALARM, **(user_input or {})}
        return self.async_show_form(step_id="add_alarm", data_schema=_alarm_schema(await self._manager.async_list_sounds(), alarm), errors=errors)

    # ---- edit
    def _alarm_choice(self) -> vol.Schema:
        opts = [sel.SelectOptionDict(value=a, label=f"{x['name']} ({x['time']})") for a, x in self._manager.alarms.items()]
        return vol.Schema({vol.Required("alarm"): sel.SelectSelector(sel.SelectSelectorConfig(options=opts))})

    async def async_step_edit_alarm(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if user_input is not None:
            self._alarm_id = user_input["alarm"]
            return await self.async_step_edit_details()
        return self.async_show_form(step_id="edit_alarm", data_schema=self._alarm_choice())

    async def async_step_edit_details(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        alarm = self._manager.alarms[self._alarm_id]
        errors = {}
        if user_input is not None:
            data = _clean(user_input)
            if not data["players"]:
                errors["players"] = "no_players"
            else:
                await self._manager.async_update(self._alarm_id, data)
                return self._done()
        return self.async_show_form(
            step_id="edit_details", data_schema=_alarm_schema(await self._manager.async_list_sounds(), {**alarm, **(user_input or {})}),
            errors=errors, description_placeholders={"name": alarm["name"]},
        )

    # ---- remove
    async def async_step_remove_alarm(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if user_input is not None:
            await self._manager.async_remove(user_input["alarm"])
            return self._done()
        return self.async_show_form(step_id="remove_alarm", data_schema=self._alarm_choice())

    # ---- global settings
    async def async_step_settings(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if user_input is not None:
            dirs = [d.strip() for d in user_input.get(CONF_SOUND_DIRS, "").splitlines() if d.strip()]
            return self.async_create_entry(data={CONF_SOUND_DIRS: dirs, CONF_LOOKAHEAD: int(user_input[CONF_LOOKAHEAD])})
        opts = self.config_entry.options
        schema = vol.Schema({
            vol.Optional(CONF_SOUND_DIRS, default="\n".join(opts.get(CONF_SOUND_DIRS, DEFAULT_SOUND_DIRS))): sel.TextSelector(
                sel.TextSelectorConfig(multiline=True)
            ),
            vol.Required(CONF_LOOKAHEAD, default=opts.get(CONF_LOOKAHEAD, DEFAULT_LOOKAHEAD)): sel.NumberSelector(
                sel.NumberSelectorConfig(min=1, max=60, step=1, unit_of_measurement="d", mode=sel.NumberSelectorMode.BOX)
            ),
        })
        return self.async_show_form(step_id="settings", data_schema=schema)

    def _done(self) -> ConfigFlowResult:
        # reload so entities of added/removed/renamed alarms appear or disappear
        self.hass.config_entries.async_schedule_reload(self.config_entry.entry_id)
        return self.async_create_entry(data=dict(self.config_entry.options))
