"""Music Alarm – alarm clocks for Home Assistant that ring through Music Assistant."""

from __future__ import annotations

import logging
import mimetypes
import secrets

import voluptuous as vol
from aiohttp import web

from homeassistant.components.http import HomeAssistantView
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.helpers import config_validation as cv

from pathlib import Path

from homeassistant.components import frontend
from homeassistant.components.http import StaticPathConfig

from . import voice, websocket
from .const import DOMAIN, PANEL_COMPONENT, PANEL_STATIC_URL, PANEL_URL_PATH, PLATFORMS, SOUND_URL, VERSION
from .manager import AlarmManager

_LOGGER = logging.getLogger(__name__)
CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)

type MusicAlarmConfigEntry = ConfigEntry[AlarmManager]


class SoundView(HomeAssistantView):
    """Serves alarm tones to the speakers.

    Music Assistant fetches the file without Home Assistant credentials, so
    the URL carries a random token instead, and only files offered as alarm
    sounds can be read.
    """

    url = SOUND_URL + "/{token}"
    name = "api:music_alarm:sound"
    requires_auth = False

    async def get(self, request: web.Request, token: str) -> web.StreamResponse:
        hass: HomeAssistant = request.app["hass"]
        if not secrets.compare_digest(token, hass.data.get("music_alarm_token", "")):
            return web.Response(status=404)
        entries = hass.config_entries.async_loaded_entries(DOMAIN)
        if not entries:
            return web.Response(status=404)
        manager = entries[0].runtime_data
        sound = request.query.get("s", "")
        loop = request.query.get("loop", "")
        if loop.isdigit() and 0 < int(loop) <= 3600:
            path = await manager.async_looped_file(sound, int(loop))
        else:
            path = manager.resolve_sound_path(sound)
        if not path:
            return web.Response(status=404)
        ctype = mimetypes.guess_type(path)[0] or "audio/ogg"
        return web.FileResponse(path, headers={"Content-Type": ctype})


def _alarm_ids(hass: HomeAssistant, call: ServiceCall) -> list[str | None]:
    """Resolve the optional alarm target (id, name or entity) of a service call."""
    manager: AlarmManager = hass.config_entries.async_loaded_entries(DOMAIN)[0].runtime_data
    wanted = call.data.get("alarm")
    if not wanted:
        return [None]
    for alarm_id, alarm in manager.alarms.items():
        if wanted in (alarm_id, alarm["name"]):
            return [alarm_id]
    # entity id of one of the alarm's entities
    from homeassistant.helpers import entity_registry as er

    if entry := er.async_get(hass).async_get(wanted):
        uid = entry.unique_id or ""
        return [uid.split("_")[0]] if uid.split("_")[0] in manager.alarms else []
    return []


async def async_setup(hass: HomeAssistant, config: dict) -> bool:
    hass.data["music_alarm_token"] = secrets.token_urlsafe(24)
    hass.http.register_view(SoundView())
    websocket.async_register(hass)
    voice.async_register_intents(hass)
    await hass.http.async_register_static_paths(
        [StaticPathConfig(PANEL_STATIC_URL, str(Path(__file__).parent / "frontend"), False)]
    )

    def manager() -> AlarmManager:
        return hass.config_entries.async_loaded_entries(DOMAIN)[0].runtime_data

    async def stop(call: ServiceCall) -> None:
        for aid in _alarm_ids(hass, call):
            await manager().async_stop(aid)

    async def snooze(call: ServiceCall) -> None:
        for aid in _alarm_ids(hass, call):
            await manager().async_snooze(aid, call.data.get("minutes"))

    async def skip_next(call: ServiceCall) -> None:
        for aid in _alarm_ids(hass, call):
            if aid:
                await manager().async_skip_next(aid, call.data.get("skip", True))

    async def ring_now(call: ServiceCall) -> None:
        for aid in _alarm_ids(hass, call):
            if aid:
                await manager().async_ring(aid)

    target = vol.Schema({vol.Optional("alarm"): cv.string}, extra=vol.ALLOW_EXTRA)
    hass.services.async_register(DOMAIN, "stop", stop, schema=target)
    hass.services.async_register(DOMAIN, "snooze", snooze, schema=target.extend({vol.Optional("minutes"): vol.All(int, vol.Range(1, 120))}))
    hass.services.async_register(DOMAIN, "skip_next", skip_next, schema=target.extend({vol.Optional("skip", default=True): bool}))
    hass.services.async_register(DOMAIN, "ring_now", ring_now, schema=target)
    return True


async def async_setup_entry(hass: HomeAssistant, entry: MusicAlarmConfigEntry) -> bool:
    manager = AlarmManager(hass, dict(entry.options))
    await manager.async_load()
    entry.runtime_data = manager
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(_async_reload))
    # bring device names and entity ids of existing alarms in line with their names
    for alarm_id in list(manager.alarms):
        manager.sync_registry(alarm_id)
        manager.prepare(alarm_id)
    _register_panel(hass)
    # voice commands ("Wecker aus", "snooze") for every Assist satellite
    hass.async_create_background_task(voice.async_install_sentences(hass), "music_alarm_sentences")
    return True


def _register_panel(hass: HomeAssistant) -> None:
    if PANEL_URL_PATH in hass.data.get("frontend_panels", {}):
        return
    german = (hass.config.language or "").startswith("de")
    frontend.async_register_built_in_panel(
        hass,
        component_name="custom",
        sidebar_title="Wecker" if german else "Alarms",
        sidebar_icon="mdi:alarm",
        frontend_url_path=PANEL_URL_PATH,
        require_admin=False,
        config={"_panel_custom": {
            "name": PANEL_COMPONENT,
            "module_url": f"{PANEL_STATIC_URL}/music-alarm-panel.js?v={VERSION}",
            "embed_iframe": False,
            "trust_external": False,
        }},
    )


async def async_remove_entry(hass: HomeAssistant, entry: MusicAlarmConfigEntry) -> None:
    frontend.async_remove_panel(hass, PANEL_URL_PATH)
    await voice.async_remove_sentences(hass)


async def _async_reload(hass: HomeAssistant, entry: MusicAlarmConfigEntry) -> None:
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: MusicAlarmConfigEntry) -> bool:
    ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if ok:
        await entry.runtime_data.async_unload()
    return ok
