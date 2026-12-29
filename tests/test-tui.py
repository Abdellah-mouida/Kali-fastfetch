import io
import os
import re
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(__file__)), "scripts"))

from dashboard import ANSI_RE, vis_width  # noqa: E402
from telemetry import TelemetryStore, sparkline  # noqa: E402
from tui import TuiState, prelaunch_notice, read_key, render_frame  # noqa: E402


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


class TestTuiRendering(unittest.TestCase):
    def _sample_state(self, **overrides):
        store = TelemetryStore(real_fastfetch_bin="true")
        live = store.sample_live()
        ff_data = {
            "Title": {"userName": "kali", "hostName": "workstation", "userId": 1000},
            "OS": {"prettyName": "Kali GNU/Linux Rolling", "name": "Kali"},
            "Kernel": {"name": "Linux", "release": "7.2.15+kali-amd64", "architecture": "x86_64"},
            "Uptime": {"uptime": 3600000},
            "Host": {"family": "ThinkPad", "name": "X1"},
            "DE": {"prettyName": "GNOME", "version": "50"},
            "WM": {"prettyName": "Mutter", "protocolName": "Wayland"},
            "Shell": {"prettyName": "zsh", "version": "5.9"},
            "CPU": {"cpu": "Intel Core i7", "cores": {"logical": 8}},
            "CPUUsage": [24.0, 30.0],
            "GPU": [{"vendor": "Intel", "name": "Iris"}],
            "Memory": {"used": 4 * 1024**3, "total": 16 * 1024**3},
            "Swap": [{"used": 0, "total": 4 * 1024**3}],
            "Disk": [{"mountpoint": "/", "filesystem": "ext4", "bytes": {"total": 200 * 1024**3, "free": 100 * 1024**3}}],
            "Battery": [{"capacity": 88.0, "status": ["Discharging"]}],
            "LocalIp": [{"name": "wlan0", "ipv4": "192.168.1.50/24", "defaultRoute": True}],
            "Terminal": {"prettyName": "GNOME Terminal"},
            "Display": [{"output": {"width": 1920, "height": 1080, "refreshRate": 60}}],
            "Theme": {"theme2": "Kali-Dark"},
            "Icons": {"icons2": "Flat-Remix-Blue-Dark"},
            "Packages": {"all": 3200},
        }
        root = os.path.dirname(os.path.dirname(__file__))
        st = TuiState(
            share_dir=root,
            color_mode="truecolor",
            icon_mode="nerd",
            logo_scheme="gradient",
            theme="cyber",
            show_ip=False,
            ff_data=ff_data,
            live=live,
        )
        for k, v in overrides.items():
            setattr(st, k, v)
        return st

    def test_prelaunch_notice_copy_and_immediate_q_abort(self):
        r_fd, w_fd = os.pipe()
        buf = io.StringIO()
        try:
            os.write(w_fd, b"q")
            os.close(w_fd)
            w_fd = -1
            proceed = prelaunch_notice(timeout_s=0.3, stream=buf, in_fd=r_fd)
        finally:
            if w_fd != -1:
                os.close(w_fd)
            os.close(r_fd)
        self.assertFalse(proceed)
        out = buf.getvalue()
        for expected in (
            "KALI FASTFETCH V3",
            "Animated Cybersecurity Dashboard",
            "Press Q at any time to quit and return to your terminal.",
            "Initializing...",
        ):
            self.assertIn(expected, out)

    def test_read_key_distinguishes_esc_and_arrow(self):
        r_fd, w_fd = os.pipe()
        try:
            os.write(w_fd, b"\x1b")
            k1 = read_key(r_fd, timeout=0.05)
            self.assertEqual(k1, "ESC")

            os.write(w_fd, b"\x1b[A")
            k2 = read_key(r_fd, timeout=0.05)
            self.assertEqual(k2, "UP")
        finally:
            os.close(r_fd)
            os.close(w_fd)

    def test_render_frame_responsive_sizes_never_exceed_viewport(self):
        st = self._sample_state()
        for cols, rows in [(160, 44), (115, 28), (78, 30), (50, 20)]:
            lines = render_frame(cols, rows, st)
            self.assertEqual(len(lines), rows, f"Height mismatch at {cols}x{rows}")
            for ln in lines:
                self.assertLessEqual(vis_width(ln), cols, f"Overflow at {cols}x{rows}: {ANSI_RE.sub('', ln)!r}")

    def test_animated_view_has_three_panes_and_subtle_dim_footer(self):
        st = self._sample_state(mode="animated")
        lines = render_frame(160, 44, st)
        plain = "\n".join(ANSI_RE.sub("", ln) for ln in lines)
        for marker in ("KALI FASTFETCH V3", "CYBER OPERATIONS", "TOPOLOGY", "HEX", "SYSTEM", "HARDWARE"):
            self.assertIn(marker, plain)
        footer_raw = lines[-1]
        footer_plain = ANSI_RE.sub("", footer_raw)
        self.assertIn("q quit · n normal · space pause · h help", footer_plain)
        self.assertIn("\x1b[2;", footer_raw)

    def test_normal_view_and_help_overlay(self):
        st_norm = self._sample_state(mode="normal")
        lines_norm = render_frame(120, 34, st_norm)
        self.assertEqual(len(lines_norm), 34)
        plain_norm = "\n".join(ANSI_RE.sub("", ln) for ln in lines_norm)
        self.assertIn("[01]", plain_norm)
        self.assertIn("[04]", plain_norm)
        self.assertIn("a animated", ANSI_RE.sub("", lines_norm[-1]))
        self.assertIn("q quit", ANSI_RE.sub("", lines_norm[-1]))

        st_help = self._sample_state(mode="animated", show_help=True)
        lines_help = render_frame(120, 34, st_help)
        self.assertEqual(len(lines_help), 34)
        plain_help = "\n".join(ANSI_RE.sub("", ln) for ln in lines_help)
        for key_hint in ("Quit", "Normal View", "Animated View", "Pause", "Refresh", "Help", "Esc"):
            self.assertIn(key_hint, plain_help)


if __name__ == "__main__":
    unittest.main()
