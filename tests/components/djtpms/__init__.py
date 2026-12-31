"""Tests for the DJTPMS integration."""

from bleak.backends.device import BLEDevice
from bluetooth_data_tools import monotonic_time_coarse
from homeassistant.components.bluetooth import BluetoothServiceInfoBleak

ADDRESS = "0C:3D:5E:4E:8B:E6"
PAYLOAD = bytes.fromhex("1F1D014400CB0C3D5E4E8BE6")


def make_service_info(
    payload: bytes = PAYLOAD,
    *,
    received: float | None = None,
    service_data: bool = False,
) -> BluetoothServiceInfoBleak:
    """Create an advertisement for a non-connectable DJTPMS sensor."""
    uuid = "0000ffe0-0000-1000-8000-00805f9b34fb"
    return BluetoothServiceInfoBleak(
        name="DJTPMS",
        manufacturer_data={} if service_data else {0: payload},
        service_uuids=[uuid],
        address=ADDRESS,
        rssi=-74,
        service_data={uuid: payload} if service_data else {},
        source="local",
        device=BLEDevice(name="DJTPMS", address=ADDRESS, details={}),
        time=monotonic_time_coarse() if received is None else received,
        advertisement=None,
        connectable=False,
        tx_power=0,
        raw=None,
    )
