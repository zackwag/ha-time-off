"""Time Off sensor platform."""

from __future__ import annotations

from datetime import datetime

import homeassistant.util.dt as dt_util
from homeassistant.components.sensor import SensorDeviceClass, SensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN
from .coordinator import TimeOffCoordinator, signal_update


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator: TimeOffCoordinator = hass.data[DOMAIN]["coordinators"][entry.entry_id]
    async_add_entities([TimerExpiresSensor(coordinator)])


class TimerExpiresSensor(SensorEntity):
    """When the running countdown expires; the frontend renders it as time remaining."""

    _attr_has_entity_name = True
    _attr_translation_key = "timer_expires"
    _attr_should_poll = False
    _attr_device_class = SensorDeviceClass.TIMESTAMP
    _attr_icon = "mdi:timer-outline"

    def __init__(self, coordinator: TimeOffCoordinator) -> None:
        self._target_id = coordinator.entity_id
        self._attr_unique_id = f"{DOMAIN}_{coordinator.slug}_timer_expires"
        self._attr_device_info = coordinator.device_info
        self.entity_id = f"sensor.{coordinator.slug}_timer_expires"

    @property
    def native_value(self) -> datetime | None:
        exp_str = self.hass.data[DOMAIN]["global_expiry"].get(self._target_id)
        return dt_util.parse_datetime(exp_str) if exp_str else None

    async def async_added_to_hass(self) -> None:
        self.async_on_remove(
            async_dispatcher_connect(
                self.hass, signal_update(self._target_id), self.async_write_ha_state
            )
        )
