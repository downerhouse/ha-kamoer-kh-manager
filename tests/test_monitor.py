"""Offline protocol checks using synthetic KH Manager responses."""
from datetime import datetime, timedelta, timezone
from pathlib import Path
import json
import struct
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "custom_components" / "kamoer_kh"))
import alerts
import polling
import protocol
import reagent


def reply(live=False):
    data = bytearray(30 if live else 88)
    data[:14] = bytes.fromhex("4d04011a14000012005a00390000" if live else
                              "4d0400541300004c005a00010000")
    struct.pack_into(">ff", data, 14 if live else 15, 8.0, 7.25)
    if live:
        data[28] = 100
    else:
        data[14] = 1
        data[31:37] = bytes([26, 1, 2, 6, 0, 0])
        data[81:87] = bytes([26, 1, 2, 12, 0, 0])
        struct.pack_into(">ff", data, 38, 1000, 700)
        struct.pack_into(">f", data, 60, 2000)
    return data


class MonitorTests(unittest.TestCase):
    def test_calibration(self):
        data = reply()
        for mask in range(256):
            data[87] = mask
            out = alerts.decode_status(data, False)
            self.assertEqual(out["ph_calibration_required"], bool(mask & 4))
            self.assertEqual(out["seawater_pump_calibration_required"], bool(mask & 1))
            self.assertEqual(out["kh_rise_pump_calibration_required"], bool(mask & 2))

    def test_alarm_bits(self):
        data = reply(True)
        for bit in range(32):
            struct.pack_into(">I", data, 23, 1 << bit)
            out = alerts.decode_status(data, True)
            self.assertEqual(out["ph_sensor_fault"], bit == 6)
            self.assertEqual(out["drip_sensor_fault"], bit == 8)
            self.assertEqual(out["wastewater_overflow"], bit == 10)
            self.assertEqual(out["test_reagent_exhausted"], bit == 4)
            self.assertEqual(out["kh_rise_reagent_exhausted"], bit == 5)
            self.assertEqual(int(out["alarm_mask"], 16), 1 << bit)

    def test_reject_bad_reply(self):
        data = reply(True)
        for bad in (data[:-1], reply(), bytes(30)):
            with self.assertRaises(ValueError):
                alerts.decode_status(bad, True)

    def test_hold_incomplete_measurement(self):
        full = protocol.decode(reply())
        live = protocol.decode_live(reply(True))
        self.assertTrue(protocol.validated(full, live))
        for change in (dict(stage=2), dict(progress=39), dict(kh=4.45)):
            self.assertFalse(protocol.validated(full, live | change))

    def test_poll_limits(self):
        self.assertEqual(polling.polling_options(dict(normal_interval=0, post_test_delay=1,
                         retry_interval=0)), dict(normal_interval=10, post_test_delay=40, retry_interval=5))

    def test_reagent_history(self):
        full = protocol.decode(reply())
        for key in ("last_test", "next_test"):
            full[key] = full[key].replace(tzinfo=timezone.utc)
        now = datetime(2026, 1, 2, 7, tzinfo=timezone.utc)
        state, _ = reagent.update({}, full, now)
        state = json.loads(json.dumps(state))
        self.assertTrue(reagent.valid_history(state))
        interval = timedelta(hours=6)
        full.update(last_test=full["next_test"], next_test=full["next_test"] + interval,
                    seawater_used=2.1, test_remaining=686)
        state, out = reagent.update(state, full, now + interval)
        self.assertEqual(out["test_count_left"], 49)
        self.assertEqual(out["test_interval_hours"], 6)
        for change in (dict(test_remaining=1000), dict(mode="manual"),
                       dict(seawater_used=2.3, last_test=full["next_test"], test_remaining=658)):
            _, out = reagent.update(state, full | change, now + interval)
            self.assertEqual(out["test_samples"], 1)
