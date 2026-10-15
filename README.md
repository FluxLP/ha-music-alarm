# Music Alarm

Alarm clocks for Home Assistant that ring through **Music Assistant** speakers –
with calendar rules, snooze, fade-in and buttons for automations and Siri.

## Features

- **Any number of alarms** – time, weekdays (or one-time), name
- **Speakers**: any Music Assistant player or player group (groups play in sync)
- **Sound**: 23 built-in alarm tones, your own files, or any music Music Assistant
  can play (playlist, radio station, Tidal/Spotify link …)
- **Fade-in**, volume per alarm, previous volume is restored afterwards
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
