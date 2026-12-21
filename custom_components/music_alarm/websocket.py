"""WebSocket API for the sidebar panel."""

from __future__ import annotations

from typing import Any
from urllib.parse import quote

import voluptuous as vol

from homeassistant.components import websocket_api
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.dispatcher import async_dispatcher_connect

from .const import DEFAULT_ALARM, DEFAULT_GROUP, DOMAIN, MODE_OFF, MODE_ONLY, MODE_SKIP, SIGNAL_UPDATE, SOUND_URL


def _manager(hass: HomeAssistant):
    entries = hass.config_entries.async_loaded_entries(DOMAIN)
    return entries[0].runtime_data if entries else None


async def _state(hass: HomeAssistant) -> dict[str, Any]:
    m = _manager(hass)
    token = hass.data.get("music_alarm_token", "")
    sounds = [
        {"value": k, "label": v, "url": f"{SOUND_URL}/{token}?s={quote(k)}"}
        for k, v in (await m.async_list_sounds()).items()
    ]
    return {"alarms": m.snapshot(), "groups": m.group_snapshot(), "sounds": sounds,
            "defaults": DEFAULT_ALARM, "group_defaults": DEFAULT_GROUP}


def _lists(m) -> dict[str, Any]:
    return {"alarms": m.snapshot(), "groups": m.group_snapshot()}


ALARM_SCHEMA = vol.Schema({
    vol.Optional("id"): str,
    vol.Required("name"): vol.All(str, vol.Length(min=1, max=60)),
    vol.Required("time"): vol.Match(r"^\d{1,2}:\d{2}"),
    vol.Required("days"): [vol.All(int, vol.Range(0, 6))],
    vol.Required("enabled"): bool,
    vol.Required("sound"): str,
    vol.Optional("media", default=""): str,
    vol.Optional("media_label", default=""): str,
    vol.Required("players"): [str],
    vol.Required("volume"): vol.All(vol.Coerce(int), vol.Range(1, 100)),
    vol.Required("fade_in"): vol.All(vol.Coerce(int), vol.Range(0, 600)),
    vol.Required("snooze"): vol.All(vol.Coerce(int), vol.Range(1, 60)),
    vol.Required("max_minutes"): vol.All(vol.Coerce(int), vol.Range(0, 120)),
    vol.Required("calendar_mode"): vol.In([MODE_OFF, MODE_SKIP, MODE_ONLY]),
    vol.Optional("calendars", default=[]): [str],
    vol.Optional("keywords", default=""): str,
    vol.Optional("group", default=""): str,
}, extra=vol.REMOVE_EXTRA)

GROUP_SCHEMA = vol.Schema({
    vol.Optional("id"): str,
    vol.Required("name"): vol.All(str, vol.Length(min=1, max=60)),
    vol.Optional("enabled", default=True): bool,
    vol.Optional("calendar_override", default=False): bool,
    vol.Optional("calendar_mode", default=MODE_OFF): vol.In([MODE_OFF, MODE_SKIP, MODE_ONLY]),
    vol.Optional("calendars", default=[]): [str],
    vol.Optional("keywords", default=""): str,
}, extra=vol.REMOVE_EXTRA)


@websocket_api.websocket_command({vol.Required("type"): "music_alarm/state"})
@websocket_api.async_response
async def ws_state(hass, connection, msg):
    m = _manager(hass)
    if not m:
        connection.send_error(msg["id"], "not_loaded", "Music Alarm is not set up")
        return
    # opening the panel re-checks calendars (new events show up right away)
    import time

    if time.monotonic() - getattr(m, "_last_panel_refresh", 0) > 30:
        m._last_panel_refresh = time.monotonic()
        await m.async_reschedule_all()
    connection.send_result(msg["id"], await _state(hass))


@websocket_api.websocket_command({vol.Required("type"): "music_alarm/calendar_check", vol.Required("alarm_id"): str})
@websocket_api.async_response
async def ws_calendar_check(hass, connection, msg):
    m = _manager(hass)
    aid = msg["alarm_id"]
    if aid not in m.alarms:
        connection.send_error(msg["id"], "not_found", "Unknown alarm")
        return
    await m.async_reschedule(aid)
    connection.send_result(msg["id"], {"days": await m.async_calendar_check(aid), **_lists(m)})


@websocket_api.websocket_command({vol.Required("type"): "music_alarm/subscribe"})
@callback
def ws_subscribe(hass, connection, msg):
    @callback
    def changed() -> None:
        if _manager(hass):
            connection.send_message(websocket_api.event_message(msg["id"], _lists(_manager(hass))))

    connection.subscriptions[msg["id"]] = async_dispatcher_connect(hass, SIGNAL_UPDATE, changed)
    connection.send_result(msg["id"])


@websocket_api.require_admin
@websocket_api.websocket_command({vol.Required("type"): "music_alarm/save", vol.Required("alarm"): dict})
@websocket_api.async_response
async def ws_save(hass, connection, msg):
    m = _manager(hass)
    try:
        data = ALARM_SCHEMA(msg["alarm"])
    except vol.Invalid as err:
        connection.send_error(msg["id"], "invalid", str(err))
        return
    data["time"] = "{:02d}:{}".format(int(data["time"].split(":")[0]), data["time"].split(":")[1][:2])
    data["days"] = sorted(set(data["days"]))
    if data.get("group") not in m.groups:
        data["group"] = ""
    alarm_id = data.pop("id", None)
    if alarm_id and alarm_id in m.alarms:
        await m.async_update(alarm_id, data)
    else:
        alarm_id = await m.async_add(data)
    connection.send_result(msg["id"], {"id": alarm_id, **(await _state(hass))})


@websocket_api.require_admin
@websocket_api.websocket_command({vol.Required("type"): "music_alarm/delete", vol.Required("alarm_id"): str})
@websocket_api.async_response
async def ws_delete(hass, connection, msg):
    await _manager(hass).async_remove(msg["alarm_id"])
    connection.send_result(msg["id"], await _state(hass))


@websocket_api.websocket_command({
    vol.Required("type"): "music_alarm/action",
    vol.Required("alarm_id"): str,
    vol.Required("action"): vol.In(["test", "stop", "snooze", "skip", "toggle"]),
})
@websocket_api.async_response
async def ws_action(hass, connection, msg):
    m = _manager(hass)
    aid, action = msg["alarm_id"], msg["action"]
    if aid not in m.alarms:
        connection.send_error(msg["id"], "not_found", "Unknown alarm")
        return
    if action == "test":
        await m.async_ring(aid)
    elif action == "stop":
        await m.async_stop(aid)
    elif action == "snooze":
        await m.async_snooze(aid)
    elif action == "skip":
        await m.async_skip_next(aid, not m.alarms[aid].get("skip_next"))
    elif action == "toggle":
        enabled = not m.alarms[aid].get("enabled")
        if not enabled:
            await m.async_stop(aid, reason="disabled")
        await m.async_update(aid, {"enabled": enabled})
    connection.send_result(msg["id"], _lists(m))


@websocket_api.require_admin
@websocket_api.websocket_command({
    vol.Required("type"): "music_alarm/group_save",
    vol.Required("group"): dict,
    vol.Optional("members"): [str],
})
@websocket_api.async_response
async def ws_group_save(hass, connection, msg):
    m = _manager(hass)
    try:
        data = GROUP_SCHEMA(msg["group"])
    except vol.Invalid as err:
        connection.send_error(msg["id"], "invalid", str(err))
        return
    if data.get("id") and data["id"] not in m.groups:
        data.pop("id")
    members = [a for a in msg["members"] if a in m.alarms] if "members" in msg else None
    group_id = await m.async_save_group(data, members)
    connection.send_result(msg["id"], {"id": group_id, **_lists(m)})


@websocket_api.require_admin
@websocket_api.websocket_command({vol.Required("type"): "music_alarm/group_delete", vol.Required("group_id"): str})
@websocket_api.async_response
async def ws_group_delete(hass, connection, msg):
    m = _manager(hass)
    await m.async_remove_group(msg["group_id"])
    connection.send_result(msg["id"], _lists(m))


@websocket_api.websocket_command({
    vol.Required("type"): "music_alarm/group_toggle",
    vol.Required("group_id"): str,
    vol.Optional("enabled"): bool,
})
@websocket_api.async_response
async def ws_group_toggle(hass, connection, msg):
    m = _manager(hass)
    gid = msg["group_id"]
    if gid not in m.groups:
        connection.send_error(msg["id"], "not_found", "Unknown group")
        return
    enabled = msg.get("enabled", not m.groups[gid].get("enabled", True))
    await m.async_set_group_enabled(gid, enabled)
    connection.send_result(msg["id"], _lists(m))


def _ma_items(resp: Any) -> list[dict[str, Any]]:
    """Flatten Music Assistant search/library results."""
    out: list[dict[str, Any]] = []
    groups = resp.values() if isinstance(resp, dict) else [resp]
    for group in groups:
        items = group.get("items", []) if isinstance(group, dict) else group
        for it in items or []:
            if not isinstance(it, dict) or not it.get("uri"):
                continue
            artists = ", ".join(a.get("name", "") for a in it.get("artists") or [] if isinstance(a, dict))
            out.append({
                "uri": it["uri"], "name": it.get("name", ""), "type": it.get("media_type", ""),
                "image": it.get("image") if isinstance(it.get("image"), str) else None,
                "subtitle": artists or (it.get("owner") or ""),
            })
    return out


@websocket_api.websocket_command({vol.Required("type"): "music_alarm/ma_search", vol.Optional("query", default=""): str})
@websocket_api.async_response
async def ws_ma_search(hass, connection, msg):
    """Find playlists, radio stations, albums and songs in Music Assistant."""
    entries = hass.config_entries.async_loaded_entries("music_assistant")
    if not entries:
        connection.send_result(msg["id"], {"available": False, "items": []})
        return
    entry_id = entries[0].entry_id
    query = msg["query"].strip()
    items: list[dict[str, Any]] = []
    try:
        if query:
            resp = await hass.services.async_call(
                "music_assistant", "search",
                {"config_entry_id": entry_id, "name": query, "media_type": ["playlist", "radio", "album", "track"]},
                blocking=True, return_response=True,
            )
            items = _ma_items(resp)
        else:
            for media_type in ("playlist", "radio"):
                resp = await hass.services.async_call(
                    "music_assistant", "get_library",
                    {"config_entry_id": entry_id, "media_type": media_type},
                    blocking=True, return_response=True,
                )
                items += _ma_items(resp)
    except Exception as err:  # MA offline or API changed
        connection.send_error(msg["id"], "ma_error", str(err))
        return
    order = {"playlist": 0, "radio": 1, "album": 2, "track": 3}
    items.sort(key=lambda x: order.get(x["type"], 9))
    connection.send_result(msg["id"], {"available": True, "items": items[:60]})


def async_register(hass: HomeAssistant) -> None:
    for handler in (ws_state, ws_subscribe, ws_save, ws_delete, ws_action, ws_ma_search, ws_calendar_check,
                    ws_group_save, ws_group_delete, ws_group_toggle):
        websocket_api.async_register_command(hass, handler)
