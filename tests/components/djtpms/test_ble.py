"""Tests for the DJTPMS BLE parser."""

from __future__ import annotations

import pytest

from custom_components.djtpms.ble import parse_djtpms_service_info

from . import PAYLOAD, make_service_info


@pytest.mark.parametrize(
    ("payload_hex", "expected_battery", "expected_temp", "expected_abs", "expected_gauge"),
    [
        ("1F1D014400CB0C3D5E4E8BE6", 3.1, 29, 0x0144, 223),
        ("1E1E012A004C0C3D5E4E8B8A", 3.0, 30, 0x012A, 197),
    ],
)
def test_parse_djtpms_payloads(
    payload_hex: str,
    expected_battery: float,
    expected_temp: int,
    expected_abs: int,
    expected_gauge: int,
) -> None:
    """Validate parsed values from captured DJTPMS payloads."""
    service_info = make_service_info(bytes.fromhex(payload_hex))
    parsed = parse_djtpms_service_info(service_info)
    assert parsed is not None
    assert parsed.battery_voltage == pytest.approx(expected_battery)
    assert parsed.temperature == expected_temp
    assert parsed.absolute_pressure == expected_abs
    assert parsed.gauge_pressure == expected_gauge


@pytest.mark.parametrize("payload", [b"", PAYLOAD[:-1], bytes([0x1E]) + PAYLOAD[1:]])
def test_reject_invalid_frames(payload: bytes) -> None:
    """Reject short and corrupt advertisements."""
    assert parse_djtpms_service_info(make_service_info(payload)) is None


def test_service_data_with_negative_temperature_and_low_pressure() -> None:
    """Service data includes the company ID and a signed temperature byte."""
    frame = bytes.fromhex("000C1FF60032005B0C3D5E4E8BE6")
    parsed = parse_djtpms_service_info(make_service_info(frame, service_data=True))
    assert parsed is not None
    assert parsed.temperature == -10
    assert parsed.absolute_pressure == 50
    assert parsed.gauge_pressure == 0
