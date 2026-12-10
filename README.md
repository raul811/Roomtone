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
- [Quiet hours (volume caps)](#quiet-hours-volume-caps)
- [Night mode](#night-mode)
- [Dashboard card](#dashboard-card)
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
- **Playing never changes the volume** unless you ask it to
- **Quiet hours**: a maximum volume per room and time window, e.g. never above 30% from 22:00 to 07:00, enforced even if someone turns the volume up by hand
- **Night mode**: one switch lowers every room to a night volume and restores the old volumes when switched off
- **Fade**: ramp volume smoothly over a number of seconds
- **Dashboard card** with night mode, all schedules and quiet hours, each with a toggle and a run-now button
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
| What to do | Set volume only, Play playlist / radio, or Stop playback |
| Volume | Target volume 0-100%. Used by **Set volume only**; for **Play** it is used only if you tick *Also set the volume before playing* on the media screen |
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

## Dashboard card

The card is loaded automatically, there is no resource to add. After installing or updating, **hard-refresh your browser** (or clear the app cache on mobile).

Dashboard → Edit → **Add card** → **Custom: Roomtone Card**, or in YAML:

```yaml
type: custom:roomtone-card
title: Roomtone            # optional
show_run_button: true      # optional, the play button on each schedule
show_quiet_hours: true     # optional
show_night_mode: true      # optional
```

The card shows night mode, all schedules sorted by time (volume or media, players, active days) and all quiet-hours rules, each with a toggle.

## Entities

All entities are grouped under one **Roomtone** device (Settings → Devices & services → Roomtone).

| Entity | Purpose |
|---|---|
| `switch.roomtone_night_mode` | Night mode on/off |
| `switch.volume_<name>` | Enable or disable a **volume** schedule (shown as "Volume <name>") |
| `switch.media_<name>` | Enable or disable a **media** schedule that plays music (shown as "Media <name>") |
| `switch.stop_<name>` | Enable or disable a stop-playback schedule |
| `switch.roomtone_quiet_hours_<name>` | Enable or disable a quiet-hours rule |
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

**Night mode:**

```yaml
action: roomtone.set_night_mode
data:
  enabled: true
```

## Notes and limitations

- Volume-only schedules skip players that are `off` or `unavailable`; playback schedules also try players that are off.
- Auto-stop timers are kept in memory, so a Home Assistant restart cancels pending timers.
- A schedule fires only at its set time; if Home Assistant is down then, it is not replayed.
- Editing or toggling a schedule or quiet-hours rule reloads the integration (about a second).
- Group expansion works for entities with an `entity_id` list attribute (e.g. group helpers). Native speaker groups (Sonos, Cast, Music Assistant groups) are controlled as one entity.
- The icon and logo ship in the integration's `brand` folder, which recent Home Assistant versions use automatically. Older versions need the images added to the [home-assistant/brands](https://github.com/home-assistant/brands) repository.

## Troubleshooting

- **The install button does nothing:** My Home Assistant needs your instance address set at [my.home-assistant.io](https://my.home-assistant.io). On Home Assistant 2026.10 or older, HACS must also be installed. Otherwise add the repository by hand or use the manual steps.
- **Update does not show up:** make sure the repository has a new release. The Marketplace and HACS install from releases.
- **Integration not found:** restart Home Assistant and check the folder is exactly `custom_components/roomtone`.
- **Card not found:** hard-refresh the browser or clear the app cache.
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
