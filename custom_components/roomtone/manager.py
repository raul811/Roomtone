"""Core logic for Roomtone: schedules, history, alarms, fade-in, volume caps, night mode."""
from __future__ import annotations

import asyncio
import logging
import random
from datetime import datetime, time as dtime, timedelta

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import ATTR_ENTITY_ID, STATE_OFF, STATE_UNAVAILABLE, STATE_UNKNOWN
from homeassistant.core import Event, HomeAssistant, callback
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.helpers.event import (
    async_call_later, async_track_state_change_event, async_track_time_change,
)
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .const import (
    ACTION_ALARM, ACTION_PLAY, ACTION_STOP, ACTION_VOLUME, CONF_ACTION, CONF_CAPS, CONF_DAYS,
    CONF_ENABLED, CONF_ENQUEUE, CONF_END, CONF_ENTITIES, CONF_FADE, CONF_FADE_IN, CONF_FADE_START,
    CONF_ID, CONF_MAX_VOLUME, CONF_MEDIA_ID, CONF_MEDIA_IDS, CONF_MEDIA_TYPE, CONF_NAME,
    CONF_NIGHT, CONF_RADIO_MODE, CONF_RANDOM, CONF_RESTORE, CONF_SCHEDULES, CONF_SET_VOLUME,
    CONF_SHUFFLE, CONF_SKIP_PLAYING, CONF_SNOOZE, CONF_START, CONF_STOP_AFTER, CONF_TIME,
    CONF_VOLUME, DAYS, DOMAIN, NIGHT_DEFAULTS,
)

_LOGGER = logging.getLogger(__name__)
_EPS = 0.004
HISTORY_LIMIT = 30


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
        self.last_run: dict[str, str] = {}
        self.history: list[dict] = []
        self._prev: dict[str, float] = {}
        self._store = Store(hass, 1, f"{DOMAIN}_{entry.entry_id}")
        self._stop_timers: dict[str, callable] = {}
        self._unsubs: list[callable] = []
        # alarm clock state, per schedule id
        self._alarm_state: dict[str, str] = {}
        self._alarm_targets: dict[str, list[str]] = {}
        self._alarm_timers: dict[str, callable] = {}
        self._snooze_timers: dict[str, callable] = {}
        self._snooze_until: dict[str, str] = {}
        self._ramps: dict[str, asyncio.Task] = {}

    # ---------- signals and config helpers ----------
    @property
    def night_signal(self) -> str:
        return f"{DOMAIN}_night_{self.entry.entry_id}"

    @property
    def update_signal(self) -> str:
        return f"{DOMAIN}_update_{self.entry.entry_id}"

    @property
    def night_cfg(self) -> dict:
        return {**NIGHT_DEFAULTS, **self.entry.options.get(CONF_NIGHT, {})}

    def schedule_by_id(self, sid: str) -> dict | None:
        return next((s for s in self.entry.options.get(CONF_SCHEDULES, []) if s[CONF_ID] == sid), None)

    def schedule_by_name(self, name: str) -> dict | None:
        wanted = name.lower()
        return next((s for s in self.entry.options.get(CONF_SCHEDULES, []) if s[CONF_NAME].lower() == wanted), None)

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
        self.last_run = dict(data.get("last_run", {}))
        self.history = list(data.get("history", []))[:HISTORY_LIMIT]
        self._setup_schedules()
        self._setup_enforcement()

    @callback
    def async_stop(self) -> None:
        for unsub in self._unsubs:
            unsub()
        self._unsubs.clear()
        for group in (self._stop_timers, self._alarm_timers, self._snooze_timers):
            for cancel in group.values():
                cancel()
            group.clear()
        for task in self._ramps.values():
            task.cancel()
        self._ramps.clear()

    async def _save(self) -> None:
        await self._store.async_save(
            {"night_on": self.night_on, "prev": self._prev, "last_run": self.last_run, "history": self.history}
        )

    def _setup_schedules(self) -> None:
        for sched in self.entry.options.get(CONF_SCHEDULES, []):
            if not sched.get(CONF_ENABLED, True):
                continue
            h, m, s = (int(x) for x in sched[CONF_TIME].split(":"))
            days = sched.get(CONF_DAYS) or DAYS

            def _make(sched=sched, days=days):
                async def _fire(now):
                    if DAYS[dt_util.as_local(now).weekday()] in days:
                        await self.async_run_schedule(sched, "schedule")
                return _fire

            self._unsubs.append(async_track_time_change(self.hass, _make(), hour=h, minute=m, second=s))

    # ---------- history: next / last run ----------
    def next_run(self, sched: dict) -> datetime | None:
        """Next time this schedule will fire (None if disabled)."""
        if not sched.get(CONF_ENABLED, True):
            return None
        at = parse_time(sched[CONF_TIME])
        days = sched.get(CONF_DAYS) or DAYS
        now = dt_util.now()
        for i in range(8):
            day = (now + timedelta(days=i)).date()
            if DAYS[day.weekday()] not in days:
                continue
            candidate = datetime.combine(day, at).replace(tzinfo=now.tzinfo)
            if candidate > now:
                return candidate
        return None

    async def _record(self, sched: dict, source: str, detail: str, update_last: bool = True) -> None:
        now = dt_util.now().isoformat(timespec="seconds")
        if update_last:
            self.last_run[sched[CONF_ID]] = now
        self.history.insert(
            0,
            {
                "id": sched[CONF_ID],
                "name": sched[CONF_NAME],
                "action": sched.get(CONF_ACTION, ACTION_VOLUME),
                "time": now,
                "source": source,
                "result": detail,
            },
        )
        del self.history[HISTORY_LIMIT:]
        await self._save()
        self.notify()

    def last_result(self, sid: str) -> str | None:
        """Result text of the most recent run of a schedule."""
        return next((h["result"] for h in self.history if h.get("id") == sid and h.get("source") != "alarm"), None)

    @callback
    def notify(self) -> None:
        async_dispatcher_send(self.hass, self.update_signal)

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

    async def _volume_one(self, eid: str, target: float, fade: int) -> bool:
        state = self.hass.states.get(eid)
        if state is None or state.state in (STATE_OFF, STATE_UNAVAILABLE, STATE_UNKNOWN):
            return False
        start = state.attributes.get("volume_level")
        try:
            if fade > 0 and start is not None:
                for i in range(1, fade + 1):
                    await self.async_set_volume(eid, start + (target - start) * i / fade)
                    await asyncio.sleep(1)
            else:
                await self.async_set_volume(eid, target)
            return True
        except Exception as err:  # noqa: BLE001
            _LOGGER.warning("Could not set volume on %s: %s", eid, err)
            return False

    async def async_apply_volume(self, entity_ids: list[str], volume_pct: float, fade: int = 0) -> None:
        await asyncio.gather(*(self._volume_one(e, volume_pct / 100, fade) for e in self.expand(entity_ids)))

    # ---------- fade-in ramps ----------
    def _cancel_ramp(self, eid: str) -> None:
        if (task := self._ramps.pop(eid, None)) is not None:
            task.cancel()

    def _start_ramp(self, eid: str, start: float, target: float, seconds: int) -> None:
        """Raise the volume gradually from `start` to `target` in the background."""
        self._cancel_ramp(eid)
        steps = max(1, int(seconds / 2))
        pause = seconds / steps

        async def _run() -> None:
            try:
                for i in range(1, steps + 1):
                    await asyncio.sleep(pause)
                    await self.async_set_volume(eid, start + (target - start) * i / steps)
            except asyncio.CancelledError:
                raise
            except Exception as err:  # noqa: BLE001
                _LOGGER.warning("Fade-in on %s stopped: %s", eid, err)

        task = self.hass.async_create_background_task(_run(), f"roomtone fade-in {eid}")
        self._ramps[eid] = task
        task.add_done_callback(lambda t, e=eid: self._ramps.pop(e, None) if self._ramps.get(e) is t else None)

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

    # ---------- running schedules ----------
    async def async_run_schedule(self, sched: dict, source: str = "manual") -> None:
        action = sched.get(CONF_ACTION, ACTION_VOLUME)
        targets = self.expand(sched[CONF_ENTITIES])
        if action == ACTION_PLAY:
            detail = await self._run_play(sched, targets)
        elif action == ACTION_ALARM:
            detail = await self._ring_alarm(sched, targets)
        elif action == ACTION_STOP:
            done = await asyncio.gather(*(self._stop_one(e) for e in targets))
            detail = f"stopped {sum(done)} of {len(targets)} players"
        elif sched.get(CONF_VOLUME) is not None:
            done = await asyncio.gather(
                *(self._volume_one(e, float(sched[CONF_VOLUME]) / 100, int(sched.get(CONF_FADE, 0))) for e in targets)
            )
            detail = f"volume {int(sched[CONF_VOLUME])}% on {sum(done)} of {len(targets)} players"
        else:
            detail = "nothing to do"
        await self._record(sched, source, detail)

    def _pick_media(self, sched: dict):
        ids = media_ids_of(sched)
        if not ids:
            return None
        # Picked once per run so every room gets the same choice
        return random.choice(ids) if sched.get(CONF_RANDOM) else (ids if len(ids) > 1 else ids[0])

    async def _run_play(self, sched: dict, targets: list[str]) -> str:
        media = self._pick_media(sched)
        if media is None:
            return "nothing to play"
        results = await asyncio.gather(*(self._play_one(e, sched, media, False) for e in targets))
        started = [e for e, ok in zip(targets, results) if ok]
        minutes = int(sched.get(CONF_STOP_AFTER) or 0)
        if minutes > 0:
            for eid in started:
                self._schedule_stop(eid, minutes)
        return f"started on {len(started)} of {len(targets)} players"

    async def _play_one(self, eid: str, sched: dict, media, alarm: bool) -> bool:
        """Start the media on one player. Volume is only changed when asked to (always for alarms)."""
        state = self.hass.states.get(eid)
        if state is None or state.state in (STATE_UNAVAILABLE, STATE_UNKNOWN):
            return False
        if not alarm and sched.get(CONF_SKIP_PLAYING, True) and state.state == "playing":
            _LOGGER.debug("Skipping %s: already playing", eid)
            return False
        try:
            volume = sched.get(CONF_VOLUME)
            set_vol = True if alarm else sched.get(CONF_SET_VOLUME)
            if set_vol is None:
                set_vol = bool(volume)  # legacy schedules: any non-zero volume counts
            target = None
            if set_vol and volume is not None:
                target = float(volume) / 100
            elif state.attributes.get("volume_level") is not None:
                target = float(state.attributes["volume_level"])  # fade back up to the current volume

            fade_in = int(sched.get(CONF_FADE_IN) or 0)
            ramp = fade_in > 0 and target is not None
            self._cancel_ramp(eid)
            if ramp:
                start = min(float(sched.get(CONF_FADE_START, 5)) / 100, target)
                await self.async_set_volume(eid, start)
            elif set_vol and target is not None:
                await self.async_set_volume(eid, target)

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
            if ramp:
                self._start_ramp(eid, start, target, fade_in)
            return True
        except Exception as err:  # noqa: BLE001
            _LOGGER.warning("Could not play %s on %s: %s", media, eid, err)
            return False

    async def _stop_one(self, eid: str) -> bool:
        self._cancel_ramp(eid)
        state = self.hass.states.get(eid)
        if state is None or state.state in (STATE_OFF, STATE_UNAVAILABLE, STATE_UNKNOWN):
            return False
        try:
            await self.hass.services.async_call("media_player", "media_stop", {ATTR_ENTITY_ID: eid}, blocking=True)
            return True
        except Exception as err:  # noqa: BLE001
            _LOGGER.warning("Could not stop %s: %s", eid, err)
            return False

    def _schedule_stop(self, eid: str, minutes: int) -> None:
        if (old := self._stop_timers.pop(eid, None)) is not None:
            old()

        @callback
        def _cb(_now) -> None:
            self._stop_timers.pop(eid, None)
            self.hass.async_create_task(self._stop_one(eid))

        self._stop_timers[eid] = async_call_later(self.hass, minutes * 60, _cb)

    # ---------- alarm clock ----------
    def alarm_state(self, sid: str) -> str | None:
        return self._alarm_state.get(sid)

    def snooze_until(self, sid: str) -> str | None:
        return self._snooze_until.get(sid) if self._alarm_state.get(sid) == "snoozed" else None

    def _clear_alarm_timers(self, sid: str) -> None:
        for group in (self._alarm_timers, self._snooze_timers):
            if (cancel := group.pop(sid, None)) is not None:
                cancel()
        self._snooze_until.pop(sid, None)

    async def _ring_alarm(self, sched: dict, targets: list[str]) -> str:
        sid = sched[CONF_ID]
        self._clear_alarm_timers(sid)
        media = self._pick_media(sched)
        if media is None:
            return "nothing to play"
        results = await asyncio.gather(*(self._play_one(e, sched, media, True) for e in targets))
        started = [e for e, ok in zip(targets, results) if ok]
        self._alarm_targets[sid] = started
        self._alarm_state[sid] = "ringing" if started else ""
        minutes = int(sched.get(CONF_STOP_AFTER) or 0)
        if started and minutes > 0:
            @callback
            def _timeout(_now, sid=sid) -> None:
                self._alarm_timers.pop(sid, None)
                self.hass.async_create_task(self._end_alarm(sid, "timed out"))

            self._alarm_timers[sid] = async_call_later(self.hass, minutes * 60, _timeout)
        self.notify()
        return f"alarm ringing on {len(started)} of {len(targets)} players"

    async def _stop_alarm_players(self, sid: str) -> None:
        await asyncio.gather(*(self._stop_one(e) for e in self._alarm_targets.get(sid, [])))

    async def _end_alarm(self, sid: str, why: str) -> None:
        self._clear_alarm_timers(sid)
        await self._stop_alarm_players(sid)
        self._alarm_state.pop(sid, None)
        if sched := self.schedule_by_id(sid):
            await self._record(sched, "alarm", f"alarm {why}", update_last=False)
        else:
            self.notify()

    async def async_snooze(self, sid: str) -> None:
        sched = self.schedule_by_id(sid)
        if sched is None or self._alarm_state.get(sid) != "ringing":
            return
        self._clear_alarm_timers(sid)
        await self._stop_alarm_players(sid)
        minutes = int(sched.get(CONF_SNOOZE) or 9)
        self._alarm_state[sid] = "snoozed"
        self._snooze_until[sid] = (dt_util.now() + timedelta(minutes=minutes)).isoformat(timespec="seconds")

        @callback
        def _again(_now, sid=sid) -> None:
            self._snooze_timers.pop(sid, None)
            self.hass.async_create_task(self._ring_again(sid))

        self._snooze_timers[sid] = async_call_later(self.hass, minutes * 60, _again)
        await self._record(sched, "alarm", f"snoozed for {minutes} min", update_last=False)

    async def _ring_again(self, sid: str) -> None:
        sched = self.schedule_by_id(sid)
        if sched is None:
            return
        detail = await self._ring_alarm(sched, self.expand(sched[CONF_ENTITIES]))
        await self._record(sched, "alarm", f"after snooze: {detail}", update_last=False)

    async def async_dismiss(self, sid: str) -> None:
        if self._alarm_state.get(sid):
            await self._end_alarm(sid, "dismissed")
