"""Test myenergi sensor."""

from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er

from custom_components.myenergi.const import DOMAIN
from custom_components.myenergi.sensor import (
    _command_status,
    _zappi_boost_amount,
    _zappi_smart_boost_amount,
    _zappi_smart_boost_time,
)

from . import setup_mock_myenergi_config_entry

TEST_HUB_SENSOR_POWER_GRID_ENTITY_ID = "sensor.myenergi_test_site_power_grid"
TEST_HUB_SENSOR_POWER_EXPORT_ENTITY_ID = "sensor.myenergi_test_site_power_export"
TEST_HUB_SENSOR_POWER_IMPORT_ENTITY_ID = "sensor.myenergi_test_site_power_import"
TEST_EDDI_SENSOR_TEMP_1_ENTITY_ID = "sensor.myenergi_test_eddi_1_temp_tank_1"
TEST_EDDI_SENSOR_TEMP_2_ENTITY_ID = "sensor.myenergi_test_eddi_1_temp_tank_2"
TEST_ZAPPI_1_SERIAL = 16042300


async def test_sensor(hass: HomeAssistant) -> None:
    """Verify device information includes expected details."""

    await setup_mock_myenergi_config_entry(hass)

    entity_state = hass.states.get(TEST_HUB_SENSOR_POWER_GRID_ENTITY_ID)
    assert entity_state
    assert entity_state.state == "4429"


async def test_sensor_power_import(hass: HomeAssistant) -> None:
    """Verify device information includes expected details."""

    await setup_mock_myenergi_config_entry(hass)

    entity_state = hass.states.get(TEST_HUB_SENSOR_POWER_GRID_ENTITY_ID)
    entity_state_import = hass.states.get(TEST_HUB_SENSOR_POWER_IMPORT_ENTITY_ID)
    entity_state_export = hass.states.get(TEST_HUB_SENSOR_POWER_EXPORT_ENTITY_ID)
    assert entity_state
    assert entity_state_import
    assert entity_state_export
    assert entity_state.state == "4429"
    assert entity_state_import.state == "4429"
    assert entity_state_export.state == "0"


async def test_sensor_power_export(hass: HomeAssistant) -> None:
    """Verify device information includes expected details."""

    await setup_mock_myenergi_config_entry(hass, {"client_data": "client_exporting"})

    entity_state = hass.states.get(TEST_HUB_SENSOR_POWER_GRID_ENTITY_ID)
    entity_state_import = hass.states.get(TEST_HUB_SENSOR_POWER_IMPORT_ENTITY_ID)
    entity_state_export = hass.states.get(TEST_HUB_SENSOR_POWER_EXPORT_ENTITY_ID)
    assert entity_state
    assert entity_state_import
    assert entity_state_export
    assert entity_state.state == "-1234"
    assert entity_state_import.state == "0"
    assert entity_state_export.state == "1234"


async def test_eddi_temp_sensor(hass: HomeAssistant) -> None:
    """Verify device information includes expected details."""

    await setup_mock_myenergi_config_entry(hass)

    print(hass.states)
    entity_state = hass.states.get(TEST_EDDI_SENSOR_TEMP_1_ENTITY_ID)
    assert entity_state
    assert entity_state.state == "49"


async def test_eddi_temp_sensor_2(hass: HomeAssistant) -> None:
    """Verify device information includes expected details."""

    await setup_mock_myenergi_config_entry(hass)

    print(hass.states)
    entity_state = hass.states.get(TEST_EDDI_SENSOR_TEMP_2_ENTITY_ID)
    assert entity_state
    assert entity_state.state == "54"


def _zappi_1_state(hass: HomeAssistant, entry, prop_name: str):
    """State of a Zappi 1 sensor, found by unique id (independent of entity id naming)."""
    registry = er.async_get(hass)
    entity_id = registry.async_get_entity_id(
        "sensor", DOMAIN, f"{entry.entry_id}-{TEST_ZAPPI_1_SERIAL}-{prop_name}"
    )
    assert entity_id
    return hass.states.get(entity_id)


async def test_zappi_smart_boost_sensors(hass: HomeAssistant) -> None:
    """Smart boost energy and time come from sbk and sbh/sbm (missing sbm = :00)."""

    entry = await setup_mock_myenergi_config_entry(hass)

    assert _zappi_1_state(hass, entry, "smart_boost_amount").state == "5"
    assert _zappi_1_state(hass, entry, "smart_boost_time").state == "17:00"


async def test_zappi_boost_amount_sensor(hass: HomeAssistant) -> None:
    """Boost energy comes from tbk."""

    entry = await setup_mock_myenergi_config_entry(hass)

    assert _zappi_1_state(hass, entry, "boost_amount").state == "5"


async def test_zappi_command_status_sensor(hass: HomeAssistant) -> None:
    """Command status is the raw cmt value."""

    entry = await setup_mock_myenergi_config_entry(hass)

    assert _zappi_1_state(hass, entry, "command_status").state == "254"


def test_zappi_value_helpers_handle_missing_fields() -> None:
    """Missing or -1 values give None (unavailable); a missing minute is :00."""

    class FakeZappi:
        def __init__(self, data):
            self.data = data

        smart_boost_start_hour = property(lambda self: self.data.get("sbh", -1))
        smart_boost_start_minute = property(lambda self: self.data.get("sbm", -1))
        smart_boost_amount = property(lambda self: self.data.get("sbk", -1))
        boost_amount = property(lambda self: self.data.get("tbk", -1))

    empty = FakeZappi({})
    assert _zappi_smart_boost_time(empty) is None
    assert _zappi_smart_boost_amount(empty) is None
    assert _zappi_boost_amount(empty) is None
    assert _command_status(empty) is None

    zappi = FakeZappi({"sbh": 7, "sbm": 5, "sbk": 23, "tbk": 31, "cmt": 3})
    assert _zappi_smart_boost_time(zappi) == "07:05"
    assert _zappi_smart_boost_time(FakeZappi({"sbh": 16})) == "16:00"
    assert _zappi_smart_boost_amount(zappi) == 23
    assert _zappi_boost_amount(zappi) == 31
    assert _command_status(zappi) == 3
