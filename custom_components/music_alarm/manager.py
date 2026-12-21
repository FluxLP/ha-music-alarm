"""Alarm logic: storage, scheduling, calendar rules, playback."""

from __future__ import annotations

import asyncio
import logging
import os
import uuid
from datetime import date, datetime, time, timedelta
from typing import Any

from homeassistant.core import CALLBACK_TYPE, HomeAssistant, callback
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.helpers.event import async_track_point_in_time, async_track_time_interval
from homeassistant.helpers.network import NoURLAvailableError, get_url
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .const import (
    AUDIO_EXT,
    CONF_LOOKAHEAD,
    CONF_SOUND_DIRS,
    DEFAULT_ALARM,
    DEFAULT_GROUP,
    GROUP_CALENDAR_KEYS,
    DEFAULT_LOOKAHEAD,
    DEFAULT_SOUND_DIRS,
    EVENT_RINGING,
    EVENT_SKIPPED,
    EVENT_SNOOZED,
    EVENT_STOPPED,
    MODE_ONLY,
    MODE_SKIP,
    SIGNAL_UPDATE,
    SOUND_URL,
    STORAGE_KEY,
    STORAGE_VERSION,
)

_LOGGER = logging.getLogger(__name__)
BUILTIN_DIR = os.path.join(os.path.dirname(__file__), "sounds")


class CalendarUnavailable(Exception):
    """None of the alarm's calendars is available in Home Assistant."""


class AlarmManager:
    """Keeps the alarms, schedules them and rings them."""

    def __init__(self, hass: HomeAssistant, options: dict[str, Any]) -> None:
        self.hass = hass
        self.options = options
        self._store: Store = Store(hass, STORAGE_VERSION, STORAGE_KEY)
        self.alarms: dict[str, dict[str, Any]] = {}
        self.groups: dict[str, dict[str, Any]] = {}
        # runtime state per alarm
        self.next_ring: dict[str, datetime | None] = {}
        self.skip_reason: dict[str, str | None] = {}
        self.ringing: dict[str, bool] = {}
        self.snoozed_until: dict[str, datetime | None] = {}
        self._timers: dict[str, CALLBACK_TYPE] = {}
        self._stop_timers: dict[str, CALLBACK_TYPE] = {}
        self._fade_tasks: dict[str, asyncio.Task] = {}
        self._saved_volume: dict[str, dict[str, float]] = {}
        # alarm id -> {entity_id: queue snapshot} of Music Assistant players
        self._queue_snapshots: dict[str, dict[str, dict[str, Any]]] = {}
        self._announce_tasks: dict[str, list[asyncio.Task]] = {}
        self._unsub_refresh: CALLBACK_TYPE | None = None
        # platform -> (async_add_entities, factory(alarm_id) -> entities)
        self.adders: dict[str, tuple] = {}
        # platform -> (async_add_entities, factory(group_id) -> entities)
        self.group_adders: dict[str, tuple] = {}
        self._loop_locks: dict[str, asyncio.Lock] = {}

    # ------------------------------------------------------------- storage

    async def async_load(self) -> None:
        data = await self._store.async_load() or {}
        for group in data.get("groups", []):
            self.groups[group["id"]] = {**DEFAULT_GROUP, **group}
        for alarm in data.get("alarms", []):
            self.alarms[alarm["id"]] = {**DEFAULT_ALARM, **alarm}
            if self.alarms[alarm["id"]].get("group") not in self.groups:
                self.alarms[alarm["id"]]["group"] = ""
        # migrate a legacy boolean skip (no date) to a dated one, so it still
        # skips exactly the next ring once instead of lingering indefinitely
        for alarm in self.alarms.values():
            if alarm.get("skip_next") and not alarm.get("skip_next_date"):
                when, _ = await self._compute_next(alarm, ignore_skip=True)
                alarm["skip_next_date"] = when.date().isoformat() if when else None
                alarm["skip_next"] = bool(alarm["skip_next_date"])
        # re-evaluate calendars regularly (events get added/removed)
        self._unsub_refresh = async_track_time_interval(
            self.hass, self._async_periodic, timedelta(minutes=15)
        )
        await self.async_reschedule_all()

    async def async_save(self) -> None:
        await self._store.async_save({"alarms": list(self.alarms.values()), "groups": list(self.groups.values())})

    async def async_unload(self) -> None:
        if self._unsub_refresh:
            self._unsub_refresh()
        for unsub in list(self._timers.values()) + list(self._stop_timers.values()):
            unsub()
        for task in self._fade_tasks.values():
            task.cancel()

    async def async_add(self, data: dict[str, Any]) -> str:
        alarm_id = uuid.uuid4().hex[:8]
        self.alarms[alarm_id] = {**DEFAULT_ALARM, **data, "id": alarm_id}
        await self.async_save()
        # create the alarm's entities right away (no reload needed)
        for add_entities, factory in self.adders.values():
            add_entities(factory(alarm_id))
        await self.async_reschedule(alarm_id)
        self.prepare(alarm_id)
        return alarm_id

    async def async_update(self, alarm_id: str, data: dict[str, Any], reschedule: bool = True) -> None:
        renamed = "name" in data and data["name"] != self.alarms[alarm_id].get("name")
        self.alarms[alarm_id].update(data)
        await self.async_save()
        if {"sound", "max_minutes", "media"} & data.keys():
            self.prepare(alarm_id)
        if renamed:
            self.sync_registry(alarm_id)
        if reschedule:
            await self.async_reschedule(alarm_id)

    async def async_remove(self, alarm_id: str) -> None:
        await self.async_stop(alarm_id, reason="removed")
        self.alarms.pop(alarm_id, None)
        if unsub := self._timers.pop(alarm_id, None):
            unsub()
        for d in (self.next_ring, self.skip_reason, self.ringing, self.snoozed_until):
            d.pop(alarm_id, None)
        await self.async_save()
        # remove its entities and device
        from homeassistant.helpers import device_registry as dr, entity_registry as er

        from .const import DOMAIN

        ent_reg = er.async_get(self.hass)
        for entry in list(ent_reg.entities.values()):
            if entry.platform == DOMAIN and (entry.unique_id or "").startswith(f"{alarm_id}_"):
                ent_reg.async_remove(entry.entity_id)
        dev_reg = dr.async_get(self.hass)
        if device := self._device(dev_reg, alarm_id):
            dev_reg.async_remove_device(device.id)
        async_dispatcher_send(self.hass, SIGNAL_UPDATE)

    # ------------------------------------------------------------- groups

    def group_of(self, alarm: dict[str, Any]) -> dict[str, Any] | None:
        return self.groups.get(alarm.get("group") or "")

    def is_active(self, alarm: dict[str, Any]) -> bool:
        """Switched on itself and not switched off through its group."""
        group = self.group_of(alarm)
        return bool(alarm.get("enabled")) and (not group or bool(group.get("enabled", True)))

    def effective(self, alarm: dict[str, Any]) -> dict[str, Any]:
        """The alarm with the calendar rules that apply – its group's, if the group sets them."""
        group = self.group_of(alarm)
        if group and group.get("calendar_override"):
            return {**alarm, **{k: group.get(k) for k in GROUP_CALENDAR_KEYS}}
        return alarm

    def group_name(self, group: dict[str, Any]) -> str:
        prefix = "Weckergruppe" if (self.hass.config.language or "").startswith("de") else "Alarm group"
        return f"{prefix} {group.get('name') or ''}".strip()

    def group_snapshot(self) -> list[dict[str, Any]]:
        out = []
        for gid, group in self.groups.items():
            members = [aid for aid, a in self.alarms.items() if a.get("group") == gid]
            out.append({**group, "members": members, "ringing": any(self.ringing.get(a) for a in members)})
        out.sort(key=lambda g: g["name"].lower())
        return out

    async def async_save_group(self, data: dict[str, Any], members: list[str] | None = None) -> str:
        gid = data.get("id") or uuid.uuid4().hex[:8]
        is_new = gid not in self.groups
        old = self.groups.get(gid, {})
        self.groups[gid] = {**DEFAULT_GROUP, **old, **data, "id": gid}
        if members is not None:
            for aid, alarm in self.alarms.items():
                if aid in members:
                    alarm["group"] = gid
                elif alarm.get("group") == gid:
                    alarm["group"] = ""
        await self.async_save()
        if is_new:
            for add_entities, factory in self.group_adders.values():
                add_entities(factory(gid))
        elif old.get("name") != self.groups[gid]["name"]:
            self._rename_group_device(gid)
        if not self.groups[gid]["enabled"]:
            await self._stop_group(gid)
        await self.async_reschedule_all()
        return gid

    async def async_set_group_enabled(self, gid: str, enabled: bool) -> None:
        if gid not in self.groups:
            return
        self.groups[gid]["enabled"] = enabled
        await self.async_save()
        if not enabled:
            await self._stop_group(gid)
        await self.async_reschedule_all()

    async def _stop_group(self, gid: str) -> None:
        for aid, alarm in self.alarms.items():
            if alarm.get("group") == gid:
                await self.async_stop(aid, reason="disabled")

    async def async_remove_group(self, gid: str) -> None:
        if gid not in self.groups:
            return
        for alarm in self.alarms.values():
            if alarm.get("group") == gid:
                alarm["group"] = ""
        self.groups.pop(gid)
        await self.async_save()
        from homeassistant.helpers import device_registry as dr, entity_registry as er

        from .const import DOMAIN

        ent_reg = er.async_get(self.hass)
        for entry in list(ent_reg.entities.values()):
            if entry.platform == DOMAIN and (entry.unique_id or "").startswith(f"group_{gid}_"):
                ent_reg.async_remove(entry.entity_id)
        dev_reg = dr.async_get(self.hass)
        if device := self._device(dev_reg, f"group_{gid}"):
            dev_reg.async_remove_device(device.id)
        await self.async_reschedule_all()

    def _rename_group_device(self, gid: str) -> None:
        from homeassistant.helpers import device_registry as dr

        dev_reg = dr.async_get(self.hass)
        if device := self._device(dev_reg, f"group_{gid}"):
            dev_reg.async_update_device(device.id, name=self.group_name(self.groups[gid]))
        async_dispatcher_send(self.hass, SIGNAL_UPDATE)

    def _device(self, dev_reg, alarm_id: str):
        """Device of an alarm (works with old and new device registry APIs)."""
        from .const import DOMAIN

        entries = self.hass.config_entries.async_entries(DOMAIN)
        if hasattr(dev_reg, "async_get_device_by_identifier") and entries:
            return dev_reg.async_get_device_by_identifier((DOMAIN, alarm_id), entries[0].entry_id)
        return dev_reg.async_get_device(identifiers={(DOMAIN, alarm_id)})

    # ------------------------------------------------------------- naming

    def device_name(self, alarm: dict[str, Any]) -> str:
        """'Wecker Arbeit' – without doubling it for names like 'Wecker Schlafzimmer'."""
        prefix = "Wecker" if (self.hass.config.language or "").startswith("de") else "Alarm"
        name = alarm.get("name") or prefix
        lowered = name.lower()
        return name if ("wecker" in lowered or "alarm" in lowered) else f"{prefix} {name}"

    @callback
    def sync_registry(self, alarm_id: str) -> None:
        """Keep device name and entity ids in line with the alarm's name.

        Entity ids are only renamed while they still look generated
        ('<device>_<entity name>'); ids or names the user changed are kept.
        """
        import re

        from homeassistant.helpers import device_registry as dr, entity_registry as er
        from homeassistant.util import slugify

        from .const import DOMAIN

        alarm = self.alarms.get(alarm_id)
        dev_reg, ent_reg = dr.async_get(self.hass), er.async_get(self.hass)
        device = self._device(dev_reg, alarm_id)
        if not alarm or not device:
            return
        new_name = self.device_name(alarm)
        if device.name != new_name:
            dev_reg.async_update_device(device.id, name=new_name)
        base = device.name_by_user or new_name
        for entry in er.async_entries_for_device(ent_reg, device.id, include_disabled_entities=True):
            if entry.platform != DOMAIN or not entry.original_name:
                continue
            suffix = slugify(entry.original_name)
            object_id = entry.entity_id.split(".", 1)[1]
            if not re.search(rf"(^|_){re.escape(suffix)}(_\d+)?$", object_id):
                continue  # renamed by the user
            wanted = f"{entry.domain}.{slugify(f'{base} {entry.original_name}')}"
            if wanted == entry.entity_id:
                continue
            if ent_reg.async_get(wanted) or self.hass.states.get(wanted):
                wanted = ent_reg.async_generate_entity_id(entry.domain, slugify(f"{base} {entry.original_name}"))
            ent_reg.async_update_entity(entry.entity_id, new_entity_id=wanted)
            _LOGGER.info("Renamed %s to %s", entry.entity_id, wanted)

    def snapshot(self) -> list[dict[str, Any]]:
        """Alarms plus their runtime state, for the panel."""
        out = []
        for aid, alarm in self.alarms.items():
            out.append({
                **alarm,
                "active": self.is_active(alarm),
                "next_ring": (n.isoformat() if (n := self.next_ring.get(aid)) else None),
                "skip_reason": self.skip_reason.get(aid),
                "ringing": bool(self.ringing.get(aid)),
                "snoozed_until": (s.isoformat() if (s := self.snoozed_until.get(aid)) else None),
            })
        out.sort(key=lambda a: a["time"])
        return out

    # ------------------------------------------------------------- sounds

    def sound_dirs(self) -> list[str]:
        return [d for d in self.options.get(CONF_SOUND_DIRS, DEFAULT_SOUND_DIRS) if d]

    async def async_list_sounds(self) -> dict[str, str]:
        """list_sounds() off the event loop (folders may be on a network share)."""
        import time as _time

        cached = getattr(self, "_sound_cache", None)
        if cached and _time.monotonic() - cached[0] < 60:
            return cached[1]
        sounds = await self.hass.async_add_executor_job(self.list_sounds)
        self._sound_cache = (_time.monotonic(), sounds)
        return sounds

    def list_sounds(self) -> dict[str, str]:
        """value -> label. 'builtin:x.ogg' for bundled, 'file:/path' for extra dirs.
        Blocking – call through async_list_sounds()."""
        out: dict[str, str] = {}
        for name in sorted(os.listdir(BUILTIN_DIR)):
            if name.lower().endswith(AUDIO_EXT):
                out[f"builtin:{name}"] = os.path.splitext(name)[0]
        seen_dirs: set[str] = set()
        for base in self.sound_dirs():
            if not os.path.isdir(base):
                continue
            for root, dirs, files in os.walk(base):
                dirs[:] = [d for d in dirs if not d.startswith(".")]
                if root.count(os.sep) - base.count(os.sep) > 3 or root in seen_dirs:
                    continue
                seen_dirs.add(root)
                for name in sorted(files):
                    if name.lower().endswith(AUDIO_EXT) and not name.startswith("."):
                        path = os.path.join(root, name)
                        rel = os.path.relpath(path, base)
                        out[f"file:{path}"] = f"{os.path.splitext(rel)[0]} ({os.path.basename(base)})"
        return out

    def resolve_sound_path(self, value: str) -> str | None:
        """Only files that list_sounds() would offer can be served."""
        if value.startswith("builtin:"):
            path = os.path.join(BUILTIN_DIR, os.path.basename(value[8:]))
            return path if os.path.isfile(path) else None
        if value.startswith("file:"):
            path = os.path.realpath(value[5:])
            for base in self.sound_dirs():
                base = os.path.realpath(base)
                if path.startswith(base + os.sep) and os.path.isfile(path) and path.lower().endswith(AUDIO_EXT):
                    return path
        return None

    def loop_seconds(self, alarm: dict[str, Any]) -> int:
        """Length of the looped tone: until the alarm stops itself (max 60 min)."""
        return min(int(alarm.get("max_minutes") or 30), 60) * 60

    def _loop_cache(self, src: str, seconds: int) -> str:
        import hashlib

        st = os.stat(src)
        key = hashlib.sha1(f"{src}|{st.st_mtime}|{st.st_size}|{seconds}".encode()).hexdigest()[:16]
        folder = self.hass.config.path(".music_alarm_cache")
        os.makedirs(folder, exist_ok=True)
        return os.path.join(folder, f"{key}.mp3")

    async def async_looped_file(self, sound: str, seconds: int) -> str | None:
        """Short tones are turned into one long MP3 so speakers get a single
        play command – Echo devices react badly to repeat/restart commands."""
        src = self.resolve_sound_path(sound)
        if not src:
            return None
        out = await self.hass.async_add_executor_job(self._loop_cache, src, seconds)
        if os.path.isfile(out):
            return out
        lock = self._loop_locks.setdefault(out, asyncio.Lock())
        async with lock:
            if os.path.isfile(out):
                return out
            tmp = out + ".part.mp3"
            proc = await asyncio.create_subprocess_exec(
                "ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-stream_loop", "-1", "-i", src,
                "-t", str(seconds), "-ac", "2", "-ar", "44100", "-c:a", "libmp3lame", "-b:a", "128k", tmp,
                stdout=asyncio.subprocess.DEVNULL, stderr=asyncio.subprocess.PIPE,
            )
            _, err = await proc.communicate()
            if proc.returncode != 0:
                _LOGGER.warning("Could not loop %s: %s", src, err.decode(errors="replace")[-300:])
                return None
            await self.hass.async_add_executor_job(os.replace, tmp, out)
            return out

    def prepare(self, alarm_id: str) -> None:
        """Build the looped tone in the background (after saving, at start)."""
        alarm = self.alarms.get(alarm_id)
        if alarm and not alarm.get("media"):
            self.hass.async_create_background_task(
                self.async_looped_file(alarm["sound"], self.loop_seconds(alarm)), f"music_alarm_prepare_{alarm_id}"
            )

    def _media_for(self, alarm: dict[str, Any], looped: bool = True) -> tuple[str, str]:
        """(media_content_id, media_content_type) to play.

        looped=False gives a 30-second MP3 of the tone – for voice satellites
        that can only announce: they play it again until the alarm is stopped.
        """
        if alarm.get("media") and looped:
            return alarm["media"], "music"
        token = self.hass.data.get("music_alarm_token", "")
        try:
            base = get_url(self.hass, prefer_external=False, allow_cloud=False)
        except NoURLAvailableError:
            base = "http://homeassistant.local:8123"
        from urllib.parse import quote

        seconds = self.loop_seconds(alarm) if looped else 30
        return f"{base}{SOUND_URL}/{token}?s={quote(alarm['sound'])}&loop={seconds}&f=.mp3", "music"

    def resolve_players(self, players: list[str]) -> tuple[list[str], list[str]]:
        """Split an alarm's speakers into media players and announce-only satellites.

        Voice satellites (assist_satellite.*) that have a media player on the
        same device – ESPHome satellites, EchoMuse, Voice PE – ring through that
        player, so volume, fade-in and stop work like on any speaker. Satellites
        without one (e.g. a tablet) can only announce.
        """
        from homeassistant.helpers import entity_registry as er

        ent_reg = er.async_get(self.hass)
        media: list[str] = []
        announce: list[str] = []
        for p in players:
            if not p.startswith("assist_satellite."):
                media.append(p)
                continue
            entry = ent_reg.async_get(p)
            player = None
            if entry and entry.device_id:
                player = next((
                    e.entity_id for e in er.async_entries_for_device(ent_reg, entry.device_id)
                    if e.domain == "media_player" and not e.disabled_by
                ), None)
            if player:
                media.append(player)
            else:
                announce.append(p)
        return list(dict.fromkeys(media)), announce

    # ------------------------------------------------------------- calendar

    async def _calendar_events(self, alarm: dict[str, Any], day: date) -> list[dict[str, Any]]:
        if not alarm.get("calendars"):
            return []
        available = [c for c in alarm["calendars"] if (st := self.hass.states.get(c)) and st.state != "unavailable"]
        if not available:
            raise CalendarUnavailable(", ".join(alarm["calendars"]))
        start = dt_util.start_of_local_day(day)
        end = start + timedelta(days=1)
        try:
            resp = await self.hass.services.async_call(
                "calendar",
                "get_events",
                {"entity_id": available, "start_date_time": start, "end_date_time": end},
                blocking=True,
                return_response=True,
            )
        except Exception as err:  # calendar unavailable must not break alarms
            _LOGGER.warning("Calendar lookup for %s failed: %s", alarm["name"], err)
            return []
        events: list[dict[str, Any]] = []
        for data in (resp or {}).values():
            events.extend(data.get("events", []))
        return events

    @staticmethod
    def _norm(text: str) -> str:
        """Loose form for comparing: case, spaces, dashes and umlaut spellings
        don't matter ("Uni - ZA" == "uni-za", "Urlaub" == "URLAUB")."""
        import re
        import unicodedata

        text = (text or "").lower()
        for a, b in (("ä", "ae"), ("ö", "oe"), ("ü", "ue"), ("ß", "ss")):
            text = text.replace(a, b)
        text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
        return re.sub(r"[^a-z0-9]+", "", text)

    @classmethod
    def _matches(cls, events: list[dict[str, Any]], keywords: str) -> dict[str, Any] | None:
        words = [cls._norm(w) for w in (keywords or "").split(",") if cls._norm(w)]
        for ev in events:
            # Match the event title only, not the description. Holiday-calendar
            # entries (e.g. "St. Martin") carry boilerplate descriptions that
            # happen to contain words like "Feiertag" ("… ist kein Feiertag …"),
            # which would otherwise skip alarms on a normal working day.
            text = cls._norm(ev.get("summary", ""))
            if not words or any(w in text for w in words):
                return ev
        return None

    async def async_calendar_check(self, alarm_id: str, days: int = 7) -> list[dict[str, Any]]:
        """What the alarm sees in its calendars for the coming days – for the panel."""
        alarm = self.effective(self.alarms[alarm_id])
        out = []
        today = dt_util.now().date()
        for offset in range(days):
            day = today + timedelta(days=offset)
            try:
                events = await self._calendar_events(alarm, day) if alarm.get("calendars") else []
            except CalendarUnavailable as err:
                out.append({"date": day.isoformat(), "weekday": day.weekday(), "scheduled": True, "events": [],
                            "match": None, "rings": True, "reason": f"Kalender nicht erreichbar: {err}", "unavailable": True})
                continue
            hit = self._matches(events, alarm.get("keywords", "")) if events else None
            ok, reason = await self._calendar_allows(alarm, day)
            scheduled = not alarm.get("days") or day.weekday() in alarm["days"]
            out.append({
                "date": day.isoformat(),
                "weekday": day.weekday(),
                "scheduled": scheduled,
                "events": [ev.get("summary", "") for ev in events],
                "match": hit.get("summary") if hit else None,
                "rings": scheduled and ok,
                "reason": reason,
            })
        return out

    async def _calendar_allows(self, alarm: dict[str, Any], day: date) -> tuple[bool, str | None]:
        alarm = self.effective(alarm)
        mode = alarm.get("calendar_mode")
        if mode not in (MODE_SKIP, MODE_ONLY) or not alarm.get("calendars"):
            return True, None
        try:
            events = await self._calendar_events(alarm, day)
        except CalendarUnavailable as err:
            # better to ring than to oversleep because a calendar is offline
            return True, f"Kalender nicht erreichbar: {err}"
        hit = self._matches(events, alarm.get("keywords", ""))
        if mode == MODE_SKIP and hit:
            return False, f"Kalender: {hit.get('summary', '')}"
        if mode == MODE_ONLY and not hit:
            return False, "Kalender: kein passender Termin"
        return True, None

    # ------------------------------------------------------------- scheduling

    def _occurrence(self, alarm: dict[str, Any], day: date) -> datetime:
        h, m = (int(x) for x in alarm["time"].split(":")[:2])
        return dt_util.as_local(datetime.combine(day, time(h, m), tzinfo=dt_util.get_default_time_zone()))

    def _pending_skip_date(self, alarm: dict[str, Any]) -> str | None:
        """The day a pending skip applies to, or None once it is in the past.

        A skip is tied to one concrete date. Anything earlier than today is
        stale and ignored, so a skip can never linger and swallow a later day.
        """
        if not alarm.get("skip_next"):
            return None
        date = alarm.get("skip_next_date")
        if not date or date < dt_util.now().date().isoformat():
            return None
        return date

    async def _compute_next(
        self, alarm: dict[str, Any], ignore_skip: bool = False
    ) -> tuple[datetime | None, str | None]:
        """Next time the alarm really rings, and why earlier days are skipped."""
        if not self.is_active(alarm):
            return None, None
        now = dt_util.now()
        days = alarm.get("days") or []
        skip_date = None if ignore_skip else self._pending_skip_date(alarm)
        first_reason = None
        for offset in range(int(self.options.get(CONF_LOOKAHEAD, DEFAULT_LOOKAHEAD)) + 1):
            day = (now + timedelta(days=offset)).date()
            if days and day.weekday() not in days:
                continue
            when = self._occurrence(alarm, day)
            if when <= now:
                continue
            ok, reason = await self._calendar_allows(alarm, day)
            if not ok:
                first_reason = first_reason or f"{day:%d.%m.}: {reason}"
                continue
            if reason:  # e.g. calendar unavailable – rings, but say why the rule wasn't applied
                first_reason = first_reason or reason
            if skip_date and day.isoformat() == skip_date:
                # only the one stored day is skipped – never a later occurrence
                first_reason = first_reason or f"{day:%d.%m.}: einmalig übersprungen"
                continue
            return when, first_reason
        return None, first_reason

    async def async_reschedule(self, alarm_id: str) -> None:
        if unsub := self._timers.pop(alarm_id, None):
            unsub()
        alarm = self.alarms.get(alarm_id)
        if not alarm:
            return
        # drop a skip whose day has passed, so the flag never lingers
        if alarm.get("skip_next") and not self._pending_skip_date(alarm):
            await self.async_update(
                alarm_id, {"skip_next": False, "skip_next_date": None}, reschedule=False
            )
            alarm = self.alarms.get(alarm_id)
            if not alarm:
                return
        when, reason = await self._compute_next(alarm)
        snooze = self.snoozed_until.get(alarm_id)
        self.next_ring[alarm_id] = when
        self.skip_reason[alarm_id] = reason
        target = min(x for x in (when, snooze) if x) if (when or snooze) else None
        if target:
            self._timers[alarm_id] = async_track_point_in_time(
                self.hass, self._make_trigger(alarm_id, target), target
            )
        async_dispatcher_send(self.hass, SIGNAL_UPDATE)

    async def async_reschedule_all(self) -> None:
        for alarm_id in list(self.alarms):
            await self.async_reschedule(alarm_id)

    async def _async_periodic(self, _now: datetime) -> None:
        await self.async_reschedule_all()

    def _make_trigger(self, alarm_id: str, target: datetime):
        @callback
        def _fire(_now: datetime) -> None:
            self._timers.pop(alarm_id, None)
            self.hass.async_create_task(self._async_triggered(alarm_id, target))

        return _fire

    async def _async_triggered(self, alarm_id: str, target: datetime) -> None:
        alarm = self.alarms.get(alarm_id)
        if not alarm:
            return
        snoozed = self.snoozed_until.get(alarm_id)
        if snoozed and abs((snoozed - target).total_seconds()) < 1:
            self.snoozed_until[alarm_id] = None
        elif alarm.get("skip_next") and alarm.get("skip_next_date") == target.date().isoformat():
            # the skip was for exactly this occurrence – use it and clear it
            await self.async_update(alarm_id, {"skip_next": False, "skip_next_date": None})
            self.hass.bus.async_fire(EVENT_SKIPPED, {"alarm_id": alarm_id, "name": alarm["name"]})
            return
        else:
            # calendars may have changed since the timer was set
            ok, reason = await self._calendar_allows(alarm, target.date())
            if not ok:
                _LOGGER.info("Alarm %s skipped: %s", alarm["name"], reason)
                self.hass.bus.async_fire(EVENT_SKIPPED, {"alarm_id": alarm_id, "name": alarm["name"], "reason": reason})
                await self.async_reschedule(alarm_id)
                return
            if not alarm.get("days"):  # one-time alarm
                await self.async_update(alarm_id, {"enabled": False}, reschedule=False)
        await self.async_ring(alarm_id)
        await self.async_reschedule(alarm_id)

    # ------------------------------------------------------------- ringing

    # ------------------------------------------------------------- MA queues

    def _mass(self):
        """Music Assistant client of the HA integration, if it is loaded."""
        entries = self.hass.config_entries.async_loaded_entries("music_assistant")
        return getattr(entries[0].runtime_data, "mass", None) if entries else None

    def _ma_player_id(self, entity_id: str) -> str | None:
        from homeassistant.helpers import entity_registry as er

        entry = er.async_get(self.hass).async_get(entity_id)
        return entry.unique_id if entry and entry.platform == "music_assistant" else None

    async def _snapshot_queues(self, alarm_id: str, players: list[str]) -> None:
        """Remember what each Music Assistant player had queued before the alarm
        replaces it (e.g. an audiobook), to put it back after the alarm."""
        mass = self._mass()
        if not mass or alarm_id in self._queue_snapshots:  # snoozed: keep the first snapshot
            return
        import time as _time

        taken = {p for snaps in self._queue_snapshots.values() for p in snaps}
        snaps: dict[str, dict[str, Any]] = {}
        for p in players:
            player_id = self._ma_player_id(p)
            if not player_id or p in taken:
                continue
            try:
                queue = await mass.player_queues.get_active_queue(player_id)
                items = []
                if queue and queue.items:
                    offset = 0
                    while True:
                        batch = await mass.player_queues.get_queue_items(queue.queue_id, limit=500, offset=offset)
                        items += batch
                        if len(batch) < 500:
                            break
                        offset += 500
                uris, index = [], None
                for i, item in enumerate(items):
                    uri = getattr(item.media_item, "uri", None) if item.media_item else None
                    if not uri:
                        continue
                    if queue.current_index is not None and i == queue.current_index:
                        index = len(uris)
                    uris.append(uri)
                elapsed = 0.0
                if queue:
                    elapsed = float(queue.elapsed_time or 0)
                    if str(getattr(queue.state, "value", queue.state)) == "playing":
                        elapsed += _time.time() - float(queue.elapsed_time_last_updated or _time.time())
                snaps[p] = {
                    "playing": bool(queue) and str(getattr(queue.state, "value", queue.state)) == "playing",
                    "queue_id": queue.queue_id if queue else None,
                    "player_id": player_id,
                    "uris": uris,
                    "index": index,
                    "elapsed": max(0, int(elapsed)),
                    "shuffle": bool(queue.shuffle_enabled) if queue else False,
                    "repeat": getattr(queue.repeat_mode, "value", queue.repeat_mode) if queue else "off",
                }
                _LOGGER.debug("Saved queue of %s: %d items, index %s at %ss", p, len(uris), index, snaps[p]["elapsed"])
            except Exception as err:  # never block the alarm because of this
                _LOGGER.warning("Could not save the queue of %s: %s", p, err)
        self._queue_snapshots[alarm_id] = snaps

    async def _restore_queues(self, alarm_id: str) -> None:
        """Put the saved queues back – playing again if they were playing before,
        otherwise paused at the old position – or empty the queue if it was empty."""
        snaps = self._queue_snapshots.pop(alarm_id, {})
        volumes = self._saved_volume.get(alarm_id) or {}
        mass = self._mass()
        if not mass or not snaps:
            return
        from music_assistant_models.enums import QueueOption, RepeatMode

        for p, snap in snaps.items():
            try:
                queue = await mass.player_queues.get_active_queue(snap["player_id"])
                queue_id = queue.queue_id if queue else snap["queue_id"]
                if not queue_id:
                    continue
                await mass.player_queues.clear(queue_id)
                if not snap["uris"]:
                    continue  # it was empty before the alarm – leave it empty
                if snap["shuffle"]:
                    await mass.player_queues.shuffle(queue_id, False)  # keep the saved order
                await mass.player_queues.play_media(queue_id, snap["uris"], option=QueueOption.ADD)
                if snap.get("playing"):
                    # it was playing before the alarm: carry on at the old volume
                    if volumes.get(p) is not None:
                        await self._call("media_player", "volume_set", {"entity_id": p, "volume_level": volumes[p]})
                    await mass.player_queues.play_index(queue_id, snap["index"] or 0, seek_position=snap["elapsed"])
                elif snap["index"] or snap["elapsed"] > 1:
                    # jump back to the old item and position silently, then pause
                    await self._call("media_player", "volume_set", {"entity_id": p, "volume_level": 0})
                    await mass.player_queues.play_index(queue_id, snap["index"] or 0, seek_position=snap["elapsed"])
                    await asyncio.sleep(2)
                    await mass.player_queues.pause(queue_id)
                if snap["repeat"] and snap["repeat"] != "off":
                    await mass.player_queues.repeat(queue_id, RepeatMode(snap["repeat"]))
                if snap["shuffle"]:
                    await mass.player_queues.shuffle(queue_id, True)
                _LOGGER.info("Restored the queue of %s (%d items)", p, len(snap["uris"]))
            except Exception as err:
                _LOGGER.warning("Could not restore the queue of %s: %s", p, err)

    async def _call(self, domain: str, service: str, data: dict[str, Any]) -> None:
        try:
            await self.hass.services.async_call(domain, service, data, blocking=True)
        except Exception as err:
            _LOGGER.warning("%s.%s failed for %s: %s", domain, service, data.get("entity_id"), err)

    async def async_ring(self, alarm_id: str) -> None:
        alarm = self.alarms[alarm_id]
        speakers = alarm.get("players") or []
        if not speakers:
            _LOGGER.warning("Alarm %s has no speakers", alarm["name"])
        players, satellites = self.resolve_players(speakers)
        media_id, media_type = self._media_for(alarm)
        target = alarm["volume"] / 100
        fade = int(alarm.get("fade_in") or 0)

        # remember volumes to restore them afterwards
        self._saved_volume[alarm_id] = {
            p: st.attributes.get("volume_level")
            for p in players
            if (st := self.hass.states.get(p)) and st.attributes.get("volume_level") is not None
        }
        self.ringing[alarm_id] = True
        async_dispatcher_send(self.hass, SIGNAL_UPDATE)
        self.hass.bus.async_fire(EVENT_RINGING, {"alarm_id": alarm_id, "name": alarm["name"], "players": speakers})

        if not alarm.get("media"):
            # make sure the long looped file exists before the speakers ask for it
            await self.async_looped_file(alarm["sound"], self.loop_seconds(alarm))
        await self._snapshot_queues(alarm_id, players)
        # volume ramp: start (almost) silent and get louder up to the alarm volume
        start_volume = 0.01 if fade else target
        for p in players:
            if (st := self.hass.states.get(p)) and st.attributes.get("is_volume_muted"):
                await self._call("media_player", "volume_mute", {"entity_id": p, "is_volume_muted": False})
            await self._call("media_player", "volume_set", {"entity_id": p, "volume_level": start_volume})
            await self._call("media_player", "play_media", {
                "entity_id": p, "media_content_id": media_id, "media_content_type": media_type,
            })

        if satellites:
            await self.async_looped_file(alarm["sound"], 30)
            tone, _ = self._media_for(alarm, looped=False)
            self._announce_tasks[alarm_id] = [
                self.hass.async_create_task(self._announce_loop(alarm_id, sat, tone)) for sat in satellites
            ]

        if fade and players:
            self._fade_tasks[alarm_id] = self.hass.async_create_task(
                self._fade(alarm_id, players, start_volume, target, fade)
            )
        max_minutes = int(alarm.get("max_minutes") or 0)
        if max_minutes:
            if unsub := self._stop_timers.pop(alarm_id, None):
                unsub()

            @callback
            def _timeout(_now: datetime) -> None:
                self._stop_timers.pop(alarm_id, None)
                self.hass.async_create_task(self.async_stop(alarm_id, reason="timeout"))

            self._stop_timers[alarm_id] = async_track_point_in_time(
                self.hass, _timeout, dt_util.now() + timedelta(minutes=max_minutes)
            )

    async def _announce_loop(self, alarm_id: str, satellite: str, media_id: str) -> None:
        """Repeat the tone on a satellite that can only announce, until stopped."""
        import time as _time

        try:
            while self.ringing.get(alarm_id):
                started = _time.monotonic()
                try:
                    await self.hass.services.async_call(
                        "assist_satellite", "announce",
                        {"entity_id": satellite, "media_id": media_id, "preannounce": False},
                        blocking=True,
                    )
                except Exception as err:
                    _LOGGER.warning("Announcing the alarm on %s failed: %s", satellite, err)
                if _time.monotonic() - started < 3:
                    await asyncio.sleep(3)  # failed or very short – don't hammer the satellite
        except asyncio.CancelledError:
            pass

    def _slow_volume(self, players: list[str]) -> bool:
        """Cloud speakers (Echo/Alexa) rate-limit commands – ramp them in coarse steps."""
        from homeassistant.helpers import entity_registry as er

        reg = er.async_get(self.hass)
        mass = self._mass()
        for p in players:
            entry = reg.async_get(p)
            if entry and entry.platform in ("alexa_media", "alexa_devices"):
                return True
            if entry and entry.platform == "music_assistant" and mass:
                try:
                    player = mass.players.get(entry.unique_id)
                    if player and "alexa" in str(getattr(player, "provider", "")).lower():
                        return True
                except Exception:  # noqa: BLE001
                    pass
        return False

    async def _fade(self, alarm_id: str, players: list[str], start: float, target: float, seconds: int) -> None:
        """Smooth volume ramp: a while loop that raises the volume in 1 % steps.

        The level is computed from the time elapsed since the start, so slow
        speaker commands never make the ramp lag behind or end late. Steps
        are at most every 0.5 s (bigger steps only for very short ramps);
        cloud speakers (Echo) rate-limit commands and get a step every 10 s.
        """
        span = target - start
        if span <= 0:
            return
        min_gap = 10.0 if self._slow_volume(players) else 0.5
        gap = max(min_gap, seconds / max(1, round(span * 100)))
        loop = asyncio.get_running_loop()
        started = loop.time()
        last = round(start, 2)
        next_at = started
        try:
            while self.ringing.get(alarm_id):
                # fixed beat: time spent on commands doesn't stretch the ramp
                next_at += gap
                await asyncio.sleep(max(0.0, next_at - loop.time()))
                if not self.ringing.get(alarm_id):
                    return
                progress = min(1.0, (loop.time() - started) / seconds)
                level = round(start + span * progress, 2)
                if level != last:
                    last = level
                    await asyncio.gather(*(
                        self._call("media_player", "volume_set", {"entity_id": p, "volume_level": level})
                        for p in players
                    ))
                if progress >= 1.0:
                    return
        except asyncio.CancelledError:
            pass

    async def _silence(self, alarm_id: str, final: bool = True) -> None:
        alarm = self.alarms.get(alarm_id) or {}
        if task := self._fade_tasks.pop(alarm_id, None):
            task.cancel()
        if unsub := self._stop_timers.pop(alarm_id, None):
            unsub()
        for task in self._announce_tasks.pop(alarm_id, []):
            task.cancel()
        players, _ = self.resolve_players(alarm.get("players") or [])
        for p in players:
            await self._call("media_player", "media_stop", {"entity_id": p})
        if final:
            # alarm is over (not snoozed): give back what was queued before
            await self._restore_queues(alarm_id)
        for p, vol in (self._saved_volume.pop(alarm_id, {}) or {}).items():
            await self._call("media_player", "volume_set", {"entity_id": p, "volume_level": vol})
        self.ringing[alarm_id] = False

    async def async_stop(self, alarm_id: str | None = None, reason: str = "stopped") -> None:
        """Stop ringing (and cancel a pending snooze). None = all alarms."""
        ids = [alarm_id] if alarm_id else list(self.alarms)
        for aid in ids:
            was_active = self.ringing.get(aid) or self.snoozed_until.get(aid)
            if not was_active:
                continue
            await self._silence(aid)
            self.snoozed_until[aid] = None
            self.hass.bus.async_fire(EVENT_STOPPED, {"alarm_id": aid, "name": self.alarms.get(aid, {}).get("name"), "reason": reason})
            await self.async_reschedule(aid)
        async_dispatcher_send(self.hass, SIGNAL_UPDATE)

    async def async_snooze(self, alarm_id: str | None = None, minutes: int | None = None) -> None:
        """Snooze ringing alarms. None = every alarm that is ringing."""
        ids = [alarm_id] if alarm_id else [a for a, r in self.ringing.items() if r]
        for aid in ids:
            if not self.ringing.get(aid):
                continue
            await self._silence(aid, final=False)
            mins = minutes or int(self.alarms[aid].get("snooze") or 9)
            until = dt_util.now() + timedelta(minutes=mins)
            self.snoozed_until[aid] = until
            self.hass.bus.async_fire(EVENT_SNOOZED, {"alarm_id": aid, "name": self.alarms[aid]["name"], "until": until.isoformat()})
            await self.async_reschedule(aid)
        async_dispatcher_send(self.hass, SIGNAL_UPDATE)

    async def async_skip_next(self, alarm_id: str, skip: bool = True) -> None:
        alarm = self.alarms.get(alarm_id)
        if not alarm:
            return
        if skip:
            # pin the skip to the date the alarm would ring next, so it applies
            # to that one day only and expires on its own afterwards
            when, _ = await self._compute_next(alarm, ignore_skip=True)
            date = when.date().isoformat() if when else None
            await self.async_update(
                alarm_id, {"skip_next": bool(date), "skip_next_date": date}
            )
        else:
            await self.async_update(alarm_id, {"skip_next": False, "skip_next_date": None})

    def any_ringing(self) -> bool:
        return any(self.ringing.values())

    def next_alarm(self) -> tuple[str | None, datetime | None]:
        candidates = [(t, a) for a, t in self.next_ring.items() if t]
        candidates += [(t, a) for a, t in self.snoozed_until.items() if t]
        if not candidates:
            return None, None
        t, a = min(candidates)
        return a, t
