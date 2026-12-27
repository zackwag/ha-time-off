"""Time Off tests."""

from datetime import timedelta
from pathlib import Path

import homeassistant.util.dt as dt_util
import pytest
from homeassistant.components.device_automation import DeviceAutomationType
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import entity_registry as er
from homeassistant.setup import async_setup_component
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_capture_events,
    async_fire_time_changed,
    async_get_device_automations,
)

from .conftest import DEVICE

EXPIRES = "sensor.closet_timer_expires"
ACTIVE = "binary_sensor.closet_timer_active"
STORE = "time_off.timers"
COMPONENT = Path(__file__).parent.parent / "custom_components" / "time_off"


async def turn(hass, state):
    await hass.services.async_call(
        "input_boolean", f"turn_{state}", {"entity_id": DEVICE}, blocking=True
    )
    await hass.async_block_till_done()


async def set_default(hass, minutes):
    await hass.services.async_call(
        "number", "set_value",
        {"entity_id": "number.closet_time_off", "value": minutes}, blocking=True,
    )


async def set_trigger_only(hass):
    await hass.services.async_call(
        "switch", "turn_on", {"entity_id": "switch.closet_trigger_only"}, blocking=True
    )


async def time_off(hass, service, entity_id=DEVICE, **data):
    await hass.services.async_call(
        "time_off", service, {"entity_id": entity_id, **data}, blocking=True
    )


async def advance(hass, freezer, minutes):
    freezer.tick(timedelta(minutes=minutes))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()


def assert_minutes_left(hass, minutes, entity_id=EXPIRES):
    expires = dt_util.parse_datetime(hass.states.get(entity_id).state)
    left = (expires - dt_util.utcnow()).total_seconds()
    # Timestamp states drop fractional seconds
    assert minutes * 60 - 2 <= left <= minutes * 60


def assert_idle(hass):
    assert hass.states.get(EXPIRES).state == "unknown"
    assert hass.states.get(ACTIVE).state == "off"


async def restart(hass, entry):
    """Reload with all in-memory state dropped, as a Home Assistant restart does."""
    assert await hass.config_entries.async_unload(entry.entry_id)
    hass.data.pop("time_off")
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done(wait_background_tasks=True)


async def test_auto_off(hass, entry, freezer):
    events = async_capture_events(hass, "time_off_timer_expired")
    await set_default(hass, 30)
    assert_idle(hass)

    await turn(hass, "on")
    assert hass.states.get(ACTIVE).state == "on"
    assert_minutes_left(hass, 30)

    await advance(hass, freezer, 29)
    assert hass.states.get(DEVICE).state == "on"
    assert not events

    await advance(hass, freezer, 2)
    assert hass.states.get(DEVICE).state == "off"
    assert [e.data["entity_id"] for e in events] == [DEVICE]
    assert_idle(hass)


async def test_default_of_zero_starts_no_timer(hass, entry):
    await turn(hass, "on")
    assert_idle(hass)


async def test_turning_off_cancels_timer(hass, entry, freezer):
    events = async_capture_events(hass, "time_off_timer_expired")
    await set_default(hass, 30)
    await turn(hass, "on")
    await turn(hass, "off")
    assert_idle(hass)

    await advance(hass, freezer, 31)
    assert not events


async def test_trigger_only_fires_and_rearms(hass, entry, freezer):
    events = async_capture_events(hass, "time_off_timer_expired")
    await set_default(hass, 30)
    await set_trigger_only(hass)
    await turn(hass, "on")

    await advance(hass, freezer, 31)
    assert len(events) == 1
    assert hass.states.get(DEVICE).state == "on"
    assert_minutes_left(hass, 30)


async def test_override_lasts_one_run(hass, entry):
    await set_default(hass, 30)
    await turn(hass, "on")
    await time_off(hass, "set_off_after", minutes=5)
    assert_minutes_left(hass, 5)

    await turn(hass, "off")
    await turn(hass, "on")
    assert_minutes_left(hass, 30)


async def test_stop_timer_leaves_device_on(hass, entry):
    await set_default(hass, 30)
    await turn(hass, "on")
    await time_off(hass, "stop_timer")
    assert hass.states.get(DEVICE).state == "on"
    assert_idle(hass)


async def test_start_timer_restarts_countdown(hass, entry, freezer):
    await set_default(hass, 30)
    await turn(hass, "on")
    await advance(hass, freezer, 10)
    assert_minutes_left(hass, 20)
    await time_off(hass, "start_timer")
    assert_minutes_left(hass, 30)


async def test_service_rejects_unmanaged_entity(hass, entry):
    with pytest.raises(ServiceValidationError):
        await time_off(hass, "start_timer", entity_id="light.other")


async def test_override_survives_restart(hass, entry, freezer):
    """The default stays 0, so only the stored override can keep the timer going."""
    await set_trigger_only(hass)
    await turn(hass, "on")
    await time_off(hass, "set_off_after", minutes=5)

    await restart(hass, entry)
    assert_minutes_left(hass, 5)

    await advance(hass, freezer, 6)
    assert_minutes_left(hass, 5)


async def test_timer_expired_while_down_turns_device_off(hass, entry, freezer):
    await set_default(hass, 30)
    await turn(hass, "on")
    assert await hass.config_entries.async_unload(entry.entry_id)
    freezer.tick(timedelta(minutes=31))
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done(wait_background_tasks=True)
    assert hass.states.get(DEVICE).state == "off"
    assert_idle(hass)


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
    assert_minutes_left(hass, 5, "sensor.pantry_timer_expires")
    assert ent_reg.async_get(EXPIRES) is None
    await hass.config_entries.async_unload(entry.entry_id)


async def test_stale_registry_entries_are_removed(hass, entry):
    ent_reg = er.async_get(hass)
    stale = ent_reg.async_get_or_create(
        "sensor", "time_off", "time_off_closet_off_after", config_entry=entry
    )
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done(wait_background_tasks=True)
    assert ent_reg.async_get(stale.entity_id) is None
    assert ent_reg.async_get(EXPIRES)


async def test_removing_entry_clears_store(hass, entry, hass_storage):
    await set_default(hass, 30)
    await turn(hass, "on")
    assert hass_storage[STORE]["data"]["durations"] == {DEVICE: 30.0}
    await hass.config_entries.async_remove(entry.entry_id)
    assert hass_storage[STORE]["data"] == {"expires": {}, "durations": {}}


async def test_config_flow(hass):
    async def submit():
        result = await hass.config_entries.flow.async_init(
            "time_off", context={"source": "user"}
        )
        assert result["type"] == "form"
        return await hass.config_entries.flow.async_configure(
            result["flow_id"], {"entity": "light.closet_lamp"}
        )

    result = await submit()
    assert result["type"] == "create_entry"
    assert result["title"] == "Closet Lamp"
    assert result["data"] == {"entities": ["light.closet_lamp"]}

    result = await submit()
    assert result["type"] == "abort"
    assert result["reason"] == "already_configured"
    await hass.async_block_till_done(wait_background_tasks=True)


async def test_device_trigger_runs_automation(hass, entry, freezer):
    device_id = er.async_get(hass).async_get(EXPIRES).device_id
    triggers = await async_get_device_automations(
        hass, DeviceAutomationType.TRIGGER, device_id
    )
    trigger = next(t for t in triggers if t["domain"] == "time_off")
    assert await async_setup_component(
        hass, "automation",
        {
            "automation": {
                "triggers": [{**trigger, "platform": "device"}],
                "actions": [{"event": "automation_ran"}],
            }
        },
    )
    await hass.async_block_till_done()
    ran = async_capture_events(hass, "automation_ran")

    await set_default(hass, 30)
    await turn(hass, "on")
    await advance(hass, freezer, 31)
    assert len(ran) == 1


async def test_entities_have_their_own_names(hass, entry):
    names = {
        e.original_name
        for e in er.async_entries_for_config_entry(er.async_get(hass), entry.entry_id)
    }
    assert names == {"Time Off", "Timer Expires", "Timer Active", "Time Off Trigger Only"}


def test_translations_match_strings():
    """Home Assistant only reads translations/ at runtime for custom integrations."""
    assert (COMPONENT / "translations" / "en.json").read_text() == (
        COMPONENT / "strings.json"
    ).read_text()
