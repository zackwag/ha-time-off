"""Time Remaining sensor and stored override tests."""

from homeassistant.components.logbook.helpers import is_sensor_continuous
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant_custom_component.common import MockConfigEntry

from .conftest import DEVICE
from .test_time_off import (
    STORE,
    advance,
    assert_minutes_left,
    restart,
    set_default,
    set_trigger_only,
    time_off,
    turn,
)

REMAINING = "sensor.closet_time_remaining"


def remaining(hass):
    return hass.states.get(REMAINING).state


async def test_sensor_counts_down(hass, entry, freezer):
    assert er.async_get(hass).async_get(REMAINING).original_name == "Time Remaining"
    await set_default(hass, 30)
    assert remaining(hass) == "0"

    await turn(hass, "on")
    assert remaining(hass) == "30"
    await advance(hass, freezer, 1)
    assert remaining(hass) == "29"
    await advance(hass, freezer, 28.5)
    assert remaining(hass) == "1"

    await time_off(hass, "set_off_after", minutes=5)
    assert remaining(hass) == "5"
    await advance(hass, freezer, 6)
    assert remaining(hass) == "0"


async def test_sensor_follows_trigger_only_rearm(hass, entry, freezer):
    await set_default(hass, 30)
    await set_trigger_only(hass)
    await turn(hass, "on")
    await advance(hass, freezer, 31)
    assert remaining(hass) == "30"


async def test_sensor_stays_out_of_activity(hass, entry):
    """Home Assistant's logbook skips sensors that have a unit."""
    assert is_sensor_continuous(hass, er.async_get(hass), REMAINING)


async def test_loads_store_without_durations(hass, entry, hass_storage):
    """Stores written before durations were saved only have "expires"."""
    await set_default(hass, 30)
    await turn(hass, "on")
    await time_off(hass, "set_off_after", minutes=5)
    del hass_storage[STORE]["data"]["durations"]
    await restart(hass, entry)
    assert_minutes_left(hass, 5)


async def test_rename_keeps_settings_and_timer(hass, hass_storage):
    old, new = "light.closet", "light.pantry"
    ent_reg = er.async_get(hass)
    ent_reg.async_get_or_create("light", "demo", "x", suggested_object_id="closet")
    hass.states.async_set(old, "on")
    entry = MockConfigEntry(domain="time_off", data={"entities": [old]})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done(wait_background_tasks=True)
    await set_default(hass, 30)
    await set_trigger_only(hass)
    ent_reg.async_update_entity(REMAINING, name="My countdown")
    await time_off(hass, "set_off_after", entity_id=old, minutes=5)

    ent_reg.async_update_entity(old, new_entity_id=new)
    hass.states.async_remove(old)
    hass.states.async_set(new, "on")
    await hass.async_block_till_done(wait_background_tasks=True)

    assert entry.data["entities"] == [new]
    assert hass_storage[STORE]["data"]["durations"] == {new: 5.0}
    assert remaining(hass) == "5"
    assert float(hass.states.get("number.closet_time_off").state) == 30
    assert hass.states.get("switch.closet_trigger_only").state == "on"
    assert ent_reg.async_get(REMAINING).name == "My countdown"
    assert len(er.async_entries_for_config_entry(ent_reg, entry.entry_id)) == 4

    # The migrated entities also have to survive a restart
    await restart(hass, entry)
    assert float(hass.states.get("number.closet_time_off").state) == 30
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
