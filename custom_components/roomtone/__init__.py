"""Roomtone: schedule volume and music for every room."""
from __future__ import annotations

import asyncio
import logging
from pathlib import Path

import voluptuous as vol

from homeassistant.components.frontend import add_extra_js_url
from homeassistant.components.http import StaticPathConfig
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import ATTR_ENTITY_ID
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.helpers import config_validation as cv

from .const import (
    CONF_NAME, CONF_SCHEDULES, DOMAIN, SERVICE_DISMISS, SERVICE_NIGHT_MODE, SERVICE_RUN_SCHEDULE,
    SERVICE_SET_VOLUME, SERVICE_SNOOZE,
)
from .manager import Roomtone

_LOGGER = logging.getLogger(__name__)
PLATFORMS = ["switch", "button", "sensor"]
CARD_URL = f"/{DOMAIN}_static/roomtone-card.js"
CARD_VERSION = "2.4.1"
CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)

SET_VOLUME_SCHEMA = vol.Schema(
    {
        vol.Required(ATTR_ENTITY_ID): cv.entity_ids,
        vol.Required("volume"): vol.All(vol.Coerce(float), vol.Range(min=0, max=100)),
        vol.Optional("fade", default=0): vol.All(vol.Coerce(int), vol.Range(min=0, max=3600)),
    }
)
RUN_SCHEDULE_SCHEMA = vol.Schema({vol.Required("name"): cv.string})
NIGHT_SCHEMA = vol.Schema({vol.Required("enabled"): cv.boolean})
ALARM_SCHEMA = vol.Schema({vol.Required("name"): cv.string})


def _manager(hass: HomeAssistant) -> Roomtone | None:
    return next(iter(hass.data.get(DOMAIN, {}).values()), None)


def _register_services(hass: HomeAssistant) -> None:
    if hass.services.has_service(DOMAIN, SERVICE_SET_VOLUME):
        return

    async def handle_set(call: ServiceCall) -> None:
        if mgr := _manager(hass):
            await mgr.async_apply_volume(call.data[ATTR_ENTITY_ID], call.data["volume"], call.data["fade"])

    async def handle_run(call: ServiceCall) -> None:
        for mgr in hass.data.get(DOMAIN, {}).values():
            if (sched := mgr.schedule_by_name(call.data["name"])) is not None:
                await mgr.async_run_schedule(sched, "manual")
                return
        _LOGGER.warning("No schedule named %s", call.data["name"])

    async def handle_snooze(call: ServiceCall) -> None:
        for mgr in hass.data.get(DOMAIN, {}).values():
            if (sched := mgr.schedule_by_name(call.data["name"])) is not None:
                await mgr.async_snooze(sched["id"])
                return

    async def handle_dismiss(call: ServiceCall) -> None:
        for mgr in hass.data.get(DOMAIN, {}).values():
            if (sched := mgr.schedule_by_name(call.data["name"])) is not None:
                await mgr.async_dismiss(sched["id"])
                return

    async def handle_night(call: ServiceCall) -> None:
        if mgr := _manager(hass):
            await mgr.async_set_night(call.data["enabled"])

    hass.services.async_register(DOMAIN, SERVICE_SET_VOLUME, handle_set, schema=SET_VOLUME_SCHEMA)
    hass.services.async_register(DOMAIN, SERVICE_RUN_SCHEDULE, handle_run, schema=RUN_SCHEDULE_SCHEMA)
    hass.services.async_register(DOMAIN, SERVICE_NIGHT_MODE, handle_night, schema=NIGHT_SCHEMA)
    hass.services.async_register(DOMAIN, SERVICE_SNOOZE, handle_snooze, schema=ALARM_SCHEMA)
    hass.services.async_register(DOMAIN, SERVICE_DISMISS, handle_dismiss, schema=ALARM_SCHEMA)


async def async_setup(hass: HomeAssistant, config: dict) -> bool:
    """Serve the dashboard card and load it automatically."""
    card = Path(__file__).parent / "www" / "roomtone-card.js"
    await hass.http.async_register_static_paths([StaticPathConfig(CARD_URL, str(card), False)])
    add_extra_js_url(hass, f"{CARD_URL}?v={CARD_VERSION}")
    return True


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    _register_services(hass)
    manager = Roomtone(hass, entry)
    await manager.async_start()
    entry.async_on_unload(manager.async_stop)
    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = manager

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(_reload))
    return True


async def _reload(hass: HomeAssistant, entry: ConfigEntry) -> None:
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if ok:
        hass.data[DOMAIN].pop(entry.entry_id, None)
    return ok
