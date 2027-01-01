import io
import os
import re
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(__file__)), "scripts"))

from dashboard import ANSI_RE, Stylist, build_console_panel, render_circular_gauge, vis_width  # noqa: E402
from telemetry import TelemetryStore, format_rate, sparkline  # noqa: E402
from tui import TuiState, load_dragon_assets, prelaunch_notice, read_key, render_frame  # noqa: E402


class TestTelemetry(unittest.TestCase):
    def test_sparkline_width_and_bounds(self):
        s = sparkline([0.0, 50.0, 100.0], 10, ascii_mode=False)
        self.assertEqual(len(s), 10)
        self.assertEqual(sparkline([], 6, ascii_mode=True), "." * 6)
        s_asc = sparkline([10.0, 90.0], 4, ascii_mode=True)
        self.assertEqual(len(s_asc), 4)

    def test_format_rate_units(self):
        self.assertEqual(format_rate(512.0), "512 B/s")
        self.assertEqual(format_rate(2048.0), "2.0 KB/s")
        self.assertEqual(format_rate(3.5 * 1024 * 1024), "3.50 MB/s")

    def test_telemetry_sample_live_returns_real_keys(self):
        store = TelemetryStore(real_fastfetch_bin="true")
        snap = store.sample_live()
        self.assertIn("cpu_pct", snap)
        self.assertGreaterEqual(snap["cpu_pct"], 0.0)
        self.assertLessEqual(snap["cpu_pct"], 100.0)
        self.assertIn("mem_tot", snap)
        self.assertGreaterEqual(snap["mem_tot"], 0)
        self.assertIn("net_rx_bps", snap)
        self.assertIn("net_tx_bps", snap)
        self.assertIn("net_connected", snap)
        self.assertIn("disk_tot", snap)
        self.assertIn("gpu_util_pct", snap)
        self.assertIn("gpu_temp_c", snap)
        self.assertIn("temp_c", snap)
        if snap["temp_c"] is not None:
            self.assertGreater(snap["temp_c"], 0.0)
            self.assertLess(snap["temp_c"], 130.0)

    def test_snapshot_thread_safe_copy(self):
        store = TelemetryStore(real_fastfetch_bin="true")
        store.sample_live()
        ff_data, live = store.snapshot()
        self.assertIsInstance(ff_data, dict)
        self.assertIsInstance(live, dict)


class TestCircularGaugeAndDashboard(unittest.TestCase):
    def test_circular_gauge_proportional_braille_fill_and_consistent_dimensions(self):
        st = Stylist("truecolor", "cyber", "nerd")
        g0 = render_circular_gauge(0.0, "RAM", st, kind="memory")
        g50 = render_circular_gauge(50.0, "RAM", st, kind="memory")
        g100 = render_circular_gauge(100.0, "RAM", st, kind="memory")
        self.assertEqual(len(g0), 4)
        self.assertEqual(len(g50), 4)
        self.assertEqual(len(g100), 4)
        self.assertEqual({vis_width(ln) for ln in g0}, {vis_width(ln) for ln in g100})

        p0 = "\n".join(ANSI_RE.sub("", ln) for ln in g0)
        p50 = "\n".join(ANSI_RE.sub("", ln) for ln in g50)
        p100 = "\n".join(ANSI_RE.sub("", ln) for ln in g100)
        self.assertIn("0%", p0)
        self.assertIn("50%", p50)
        self.assertIn("100%", p100)
        # Braille dot count increases monotonically from 0% -> 50% -> 100%
        dots = lambda s: sum(bin(ord(c) - 0x2800).count("1") for c in s if 0x2800 <= ord(c) <= 0x28FF)
        self.assertLess(dots(p0), dots(p50))
        self.assertLess(dots(p50), dots(p100))

    def test_static_console_has_three_consolidated_sections_bold_labels_and_no_bars(self):
        st = Stylist("truecolor", "cyber", "nerd")
        ff_data = {
            "Title": {"userName": "kali", "hostName": "workstation", "userId": 1000},
            "OS": {"prettyName": "Kali GNU/Linux Rolling", "name": "Kali"},
            "Kernel": {"name": "Linux", "release": "7.2.15+kali-amd64", "architecture": "x86_64"},
            "Uptime": {"uptime": 3600000},
            "DE": {"prettyName": "GNOME", "version": "50"},
            "WM": {"prettyName": "Mutter", "protocolName": "Wayland"},
            "Shell": {"prettyName": "zsh", "version": "5.9"},
            "CPU": {"cpu": "Intel Core i7", "cores": {"logical": 8}},
            "CPUUsage": [24.0],
            "GPU": [{"vendor": "Intel", "name": "Iris"}],
            "Memory": {"used": 4 * 1024**3, "total": 16 * 1024**3},
            "Swap": [{"used": 1 * 1024**3, "total": 4 * 1024**3}],
            "Disk": [{"mountpoint": "/", "filesystem": "ext4", "bytes": {"total": 200 * 1024**3, "free": 100 * 1024**3}}],
            "Battery": [{"capacity": 88.0, "status": ["Discharging"]}],
            "LocalIp": [{"name": "wlan0", "ipv4": "192.168.1.50/24", "defaultRoute": True}],
        }
        panel = build_console_panel(ff_data, 72, st, show_ip=False)
        raw = "\n".join(panel)
        plain = ANSI_RE.sub("", raw)
        for sec in ("SYSTEM", "HARDWARE", "NETWORK"):
            self.assertIn(sec, plain)
        self.assertNotIn("ENVIRONMENT", plain)
        self.assertNotIn("KALI LIVE", plain)
        # No rectangular bar glyphs
        for rect_ch in ("█", "▓", "▒", "░", "◆", "◈", "◇"):
            self.assertNotIn(rect_ch, plain)
        # Bold ANSI codes present on section titles and labels
        self.assertIn("\x1b[1;", raw)


class TestTuiRendering(unittest.TestCase):
    def _sample_state(self, **overrides):
        store = TelemetryStore(real_fastfetch_bin="true")
        live = store.sample_live()
        live.update({
            "cpu_pct": 28.0,
            "mem_used": 4 * 1024**3,
            "mem_tot": 16 * 1024**3,
            "mem_pct": 25.0,
            "swap_used": 512 * 1024**2,
            "swap_tot": 4 * 1024**3,
            "swap_pct": 12.5,
            "disk_used": 50 * 1024**3,
            "disk_avail": 150 * 1024**3,
            "disk_tot": 200 * 1024**3,
            "disk_pct": 25.0,
            "net_iface": "wlan0",
            "net_connected": True,
            "net_link_desc": "WIFI 84% (-52 dBm)",
            "net_rx_bps": 2048.0,
            "net_tx_bps": 512.0,
            "temp_c": 45.0,
        })
        ff_data = {
            "Title": {"userName": "kali", "hostName": "workstation", "userId": 1000},
            "OS": {"prettyName": "Kali GNU/Linux Rolling", "name": "Kali"},
            "Kernel": {"name": "Linux", "release": "7.2.15+kali-amd64", "architecture": "x86_64"},
            "Uptime": {"uptime": 3600000},
            "DE": {"prettyName": "GNOME", "version": "50"},
            "WM": {"prettyName": "Mutter", "protocolName": "Wayland"},
            "Shell": {"prettyName": "zsh", "version": "5.9"},
            "CPU": {"cpu": "Intel Core i7", "cores": {"logical": 8}},
            "CPUUsage": [28.0],
            "GPU": [{"vendor": "Intel", "name": "Iris"}],
            "Memory": {"used": 4 * 1024**3, "total": 16 * 1024**3},
            "Swap": [{"used": 512 * 1024**2, "total": 4 * 1024**3}],
            "Disk": [{"mountpoint": "/", "filesystem": "ext4", "bytes": {"total": 200 * 1024**3, "free": 150 * 1024**3}}],
            "Battery": [{"capacity": 88.0, "status": ["Discharging"]}],
            "LocalIp": [{"name": "wlan0", "ipv4": "192.168.1.50/24", "defaultRoute": True}],
        }
        root = os.path.dirname(os.path.dirname(__file__))
        d_full, d_compact = load_dragon_assets(root)
        st = TuiState(
            share_dir=root,
            color_mode="truecolor",
            icon_mode="nerd",
            logo_scheme="gradient",
            theme="cyber",
            show_ip=False,
            ff_data=ff_data,
            live=live,
            dragon_full=d_full,
            dragon_compact=d_compact,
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
            "KALI FASTFETCH V3.2.3",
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
        for cols, rows in [(160, 46), (115, 34), (80, 32), (52, 22)]:
            lines = render_frame(cols, rows, st)
            self.assertEqual(len(lines), rows, f"Height mismatch at {cols}x{rows}")
            for ln in lines:
                self.assertLessEqual(vis_width(ln), cols, f"Overflow at {cols}x{rows}: {ANSI_RE.sub('', ln)!r}")

    def test_single_centered_dashboard_layout_no_dividers_no_bars_bottom_clock(self):
        st = self._sample_state()
        lines = render_frame(160, 46, st)
        plain_lines = [ANSI_RE.sub("", ln) for ln in lines]
        plain = "\n".join(plain_lines)

        # Consolidated 3 sections only
        for sec in ("SYSTEM", "HARDWARE", "NETWORK"):
            self.assertIn(sec, plain)
        for forbidden in ("CYBER OPERATIONS", "ENVIRONMENT", "KALI LIVE", "ANIM PAUSED", "a animated", "space pause", "n normal"):
            self.assertNotIn(forbidden, plain)

        # No rectangular progress bars anywhere
        for rect_ch in ("▓", "▒", "░", "◆", "◈", "◇"):
            self.assertNotIn(rect_ch, plain)

        # No decorative horizontal rules or divider lines around logo
        for ln in plain_lines:
            self.assertNotIn("━━━", ln)
            self.assertNotIn("───", ln)

        # Every key/value row shares the exact same separator column and bold labels
        kv_lines = [ln for ln in plain_lines if "│" in ln]
        self.assertGreaterEqual(len(kv_lines), 14)
        sep_cols = {ln.index("│") for ln in kv_lines}
        self.assertEqual(len(sep_cols), 1, f"Separator columns misaligned: {sep_cols}")

        # Bottom-centered large clock (3 rows above footer, no YYYY-MM-DD date)
        self.assertNotRegex(plain, r"\d{4}-\d{2}-\d{2}")
        clock_band = plain_lines[-5:-2]
        self.assertTrue(any(any(ch in ln for ch in ("█", "▀", "▄")) for ln in clock_band), "Expected large bottom clock")
        for cln in clock_band:
            if cln.strip():
                l_sp = len(cln) - len(cln.lstrip(" "))
                r_sp = len(cln) - len(cln.rstrip(" "))
                self.assertLessEqual(abs(l_sp - r_sp), 2, f"Bottom clock not horizontally centered: {cln!r}")

        # Top breathing padding & dim footer with only preserved controls
        self.assertEqual(plain_lines[0].strip(), "")
        footer_raw = lines[-1]
        footer_plain = ANSI_RE.sub("", footer_raw)
        self.assertIn("r refresh", footer_plain)
        self.assertIn("h help", footer_plain)
        self.assertIn("q quit", footer_plain)
        self.assertIn("\x1b[2;", footer_raw)

    def test_neon_logo_flows_smoothly_between_consecutive_ticks(self):
        st0 = self._sample_state(tick=0)
        st1 = self._sample_state(tick=1)
        st2 = self._sample_state(tick=2)
        l0 = render_frame(160, 46, st0)
        l1 = render_frame(160, 46, st1)
        l2 = render_frame(160, 46, st2)
        self.assertNotEqual(l0[:-1], l1[:-1], "Logo must visibly animate between consecutive frames")
        self.assertNotEqual(l1[:-1], l2[:-1], "Logo must keep flowing smoothly on every frame")

    def test_help_overlay_only_lists_preserved_controls(self):
        st_help = self._sample_state(show_help=True)
        lines_help = render_frame(120, 34, st_help)
        self.assertEqual(len(lines_help), 34)
        plain_help = "\n".join(ANSI_RE.sub("", ln) for ln in lines_help)
        for key_hint in ("Full-Screen", "Quit", "Refresh", "Help", "Esc", "Layout: Centered"):
            self.assertIn(key_hint, plain_help)
        for removed in ("Animated View", "Normal View", "Pause", "Space"):
            self.assertNotIn(removed, plain_help)

        st_full_help = self._sample_state(show_help=True, fullscreen=True)
        plain_full_help = "\n".join(ANSI_RE.sub("", ln) for ln in render_frame(120, 34, st_full_help))
        self.assertIn("Layout: Full-Screen", plain_full_help)

    def test_clock_digit_one_fixed_width_and_transitions(self):
        from tui import render_large_clock

        st = Stylist("truecolor", "cyber", "nerd")
        transitions = [
            "00:00:01", "00:00:09", "00:00:10", "00:00:11",
            "00:00:19", "00:00:20", "00:00:59", "00:01:00",
            "01:11:11", "11:11:11", "23:59:51",
        ]
        for cols in (50, 51, 80, 160):
            ref_rows = [ANSI_RE.sub("", r) for r in render_large_clock("00:00:00", cols, st)]
            base_margin = len(ref_rows[2]) - len(ref_rows[2].lstrip(" "))
            for hms in transitions:
                plain = [ANSI_RE.sub("", r) for r in render_large_clock(hms, cols, st)]
                self.assertEqual(len(plain), 3)
                self.assertTrue(all(len(p) == cols for p in plain), f"Row width mismatch for {hms} at cols={cols}")
                # Row 2 base ("▀▀▀") always starts at exact same left margin regardless of digits
                self.assertEqual(len(plain[2]) - len(plain[2].lstrip(" ")), base_margin)
                # Rightmost seconds digit ("1") must stay aligned directly over its row-2 base (offset +24..+27)
                if hms.endswith("1"):
                    self.assertEqual(plain[0][base_margin + 24 : base_margin + 27], "▄█ ")
                    self.assertEqual(plain[1][base_margin + 24 : base_margin + 27], " █ ")
                    self.assertEqual(plain[2][base_margin + 24 : base_margin + 27], "▀▀▀")

    def test_fullscreen_mode_expands_across_viewport_and_keeps_centered_clock(self):
        st_centered = self._sample_state(fullscreen=False)
        st_full = self._sample_state(fullscreen=True)
        for cols, rows in [(200, 48), (150, 40), (115, 32), (80, 28)]:
            c_lines = render_frame(cols, rows, st_centered)
            f_lines = render_frame(cols, rows, st_full)
            self.assertEqual(len(f_lines), rows)
            for ln in f_lines:
                self.assertLessEqual(vis_width(ln), cols)
            f_plain = [ANSI_RE.sub("", ln) for ln in f_lines]
            c_plain = [ANSI_RE.sub("", ln) for ln in c_lines]
            joined = "\n".join(f_plain)
            for sec in ("SYSTEM", "HARDWARE", "NETWORK"):
                self.assertIn(sec, joined)
            # Bottom clock remains horizontally centered
            clock_band = f_plain[-5:-2]
            self.assertTrue(any(any(ch in ln for ch in ("█", "▀", "▄")) for ln in clock_band))
            for cln in clock_band:
                if cln.strip():
                    l_sp = len(cln) - len(cln.lstrip(" "))
                    r_sp = len(cln) - len(cln.rstrip(" "))
                    self.assertLessEqual(abs(l_sp - r_sp), 2)
            # Full-Screen uses the available viewport edges rather than centering with wide margins
            def _span(lines_in):
                ls = [len(ln) - len(ln.lstrip(" \u2800")) for ln in lines_in if ln.strip(" \u2800")]
                rs = [len(ln.rstrip(" \u2800")) for ln in lines_in if ln.strip(" \u2800")]
                return (min(ls), max(rs), max(rs) - min(ls)) if (ls and rs) else (0, 0, 0)
            f_min, _f_max, f_span = _span(f_plain[:-5])
            _c_min, _c_max, c_span = _span(c_plain[:-5])
            self.assertLessEqual(f_min, 4)
            if cols >= 165:
                self.assertGreater(f_span, c_span + 15)


if __name__ == "__main__":
    unittest.main()
