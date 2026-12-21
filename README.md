# Music Alarm

Alarm clocks for Home Assistant that ring through **Music Assistant** speakers –
with calendar rules, snooze, fade-in and buttons for automations and Siri.

## Features

- **Any number of alarms** – time, weekdays (or one-time), name
- **Speakers**: any Music Assistant player or player group (groups play in sync)
- **Voice satellites** (Assist) can ring as well – ESPHome/Voice PE/EchoMuse
  satellites through their own speaker, others (e.g. a tablet) by repeating an
  announcement
- **Voice commands** out of the box on every satellite: *"Wecker aus"*,
  *"Schlummern"*, *"Schlummern für 5 Minuten"*, *"Ich bin wach"* – or in English
  *"stop the alarm"*, *"snooze"*, *"snooze for 5 minutes"* (see below)
- **Sound**: 23 built-in alarm tones, your own files, or any music Music Assistant
  can play (playlist, radio station, Tidal/Spotify link …)
- **Volume ramp**: from 0 up to the alarm volume over N seconds; previous volume is restored afterwards
- **Your queue survives the alarm**: what was queued on a Music Assistant player (e.g. an
  audiobook) is put back afterwards – playing again if it was playing, otherwise paused at
  the same position; an empty queue stays empty
- **Alarm groups**: switch all alarms of a group on/off at once (one switch entity per
  group), optionally with calendar rules for the whole group; collapsible in the panel
- **Snooze**, automatic stop after N minutes, **skip the next ring once**
- **Calendar rules** per alarm: *don't ring on days with a matching event* or
  *only ring on days with a matching event* – e.g. "skip whenever my calendar
  says `Day off`". The next ring time shown already takes this into account.
- Renaming an alarm renames its device and entity ids too
  (`switch.alarm_work_enabled` → `switch.alarm_early_shift_enabled`)
- Entities per alarm: on/off switch, time (editable on dashboards), next ring
  (with the reason when days are skipped), ringing, and buttons
  **Stop / Snooze / Skip next / Test**
- Global buttons **Stop all alarms / Snooze all alarms**, actions
  `music_alarm.stop`, `music_alarm.snooze`, `music_alarm.skip_next`,
  `music_alarm.ring_now`, and events `music_alarm_ringing`, `_stopped`,
  `_snoozed`, `_skipped`

## Installation

HACS → ⋮ → Custom repositories → `https://github.com/FluxLP/ha-music-alarm`
(type *Integration*) → install → restart Home Assistant →
Settings → Devices & services → Add integration → **Music Alarm**.

Alarms are managed in the **Alarms** page in the sidebar: an overview of all
alarms (next ring, skipped days, ringing/snoozed) and a dialog to add or edit
them – tones play as a preview on the device you are using, and music can be
picked by searching Music Assistant. (Music Alarm → *Configure* offers the same
as a fallback, plus folder settings.)

## Own alarm sounds

Put audio files (ogg, mp3, flac, m4a, wav) into a folder Home Assistant can
read and add it under *Settings* (one folder per line). For a NAS: Settings →
System → Storage → *Add network storage* with usage **Media**; the share then
shows up under `/media/<name>/`.

## Stop or snooze with a button

```yaml
automation:
  - alias: Bedroom button stops the alarm
    triggers:
      - trigger: state
        entity_id: event.bedroom_button_action   # your button
    actions:
      - action: music_alarm.stop
  - alias: Double press = snooze
    triggers:
      - trigger: device  # or state/event of your button
        # …
    actions:
      - action: music_alarm.snooze
```

## Voice commands

When the integration is set up it writes
`custom_sentences/de/music_alarm.yaml` and `custom_sentences/en/music_alarm.yaml`
to your configuration folder and reloads Assist. Afterwards every voice
satellite understands, while an alarm rings:

| German | English | Does |
|---|---|---|
| Wecker aus · Stopp den Wecker · Schalte den Wecker aus · Ich bin wach | Stop the alarm · Turn off the alarm · I'm awake | stops all ringing or snoozed alarms |
| Schlummern · Wecker snoozen · Lass mich noch schlafen | Snooze · Snooze the alarm · Let me sleep | snoozes for the alarm's snooze time |
| Schlummern für 5 Minuten · Noch 10 Minuten | Snooze for 5 minutes · 10 more minutes | snoozes for that long |

The files are refreshed on updates; a file you edited yourself (first line
changed) is left alone. Add your own phrases in a separate file in the same
folder. Removing the integration removes the files again.

## Stop the alarm with Siri

In the Shortcuts app create a shortcut named e.g. "Alarm off" with the Home
Assistant action **Press button** → `button.music_alarm_stop_all_alarms`
(or **Perform action** → `music_alarm.stop`). Saying *"Hey Siri, Alarm off"*
then stops it. The same works for snooze.

## Calendar example

Alarm "Work", Monday–Friday 06:30, calendar rule *Don't ring on days with a
matching event*, calendar `calendar.personal`, keywords `Vacation, Day off, Holiday`.
On days with an all-day event "Day off" the alarm stays silent; the sensor
*Next ring* shows the next real day and why the others are skipped.

## License

MIT. The bundled alarm sounds are from the Android Open Source Project
(Apache 2.0, see `custom_components/music_alarm/sounds/NOTICE`).
