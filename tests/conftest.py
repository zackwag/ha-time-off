"""Shared fixtures."""

# Import before the test plugin adds its own custom_components package to sys.path.
import custom_components  # noqa: F401
import pytest
from homeassistant.setup import async_setup_component
from pytest_homeassistant_custom_component.common import MockConfigEntry

DEVICE = "input_boolean.closet"


@pytest.fixture(scope="session")
def mock_bluetooth_adapters():
    """Skip the plugin's Bluetooth mock, which breaks on newer habluetooth releases."""
    yield


@pytest.fixture(autouse=True)
def _auto_enable_custom_integrations(enable_custom_integrations, hass_storage):
    """Load custom integrations and keep storage in memory."""
    yield


@pytest.fixture
async def entry(hass):
    """Set up Time Off managing an input_boolean, with the default duration at 0."""
    assert await async_setup_component(hass, "homeassistant", {})
    assert await async_setup_component(hass, "input_boolean", {"input_boolean": {"closet": {}}})
    config_entry = MockConfigEntry(domain="time_off", data={"entities": [DEVICE]})
    config_entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done(wait_background_tasks=True)
    yield config_entry
    if hass.config_entries.async_get_entry(config_entry.entry_id):
        await hass.config_entries.async_unload(config_entry.entry_id)
