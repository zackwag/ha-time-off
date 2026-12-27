"""Tests for what a newly added device starts out with."""

import pytest
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant_custom_component.common import MockConfigEntry

LAMP = "switch.lamp"
DURATION = "number.lamp_time_off"


@pytest.fixture
def lamp(hass):
    """A switch on another integration's device, in the bedroom."""
    source = MockConfigEntry(domain="lutron_caseta")
    source.add_to_hass(hass)
    device = dr.async_get(hass).async_get_or_create(
        config_entry_id=source.entry_id, identifiers={("lutron_caseta", 1)}, name="Lamp"
    )
    bedroom = ar.async_get(hass).async_create("Bedroom")
    dr.async_get(hass).async_update_device(device.id, area_id=bedroom.id)
    er.async_get(hass).async_get_or_create(
        "switch", "lutron_caseta", "1", suggested_object_id="lamp",
        original_name="Lamp", device_id=device.id, config_entry=source,
    )
    hass.states.async_set(LAMP, "off")
    return device


async def add(hass, **data):
    entry = MockConfigEntry(domain="time_off", data={"entities": [LAMP], **data})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done(wait_background_tasks=True)
    return entry


async def reload(hass, entry):
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done(wait_background_tasks=True)


async def set_duration(hass, value):
    await hass.services.async_call(
        "number", "set_value", {"entity_id": DURATION, "value": value}, blocking=True
    )


def duration(hass):
    return float(hass.states.get(DURATION).state)


def helper_device(hass, entry):
    (device,) = dr.async_entries_for_config_entry(dr.async_get(hass), entry.entry_id)
    return device


async def test_duration_changes_survive_reload(hass, lamp):
    entry = await add(hass, duration=45)
    assert duration(hass) == 45
    await set_duration(hass, 10)
    await reload(hass, entry)
    assert duration(hass) == 10


async def test_readding_uses_the_new_duration(hass, lamp):
    entry = await add(hass, duration=45)
    await set_duration(hass, 10)
    await hass.config_entries.async_remove(entry.entry_id)
    entry = await add(hass, duration=60)
    assert duration(hass) == 60
    await reload(hass, entry)
    assert duration(hass) == 60


async def test_entry_from_before_durations_still_loads(hass, lamp):
    entry = await add(hass)
    assert duration(hass) == 0
    await set_duration(hass, 10)
    await reload(hass, entry)
    assert duration(hass) == 10


async def test_area_comes_from_source_device(hass, lamp):
    entry = await add(hass, duration=45)
    assert helper_device(hass, entry).id != lamp.id
    assert helper_device(hass, entry).area_id == "bedroom"


async def test_entity_area_wins_over_device_area(hass, lamp):
    den = ar.async_get(hass).async_create("Den")
    er.async_get(hass).async_update_entity(LAMP, name="Night light", area_id=den.id)
    entry = await add(hass, duration=45)
    assert helper_device(hass, entry).area_id == den.id


async def test_area_without_a_source_device(hass):
    den = ar.async_get(hass).async_create("Den")
    er.async_get(hass).async_get_or_create(
        "switch", "demo", "1", suggested_object_id="lamp", original_name="Lamp"
    )
    er.async_get(hass).async_update_entity(LAMP, area_id=den.id)
    entry = await add(hass, duration=45)
    assert helper_device(hass, entry).area_id == den.id


@pytest.mark.parametrize("area", [None, "den"])
async def test_user_area_choice_is_kept(hass, lamp, area):
    ar.async_get(hass).async_create("Den")
    entry = await add(hass, duration=45)
    dr.async_get(hass).async_update_device(helper_device(hass, entry).id, area_id=area)
    await reload(hass, entry)
    assert helper_device(hass, entry).area_id == area


async def test_readding_uses_the_current_area(hass, lamp):
    entry = await add(hass, duration=45)
    await hass.config_entries.async_remove(entry.entry_id)
    den = ar.async_get(hass).async_create("Den")
    dr.async_get(hass).async_update_device(lamp.id, area_id=den.id)
    entry = await add(hass, duration=45)
    assert helper_device(hass, entry).area_id == den.id
