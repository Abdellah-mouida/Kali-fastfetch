import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(__file__)), "scripts"))

from telemetry import TelemetryStore, sparkline  # noqa: E402


class TestTelemetry(unittest.TestCase):
    def test_sparkline_width_and_bounds(self):
        s = sparkline([0.0, 50.0, 100.0], 10, ascii_mode=False)
        self.assertEqual(len(s), 10)
        self.assertEqual(sparkline([], 6, ascii_mode=True), "." * 6)
        s_asc = sparkline([10.0, 90.0], 4, ascii_mode=True)
        self.assertEqual(len(s_asc), 4)

    def test_telemetry_sample_live_returns_real_keys(self):
        store = TelemetryStore(real_fastfetch_bin="true")
        snap = store.sample_live()
        self.assertIn("cpu_pct", snap)
        self.assertGreaterEqual(snap["cpu_pct"], 0.0)
        self.assertLessEqual(snap["cpu_pct"], 100.0)
        self.assertIn("mem_tot", snap)
        self.assertGreaterEqual(snap["mem_tot"], 0)
        self.assertIn("cpu_hist", snap)
        self.assertGreaterEqual(len(snap["cpu_hist"]), 1)
        self.assertIn("net_rx_kbps", snap)
        self.assertIn("net_tx_kbps", snap)

    def test_snapshot_thread_safe_copy(self):
        store = TelemetryStore(real_fastfetch_bin="true")
        store.sample_live()
        ff_data, live = store.snapshot()
        self.assertIsInstance(ff_data, dict)
        self.assertIsInstance(live, dict)


if __name__ == "__main__":
    unittest.main()
