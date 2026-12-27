"""Device trigger tests against a device that another integration owns."""

import pytest
from homeassistant.components.device_automation import DeviceAutomationType
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.setup import async_setup_component
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_capture_events,
    async_get_device_automations,
)

from .test_time_off import advance, time_off


@pytest.fixture
async def fans(hass):
    """Two managed fans, each on its own device; returns (source, helper) device IDs."""
    assert await async_setup_component(hass, "homeassistant", {})
    source = MockConfigEntry(domain="lutron_caseta")
    source.add_to_hass(hass)
    dev_reg, ent_reg = dr.async_get(hass), er.async_get(hass)
    devices, entries = {}, []
    for name in ("den", "attic"):
        device = dev_reg.async_get_or_create(
            config_entry_id=source.entry_id, identifiers={("lutron_caseta", name)}, name=name
        )
        ent_reg.async_get_or_create(
            "fan", "lutron_caseta", name, suggested_object_id=name,
            device_id=device.id, config_entry=source,
        )
        hass.states.async_set(f"fan.{name}", "on")
        entry = MockConfigEntry(domain="time_off", data={"entities": [f"fan.{name}"]})
        entry.add_to_hass(hass)
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done(wait_background_tasks=True)
        (helper,) = dr.async_entries_for_config_entry(dev_reg, entry.entry_id)
        assert helper.id != device.id
        devices[name] = (device.id, helper.id)
        entries.append(entry)
    # Expiry then only fires the event, with no turn_off service needed
    for name in devices:
        await hass.services.async_call(
            "switch", "turn_on", {"entity_id": f"switch.{name}_trigger_only"}, blocking=True
        )
    yield devices
    for entry in entries:
        await hass.config_entries.async_unload(entry.entry_id)


async def automate(hass, trigger):
    assert await async_setup_component(
        hass, "automation",
        {"automation": {"triggers": [trigger], "actions": [{"event": "automation_ran"}]}},
    )
    await hass.async_block_till_done()
    return async_capture_events(hass, "automation_ran")


async def offered_trigger(hass, device_id):
    triggers = await async_get_device_automations(
        hass, DeviceAutomationType.TRIGGER, device_id
    )
    return next(t for t in triggers if t["domain"] == "time_off")


async def test_fires_only_for_its_own_device(hass, fans, freezer):
    ran = await automate(hass, await offered_trigger(hass, fans["den"][1]))
    await time_off(hass, "set_off_after", entity_id="fan.attic", minutes=5)
    await advance(hass, freezer, 6)
    assert not ran

    await time_off(hass, "stop_timer", entity_id="fan.attic")
    await time_off(hass, "set_off_after", entity_id="fan.den", minutes=5)
    await advance(hass, freezer, 6)
    assert len(ran) == 1


async def test_still_fires_after_rename(hass, fans, freezer):
    ran = await automate(hass, await offered_trigger(hass, fans["den"][1]))
    er.async_get(hass).async_update_entity("fan.den", new_entity_id="fan.study")
    hass.states.async_remove("fan.den")
    hass.states.async_set("fan.study", "on")
    await hass.async_block_till_done(wait_background_tasks=True)
    await time_off(hass, "set_off_after", entity_id="fan.study", minutes=5)
    await advance(hass, freezer, 6)
    assert len(ran) == 1


async def test_source_device_id_still_works(hass, fans, freezer):
    """Automations written against the source device's ID keep working."""
    trigger = await offered_trigger(hass, fans["den"][1])
    events = async_capture_events(hass, "time_off_timer_expired")
    ran = await automate(hass, {**trigger, "device_id": fans["den"][0]})
    await time_off(hass, "set_off_after", entity_id="fan.den", minutes=5)
    await advance(hass, freezer, 6)
    assert events[0].data["device_id"] == fans["den"][0]
    assert len(ran) == 1
