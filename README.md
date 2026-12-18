<p align="center">
  <img src="docs/banner.png" alt="Roomtone: schedule volume and music for every room" width="720">
</p>

<p align="center">
  <img alt="Marketplace / HACS" src="https://img.shields.io/badge/Marketplace%20%2F%20HACS-custom%20repository-orange.svg">
  <img alt="Home Assistant" src="https://img.shields.io/badge/Home%20Assistant-2024.11%2B-blue.svg">
  <img alt="License" src="https://img.shields.io/badge/license-MIT-green.svg">
</p>

# Roomtone for Home Assistant

Roomtone sets the volume of your media players on a schedule, starts **playlists and radio stations from Music Assistant**, keeps rooms quiet at night, and gives you a dashboard card to control it all. Everything is set up in the Home Assistant UI, no YAML needed.

## Install in one tap

<div align="center">
  <a href="https://my.home-assistant.io/redirect/marketplace_repository/?owner=raul811&repository=Roomtone&category=integration">
    <img src="https://my.home-assistant.io/badges/marketplace_repository.svg" alt="Open in the Marketplace">
  </a>
  <a href="https://my.home-assistant.io/redirect/hacs_repository/?owner=raul811&repository=Roomtone&category=integration">
    <img src="https://my.home-assistant.io/badges/hacs_repository.svg" alt="Open in HACS">
  </a>
  <a href="https://my.home-assistant.io/redirect/config_flow_start/?domain=roomtone">
    <img src="https://my.home-assistant.io/badges/config_flow_start.svg" alt="Add Integration">
  </a>
</div>

1. Tap **Open in the Marketplace** (Home Assistant **2026.11 or newer**) or **Open in HACS** (Home Assistant 2026.10 or older). It opens Roomtone in your Home Assistant, and offers to add the repository first if it isn't known yet.
2. Tap **Download**, then **restart Home Assistant**.
3. Tap **Add Integration** to start the Roomtone setup.

> The buttons use [My Home Assistant](https://my.home-assistant.io). The first time, you enter the address of your Home Assistant (for example `http://homeassistant.local:8123`). On 2026.11 and newer, the HACS button also opens the Marketplace. If a button does not work, use the manual steps in [Installation](#installation).

## Contents

- [Features](#features)
- [Requirements](#requirements)
- [Installation](#installation)
- [Quick start](#quick-start)
- [Schedules](#schedules)
- [Playing music with Music Assistant](#playing-music-with-music-assistant)
- [Fade-in playback](#fade-in-playback)
- [Alarm clock](#alarm-clock)
- [Schedule history](#schedule-history)
- [Quiet hours (volume caps)](#quiet-hours-volume-caps)
- [Night mode](#night-mode)
- [Dashboard cards](#dashboard-cards)
- [Entities](#entities)
- [Services and automations](#services-and-automations)
- [Notes and limitations](#notes-and-limitations)
- [Troubleshooting](#troubleshooting)
- [Changelog](CHANGELOG.md)

## Features

- **Schedules**: unlimited, each with its own time, days of the week, players and action (set volume, play music or stop)
- **Quick day selection**: every day, weekdays, weekend, or pick days one by one
- **Different volumes by time and day**: one schedule per combination, e.g. 25% weekday mornings and 35% weekend mornings
- **Music Assistant playback**: playlists, radio stations, albums, tracks or artists, by name or URI
- **Random pick**: list several playlists or stations and play a different one each time
- **Only if nobody is playing**: skip players that are already playing, so you never interrupt music someone started
- **Auto-stop timer**: play for a set time (e.g. 60 minutes), then stop
- **Fade-in playback**: start quietly and ramp up to the target volume
- **Alarm clock**: wake-up music that gets louder, with a **snooze** button
- **Schedule history**: `next_run`, `last_run` and `last_result` attributes on every schedule switch, plus a run log sensor
- **Playing never changes the volume** unless you ask it to
- **Quiet hours**: a maximum volume per room and time window, e.g. never above 30% from 22:00 to 07:00, enforced even if someone turns the volume up by hand
- **Night mode**: one switch lowers every room to a night volume and restores the old volumes when switched off
- **Fade**: ramp volume smoothly over a number of seconds
- **Dashboard card** with night mode, quiet hours and your schedules in separate sections (Volume, Media, Alarms, Stop), each with a toggle. Hide the details for a clean list
- **Shortcuts card**: button-style shortcuts (choose columns and style in the visual editor) that run any schedule right now
- **On/off switches** for every schedule and quiet-hours rule, named **Volume <name>** and **Media <name>**
- **Run buttons** to trigger any schedule's action on demand (disabled by default)

## Requirements

- Home Assistant **2024.11.0** or newer
- The **Marketplace** (built into Home Assistant 2026.11 and newer) or [HACS](https://hacs.xyz) (Home Assistant 2026.10 and older). Manual install works without either
- At least one `media_player` entity that supports volume control (Sonos, Google Cast, Music Assistant players, AV receivers, etc.)
- The **[Music Assistant](https://www.home-assistant.io/integrations/music_assistant/)** integration, only for playback schedules
- No extra Python packages and no internet access needed

## Installation

### Option A: Marketplace (Home Assistant 2026.11 or newer)

Use the [one-tap buttons](#install-in-one-tap) above, or add it by hand:

1. Settings → **Marketplace**
2. Use **Add from link** (or the custom repository option in the menu) and enter `https://github.com/raul811/Roomtone`, category **Integration**
3. Open **Roomtone** and tap **Download**
4. **Restart Home Assistant**
5. Settings → Devices & services → **Add integration** → **Roomtone**

The menu wording can differ slightly between Home Assistant versions.

### Option A2: HACS (Home Assistant 2026.10 or older)

1. HACS → three-dot menu → **Custom repositories**
2. Add `https://github.com/raul811/Roomtone` with category **Integration**
3. Open **Roomtone** in HACS and tap **Download**
4. **Restart Home Assistant**
5. Settings → Devices & services → **Add integration** → **Roomtone**

If you update Home Assistant to 2026.11, the Marketplace takes over from HACS and keeps your installed repositories, custom repositories and updates.

### Option B: Manual

1. Download this repository (Code → Download ZIP)
2. Copy the `custom_components/roomtone` folder into your Home Assistant `config/custom_components/` folder
3. **Restart Home Assistant**
4. Settings → Devices & services → **Add integration** → **Roomtone**

```
config/custom_components/roomtone/
├── __init__.py
├── button.py
├── config_flow.py
├── const.py
├── manager.py
├── manifest.json
├── services.yaml
├── strings.json
├── switch.py
├── brand/              (icon and logo)
├── translations/en.json
└── www/roomtone-card.js
```

## Quick start

1. Add the integration (see above)
2. Open **Roomtone** in Devices & services and tap **Configure**
3. Choose what to set up:

| Menu | What it does |
|---|---|
| Schedules | Add, edit and delete schedules (volume, music, stop) |
| Quiet hours | Add, edit and delete volume caps |
| Night mode settings | Night volume, which players, restore option |

4. Add the [dashboard card](#dashboard-card)

## Schedules

Configure → Schedules → **Add schedule**.

| Field | Meaning |
|---|---|
| Name | Label, also used by `run_schedule` |
| Media players or groups | One or more `media_player` entities |
| Time | When it runs (Home Assistant time zone) |
| Days (quick select) | **Every day**, **Weekdays** (Mon-Fri), **Weekend** (Sat-Sun), or **Pick days one by one** to tick any combination (e.g. Mon, Wed, Fri) |
| What to do | Set volume only, Play playlist / radio, **Alarm clock**, or Stop playback |
| Volume | Target volume 0-100%. Used by **Set volume only** and **Alarm clock**; for **Play** it is used only if you tick *Also set the volume before playing* on the media screen |
| Fade time | Seconds to ramp to the volume (volume-only schedules) |

One schedule = one time + one action + a set of days. To use different volumes at different times and days, create several schedules:

| Name | Time | Days | Action |
|---|---|---|---|
| Weekday morning | 07:00 | Weekdays | Volume 25% |
| Weekend morning | 09:00 | Weekend | Volume 35% |
| Daytime | 12:00 | Every day | Volume 45% |
| Evening | 18:00 | Every day | Volume 55% |
| Night | 22:00 | Sun-Thu | Volume 15% |

Different rooms can have different schedules: just choose different players.

## Playing music with Music Assistant

Choose **Play playlist / radio** and fill in the media options:

| Field | Meaning |
|---|---|
| Also set the volume before playing | **Off by default**: the player keeps its current volume. Turn on to use the volume from the schedule screen |
| Fade in | Seconds to ramp up from the starting volume (0 = off). See [Fade-in playback](#fade-in-playback) |
| Fade-in starting volume | Where the ramp starts, default 5% |
| Playlists / radio / media | One or more names or Music Assistant URIs, e.g. `library://playlist/3`, `library://radio/10`, `spotify://playlist/...` |
| Random pick | Choose one item from the list each time. If off and you list several, all are queued in order |
| Media type | Auto-detect, playlist, radio, album, track or artist |
| Queue mode | Replace queue and play (default), play now, play next, replace upcoming, add to queue |
| Radio mode | Fill the queue with similar tracks |
| Shuffle | Shuffle the queue |
| Skip players that are already playing | On by default, so nobody's music is interrupted |
| Auto-stop after | Minutes, 0 = never |

**Finding names and URIs:** type the exact playlist or station name, or look up the URI in Developer tools → Actions with `music_assistant.search` or `music_assistant.get_library`.

**Synchronised rooms:** several players in one schedule each start the media separately. For perfectly synchronised playback, create a **group player** in Music Assistant and choose that group as the target.

Example schedules:

| Name | Time | Days | Setup |
|---|---|---|---|
| Wake-up radio | 07:00 | Weekdays | Radio *BBC Radio 2* in the kitchen, auto-stop after 90 min |
| Weekend chill | 09:30 | Weekend | Random pick from *Chill Morning*, *Coffee Jazz*, *Acoustic*, volume 30% |
| Dinner music | 18:30 | Every day | Playlist *Dinner Jazz* downstairs, skip if already playing |
| Music off | 23:00 | Every day | Stop playback |

## Fade-in playback

Start music quietly and let it rise to the target volume.

On a **Play playlist / radio** schedule, open the media screen and set **Fade in** to a number of seconds (for example 60). Roomtone then:

1. sets the player to the **starting volume** (default 5%),
2. starts the music,
3. raises the volume step by step until it reaches the target.

The target is the schedule's volume if you ticked *Also set the volume before playing*. If you didn't, the target is the player's **current volume**, so music fades back up to where you had it. Quiet hours and night mode still limit the volume while it rises.

## Alarm clock

Choose **Alarm clock (music that gets louder, with snooze)** as the action. An alarm is a play schedule made for waking up:

| Field | Meaning |
|---|---|
| Volume | The loudest level the alarm reaches |
| Fade in | How long it takes to get from the starting volume to the loudest level. Default 120 seconds |
| Fade-in starting volume | Default 5% |
| Playlists / radio | Same as music schedules, including random pick |
| Auto-stop after | Stops the alarm by itself. Default 30 minutes, 0 = rings until dismissed |
| Snooze time | Minutes before it rings again after you snooze. Default 9 |

Alarms always play, even on a player that is already playing, and always set the volume.

**While it rings** you can:
- tap **Snooze** or **Dismiss** on the dashboard cards,
- press `button.alarm_<name>_snooze` or `button.alarm_<name>_dismiss`,
- call `roomtone.snooze_alarm` or `roomtone.dismiss_alarm` from an automation (for example a physical button or a phone notification action).

Snooze stops the music and starts the alarm again from the quiet starting volume after the snooze time. Dismiss stops it for good. If Home Assistant restarts, a ringing or snoozed alarm is forgotten.

Example: *Wake up*, 06:45, weekdays, radio *BBC Radio 2*, loudest 40%, fade in 120 s, snooze 9 min, auto-stop 30 min.

## Schedule history

Roomtone remembers when each schedule ran. This survives restarts.

**On every schedule switch** (for example `switch.media_dinner_music`), look at the attributes:

| Attribute | Shows |
|---|---|
| `next_run` | When the schedule will run next (empty if its switch is off) |
| `last_run` | When it last ran, from its timer or a button or service |
| `last_result` | What happened, such as *started on 2 of 3 players* |

Open the switch and tap **Attributes**, or use them in templates, for example `{{ state_attr('switch.media_dinner_music', 'next_run') }}`. The Roomtone card shows "Next" and "Last" under every schedule.

There is also one log sensor, `sensor.roomtone_history`. Its state is the time of the latest run, and its `runs` attribute lists the last 30 runs: name, action, time, source (schedule, manual or alarm) and result.

## Quiet hours (volume caps)

Configure → Quiet hours → **Add quiet hours**.

| Field | Meaning |
|---|---|
| Name | Label |
| Media players | Leave empty for all players |
| Starts at / Ends at | Windows can cross midnight, e.g. 22:00 to 07:00 |
| Maximum volume | The limit while the window is active |

While a window is active, Roomtone keeps those players at or below the maximum: if someone raises the volume, it is brought back down, and schedules or services cannot set a higher volume. When rules overlap, the lowest limit wins. Quiet hours limit volume only; they do not stop music.

## Night mode

Configure → Night mode settings:

| Field | Meaning |
|---|---|
| Night volume | The level rooms are lowered to |
| Media players | Leave empty for all players |
| Restore previous volumes | Put volumes back when night mode is switched off |

Turn on `switch.roomtone_night_mode` (or use the dashboard card). Players above the night volume are lowered and stay capped until you turn it off. You can also automate it, e.g. at bedtime or when the house goes to sleep.

## Dashboard cards

The cards are loaded automatically, there is no resource to add. After installing or updating, **hard-refresh your browser** (or clear the app cache on mobile).

### Roomtone card

The card that shows your switches. Add it: Dashboard → Edit → **Add card** → **Roomtone Card**, and use the visual editor, or YAML:

```yaml
type: custom:roomtone-card
title: Roomtone            # optional, empty = no title
group_by_type: true        # separate sections for Volume, Media, Alarms and Stop
collapsible: true          # tap a section title to collapse it
types: [volume, play, alarm, stop]   # which kinds of schedule to show
show_details: true         # players, volume, media. Turn off for a clean list
show_days: true            # day circles (needs show_details)
show_history: true         # "Next / Last" line (needs show_details)
show_run_button: true      # the play button on each schedule
show_night_mode: true
show_quiet_hours: true
```

What you get:
- **Separate sections** for each type: **Volume**, **Media**, **Alarms** and **Stop**, each with a count. Turn `group_by_type` off to see one list sorted by time.
- **Hide the details**: with `show_details: false` every row shows only the time, the name and the toggle, like a clean switch list.
- **Collapse sections**: tap a section title to fold it away, tap again to open it. Use `types` to remove a whole kind from the card.
- Night mode and quiet hours keep their own sections, and a ringing alarm shows **Snooze** and **Dismiss** buttons even when the details are hidden.

### Shortcuts card

Button-style shortcuts that run your schedules right now. Tap a button and the schedule's action runs immediately (volume, music, alarm or stop). It ignores the schedule's time and days, and works even if the schedule's switch is off. The button flashes when it runs, and a ringing alarm shows **Snooze** and **Dismiss** on its button. You do not need to enable the run buttons for this card.

**Add it from the dashboard:** Dashboard → Edit → **Add card** → search **Roomtone Shortcuts Card**. The visual editor lets you choose:

| Option | Meaning |
|---|---|
| Columns | How many buttons per row (1 to 8) |
| Button style | **Button** (icon on top, like a custom button card), **Tile** (icon on the left) or **Compact** (small) |
| Separate sections | Group the buttons into **Volume**, **Media**, **Alarms** and **Stop** sections, each with its own grid of buttons |
| Collapsible | Tap a section title to fold that section away |
| Order of the buttons | By name, or by time of day |
| Show these kinds of schedule | Volume, Media, Alarm clock, Stop |
| Show details under the name | Volume, media and fade info |
| Colour by type | Blue for volume, green for media, orange for alarms, red for stop |

Or in YAML:

```yaml
type: custom:roomtone-shortcuts-card
title: Roomtone shortcuts           # optional, empty = no title
columns: 3                          # buttons per row, 1-8 (applies to every section)
group_by_type: true                 # sections: Volume, Media, Alarms, Stop
collapsible: true                   # tap a section title to collapse it
sort: name                          # name or time
style: button                       # button, tile or compact
types: [volume, play, alarm, stop]  # which kinds of schedule to show
show_meta: true                     # details under the name
color_by_type: true                 # blue / green / orange / red
colors:                             # optional, your own colours per type
  play: "#8e24aa"
```

For example `types: [play]` shows only your music schedules. With `group_by_type: false` all buttons sit in one grid with no section titles. Sections only appear for kinds you actually have.

## Entities

All entities are grouped under one **Roomtone** device (Settings → Devices & services → Roomtone).

| Entity | Purpose |
|---|---|
| `switch.roomtone_night_mode` | Night mode on/off |
| `switch.volume_<name>` | Enable or disable a **volume** schedule (shown as "Volume <name>"). Attributes: `next_run`, `last_run`, `last_result` |
| `switch.media_<name>` | Enable or disable a **media** schedule that plays music (shown as "Media <name>") |
| `switch.stop_<name>` | Enable or disable a stop-playback schedule |
| `switch.roomtone_quiet_hours_<name>` | Enable or disable a quiet-hours rule |
| `switch.alarm_<name>` | Enable or disable an alarm clock schedule |
| `sensor.roomtone_history` | Time of the latest run, with the last 30 runs in the `runs` attribute |
| `button.alarm_<name>_snooze` | Snooze a ringing alarm (enabled by default) |
| `button.alarm_<name>_dismiss` | Dismiss a ringing alarm (enabled by default) |
| `button.volume_<name>_run` | Press to set the volume now (volume schedule) |
| `button.media_<name>_run` | Press to start the music now (media schedule) |
| `button.stop_<name>_run` | Press to stop playback now (stop schedule) |

Disabling a schedule's switch pauses it without deleting it, handy for holidays. The prefix comes from the schedule's action when the entity is first created. If you later change a schedule's action, its display name updates but the entity ID stays the same; rename the entity ID in the entity settings if you want them to match.

### Run buttons (disabled by default)

Every schedule has a **run button** that does its action immediately when pressed: set the volume, start the music, or stop playback. It ignores the schedule's time and days, and works even if the schedule's switch is off.

The buttons are **disabled by default** so they don't clutter your entity list. To use one: Settings → Devices & services → Roomtone → the Roomtone device → **entities not shown** → open the button → **Enable** (cog icon) → wait about 30 seconds or reload the integration. Then add it to dashboards, scripts or automations like any other button.

## Services and automations

**Set volume now** (respects quiet hours and night mode):

```yaml
action: roomtone.set_volume
data:
  entity_id: [media_player.kitchen, media_player.living_room]
  volume: 40      # 0-100
  fade: 10        # optional, seconds
```

**Run a schedule now** (ignores its time and days):

```yaml
action: roomtone.run_schedule
data:
  name: Dinner music
```

**Snooze or dismiss an alarm:**

```yaml
action: roomtone.snooze_alarm   # or roomtone.dismiss_alarm
data:
  name: Wake up
```

**Night mode:**

```yaml
action: roomtone.set_night_mode
data:
  enabled: true
```

## Notes and limitations

- Volume-only schedules skip players that are `off` or `unavailable`; playback schedules also try players that are off.
- Auto-stop timers, fade-ins and alarm snoozes are kept in memory, so a Home Assistant restart cancels them. Run history is saved and survives restarts.
- A schedule fires only at its set time; if Home Assistant is down then, it is not replayed.
- Editing or toggling a schedule or quiet-hours rule reloads the integration (about a second).
- Group expansion works for entities with an `entity_id` list attribute (e.g. group helpers). Native speaker groups (Sonos, Cast, Music Assistant groups) are controlled as one entity.
- The icon and logo ship in the integration's `brand` folder, which recent Home Assistant versions use automatically. Older versions need the images added to the [home-assistant/brands](https://github.com/home-assistant/brands) repository.

## Troubleshooting

- **The install button does nothing:** My Home Assistant needs your instance address set at [my.home-assistant.io](https://my.home-assistant.io). On Home Assistant 2026.10 or older, HACS must also be installed. Otherwise add the repository by hand or use the manual steps.
- **Update does not show up:** make sure the repository has a new release. The Marketplace and HACS install from releases.
- **Integration not found:** restart Home Assistant and check the folder is exactly `custom_components/roomtone`.
- **Card not found or not in the card list:** hard-refresh the browser or clear the app cache, then restart Home Assistant if it still does not show. Check that the integration is loaded (Settings → Devices & services → Roomtone).
- **Music does not start:** check Music Assistant is set up, the target is a Music Assistant player, and the name or URI is right. Test it in Developer tools → Actions with `music_assistant.play_media`.
- **Music skipped:** the player was already playing and "skip players that are already playing" is on.
- **Volume does not change:** the player must be on and support volume control. Check whether quiet hours or night mode is limiting it.
- **Debug logs:**

```yaml
logger:
  logs:
    custom_components.roomtone: debug
```

## Contributing

Issues and pull requests are welcome at [github.com/raul811/Roomtone](https://github.com/raul811/Roomtone/issues).

## License

MIT, see [LICENSE](LICENSE).
