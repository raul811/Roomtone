"""Switches: night mode, one per schedule, one per quiet-hours cap. Also cleans up old entities."""
from __future__ import annotations

from homeassistant.components.switch import SwitchEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import (
    ACTION_ALARM, ACTION_PREFIX, ACTION_VOLUME, CONF_ACTION, CONF_CAPS, CONF_ENABLED,
    CONF_ENTITIES, CONF_ID, CONF_NAME, CONF_SCHEDULES, CONF_VOLUME, DOMAIN, TYPE_CAP,
    TYPE_NIGHT, TYPE_SCHEDULE,
)


def _device(entry: ConfigEntry) -> DeviceInfo:
    return DeviceInfo(
        identifiers={(DOMAIN, entry.entry_id)},
        name="Roomtone",
        manufacturer="Roomtone",
        model="Volume and music scheduler",
        entry_type=DeviceEntryType.SERVICE,
    )


def _schedule_prefix(sched: dict) -> str:
    """Volume schedules are named 'Volume <name>', music 'Media <name>', alarms 'Alarm <name>'."""
    return ACTION_PREFIX.get(sched.get(CONF_ACTION, ACTION_VOLUME), "Volume")


def valid_unique_ids(entry: ConfigEntry) -> set[str]:
    """Every unique id Roomtone creates, so deleted schedules can be cleaned up."""
    e = entry.entry_id
    valid = {f"{e}_night", f"{e}_history"}
    for c in entry.options.get(CONF_CAPS, []):
        valid.add(f"{e}_{c[CONF_ID]}")
    for s in entry.options.get(CONF_SCHEDULES, []):
        sid = s[CONF_ID]
        valid |= {f"{e}_{sid}", f"{e}_{sid}_run"}
        if s.get(CONF_ACTION) == ACTION_ALARM:
            valid |= {f"{e}_{sid}_snooze", f"{e}_{sid}_dismiss"}
    return valid


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback) -> None:
    manager = hass.data[DOMAIN][entry.entry_id]
    schedules = entry.options.get(CONF_SCHEDULES, [])
    caps = entry.options.get(CONF_CAPS, [])

    valid = valid_unique_ids(entry)
    registry = er.async_get(hass)
    for ent in er.async_entries_for_config_entry(registry, entry.entry_id):
        if ent.unique_id not in valid:
            registry.async_remove(ent.entity_id)

    entities: list[SwitchEntity] = [NightSwitch(entry, manager)]
    entities += [ItemSwitch(entry, manager, s, TYPE_SCHEDULE, CONF_SCHEDULES, _schedule_prefix(s)) for s in schedules]
    entities += [ItemSwitch(entry, manager, c, TYPE_CAP, CONF_CAPS, "Roomtone quiet hours") for c in caps]
    async_add_entities(entities)


class NightSwitch(SwitchEntity):
    _attr_icon = "mdi:weather-night"
    _attr_should_poll = False

    def __init__(self, entry: ConfigEntry, manager) -> None:
        self._manager = manager
        self._entry = entry
        self._attr_unique_id = f"{entry.entry_id}_night"
        self._attr_name = "Roomtone night mode"
        self._attr_device_info = _device(entry)

    @property
    def is_on(self) -> bool:
        return self._manager.night_on

    @property
    def extra_state_attributes(self) -> dict:
        cfg = self._manager.night_cfg
        return {"roomtone_type": TYPE_NIGHT, CONF_VOLUME: cfg[CONF_VOLUME], CONF_ENTITIES: cfg[CONF_ENTITIES]}

    async def async_added_to_hass(self) -> None:
        self.async_on_remove(
            async_dispatcher_connect(self.hass, self._manager.night_signal, self.async_write_ha_state)
        )

    async def async_turn_on(self, **kwargs) -> None:
        await self._manager.async_set_night(True)

    async def async_turn_off(self, **kwargs) -> None:
        await self._manager.async_set_night(False)


class ItemSwitch(SwitchEntity):
    """Enable/disable a schedule or a quiet-hours cap."""

    _attr_should_poll = False

    def __init__(self, entry: ConfigEntry, manager, item: dict, kind: str, key: str, prefix: str) -> None:
        self._entry = entry
        self._manager = manager
        self._item = item
        self._kind = kind
        self._item_id = item[CONF_ID]
        self._key = key
        self._attr_unique_id = f"{entry.entry_id}_{item[CONF_ID]}"
        self._attr_name = f"{prefix} {item[CONF_NAME]}"
        icon = "mdi:volume-high"
        if kind == TYPE_CAP:
            icon = "mdi:volume-off"
        elif item.get(CONF_ACTION) == ACTION_ALARM:
            icon = "mdi:alarm"
        self._attr_icon = icon
        self._attr_device_info = _device(entry)
        self._attr_is_on = item.get(CONF_ENABLED, True)
        self._static = {
            "roomtone_type": kind,
            "schedule_id": item[CONF_ID],
            **{k: v for k, v in item.items() if k not in (CONF_ID, CONF_ENABLED)},
        }

    @property
    def extra_state_attributes(self) -> dict:
        attrs = dict(self._static)
        if self._kind == TYPE_SCHEDULE:
            nxt = self._manager.next_run(self._item)
            attrs["next_run"] = nxt.isoformat(timespec="seconds") if nxt else None
            attrs["last_run"] = self._manager.last_run.get(self._item_id)
            attrs["last_result"] = self._manager.last_result(self._item_id)
            if state := self._manager.alarm_state(self._item_id):
                attrs["alarm_state"] = state
                attrs["snooze_until"] = self._manager.snooze_until(self._item_id)
        return attrs

    async def async_added_to_hass(self) -> None:
        if self._kind == TYPE_SCHEDULE:
            self.async_on_remove(
                async_dispatcher_connect(self.hass, self._manager.update_signal, self.async_write_ha_state)
            )

    async def _set(self, enabled: bool) -> None:
        items = [
            {**i, CONF_ENABLED: enabled} if i[CONF_ID] == self._item_id else i
            for i in self._entry.options.get(self._key, [])
        ]
        # Triggers a reload through the update listener
        self.hass.config_entries.async_update_entry(self._entry, options={**self._entry.options, self._key: items})

    async def async_turn_on(self, **kwargs) -> None:
        await self._set(True)

    async def async_turn_off(self, **kwargs) -> None:
        await self._set(False)
