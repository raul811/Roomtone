"""One history sensor with the recent run log. Next/last run are attributes of each schedule switch."""
from __future__ import annotations

from datetime import datetime

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.util import dt as dt_util

from .const import DOMAIN
from .switch import _device


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback) -> None:
    manager = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([HistorySensor(entry, manager)])


class _Base(SensorEntity):
    _attr_should_poll = False

    async def async_added_to_hass(self) -> None:
        self.async_on_remove(
            async_dispatcher_connect(self.hass, self._manager.update_signal, self.async_write_ha_state)
        )


class HistorySensor(_Base):
    """Timestamp of the latest run, with the recent run log as an attribute."""

    _attr_device_class = SensorDeviceClass.TIMESTAMP
    _attr_icon = "mdi:history"

    def __init__(self, entry: ConfigEntry, manager) -> None:
        self._manager = manager
        self._attr_unique_id = f"{entry.entry_id}_history"
        self._attr_name = "Roomtone history"
        self._attr_device_info = _device(entry)

    @property
    def native_value(self) -> datetime | None:
        history = self._manager.history
        return dt_util.parse_datetime(history[0]["time"]) if history else None

    @property
    def extra_state_attributes(self) -> dict:
        return {"count": len(self._manager.history), "runs": self._manager.history}
