"""Time Off sensor platform."""

from __future__ import annotations

from datetime import timedelta
from math import ceil

import homeassistant.util.dt as dt_util
from homeassistant.components.sensor import SensorDeviceClass, SensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import UnitOfTime
from homeassistant.core import HomeAssistant
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN
from .coordinator import TimeOffCoordinator, signal_update

# Home Assistant polls at this interval, which is what makes the countdown tick.
SCAN_INTERVAL = timedelta(seconds=30)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator: TimeOffCoordinator = hass.data[DOMAIN]["coordinators"][entry.entry_id]
    async_add_entities([TimeRemainingSensor(coordinator)])


class TimeRemainingSensor(SensorEntity):
    """Minutes left on the running countdown, rounded up; 0 when idle."""

    _attr_has_entity_name = True
    _attr_translation_key = "time_remaining"
    _attr_device_class = SensorDeviceClass.DURATION
    # The unit also keeps the countdown out of the device's Activity feed.
    _attr_native_unit_of_measurement = UnitOfTime.MINUTES

    def __init__(self, coordinator: TimeOffCoordinator) -> None:
        self._target_id = coordinator.entity_id
        self._attr_unique_id = f"{DOMAIN}_{coordinator.slug}_time_remaining"
        self._attr_device_info = coordinator.device_info
        self.entity_id = f"sensor.{coordinator.slug}_time_remaining"

    @property
    def native_value(self) -> int:
        exp_str = self.hass.data[DOMAIN]["global_expiry"].get(self._target_id)
        expiry = dt_util.parse_datetime(exp_str) if exp_str else None
        if expiry is None:
            return 0
        return max(0, ceil((expiry - dt_util.now()).total_seconds() / 60))

    @property
    def icon(self) -> str:
        return "mdi:timer-sand" if self.native_value > 0 else "mdi:timer-sand-empty"

    async def async_added_to_hass(self) -> None:
        self.async_on_remove(
            async_dispatcher_connect(
                self.hass, signal_update(self._target_id), self.async_write_ha_state
            )
        )
