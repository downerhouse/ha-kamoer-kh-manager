"""Read-only status fields traced in Kamoer Remote 2.10.10.

The app addresses the body after a 12-byte header. KHStateFragment uses
body[75] for calibration. KHDetectActivity converts body[11:15] to hex
in wire order and tests the resulting integer from its least significant
bit. It displays one warning at a time. Here each flag is independent.
Physical confirmation of the individual warnings is pending.
"""

CALIBRATION = {
    0x01: ("seawater_pump_calibration_required", "Seawater pump calibration required"),
    0x02: ("kh_rise_pump_calibration_required", "KH Rise pump calibration required"),
    0x04: ("ph_calibration_required", "pH calibration required"),
}

ALARMS = {
    0x0010: ("test_reagent_exhausted", "Test reagent exhausted"),
    0x0020: ("kh_rise_reagent_exhausted", "KH Rise reagent exhausted"),
    0x0040: ("ph_sensor_fault", "pH sensor fault"),
    0x0100: ("drip_sensor_fault", "Drip sensor fault"),
    0x0400: ("wastewater_overflow", "Wastewater overflow"),
}

TEST_TYPES = {
    0: "idle",
    1: "manual",
    2: "automatic",
    3: "abnormal_kh_test",
    4: "abnormal_kh_retest",
}


def decode_status(packet, live):
    """Decode status independently of the numerical readings."""
    size, prefix, command = (
        (30, b"\x4d\x04\x01\x1a\x14", b"\x00\x39") if live
        else (88, b"\x4d\x04\x00\x54\x13", b"\x00\x01")
    )
    if (len(packet) != size or packet[:5] != prefix
            or packet[9:12] != b"\x5a" + command or packet[13] != 0):
        raise ValueError("Unexpected or unsuccessful status response")
    if live:
        mask = int.from_bytes(packet[23:27], "big")
        result = {
            "alarm_mask": f"0x{mask:08X}",
            "unmapped_alarm_bits": f"0x{mask & ~sum(ALARMS):08X}",
            "test_type": TEST_TYPES.get(packet[27], "unrecognised"),
            "stage": packet[27],
        }
        flags = ALARMS
    else:
        mask = packet[87]
        result = {"calibration_mask": f"0x{mask:02X}"}
        flags = CALIBRATION
    result.update({key: bool(mask & bit) for bit, (key, _) in flags.items()})
    return result
