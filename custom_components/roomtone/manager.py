"""Core logic for Roomtone: schedules, volume caps, night mode, playback."""
from __future__ import annotations

import asyncio
import logging
import random
from datetime import time as dtime

from homeassistant.const import ATTR_ENTITY_ID, STATE_OFF, STATE_UNAVAILABLE, STATE_UNKNOWN
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import Event, HomeAssistant, callback
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.helpers.event import (
    async_call_later, async_track_state_change_event, async_track_time_change,
)
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .const import (
    ACTION_PLAY, ACTION_STOP, ACTION_VOLUME, CONF_ACTION, CONF_CAPS, CONF_DAYS, CONF_ENABLED,
    CONF_ENQUEUE, CONF_END, CONF_ENTITIES, CONF_FADE, CONF_MAX_VOLUME, CONF_MEDIA_ID,
    CONF_MEDIA_IDS, CONF_MEDIA_TYPE, CONF_NIGHT, CONF_RADIO_MODE, CONF_RANDOM, CONF_RESTORE,
    CONF_SCHEDULES, CONF_SET_VOLUME, CONF_SHUFFLE, CONF_SKIP_PLAYING, CONF_START, CONF_STOP_AFTER, CONF_TIME,
    CONF_VOLUME, DAYS, DOMAIN, NIGHT_DEFAULTS,
)

_LOGGER = logging.getLogger(__name__)
_EPS = 0.004


def parse_time(value: str) -> dtime:
    parts = [int(p) for p in value.split(":")]
    parts += [0] * (3 - len(parts))
    return dtime(*parts[:3])


def window_active(start: dtime, end: dtime, now: dtime) -> bool:
    """True if `now` is inside the window; handles windows that cross midnight."""
    if start == end:
        return True  # same start and end = always active
    if start < end:
        return start <= now < end
    return now >= start or now < end


def media_ids_of(sched: dict) -> list[str]:
    ids = sched.get(CONF_MEDIA_IDS)
    if ids:
        return [i for i in ids if i]
    legacy = sched.get(CONF_MEDIA_ID)
    return [legacy] if legacy else []


class Roomtone:
    """One instance per config entry."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        self.hass = hass
        self.entry = entry
        self.night_on = False
        self._prev: dict[str, float] = {}
        self._store = Store(hass, 1, f"{DOMAIN}_{entry.entry_id}")
        self._stop_timers: dict[str, callable] = {}
        self._unsubs: list[callable] = []

    # ---------- config helpers ----------
    @property
    def night_signal(self) -> str:
        return f"{DOMAIN}_night_{self.entry.entry_id}"

    @property
    def night_cfg(self) -> dict:
        return {**NIGHT_DEFAULTS, **self.entry.options.get(CONF_NIGHT, {})}

    def expand(self, entity_ids: list[str]) -> list[str]:
        """Expand groups (entities exposing an entity_id list)."""
        result: list[str] = []
        for eid in entity_ids:
            state = self.hass.states.get(eid)
            members = state.attributes.get(ATTR_ENTITY_ID) if state else None
            if isinstance(members, list):
                result.extend(m for m in members if m.startswith("media_player."))
            else:
                result.append(eid)
        return list(dict.fromkeys(result))

    def _all_players(self) -> list[str]:
        return self.hass.states.async_entity_ids("media_player")

    def _targets(self, entity_ids: list[str]) -> list[str]:
        return self.expand(entity_ids) if entity_ids else self._all_players()

    def night_targets(self) -> list[str]:
        return self._targets(self.night_cfg[CONF_ENTITIES])

    # ---------- lifecycle ----------
    async def async_start(self) -> None:
        data = await self._store.async_load() or {}
        self.night_on = bool(data.get("night_on", False))
        self._prev = dict(data.get("prev", {}))
        self._setup_schedules()
        self._setup_enforcement()

    @callback
    def async_stop(self) -> None:
        for unsub in self._unsubs:
            unsub()
        self._unsubs.clear()
        for cancel in self._stop_timers.values():
            cancel()
        self._stop_timers.clear()

    async def _save(self) -> None:
        await self._store.async_save({"night_on": self.night_on, "prev": self._prev})

    def _setup_schedules(self) -> None:
        for sched in self.entry.options.get(CONF_SCHEDULES, []):
            if not sched.get(CONF_ENABLED, True):
                continue
            h, m, s = (int(x) for x in sched[CONF_TIME].split(":"))
            days = sched.get(CONF_DAYS) or DAYS

            def _make(sched=sched, days=days):
                async def _fire(now):
                    if DAYS[dt_util.as_local(now).weekday()] in days:
                        await self.async_run_schedule(sched)
                return _fire

            self._unsubs.append(async_track_time_change(self.hass, _make(), hour=h, minute=m, second=s))

    # ---------- caps (quiet hours + night mode) ----------
    def effective_cap(self, eid: str) -> float | None:
        """Lowest volume limit (0-1) currently applying to a player, or None."""
        now = dt_util.now().time()
        limits: list[float] = []
        for cap in self.entry.options.get(CONF_CAPS, []):
            if not cap.get(CONF_ENABLED, True):
                continue
            if eid not in self._targets(cap.get(CONF_ENTITIES, [])):
                continue
            if window_active(parse_time(cap[CONF_START]), parse_time(cap[CONF_END]), now):
                limits.append(float(cap[CONF_MAX_VOLUME]) / 100)
        if self.night_on and eid in self.night_targets():
            limits.append(float(self.night_cfg[CONF_VOLUME]) / 100)
        return min(limits) if limits else None

    def _setup_enforcement(self) -> None:
        tracked: set[str] = set(self.night_targets())
        for cap in self.entry.options.get(CONF_CAPS, []):
            if cap.get(CONF_ENABLED, True):
                tracked.update(self._targets(cap.get(CONF_ENTITIES, [])))
                start = parse_time(cap[CONF_START])
                self._unsubs.append(
                    async_track_time_change(
                        self.hass, self._enforce_all, hour=start.hour, minute=start.minute, second=start.second
                    )
                )
        if tracked:
            self._unsubs.append(async_track_state_change_event(self.hass, list(tracked), self._on_state))
            self.hass.async_create_task(self._enforce_all(None))

    @callback
    def _on_state(self, event: Event) -> None:
        if event.data.get("new_state") is not None:
            self.hass.async_create_task(self._enforce(event.data["entity_id"]))

    async def _enforce_all(self, _now) -> None:
        eids = set(self.night_targets())
        for cap in self.entry.options.get(CONF_CAPS, []):
            if cap.get(CONF_ENABLED, True):
                eids.update(self._targets(cap.get(CONF_ENTITIES, [])))
        await asyncio.gather(*(self._enforce(e) for e in eids))

    async def _enforce(self, eid: str) -> None:
        state = self.hass.states.get(eid)
        if state is None or state.state in (STATE_UNAVAILABLE, STATE_UNKNOWN):
            return
        vol = state.attributes.get("volume_level")
        cap = self.effective_cap(eid)
        if vol is not None and cap is not None and vol > cap + _EPS:
            _LOGGER.debug("Limiting %s from %.2f to %.2f", eid, vol, cap)
            await self.async_set_volume(eid, cap)

    # ---------- volume ----------
    async def async_set_volume(self, eid: str, level: float) -> None:
        level = max(0.0, min(1.0, level))
        cap = self.effective_cap(eid)
        if cap is not None:
            level = min(level, cap)
        await self.hass.services.async_call(
            "media_player", "volume_set",
            {ATTR_ENTITY_ID: eid, "volume_level": round(level, 3)}, blocking=True,
        )

    async def _volume_one(self, eid: str, target: float, fade: int) -> None:
        state = self.hass.states.get(eid)
        if state is None or state.state in (STATE_OFF, STATE_UNAVAILABLE, STATE_UNKNOWN):
            return
        start = state.attributes.get("volume_level")
        try:
            if fade > 0 and start is not None:
                for i in range(1, fade + 1):
                    await self.async_set_volume(eid, start + (target - start) * i / fade)
                    await asyncio.sleep(1)
            else:
                await self.async_set_volume(eid, target)
        except Exception as err:  # noqa: BLE001
            _LOGGER.warning("Could not set volume on %s: %s", eid, err)

    async def async_apply_volume(self, entity_ids: list[str], volume_pct: float, fade: int = 0) -> None:
        await asyncio.gather(*(self._volume_one(e, volume_pct / 100, fade) for e in self.expand(entity_ids)))

    # ---------- night mode ----------
    async def async_set_night(self, on: bool) -> None:
        if on == self.night_on:
            return
        cfg = self.night_cfg
        level = float(cfg[CONF_VOLUME]) / 100
        if on:
            self.night_on = True  # set first so the cap applies
            prev: dict[str, float] = {}
            for eid in self.night_targets():
                state = self.hass.states.get(eid)
                vol = state.attributes.get("volume_level") if state else None
                if vol is not None and vol > level + _EPS:
                    prev[eid] = vol
                    try:
                        await self.async_set_volume(eid, level)
                    except Exception as err:  # noqa: BLE001
                        _LOGGER.warning("Night mode: could not lower %s: %s", eid, err)
            self._prev = prev
        else:
            self.night_on = False
            if cfg[CONF_RESTORE]:
                for eid, vol in self._prev.items():
                    try:
                        await self.async_set_volume(eid, vol)
                    except Exception as err:  # noqa: BLE001
                        _LOGGER.warning("Night mode: could not restore %s: %s", eid, err)
            self._prev = {}
        await self._save()
        async_dispatcher_send(self.hass, self.night_signal)

    # ---------- schedules ----------
    async def async_run_schedule(self, sched: dict) -> None:
        action = sched.get(CONF_ACTION, ACTION_VOLUME)
        targets = self.expand(sched[CONF_ENTITIES])
        if action == ACTION_PLAY:
            ids = media_ids_of(sched)
            if not ids:
                _LOGGER.warning("Schedule %s has nothing to play", sched.get("name"))
                return
            # Pick once per run so every room gets the same choice
            media = random.choice(ids) if sched.get(CONF_RANDOM) else (ids if len(ids) > 1 else ids[0])
            results = await asyncio.gather(*(self._play_one(e, sched, media) for e in targets))
            minutes = int(sched.get(CONF_STOP_AFTER) or 0)
            if minutes > 0:
                for eid, started in zip(targets, results):
                    if started:
                        self._schedule_stop(eid, minutes)
        elif action == ACTION_STOP:
            await asyncio.gather(*(self._stop_one(e) for e in targets))
        elif sched.get(CONF_VOLUME) is not None:
            await self.async_apply_volume(targets, float(sched[CONF_VOLUME]), int(sched.get(CONF_FADE, 0)))

    async def _play_one(self, eid: str, sched: dict, media) -> bool:
        state = self.hass.states.get(eid)
        if state is None or state.state in (STATE_UNAVAILABLE, STATE_UNKNOWN):
            return False
        if sched.get(CONF_SKIP_PLAYING, True) and state.state == "playing":
            _LOGGER.debug("Skipping %s: already playing", eid)
            return False
        try:
            # Volume is only changed when asked to; legacy schedules: any non-zero volume counts
            set_vol = sched.get(CONF_SET_VOLUME)
            if set_vol is None:
                set_vol = bool(sched.get(CONF_VOLUME))
            if set_vol and sched.get(CONF_VOLUME) is not None:
                await self.async_set_volume(eid, float(sched[CONF_VOLUME]) / 100)
            data: dict = {
                ATTR_ENTITY_ID: eid,
                "media_id": media,
                "enqueue": sched.get(CONF_ENQUEUE, "replace"),
            }
            media_type = sched.get(CONF_MEDIA_TYPE)
            if media_type and media_type != "auto":
                data["media_type"] = media_type
            if sched.get(CONF_RADIO_MODE):
                data["radio_mode"] = True
            await self.hass.services.async_call("music_assistant", "play_media", data, blocking=True)
            if sched.get(CONF_SHUFFLE) and media_type != "radio":
                await self.hass.services.async_call(
                    "media_player", "shuffle_set", {ATTR_ENTITY_ID: eid, "shuffle": True}, blocking=True
                )
            return True
        except Exception as err:  # noqa: BLE001
            _LOGGER.warning("Could not play %s on %s: %s", media, eid, err)
            return False

    async def _stop_one(self, eid: str) -> None:
        state = self.hass.states.get(eid)
        if state is None or state.state in (STATE_OFF, STATE_UNAVAILABLE, STATE_UNKNOWN):
            return
        try:
            await self.hass.services.async_call("media_player", "media_stop", {ATTR_ENTITY_ID: eid}, blocking=True)
        except Exception as err:  # noqa: BLE001
            _LOGGER.warning("Could not stop %s: %s", eid, err)

    def _schedule_stop(self, eid: str, minutes: int) -> None:
        if (old := self._stop_timers.pop(eid, None)) is not None:
            old()

        @callback
        def _cb(_now) -> None:
            self._stop_timers.pop(eid, None)
            self.hass.async_create_task(self._stop_one(eid))

        self._stop_timers[eid] = async_call_later(self.hass, minutes * 60, _cb)
