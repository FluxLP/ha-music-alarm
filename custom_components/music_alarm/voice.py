"""Voice commands: intents for Assist plus the sentences that trigger them.

Home Assistant's built-in conversation agent reads extra sentences from
``<config>/custom_sentences/<language>/``. Music Alarm writes its own file
there when it is set up, so "Wecker aus" or "snooze" work right away on every
voice satellite – no manual configuration needed.
"""

from __future__ import annotations

import logging
import os

import voluptuous as vol

from homeassistant.core import HomeAssistant
from homeassistant.helpers import config_validation as cv, intent

from .const import DOMAIN, VERSION

_LOGGER = logging.getLogger(__name__)

INTENT_SNOOZE = "MusicAlarmSnooze"
INTENT_STOP = "MusicAlarmStop"
SENTENCE_FILE = "music_alarm.yaml"
MARKER = "# Music Alarm"

SENTENCES = {
    "de": f"""{MARKER} {VERSION} – automatisch erzeugt, wird bei Updates überschrieben.
# Eigene Sätze bitte in eine andere Datei in diesem Ordner schreiben.
language: de
intents:
  {INTENT_SNOOZE}:
    data:
      - sentences:
          - "[(den|die)] (Wecker|Alarm|Weckton) (schlummern|snoozen|snooze|schlafen lassen|pausieren)"
          - "(schlummer[n]|snooze[n]) [bitte]"
          - "schlummertaste"
          - "lass mich [noch] [etwas|ein bisschen] (schlafen|weiterschlafen)"
          - "noch (ein paar|fünf) Minuten"
      - sentences:
          - "[(den|die)] (Wecker|Alarm) [für] {{minutes}} Minuten (schlummern|snoozen|snooze|pausieren)"
          - "(schlummer[n]|snooze[n]) [für] {{minutes}} Minuten"
          - "noch {{minutes}} Minuten [(schlafen|weiterschlafen|schlummern)]"
  {INTENT_STOP}:
    data:
      - sentences:
          - "[(den|die)] (Wecker|Alarm|Weckton) (aus|stopp|stop|beenden|ausschalten|abschalten|ausmachen|abstellen|aus machen)"
          - "(beende|stoppe|stopp|stop) [(den|die)] (Wecker|Alarm|Weckton)"
          - "(schalte|mach|stell) [(den|die)] (Wecker|Alarm|Weckton) aus"
          - "(schalte|mach|stell) [(den|die)] (Wecker|Alarm|Weckton) ab"
          - "ich bin (wach|aufgestanden|schon wach)"
lists:
  minutes:
    range:
      from: 1
      to: 120
""",
    "en": f"""{MARKER} {VERSION} – generated automatically, overwritten on updates.
# Put your own sentences into another file in this folder.
language: en
intents:
  {INTENT_SNOOZE}:
    data:
      - sentences:
          - "snooze [the] (alarm|alarm clock)"
          - "snooze [please]"
          - "let me sleep [a bit] [longer]"
          - "[give me] (a few|five) more minutes"
      - sentences:
          - "snooze [the] [(alarm|alarm clock)] [for] {{minutes}} minutes"
          - "{{minutes}} more minutes"
  {INTENT_STOP}:
    data:
      - sentences:
          - "(stop|end|dismiss|cancel) [the] (alarm|alarm clock)"
          - "(turn|switch) off [the] (alarm|alarm clock)"
          - "(turn|switch) [the] (alarm|alarm clock) off"
          - "[the] (alarm|alarm clock) off"
          - "(i'm|i am) (awake|up)"
lists:
  minutes:
    range:
      from: 1
      to: 120
""",
}

TEXT = {
    "de": {
        "snoozed": "Okay, ich wecke dich in {minutes} Minuten wieder.",
        "snoozed_default": "Okay, Schlummern.",
        "stopped": "Wecker aus. Guten Morgen!",
        "nothing": "Gerade klingelt kein Wecker.",
        "not_loaded": "Music Alarm ist nicht eingerichtet.",
    },
    "en": {
        "snoozed": "Okay, I'll wake you again in {minutes} minutes.",
        "snoozed_default": "Okay, snoozing.",
        "stopped": "Alarm off. Good morning!",
        "nothing": "No alarm is ringing right now.",
        "not_loaded": "Music Alarm is not set up.",
    },
}


def _text(intent_obj: intent.Intent, key: str, **kwargs) -> str:
    lang = "de" if (intent_obj.language or "").startswith("de") else "en"
    return TEXT[lang][key].format(**kwargs)


def _manager(hass: HomeAssistant):
    entries = hass.config_entries.async_loaded_entries(DOMAIN)
    return entries[0].runtime_data if entries else None


class SnoozeIntentHandler(intent.IntentHandler):
    """Snooze every ringing alarm."""

    intent_type = INTENT_SNOOZE
    description = "Snoozes the ringing alarm clock"
    slot_schema = {vol.Optional("minutes"): cv.positive_int}

    async def async_handle(self, intent_obj: intent.Intent) -> intent.IntentResponse:
        response = intent_obj.create_response()
        manager = _manager(intent_obj.hass)
        if manager is None:
            response.async_set_speech(_text(intent_obj, "not_loaded"))
            return response
        slots = self.async_validate_slots(intent_obj.slots)
        minutes = slots.get("minutes", {}).get("value")
        ringing = [aid for aid, on in manager.ringing.items() if on]
        if not ringing:
            response.async_set_speech(_text(intent_obj, "nothing"))
            return response
        await manager.async_snooze(None, minutes)
        if not minutes:
            minutes = int(manager.alarms[ringing[0]].get("snooze") or 9)
        response.async_set_speech(_text(intent_obj, "snoozed", minutes=minutes))
        return response


class StopIntentHandler(intent.IntentHandler):
    """Stop every ringing or snoozed alarm."""

    intent_type = INTENT_STOP
    description = "Stops the ringing alarm clock"

    async def async_handle(self, intent_obj: intent.Intent) -> intent.IntentResponse:
        response = intent_obj.create_response()
        manager = _manager(intent_obj.hass)
        if manager is None:
            response.async_set_speech(_text(intent_obj, "not_loaded"))
            return response
        active = any(manager.ringing.values()) or any(manager.snoozed_until.values())
        if not active:
            response.async_set_speech(_text(intent_obj, "nothing"))
            return response
        await manager.async_stop(None, reason="voice")
        response.async_set_speech(_text(intent_obj, "stopped"))
        return response


def async_register_intents(hass: HomeAssistant) -> None:
    intent.async_register(hass, SnoozeIntentHandler())
    intent.async_register(hass, StopIntentHandler())


def _write_sentences(config_dir: str) -> bool:
    """Write or refresh the sentence files. True if anything changed.

    A file that no longer starts with the marker was edited by the user and is
    left alone.
    """
    changed = False
    for lang, content in SENTENCES.items():
        folder = os.path.join(config_dir, "custom_sentences", lang)
        path = os.path.join(folder, SENTENCE_FILE)
        if os.path.isfile(path):
            with open(path, encoding="utf-8") as f:
                current = f.read()
            if current == content:
                continue
            if not current.startswith(MARKER):
                _LOGGER.info("Leaving %s alone – it was edited by hand", path)
                continue
        os.makedirs(folder, exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(content)
        changed = True
    return changed


def _remove_sentences(config_dir: str) -> None:
    for lang in SENTENCES:
        path = os.path.join(config_dir, "custom_sentences", lang, SENTENCE_FILE)
        try:
            with open(path, encoding="utf-8") as f:
                ours = f.read().startswith(MARKER)
        except OSError:
            continue
        if ours:
            os.remove(path)


async def async_install_sentences(hass: HomeAssistant) -> None:
    """Make the voice commands available to Assist."""
    changed = await hass.async_add_executor_job(_write_sentences, hass.config.config_dir)
    if changed and hass.services.has_service("conversation", "reload"):
        try:
            await hass.services.async_call("conversation", "reload", {}, blocking=True)
        except Exception as err:  # never block the alarm setup because of Assist
            _LOGGER.warning("Could not reload Assist sentences: %s", err)


async def async_remove_sentences(hass: HomeAssistant) -> None:
    await hass.async_add_executor_job(_remove_sentences, hass.config.config_dir)
    if hass.services.has_service("conversation", "reload"):
        try:
            await hass.services.async_call("conversation", "reload", {}, blocking=True)
        except Exception as err:
            _LOGGER.warning("Could not reload Assist sentences: %s", err)
