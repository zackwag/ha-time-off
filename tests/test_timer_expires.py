"""Timer Expires sensor and stored override tests."""

import homeassistant.util.dt as dt_util
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant_custom_component.common import MockConfigEntry

from .conftest import DEVICE
from .test_time_off import (
    ACTIVE,
    STORE,
    advance,
    assert_minutes_left,
    restart,
    set_default,
    set_trigger_only,
    time_off,
    turn,
)

EXPIRES = "sensor.closet_timer_expires"


def assert_matches_active(hass):
    """The sensor shows the same expiry as Timer Active, without fractional seconds."""
    expiry = dt_util.parse_datetime(hass.states.get(ACTIVE).attributes["expiry"])
    shown = dt_util.parse_datetime(hass.states.get(EXPIRES).state)
    assert shown == expiry.replace(microsecond=0)


async def test_sensor_follows_the_countdown(hass, entry, freezer):
    assert er.async_get(hass).async_get(EXPIRES).original_name == "Timer Expires"
    await set_default(hass, 30)
    assert hass.states.get(EXPIRES).state == "unknown"

    await turn(hass, "on")
    assert_matches_active(hass)
    await time_off(hass, "set_off_after", minutes=5)
    assert_matches_active(hass)

    await advance(hass, freezer, 6)
    assert hass.states.get(EXPIRES).state == "unknown"


async def test_sensor_follows_trigger_only_rearm(hass, entry, freezer):
    await set_default(hass, 30)
    await set_trigger_only(hass)
    await turn(hass, "on")
    await advance(hass, freezer, 31)
    assert_minutes_left(hass, 30)
    assert_matches_active(hass)


async def test_loads_store_without_durations(hass, entry, hass_storage):
    """Stores written before durations were saved only have "expires"."""
    await set_default(hass, 30)
    await turn(hass, "on")
    await time_off(hass, "set_off_after", minutes=5)
    del hass_storage[STORE]["data"]["durations"]
    await restart(hass, entry)
    assert_minutes_left(hass, 5)


async def test_override_survives_rename(hass, hass_storage):
    old, new = "light.closet", "light.pantry"
    ent_reg = er.async_get(hass)
    ent_reg.async_get_or_create("light", "demo", "x", suggested_object_id="closet")
    hass.states.async_set(old, "on")
    entry = MockConfigEntry(domain="time_off", data={"entities": [old]})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done(wait_background_tasks=True)
    await time_off(hass, "set_off_after", entity_id=old, minutes=5)

    ent_reg.async_update_entity(old, new_entity_id=new)
    hass.states.async_remove(old)
    hass.states.async_set(new, "on")
    await hass.async_block_till_done(wait_background_tasks=True)

    assert entry.data["entities"] == [new]
    assert hass_storage[STORE]["data"]["durations"] == {new: 5.0}
    assert dt_util.parse_datetime(hass.states.get("sensor.pantry_timer_expires").state)
    assert ent_reg.async_get(EXPIRES) is None
    await hass.config_entries.async_unload(entry.entry_id)


async def test_off_after_sensor_is_removed_on_upgrade(hass, entry):
    ent_reg = er.async_get(hass)
    old = ent_reg.async_get_or_create(
        "sensor", "time_off", "time_off_closet_off_after", config_entry=entry
    )
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done(wait_background_tasks=True)
    assert ent_reg.async_get(old.entity_id) is None


async def test_removing_entry_clears_durations(hass, entry, hass_storage):
    await set_default(hass, 30)
    await turn(hass, "on")
    assert hass_storage[STORE]["data"]["durations"] == {DEVICE: 30.0}
    await hass.config_entries.async_remove(entry.entry_id)
    assert hass_storage[STORE]["data"]["durations"] == {}
