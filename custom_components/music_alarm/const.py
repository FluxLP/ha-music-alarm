"""Constants for Music Alarm."""

DOMAIN = "music_alarm"
STORAGE_KEY = "music_alarm.alarms"
STORAGE_VERSION = 1

PLATFORMS = ["switch", "time", "sensor", "binary_sensor", "button"]

SOUND_URL = "/api/music_alarm/sound"
PANEL_URL_PATH = "music-alarm"
PANEL_STATIC_URL = "/music_alarm_static"
PANEL_COMPONENT = "music-alarm-panel"
VERSION = "0.6.3"
AUDIO_EXT = (".ogg", ".mp3", ".flac", ".m4a", ".wav", ".aac", ".opus")

# global options
CONF_SOUND_DIRS = "sound_dirs"
DEFAULT_SOUND_DIRS = ["/media/sounds/wecker", "/media"]
CONF_LOOKAHEAD = "lookahead_days"
DEFAULT_LOOKAHEAD = 14

# calendar rule modes
MODE_OFF = "off"
MODE_SKIP = "skip"  # don't ring on days with a matching event
MODE_ONLY = "only"  # only ring on days with a matching event

# defaults for a new alarm
DEFAULT_ALARM = {
    "name": "Wecker",
    "time": "07:00",
    "days": [0, 1, 2, 3, 4],
    "enabled": True,
    "sound": "builtin:Oxygen.ogg",
    "media": "",
    "media_label": "",
    "players": [],
    "volume": 30,
    "fade_in": 60,
    "snooze": 9,
    "max_minutes": 15,
    "calendars": [],
    "keywords": "",
    "calendar_mode": MODE_OFF,
    "skip_next": False,
    # the single date (ISO "YYYY-MM-DD") a pending skip applies to; keeps a
    # skip from lingering past its day and later swallowing a wrong occurrence
    "skip_next_date": None,
    # id of the alarm group ("" = none)
    "group": "",
}

# defaults for a new alarm group
DEFAULT_GROUP = {
    "name": "Gruppe",
    "enabled": True,
    # True: the group's calendar rules apply to all of its alarms
    "calendar_override": False,
    "calendar_mode": MODE_OFF,
    "calendars": [],
    "keywords": "",
}
GROUP_CALENDAR_KEYS = ("calendar_mode", "calendars", "keywords")

EVENT_RINGING = "music_alarm_ringing"
EVENT_STOPPED = "music_alarm_stopped"
EVENT_SNOOZED = "music_alarm_snoozed"
EVENT_SKIPPED = "music_alarm_skipped"

SIGNAL_UPDATE = "music_alarm_update"
