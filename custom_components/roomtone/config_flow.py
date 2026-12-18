"""Config + options flow for Roomtone."""
from __future__ import annotations

import uuid
from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigEntry, ConfigFlow, OptionsFlow
from homeassistant.helpers import selector

from .const import (
    ACTION_ALARM, ACTION_PLAY, ACTION_STOP, ACTION_VOLUME, ACTIONS, CONF_ACTION, CONF_CAPS, CONF_DAYS, CONF_DAYS_PRESET, CONF_ENABLED,
    CONF_ENQUEUE, CONF_END, CONF_ENTITIES, CONF_FADE, CONF_FADE_IN, CONF_FADE_START, CONF_ID, CONF_MAX_VOLUME, CONF_MEDIA_ID,
    CONF_MEDIA_IDS, CONF_MEDIA_TYPE, CONF_NAME, CONF_NIGHT, CONF_RADIO_MODE, CONF_RANDOM,
    CONF_RESTORE, CONF_SCHEDULES, CONF_SET_VOLUME, CONF_SHUFFLE, CONF_SKIP_PLAYING, CONF_SNOOZE,
    CONF_START, CONF_STOP_AFTER,
    CONF_TIME, CONF_VOLUME, DAY_PRESETS, DAYS, DAYS_PRESET_OPTIONS, DOMAIN, ENQUEUE_MODES,
    MEDIA_TYPES, NIGHT_DEFAULTS,
)
from .manager import media_ids_of


class RoomtoneConfigFlow(ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input: dict[str, Any] | None = None):
        await self.async_set_unique_id(DOMAIN)
        self._abort_if_unique_id_configured()
        if user_input is not None:
            return self.async_create_entry(
                title="Roomtone", data={}, options={CONF_SCHEDULES: [], CONF_CAPS: []}
            )
        return self.async_show_form(step_id="user")

    @staticmethod
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        return RoomtoneOptionsFlow()


# ---------- selectors / schemas ----------
def _dropdown(options: list[str], key: str) -> selector.SelectSelector:
    return selector.SelectSelector(
        selector.SelectSelectorConfig(options=options, translation_key=key, mode=selector.SelectSelectorMode.DROPDOWN)
    )


def _players(multiple: bool = True) -> selector.EntitySelector:
    return selector.EntitySelector(selector.EntitySelectorConfig(domain="media_player", multiple=multiple))


def _percent() -> selector.NumberSelector:
    return selector.NumberSelector(
        selector.NumberSelectorConfig(min=0, max=100, step=1, unit_of_measurement="%",
                                      mode=selector.NumberSelectorMode.SLIDER)
    )


def _preset_of(days: list[str]) -> str:
    for name, preset in DAY_PRESETS.items():
        if set(days) == set(preset):
            return name
    return "custom"


def _days_schema(days: list[str]) -> vol.Schema:
    return vol.Schema(
        {
            vol.Required(CONF_DAYS, default=days): selector.SelectSelector(
                selector.SelectSelectorConfig(options=DAYS, multiple=True, translation_key="days",
                                              mode=selector.SelectSelectorMode.LIST)
            )
        }
    )


def _schedule_schema(d: dict | None = None) -> vol.Schema:
    d = d or {}
    return vol.Schema(
        {
            vol.Required(CONF_NAME, default=d.get(CONF_NAME, "")): selector.TextSelector(),
            vol.Required(CONF_ENTITIES, default=d.get(CONF_ENTITIES, [])): _players(),
            vol.Required(CONF_TIME, default=d.get(CONF_TIME, "08:00:00")): selector.TimeSelector(),
            vol.Required(
                CONF_DAYS_PRESET, default=d.get(CONF_DAYS_PRESET) or _preset_of(d.get(CONF_DAYS, DAYS))
            ): _dropdown(DAYS_PRESET_OPTIONS, "days_preset"),
            vol.Required(CONF_ACTION, default=d.get(CONF_ACTION, ACTION_VOLUME)): _dropdown(ACTIONS, "action"),
            vol.Required(CONF_VOLUME, default=d.get(CONF_VOLUME, 30)): _percent(),
            vol.Required(CONF_FADE, default=d.get(CONF_FADE, 0)): selector.NumberSelector(
                selector.NumberSelectorConfig(min=0, max=600, step=1, unit_of_measurement="s",
                                              mode=selector.NumberSelectorMode.BOX)
            ),
        }
    )


def _media_schema(d: dict | None = None) -> vol.Schema:
    d = d or {}
    alarm = d.get(CONF_ACTION) == ACTION_ALARM
    return vol.Schema(
        {
            vol.Required(CONF_SET_VOLUME, default=d.get(CONF_SET_VOLUME, False)): selector.BooleanSelector(),
            vol.Required(CONF_FADE_IN, default=d.get(CONF_FADE_IN, 120 if alarm else 0)): selector.NumberSelector(
                selector.NumberSelectorConfig(min=0, max=3600, step=1, unit_of_measurement="s",
                                              mode=selector.NumberSelectorMode.BOX)
            ),
            vol.Required(CONF_FADE_START, default=d.get(CONF_FADE_START, 5)): _percent(),
            vol.Required(CONF_MEDIA_IDS, default=media_ids_of(d)): selector.TextSelector(
                selector.TextSelectorConfig(multiple=True)
            ),
            vol.Required(CONF_RANDOM, default=d.get(CONF_RANDOM, False)): selector.BooleanSelector(),
            vol.Required(CONF_MEDIA_TYPE, default=d.get(CONF_MEDIA_TYPE, "auto")): _dropdown(MEDIA_TYPES, "media_type"),
            vol.Required(CONF_ENQUEUE, default=d.get(CONF_ENQUEUE, "replace")): _dropdown(ENQUEUE_MODES, "enqueue"),
            vol.Required(CONF_RADIO_MODE, default=d.get(CONF_RADIO_MODE, False)): selector.BooleanSelector(),
            vol.Required(CONF_SHUFFLE, default=d.get(CONF_SHUFFLE, False)): selector.BooleanSelector(),
            vol.Required(CONF_SKIP_PLAYING, default=d.get(CONF_SKIP_PLAYING, True)): selector.BooleanSelector(),
            vol.Required(CONF_STOP_AFTER, default=d.get(CONF_STOP_AFTER, 30 if alarm else 0)): selector.NumberSelector(
                selector.NumberSelectorConfig(min=0, max=720, step=1, unit_of_measurement="min",
                                              mode=selector.NumberSelectorMode.BOX)
            ),
        }
    )


def _alarm_schema(d: dict | None = None) -> vol.Schema:
    d = d or {}
    return vol.Schema(
        {
            vol.Required(CONF_SNOOZE, default=d.get(CONF_SNOOZE, 9)): selector.NumberSelector(
                selector.NumberSelectorConfig(min=1, max=120, step=1, unit_of_measurement="min",
                                              mode=selector.NumberSelectorMode.BOX)
            ),
        }
    )


def _cap_schema(d: dict | None = None) -> vol.Schema:
    d = d or {}
    return vol.Schema(
        {
            vol.Required(CONF_NAME, default=d.get(CONF_NAME, "")): selector.TextSelector(),
            vol.Optional(CONF_ENTITIES, default=d.get(CONF_ENTITIES, [])): _players(),
            vol.Required(CONF_START, default=d.get(CONF_START, "22:00:00")): selector.TimeSelector(),
            vol.Required(CONF_END, default=d.get(CONF_END, "07:00:00")): selector.TimeSelector(),
            vol.Required(CONF_MAX_VOLUME, default=d.get(CONF_MAX_VOLUME, 30)): _percent(),
        }
    )


def _night_schema(d: dict) -> vol.Schema:
    return vol.Schema(
        {
            vol.Required(CONF_VOLUME, default=d[CONF_VOLUME]): _percent(),
            vol.Optional(CONF_ENTITIES, default=d[CONF_ENTITIES]): _players(),
            vol.Required(CONF_RESTORE, default=d[CONF_RESTORE]): selector.BooleanSelector(),
        }
    )


# ---------- options flow ----------
class RoomtoneOptionsFlow(OptionsFlow):
    def __init__(self) -> None:
        self._edit_id: str | None = None
        self._pending: dict = {}
        self._orig: dict = {}

    def _items(self, key: str) -> list[dict]:
        return list(self.config_entry.options.get(key, []))

    def _save(self, key: str, items: list[dict]):
        return self.async_create_entry(data={**self.config_entry.options, key: items})

    def _commit(self, key: str):
        items = self._items(key)
        if self._edit_id:
            items = [self._pending if i[CONF_ID] == self._edit_id else i for i in items]
        else:
            items = items + [self._pending]
        return self._save(key, items)

    async def _pick(self, step_id: str, key: str, label):
        items = self._items(key)
        if not items:
            return self.async_abort(reason="nothing_yet")
        schema = vol.Schema(
            {vol.Required(CONF_ID): selector.SelectSelector(selector.SelectSelectorConfig(
                options=[{"value": i[CONF_ID], "label": label(i)} for i in items]))}
        )
        return self.async_show_form(step_id=step_id, data_schema=schema)

    # menus
    async def async_step_init(self, user_input=None):
        self._edit_id, self._pending, self._orig = None, {}, {}
        return self.async_show_menu(step_id="init", menu_options=["schedules", "quiet_hours", "night_mode"])

    async def async_step_schedules(self, user_input=None):
        self._edit_id, self._pending, self._orig = None, {}, {}
        return self.async_show_menu(step_id="schedules", menu_options=["add", "edit", "delete"])

    async def async_step_quiet_hours(self, user_input=None):
        self._edit_id, self._pending, self._orig = None, {}, {}
        return self.async_show_menu(step_id="quiet_hours", menu_options=["add_cap", "edit_cap", "delete_cap"])

    # schedules
    @staticmethod
    def _clean(user_input: dict) -> dict:
        out = {**user_input, CONF_FADE: int(user_input[CONF_FADE])}
        if user_input.get(CONF_VOLUME) is not None:
            out[CONF_VOLUME] = float(user_input[CONF_VOLUME])
        else:
            out.pop(CONF_VOLUME, None)
        return out

    async def _schedule_form(self, step_id: str, user_input, defaults: dict | None, base: dict):
        errors: dict[str, str] = {}
        if user_input is not None:
            clean = self._clean(user_input)
            preset = clean.pop(CONF_DAYS_PRESET)
            if clean[CONF_ACTION] == ACTION_VOLUME and CONF_VOLUME not in clean:
                errors[CONF_VOLUME] = "volume_required"
            else:
                self._pending = {**base, **clean}
                if clean[CONF_ACTION] == ACTION_STOP:
                    self._pending.pop(CONF_VOLUME, None)
                if preset == "custom":
                    self._pending.setdefault(CONF_DAYS, list(DAYS))
                    return await self.async_step_days()
                self._pending[CONF_DAYS] = list(DAY_PRESETS[preset])
                return await self._after_days()
        return self.async_show_form(step_id=step_id, data_schema=_schedule_schema(defaults or user_input), errors=errors)

    async def async_step_days(self, user_input=None):
        errors: dict[str, str] = {}
        if user_input is not None:
            if not user_input[CONF_DAYS]:
                errors[CONF_DAYS] = "days_required"
            else:
                self._pending[CONF_DAYS] = sorted(user_input[CONF_DAYS], key=DAYS.index)
                return await self._after_days()
        return self.async_show_form(
            step_id="days", data_schema=_days_schema(self._pending.get(CONF_DAYS, list(DAYS))), errors=errors
        )

    async def _after_days(self):
        if self._pending.get(CONF_ACTION) in (ACTION_PLAY, ACTION_ALARM):
            return await self.async_step_media()
        return self._commit(CONF_SCHEDULES)

    async def async_step_add(self, user_input=None):
        return await self._schedule_form("add", user_input, None, {CONF_ID: uuid.uuid4().hex[:8], CONF_ENABLED: True})

    async def async_step_media(self, user_input=None):
        errors: dict[str, str] = {}
        is_alarm = self._pending.get(CONF_ACTION) == ACTION_ALARM
        if user_input is not None:
            ids = [i.strip() for i in user_input[CONF_MEDIA_IDS] if i.strip()]
            if not ids:
                errors[CONF_MEDIA_IDS] = "media_required"
            else:
                self._pending = {k: v for k, v in self._pending.items() if k != CONF_MEDIA_ID}
                self._pending.update(
                    {
                        **user_input,
                        CONF_MEDIA_IDS: ids,
                        CONF_STOP_AFTER: int(user_input[CONF_STOP_AFTER]),
                        CONF_FADE_IN: int(user_input[CONF_FADE_IN]),
                        CONF_FADE_START: float(user_input[CONF_FADE_START]),
                    }
                )
                if not user_input[CONF_SET_VOLUME] and not is_alarm:
                    self._pending.pop(CONF_VOLUME, None)  # keep the player's current volume
                if is_alarm:
                    return await self.async_step_alarm()
                return self._commit(CONF_SCHEDULES)
        orig = self._orig
        default_set = orig.get(CONF_SET_VOLUME, bool(orig.get(CONF_VOLUME))) if orig else False
        d = {**self._pending, CONF_SET_VOLUME: default_set, **(user_input or {})}
        return self.async_show_form(step_id="media", data_schema=_media_schema(d), errors=errors)

    async def async_step_alarm(self, user_input=None):
        if user_input is not None:
            self._pending[CONF_SNOOZE] = int(user_input[CONF_SNOOZE])
            return self._commit(CONF_SCHEDULES)
        return self.async_show_form(step_id="alarm", data_schema=_alarm_schema(self._pending))

    async def async_step_edit(self, user_input=None):
        if user_input is None:
            return await self._pick("edit", CONF_SCHEDULES, lambda s: f"{s[CONF_NAME]} ({s[CONF_TIME][:5]})")
        self._edit_id = user_input[CONF_ID]
        return await self.async_step_edit_form()

    async def async_step_edit_form(self, user_input=None):
        current = next(s for s in self._items(CONF_SCHEDULES) if s[CONF_ID] == self._edit_id)
        base = {k: v for k, v in current.items() if k != CONF_VOLUME}
        self._pending = current
        self._orig = current
        return await self._schedule_form("edit_form", user_input, current if user_input is None else None, base)

    async def async_step_delete(self, user_input=None):
        if user_input is None:
            return await self._pick("delete", CONF_SCHEDULES, lambda s: f"{s[CONF_NAME]} ({s[CONF_TIME][:5]})")
        return self._save(CONF_SCHEDULES, [s for s in self._items(CONF_SCHEDULES) if s[CONF_ID] != user_input[CONF_ID]])

    # quiet hours (volume caps)
    async def _cap_form(self, step_id: str, user_input, defaults: dict | None, base: dict):
        if user_input is not None:
            self._pending = {**base, **user_input, CONF_MAX_VOLUME: float(user_input[CONF_MAX_VOLUME])}
            return self._commit(CONF_CAPS)
        return self.async_show_form(step_id=step_id, data_schema=_cap_schema(defaults))

    async def async_step_add_cap(self, user_input=None):
        return await self._cap_form("add_cap", user_input, None, {CONF_ID: uuid.uuid4().hex[:8], CONF_ENABLED: True})

    async def async_step_edit_cap(self, user_input=None):
        label = lambda c: f"{c[CONF_NAME]} ({c[CONF_START][:5]}-{c[CONF_END][:5]}, max {int(c[CONF_MAX_VOLUME])}%)"
        if user_input is None:
            return await self._pick("edit_cap", CONF_CAPS, label)
        self._edit_id = user_input[CONF_ID]
        return await self.async_step_edit_cap_form()

    async def async_step_edit_cap_form(self, user_input=None):
        current = next(c for c in self._items(CONF_CAPS) if c[CONF_ID] == self._edit_id)
        return await self._cap_form("edit_cap_form", user_input, current, {CONF_ID: current[CONF_ID], CONF_ENABLED: current.get(CONF_ENABLED, True)})

    async def async_step_delete_cap(self, user_input=None):
        if user_input is None:
            return await self._pick("delete_cap", CONF_CAPS, lambda c: f"{c[CONF_NAME]} ({c[CONF_START][:5]}-{c[CONF_END][:5]})")
        return self._save(CONF_CAPS, [c for c in self._items(CONF_CAPS) if c[CONF_ID] != user_input[CONF_ID]])

    # night mode
    async def async_step_night_mode(self, user_input=None):
        current = {**NIGHT_DEFAULTS, **self.config_entry.options.get(CONF_NIGHT, {})}
        if user_input is not None:
            return self.async_create_entry(
                data={**self.config_entry.options, CONF_NIGHT: {**user_input, CONF_VOLUME: float(user_input[CONF_VOLUME])}}
            )
        return self.async_show_form(step_id="night_mode", data_schema=_night_schema(current))
