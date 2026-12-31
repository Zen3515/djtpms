"""Coordinator for DJTPMS Bluetooth devices."""

from __future__ import annotations

import logging

from homeassistant.components.bluetooth import (
    BluetoothChange,
    BluetoothScanningMode,
    BluetoothServiceInfoBleak,
)
from homeassistant.components.bluetooth.passive_update_processor import (
    PassiveBluetoothProcessorCoordinator,
)
from homeassistant.core import HomeAssistant, callback

from .ble import DjtpmsAdvertisement, parse_djtpms_service_info

_LOGGER = logging.getLogger(__name__)


type DjtpmsBluetoothUpdate = DjtpmsAdvertisement | None


class DjtpmsCoordinator(
    PassiveBluetoothProcessorCoordinator[DjtpmsBluetoothUpdate]
):
    """Process DJTPMS advertisements from a single address."""

    def __init__(self, hass: HomeAssistant, address: str) -> None:
        """Initialize the DJTPMS coordinator."""
        super().__init__(
            hass,
            _LOGGER,
            address=address,
            mode=BluetoothScanningMode.PASSIVE,
            update_method=parse_djtpms_service_info,
            connectable=False,
        )

    @callback
    def _async_handle_bluetooth_event(
        self, service_info: BluetoothServiceInfoBleak, change: BluetoothChange
    ) -> None:
        """Only a valid reading can bring unavailable sensors back online."""
        if self.hass.is_stopping:
            return

        # The default handler marks the device available before parsing the frame.
        if (reading := self._update_method(service_info)) is not None:
            self.async_set_updated_data(reading)
