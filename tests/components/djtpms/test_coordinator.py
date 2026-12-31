"""Exercise DJTPMS setup and recovery through Home Assistant's Bluetooth callbacks."""

import asyncio
from datetime import UTC, datetime
from unittest.mock import Mock, patch

from homeassistant.components.bluetooth import BluetoothChange
from homeassistant.components.bluetooth.passive_update_processor import (
    PASSIVE_UPDATE_PROCESSOR,
    PassiveBluetoothProcessorData,
)
from homeassistant.components.sensor import SensorDeviceClass

from custom_components.djtpms import async_setup_entry, sensor

from . import ADDRESS, PAYLOAD, make_service_info


def test_only_valid_frames_restore_availability() -> None:
    """Ignore corrupt packets before, during and after a valid reading."""
    entities = []
    unload = []

    async def forward_platforms(entry, platforms):
        await sensor.async_setup_entry(hass, entry, entities.extend)

    hass = Mock(is_stopping=False)
    hass.data = {PASSIVE_UPDATE_PROCESSOR: PassiveBluetoothProcessorData(set(), {})}
    hass.config_entries.async_forward_entry_setups = forward_platforms
    entry = Mock(unique_id=ADDRESS, async_on_unload=unload.append)

    with (
        patch("homeassistant.components.bluetooth.api._get_manager") as get_manager,
        patch("custom_components.djtpms.ble.time") as clock,
    ):
        manager = get_manager.return_value
        manager.async_address_present.return_value = False
        manager.async_last_service_info.return_value = None
        clock.monotonic.return_value = 500
        clock.time.return_value = 1_770_000_000
        assert asyncio.run(async_setup_entry(hass, entry))
        advertise = manager.async_register_callback.call_args.args[0]
        disappear = manager.async_track_unavailable.call_args.args[0]

        corrupt = make_service_info(PAYLOAD[:5] + b"\x00" + PAYLOAD[6:], received=490)
        advertise(corrupt, BluetoothChange.ADVERTISEMENT)
        assert not entities

        cached = make_service_info(received=380)
        advertise(cached, BluetoothChange.ADVERTISEMENT)
        sensors = {entity.entity_key.key: entity for entity in entities}
        timestamp = sensors.pop("last_valid_reading")
        assert timestamp.device_class == SensorDeviceClass.TIMESTAMP
        assert not timestamp.entity_registry_enabled_default
        original = datetime.fromtimestamp(1_770_000_000 - 120, UTC)
        assert timestamp.native_value == original
        assert len(sensors) == 5
        assert sensors["gauge_pressure"].native_value == 223

        advertise(corrupt, BluetoothChange.ADVERTISEMENT)
        assert all(entity.available for entity in sensors.values())
        assert timestamp.native_value == original

        disappear(cached)
        assert not any(entity.available for entity in sensors.values())
        advertise(corrupt, BluetoothChange.ADVERTISEMENT)
        assert not any(entity.available for entity in sensors.values())
        assert timestamp.available and timestamp.native_value == original

        # Recovery must work even when the pressure has not changed.
        advertise(make_service_info(received=500), BluetoothChange.ADVERTISEMENT)
        assert all(entity.available for entity in sensors.values())
        assert timestamp.native_value == datetime.fromtimestamp(1_770_000_000, UTC)
        assert len(entities) == 6

        for remove in reversed(unload):
            remove()
        manager.async_register_callback.return_value.assert_called_once()
        manager.async_track_unavailable.return_value.assert_called_once()
