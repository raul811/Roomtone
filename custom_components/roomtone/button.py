"""Buttons: a run button per schedule (disabled by default), and snooze/dismiss for alarms."""
from __future__ import annotations

from homeassistant.components.button import ButtonEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import (
    ACTION_ALARM, ACTION_PLAY, ACTION_PREFIX, ACTION_STOP, ACTION_VOLUME, CONF_ACTION, CONF_ID,
    CONF_NAME, CONF_SCHEDULES, DOMAIN,
)
from .switch import _device

ICONS = {
    ACTION_VOLUME: "mdi:volume-high",
    ACTION_PLAY: "mdi:play-circle",
    ACTION_ALARM: "mdi:alarm",
    ACTION_STOP: "mdi:stop-circle",
}


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback) -> None:
    manager = hass.data[DOMAIN][entry.entry_id]
    entities: list[ButtonEntity] = []
    for sched in entry.options.get(CONF_SCHEDULES, []):
        entities.append(ScheduleButton(manager, entry, sched))
        if sched.get(CONF_ACTION) == ACTION_ALARM:
            entities.append(AlarmButton(manager, entry, sched, "snooze"))
            entities.append(AlarmButton(manager, entry, sched, "dismiss"))
    async_add_entities(entities)


class ScheduleButton(ButtonEntity):
    """Runs a schedule's action right now (ignores its time and days)."""

    _attr_should_poll = False
    _attr_entity_registry_enabled_default = False  # enable the ones you want in the entity settings

    def __init__(self, manager, entry: ConfigEntry, sched: dict) -> None:
        action = sched.get(CONF_ACTION, ACTION_VOLUME)
        self._manager = manager
        self._sched = sched
        self._attr_unique_id = f"{entry.entry_id}_{sched[CONF_ID]}_run"
        self._attr_name = f"{ACTION_PREFIX.get(action, 'Volume')} {sched[CONF_NAME]} run"
        self._attr_icon = ICONS.get(action, "mdi:play")
        self._attr_device_info = _device(entry)

    async def async_press(self) -> None:
        await self._manager.async_run_schedule(self._sched, "manual")


class AlarmButton(ButtonEntity):
    """Snooze or dismiss a ringing alarm. Enabled by default."""

    _attr_should_poll = False

    def __init__(self, manager, entry: ConfigEntry, sched: dict, kind: str) -> None:
        self._manager = manager
        self._sid = sched[CONF_ID]
        self._kind = kind
        self._attr_unique_id = f"{entry.entry_id}_{sched[CONF_ID]}_{kind}"
        self._attr_name = f"Alarm {sched[CONF_NAME]} {kind}"
        self._attr_icon = "mdi:alarm-snooze" if kind == "snooze" else "mdi:alarm-off"
        self._attr_device_info = _device(entry)

    async def async_press(self) -> None:
        if self._kind == "snooze":
            await self._manager.async_snooze(self._sid)
        else:
            await self._manager.async_dismiss(self._sid)
