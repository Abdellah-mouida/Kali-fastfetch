#!/usr/bin/env python3
"""Kali Fastfetch V3.2.4 — Consolidated Console Renderer & Circular Gauges.

Renders Fastfetch JSON telemetry and local Linux sysfs/procfs probes with:
- Deep Violet -> Dark Purple -> Dark Indigo -> Midnight Blue -> Electric Blue -> Cyan
- Three consolidated sections: SYSTEM, HARDWARE, NETWORK (no divider clutter)
- Bold section headings and bold specification labels aligned to one separator column
- Reusable Braille circular utilization gauges (zero rectangular progress bars)
- Clean negative-space separation and top/bottom vertical breathing padding
"""

import json
import math
import os
import re
import sys
import unicodedata

ANSI_RE = re.compile(r"\x1b\[[0-9;]*m")

# Primary Kali Logo Gradient: Deep Violet -> Dark Purple -> Dark Indigo -> Midnight Blue -> Electric Blue -> Cyan
LOGO_GRADIENT_STOPS = [
    (59, 21, 120),   # Deep violet    #3B1578
    (91, 33, 182),   # Dark purple    #5B21B6
    (49, 46, 129),   # Dark indigo    #312E81
    (29, 64, 158),   # Midnight blue  #1D409E
    (54, 123, 245),  # Electric blue  #367BF5
    (0, 215, 255),   # Cyan highlight #00D7FF
]

# Luminous Heading Spectrum: Electric Blue -> Violet -> Magenta -> Crimson Accent
HEADING_STOPS = [
    (0, 215, 255),   # Cyan highlight  #00D7FF
    (54, 123, 245),  # Electric blue   #367BF5
    (139, 92, 246),  # Luminous violet #8B5CF6
    (217, 70, 239),  # Magenta         #D946EF
    (225, 29, 72),   # Crimson accent  #E11D48
]

PALETTE = {
    "deep_violet": (59, 21, 120),    # #3B1578
    "dark_purple": (91, 33, 182),    # #5B21B6
    "dark_indigo": (49, 46, 129),    # #312E81
    "midnight_blue": (29, 64, 158),  # #1D409E
    "kali_blue": (54, 123, 245),     # #367BF5
    "violet": (139, 92, 246),        # #8B5CF6
    "magenta": (217, 70, 239),       # #D946EF
    "crimson": (225, 29, 72),        # #E11D48
    "cyan": (0, 215, 255),           # #00D7FF
    "white": (240, 246, 255),        # #F0F6FF
    "light_gray": (186, 200, 220),   # #BAC8DC
    "muted": (146, 165, 192),        # #92A5C0
    "dim_track": (56, 62, 102),      # #383E66
    "rule": (58, 74, 108),           # #3A4A6C
    "green": (50, 213, 131),         # #32D583
    "yellow": (255, 181, 71),        # #FFB547
    "red": (255, 90, 112),           # #FF5A70
}

ICONS = {
    "nerd": {
        "system": "󰣇",
        "hardware": "󰻠",
        "network": "󰖟",
        "user": "󰀄",
        "kernel": "󰒋",
        "uptime": "󰥔",
        "desktop": "󰇄",
        "shell": "󰆍",
        "cpu": "󰻠",
        "gpu": "󰢮",
        "ram": "󰍛",
        "swap": "󰾴",
        "disk": "󰋊",
        "thermal": "󰔏",
        "battery": "󰁹",
        "iface": "󰖟",
        "wifi": "󰤨",
        "download": "󰇚",
        "upload": "󰕒",
        "ip": "󰩟",
    },
    "unicode": {
        "system": "✦",
        "hardware": "⚙",
        "network": "⇄",
        "user": "●",
        "kernel": "◎",
        "uptime": "◷",
        "desktop": "▤",
        "shell": "▸",
        "cpu": "◎",
        "gpu": "◉",
        "ram": "◐",
        "swap": "◑",
        "disk": "◫",
        "thermal": "☼",
        "battery": "⏻",
        "iface": "⇄",
        "wifi": "◉",
        "download": "↓",
        "upload": "↑",
        "ip": "◎",
    },
    "ascii": {
        "system": "",
        "hardware": "",
        "network": "",
        "user": "[U]",
        "kernel": "[K]",
        "uptime": "[T]",
        "desktop": "[D]",
        "shell": "[$]",
        "cpu": "[C]",
        "gpu": "[G]",
        "ram": "[M]",
        "swap": "[W]",
        "disk": "[S]",
        "thermal": "[F]",
        "battery": "[B]",
        "iface": "[N]",
        "wifi": "[~]",
        "download": "[v]",
        "upload": "[^]",
        "ip": "[@]",
    },
}


def char_width(ch: str) -> int:
    """Return terminal cell width for a single Unicode character."""
    cp = ord(ch)
    if cp == 0 or unicodedata.combining(ch):
        return 0
    if cp < 32 or (0x7F <= cp < 0xA0):
        return 0
    # Nerd Font PUA glyphs render in 1 cell in monospace terminal fonts
    if (0xE000 <= cp <= 0xF8FF) or (0xF0000 <= cp <= 0xFFFFD) or (0x100000 <= cp <= 0x10FFFD):
        return 1
    eaw = unicodedata.east_asian_width(ch)
    if eaw in ("W", "F"):
        return 2
    return 1


def vis_width(s: str) -> int:
    """Compute terminal display width ignoring ANSI SGR escape sequences."""
    plain = ANSI_RE.sub("", s)
    return sum(char_width(ch) for ch in plain)


def pad_vis(s: str, target_w: int) -> str:
    w = vis_width(s)
    if w >= target_w:
        return s
    return s + (" " * (target_w - w))


def truncate_plain(s: str, max_w: int, unicode_ok: bool = True) -> str:
    if max_w <= 0:
        return ""
    plain = ANSI_RE.sub("", s)
    if vis_width(plain) <= max_w:
        return s
    ell = "…" if (unicode_ok and max_w > 3) else "."
    ell_w = char_width(ell)
    budget = max(0, max_w - ell_w)
    out = []
    acc = 0
    for ch in plain:
        cw = char_width(ch)
        if acc + cw > budget:
            break
        out.append(ch)
        acc += cw
    return "".join(out) + ell


def lerp(a: int, b: int, t: float) -> int:
    t = max(0.0, min(1.0, t))
    return int(a + (b - a) * t)


def sample_spectrum(t: float, stops=None) -> tuple[int, int, int]:
    stops = stops or LOGO_GRADIENT_STOPS
    t = max(0.0, min(1.0, t))
    if len(stops) == 1:
        return stops[0]
    scaled = t * (len(stops) - 1)
    idx = min(len(stops) - 2, int(scaled))
    u = scaled - idx
    c0, c1 = stops[idx], stops[idx + 1]
    return (lerp(c0[0], c1[0], u), lerp(c0[1], c1[1], u), lerp(c0[2], c1[2], u))


class Stylist:
    def __init__(self, color_mode: str, theme: str, icon_mode: str):
        self.color_mode = color_mode
        self.theme = theme
        self.icon_mode = icon_mode
        self.ascii_mode = icon_mode == "ascii"

    def dim(self, text: str, rgb=None) -> str:
        if self.color_mode == "none" or not text:
            return text
        if self.color_mode == "truecolor":
            r, g, b = rgb or (84, 80, 134)
            return f"\x1b[2;38;2;{r};{g};{b}m{text}\x1b[0m"
        if self.color_mode == "256":
            return f"\x1b[2;38;5;60m{text}\x1b[0m"
        return f"\x1b[2;37m{text}\x1b[0m"

    def fg(self, rgb, bold: bool = False) -> str:
        if self.color_mode == "none":
            return ""
        r, g, b = rgb
        prefix = "1;" if bold else ""
        if self.color_mode == "truecolor":
            return f"\x1b[{prefix}38;2;{r};{g};{b}m"
        if self.color_mode == "256":
            return f"\x1b[{prefix}38;5;{self._to_256(r, g, b)}m"
        return f"\x1b[{prefix}{self._to_ansi(r, g, b)}m"

    def rst(self) -> str:
        return "" if self.color_mode == "none" else "\x1b[0m"

    def paint(self, text: str, rgb, bold: bool = False) -> str:
        if self.color_mode == "none" or not text:
            return text
        return f"{self.fg(rgb, bold)}{text}{self.rst()}"

    def gradient_text(self, text: str, stops=None, bold: bool = False) -> str:
        if self.color_mode == "none" or not text:
            return text
        if self.color_mode != "truecolor":
            mid = sample_spectrum(0.45, stops)
            return self.paint(text, mid, bold=bold)
        n = len(text)
        parts = []
        last_rgb = None
        for i, ch in enumerate(text):
            if ch == " ":
                parts.append(ch)
                continue
            t = i / max(1, n - 1)
            rgb = sample_spectrum(t, stops)
            if rgb != last_rgb:
                parts.append(self.fg(rgb, bold=bold))
                last_rgb = rgb
            parts.append(ch)
        if last_rgb is not None:
            parts.append(self.rst())
        return "".join(parts)

    @staticmethod
    def _to_256(r: int, g: int, b: int) -> int:
        if r > 200 and g < 80 and b < 110:
            return 197
        if r > 180 and b > 200 and g < 120:
            return 165
        if r < 70 and g < 50 and b >= 110:
            return 54
        if r < 50 and g < 90 and b >= 140:
            return 19
        if r > 120 and b > 210 and g < 150:
            return 135
        if r < 40 and g > 180:
            return 45
        if r < 90 and b > 200:
            return 33
        if g > 190 and r < 80:
            return 48
        if r > 200 and g > 150 and b < 120:
            return 215
        if r > 200 and g < 120:
            return 204
        if r > 210 and g > 210:
            return 255
        if r > 160 and g > 180:
            return 251
        if r < 85 and g < 95:
            return 239
        return 103

    @staticmethod
    def _to_ansi(r: int, g: int, b: int) -> int:
        if r > 180 and g < 100 and b < 110:
            return 91
        if r > 120 and b > 150 and g < 150:
            return 95
        if r < 40 and g > 180:
            return 96
        if r < 90 and b >= 120:
            return 94
        if g > 190 and r < 80:
            return 92
        if r > 200 and g > 150 and b < 120:
            return 93
        if r > 200 and g < 120:
            return 91
        if r < 145 and g < 165 and b < 190:
            return 90 if r < 85 else 37
        return 97


def colorize_dragon(lines: list[str], scheme: str, stylist: Stylist) -> list[str]:
    """Colorize Kali dragon with Deep Violet -> Dark Purple -> Dark Indigo -> Midnight Blue -> Electric Blue -> Cyan."""
    if not lines:
        return []
    if stylist.color_mode == "none":
        return lines
    n = len(lines)
    w = max((len(ln) for ln in lines), default=1)
    out = []
    for y, line in enumerate(lines):
        ty = y / max(1, n - 1)
        if scheme == "cyan":
            out.append(stylist.paint(line, PALETTE["cyan"], bold=True))
            continue
        if scheme == "blue":
            out.append(stylist.paint(line, PALETTE["kali_blue"], bold=True))
            continue
        if scheme == "violet":
            out.append(stylist.paint(line, PALETTE["violet"], bold=True))
            continue
        if scheme == "mono":
            out.append(stylist.paint(line, PALETTE["white"], bold=True))
            continue

        if stylist.color_mode != "truecolor":
            rgb = sample_spectrum(ty, LOGO_GRADIENT_STOPS)
            out.append(stylist.paint(line, rgb, bold=(ty > 0.35)))
            continue

        parts = []
        last_rgb = None
        for x, ch in enumerate(line):
            if ch in (" ", "\u2800"):
                parts.append(ch)
                continue
            tx = x / max(1, w - 1)
            t = max(0.0, min(1.0, ty * 0.78 + tx * 0.22))
            rgb = sample_spectrum(t, LOGO_GRADIENT_STOPS)
            if rgb != last_rgb:
                parts.append(stylist.fg(rgb, bold=(t > 0.32)))
                last_rgb = rgb
            parts.append(ch)
        if last_rgb is not None:
            parts.append(stylist.rst())
        out.append("".join(parts))
    return out


def format_bytes(b: int) -> str:
    gib = b / (1024**3)
    if gib >= 100:
        return f"{gib:.0f} GiB"
    if gib >= 10:
        return f"{gib:.1f} GiB"
    if gib >= 1.0 or b == 0:
        return f"{gib:.2f} GiB"
    mib = b / (1024**2)
    return f"{mib:.0f} MiB"


def format_uptime(ms: int) -> str:
    sec = max(0, ms // 1000)
    days, rem = divmod(sec, 86400)
    hrs, rem = divmod(rem, 3600)
    mins = rem // 60
    if days > 0:
        return f"{days}d {hrs}h {mins}m"
    if hrs > 0:
        return f"{hrs}h {mins}m"
    return f"{mins}m"


def metric_palette(kind: str, pct: float):
    """Return (arc_gradient_stops, accent_rgb, pct_rgb) with intensity scaling per utilization."""
    if kind in ("memory", "swap"):
        if pct < 50:
            return (
                [PALETTE["dark_purple"], PALETTE["dark_indigo"], PALETTE["kali_blue"], PALETTE["cyan"]],
                PALETTE["cyan"],
                PALETTE["white"],
            )
        if pct < 80:
            return (
                [PALETTE["dark_purple"], PALETTE["violet"], PALETTE["kali_blue"], PALETTE["cyan"]],
                PALETTE["kali_blue"],
                PALETTE["cyan"],
            )
        if pct < 92:
            return (
                [PALETTE["violet"], PALETTE["magenta"], PALETTE["crimson"]],
                PALETTE["magenta"],
                PALETTE["yellow"],
            )
        return (
            [PALETTE["magenta"], PALETTE["crimson"], PALETTE["red"]],
            PALETTE["crimson"],
            PALETTE["red"],
        )

    if kind == "storage":
        if pct < 75:
            return (
                [PALETTE["dark_indigo"], PALETTE["midnight_blue"], PALETTE["kali_blue"], PALETTE["cyan"]],
                PALETTE["kali_blue"],
                PALETTE["white"],
            )
        if pct < 90:
            return (
                [PALETTE["dark_purple"], PALETTE["violet"], PALETTE["magenta"]],
                PALETTE["magenta"],
                PALETTE["yellow"],
            )
        return (
            [PALETTE["magenta"], PALETTE["crimson"], PALETTE["red"]],
            PALETTE["crimson"],
            PALETTE["red"],
        )

    if kind == "gpu":
        if pct < 60:
            return (
                [PALETTE["deep_violet"], PALETTE["dark_purple"], PALETTE["violet"], PALETTE["cyan"]],
                PALETTE["violet"],
                PALETTE["white"],
            )
        if pct < 85:
            return (
                [PALETTE["violet"], PALETTE["kali_blue"], PALETTE["magenta"]],
                PALETTE["magenta"],
                PALETTE["cyan"],
            )
        return (
            [PALETTE["magenta"], PALETTE["crimson"], PALETTE["red"]],
            PALETTE["crimson"],
            PALETTE["red"],
        )

    if kind == "power":
        if pct >= 60:
            return (
                [PALETTE["midnight_blue"], PALETTE["kali_blue"], PALETTE["cyan"]],
                PALETTE["green"],
                PALETTE["cyan"],
            )
        if pct >= 25:
            return (
                [PALETTE["dark_purple"], PALETTE["violet"], PALETTE["magenta"]],
                PALETTE["yellow"],
                PALETTE["yellow"],
            )
        return (
            [PALETTE["magenta"], PALETTE["crimson"], PALETTE["red"]],
            PALETTE["crimson"],
            PALETTE["red"],
        )

    # CPU load
    if pct < 45:
        return (
            [PALETTE["deep_violet"], PALETTE["dark_indigo"], PALETTE["kali_blue"], PALETTE["cyan"]],
            PALETTE["cyan"],
            PALETTE["white"],
        )
    if pct < 80:
        return (
            [PALETTE["dark_purple"], PALETTE["violet"], PALETTE["kali_blue"], PALETTE["magenta"]],
            PALETTE["violet"],
            PALETTE["cyan"],
        )
    return (
        [PALETTE["magenta"], PALETTE["crimson"], PALETTE["red"]],
        PALETTE["crimson"],
        PALETTE["red"],
    )


def render_circular_gauge(
    pct: float | None,
    label: str,
    stylist: Stylist,
    kind: str = "memory",
    prominent: bool = False,
    large: bool = False,
) -> list[str]:
    """Reusable circular consumption indicator (4 rows standard, or 6 rows when large=True).

    Truecolor/Unicode renders a 6x3 (12x12 dot) or 10x5 (20x20 dot) Braille dot-matrix ring
    with thin empty track (`0%`), smooth clockwise proportional arc (`1..99%`), full luminous
    ring (`100%`), exact percentage centered inside the ring, and a bold label underneath.
    ASCII mode renders a compact circular parenthesized gauge without rectangular bars.
    """
    pct_val = 0.0 if pct is None else max(0.0, min(100.0, float(pct)))
    stops, accent_rgb, pct_rgb = metric_palette(kind, pct_val)
    center_txt = " N/A" if pct is None else f"{int(round(pct_val)):3d}%"
    w_cells, h_cells = (10, 5) if large else (6, 3)
    lbl_txt = label[:w_cells].center(w_cells)

    if stylist.ascii_mode:
        ring_w = 9 if large else 7
        if pct is None:
            arc_top, arc_bot = ("  .---.  ", "  '---'  ") if large else (" .---. ", " '---' ")
        else:
            filled = int(round((pct_val / 100.0) * 6))
            top_dots = "*" * min(3, filled) + "." * max(0, 3 - filled)
            bot_dots = "*" * max(0, filled - 3) + "." * max(0, 6 - max(3, filled))
            arc_top = f" .{top_dots}. ".center(ring_w)
            arc_bot = f" '{bot_dots}' ".center(ring_w)
        mid = f"( {center_txt[:4]} )".center(ring_w) if large else f"({center_txt[:4]}) "
        lbl_a = label[:ring_w].center(ring_w)
        if large:
            return [
                pad_vis(arc_top, ring_w),
                pad_vis(" /     \\ ", ring_w),
                pad_vis(mid, ring_w),
                pad_vis(" \\     / ", ring_w),
                pad_vis(arc_bot, ring_w),
                pad_vis(lbl_a, ring_w),
            ]
        return [
            pad_vis(arc_top, ring_w),
            pad_vis(mid, ring_w),
            pad_vis(arc_bot, ring_w),
            pad_vis(lbl_a, ring_w),
        ]

    px_w, px_h = w_cells * 2, h_cells * 4
    cx, cy = (px_w - 1) / 2.0, (px_h - 1) / 2.0
    r_outer = min(cx, cy) + 0.2
    r_track_in = r_outer - (1.15 if large else 0.85)
    r_fill_in = r_outer - ((3.1 if prominent else 2.7) if large else (2.35 if prominent else 2.15))
    dot_bits = (
        (0, 0, 0x01), (0, 1, 0x02), (0, 2, 0x04), (0, 3, 0x40),
        (1, 0, 0x08), (1, 1, 0x10), (1, 2, 0x20), (1, 3, 0x80),
    )

    mid_row = h_cells // 2
    txt_c0 = (w_cells - 4) // 2
    txt_c1 = txt_c0 + 3
    track_rgb = PALETTE["dark_indigo"] if prominent else PALETTE["dim_track"]
    rows: list[str] = []
    for cy_c in range(h_cells):
        parts: list[str] = []
        for cx_c in range(w_cells):
            if cy_c == mid_row and txt_c0 <= cx_c <= txt_c1:
                ch = center_txt[cx_c - txt_c0]
                col = PALETTE["muted"] if pct is None else pct_rgb
                parts.append(stylist.paint(ch, col, bold=(pct is not None)))
                continue

            mask = 0
            filled_hits = 0
            cell_ang_sum = 0.0
            for dx, dy, bit in dot_bits:
                x = cx_c * 2 + dx
                y = cy_c * 4 + dy
                dist = math.hypot(x - cx, y - cy)
                ang = (math.atan2(x - cx, -(y - cy)) / (2.0 * math.pi)) % 1.0
                is_filled = (pct is not None) and (pct_val >= 99.5 or (pct_val > 0.0 and ang <= pct_val / 100.0))
                if is_filled and (r_fill_in <= dist <= r_outer):
                    mask |= bit
                    filled_hits += 1
                    cell_ang_sum += ang
                elif (not is_filled) and (r_track_in <= dist <= r_outer):
                    mask |= bit

            if mask == 0:
                parts.append(" ")
            elif filled_hits > 0:
                avg_ang = cell_ang_sum / filled_hits
                t_col = min(1.0, (avg_ang / max(0.01, pct_val / 100.0)) * 0.75 + (pct_val / 100.0) * 0.25)
                rgb = sample_spectrum(t_col, stops)
                parts.append(stylist.paint(chr(0x2800 + mask), rgb, bold=True))
            else:
                parts.append(stylist.paint(chr(0x2800 + mask), track_rgb, bold=False))
        rows.append("".join(parts))

    lbl_col = PALETTE["cyan"] if prominent else accent_rgb
    rows.append(stylist.paint(lbl_txt, lbl_col, bold=True))
    return rows


def render_circular_gauge_cluster(
    gauges: list[tuple[str, float | None, str, bool]],
    avail_w: int,
    stylist: Stylist,
    indent: str = "  ",
    large: bool = False,
    max_gap: int = 5,
) -> list[str]:
    """Arrange consistent circular gauges horizontally (wrapping cleanly if needed)."""
    if not gauges:
        return []
    blocks = [
        render_circular_gauge(pct, lbl, stylist, kind=kind, prominent=prom, large=large)
        for lbl, pct, kind, prom in gauges
    ]
    blk_w = max(vis_width(b[0]) for b in blocks)
    blk_h = len(blocks[0])
    indent_w = vis_width(indent)
    usable = max(blk_w, avail_w - indent_w)

    # Fit as many gauges per row as possible with >=2 spaces gap
    per_row = len(blocks)
    while per_row > 1 and (per_row * blk_w + (per_row - 1) * 2) > usable:
        per_row -= 1

    out: list[str] = []
    for start in range(0, len(blocks), per_row):
        chunk = blocks[start : start + per_row]
        if len(chunk) > 1:
            gap_w = min(max_gap, max(2, (usable - len(chunk) * blk_w) // max(1, len(chunk) - 1)))
        else:
            gap_w = 0
        gap = " " * gap_w
        for r in range(blk_h):
            out.append(indent + gap.join(pad_vis(b[r], blk_w) for b in chunk))
        if start + per_row < len(blocks):
            out.append("")
    return out


def extract_data(ff_json: list[dict]) -> dict:
    data = {}
    for entry in ff_json:
        t = entry.get("type")
        if t and "result" in entry:
            data[t] = entry["result"]
    return data


def probe_network_details(ifname: str) -> tuple[str, str]:
    if not ifname:
        return ("No active link", "DISCONNECTED")

    operstate = "unknown"
    op_path = f"/sys/class/net/{ifname}/operstate"
    if os.path.isfile(op_path):
        try:
            with open(op_path, "r", encoding="utf-8") as fh:
                operstate = fh.read().strip().lower()
        except OSError:
            pass

    if os.path.isdir(f"/sys/class/net/{ifname}/wireless"):
        try:
            with open("/proc/net/wireless", "r", encoding="utf-8") as fh:
                for ln in fh.readlines()[2:]:
                    cols = ln.split()
                    if cols and cols[0].rstrip(":") == ifname:
                        link_val = float(cols[2].rstrip("."))
                        sig_dbm = int(float(cols[3].rstrip(".")))
                        pct = max(0, min(100, int(round(link_val / 70.0 * 100.0))))
                        return (f"WIFI {pct}% ({sig_dbm} dBm)", "ONLINE")
        except (OSError, ValueError, IndexError):
            pass
        return ("WIFI UP" if operstate == "up" else operstate.upper(), "ONLINE" if operstate == "up" else "DISCONNECTED")

    speed_path = f"/sys/class/net/{ifname}/speed"
    if os.path.isfile(speed_path):
        try:
            with open(speed_path, "r", encoding="utf-8") as fh:
                spd = int(fh.read().strip())
                if spd > 0:
                    return (f"LINK {spd} Mbps", "ONLINE" if operstate == "up" else "DISCONNECTED")
        except (OSError, ValueError):
            pass

    return (operstate.upper(), "ONLINE" if operstate == "up" else "DISCONNECTED")


def probe_thermal_c() -> float | None:
    tz_root = "/sys/class/thermal"
    if not os.path.isdir(tz_root):
        return None
    try:
        zones = sorted(z for z in os.listdir(tz_root) if z.startswith("thermal_zone"))
    except OSError:
        return None
    preferred: list[float] = []
    fallback: list[float] = []
    for z in zones:
        tp = os.path.join(tz_root, z, "temp")
        ty = os.path.join(tz_root, z, "type")
        if not os.path.isfile(tp):
            continue
        try:
            with open(tp, "r", encoding="utf-8") as fh:
                val = float(fh.read().strip()) / 1000.0
            if not (5.0 <= val <= 125.0):
                continue
            ztype = ""
            if os.path.isfile(ty):
                with open(ty, "r", encoding="utf-8") as fh:
                    ztype = fh.read().strip().lower()
            if any(k in ztype for k in ("x86_pkg", "k10temp", "tctl", "cpu", "core", "acpitz")):
                preferred.append(val)
            else:
                fallback.append(val)
        except (OSError, ValueError):
            pass
    if preferred:
        return preferred[0]
    if fallback:
        return fallback[0]
    return None


def _fmt_bps(bps: float) -> str:
    bps = max(0.0, float(bps))
    if bps < 1024.0:
        return f"{int(round(bps))} B/s"
    kbps = bps / 1024.0
    if kbps < 1024.0:
        return f"{kbps:.1f} KB/s"
    mbps = kbps / 1024.0
    if mbps < 100.0:
        return f"{mbps:.2f} MB/s"
    return f"{mbps:.1f} MB/s"


def build_console_sections(
    data: dict,
    panel_w: int,
    stylist: Stylist,
    show_ip: bool,
    live: dict | None = None,
    compact_rows: bool = False,
    large_gauges: bool = False,
) -> dict[str, list[str]]:
    """Build consolidated masthead + SYSTEM, HARDWARE, NETWORK section blocks."""
    ic = ICONS[stylist.icon_mode]
    asc = stylist.ascii_mode
    vsep_ch = "|" if asc else "│"

    lbl_col = PALETTE["light_gray"]
    val_col = PALETTE["white"]
    sec_val_col = PALETTE["light_gray"]
    lv = live or {}

    # Identity
    title_res = data.get("Title", {})
    user = title_res.get("userName") or os.environ.get("USER", "kali")
    host_name = title_res.get("hostName") or os.uname().nodename
    uid = title_res.get("userId", 1000)

    # SYSTEM
    os_res = data.get("OS", {})
    os_name = os_res.get("prettyName") or os_res.get("name") or "Kali GNU/Linux"
    kern_res = data.get("Kernel", {})
    kern_rel = kern_res.get("release", os.uname().release)
    kern_arch = kern_res.get("architecture", os.uname().machine)
    kern_str = f"{kern_res.get('name', 'Linux')} {kern_rel}".strip()
    os_disp = f"{os_name} ({kern_arch})" if kern_arch else os_name

    wm_res = data.get("WM", {})
    de_res = data.get("DE", {})
    de_str = f"{de_res.get('prettyName', '')} {de_res.get('version', '')}".strip()
    wm_str = wm_res.get("prettyName", "")
    proto = wm_res.get("protocolName") or os.environ.get("XDG_SESSION_TYPE", "")
    de_wm = " / ".join(x for x in [de_str, wm_str] if x) or "Headless / TTY"
    if proto and panel_w >= 46:
        de_wm = f"{de_wm} ({proto})"

    sh_res = data.get("Shell", {})
    sh_name = sh_res.get("prettyName") or sh_res.get("exeName") or "sh"
    sh_ver = sh_res.get("version", "")
    user_shell = title_res.get("userShell") or os.environ.get("SHELL", "")
    user_shell_name = os.path.basename(user_shell) if user_shell else ""
    if (sh_name in ("sh", "dash", "tui.py", "python3") or sh_name.endswith(".py")) and user_shell_name:
        sh_str = user_shell_name
    else:
        sh_str = f"{sh_name} {sh_ver}".strip()

    up_ms = (lv.get("uptime_sec", 0) * 1000) if lv.get("uptime_sec") else data.get("Uptime", {}).get("uptime", 0)
    up_str = format_uptime(up_ms)

    # HARDWARE
    cpu_res = data.get("CPU", {})
    cpu_base = (cpu_res.get("cpu") or "Unknown CPU").replace("(R)", "").replace("(TM)", "").replace("  ", " ").strip()
    cores_l = cpu_res.get("cores", {}).get("logical") or os.cpu_count()
    cpu_pct = lv.get("cpu_pct")
    if cpu_pct is None:
        cpu_usage_list = data.get("CPUUsage", [])
        if isinstance(cpu_usage_list, list) and cpu_usage_list:
            vals = [float(v) for v in cpu_usage_list if isinstance(v, (int, float))]
            if vals:
                cpu_pct = sum(vals) / len(vals)
    cpu_name = f"{cpu_base} ({cores_l}c)" if (cores_l and panel_w >= 46) else cpu_base
    cpu_disp = f"{cpu_name} · {float(cpu_pct):.1f}%" if cpu_pct is not None else cpu_name

    gpu_list = data.get("GPU", [])
    gpu_name = "Integrated / Unknown"
    if isinstance(gpu_list, list) and gpu_list:
        g0 = gpu_list[0]
        gpu_name = " ".join(x for x in [g0.get("vendor", ""), g0.get("name", "")] if x).strip() or "GPU"
    gpu_util = lv.get("gpu_util_pct")
    gpu_freq = lv.get("gpu_freq_mhz")
    gpu_max = lv.get("gpu_max_mhz")
    gpu_vram_u = lv.get("gpu_vram_used")
    gpu_vram_t = lv.get("gpu_vram_tot")
    gpu_temp = lv.get("gpu_temp_c")
    gpu_extras: list[str] = []
    if gpu_util is not None:
        gpu_extras.append(f"{gpu_util:.0f}%")
    if gpu_vram_u is not None and gpu_vram_t:
        gpu_extras.append(f"VRAM {format_bytes(gpu_vram_u)}/{format_bytes(gpu_vram_t)}")
    if gpu_freq is not None:
        gpu_extras.append(f"{gpu_freq}/{gpu_max} MHz" if gpu_max else f"{gpu_freq} MHz")
    if gpu_temp is not None:
        gpu_extras.append(f"{gpu_temp:.0f}°C")
    gpu_disp = f"{gpu_name} · {' · '.join(gpu_extras)}" if gpu_extras else gpu_name

    mem_used = lv.get("mem_used") or data.get("Memory", {}).get("used", 0) or 0
    mem_tot = lv.get("mem_tot") or data.get("Memory", {}).get("total", 0) or 0
    mem_pct = (mem_used / mem_tot * 100.0) if mem_tot > 0 else 0.0
    ram_disp = f"{format_bytes(mem_used)} / {format_bytes(mem_tot)} ({mem_pct:.0f}%)" if mem_tot > 0 else "N/A"

    swap_used = lv.get("swap_used", 0)
    swap_tot = lv.get("swap_tot", 0)
    if swap_tot == 0 and isinstance(data.get("Swap"), list) and data["Swap"]:
        swap_used = sum((s.get("used", 0) or 0) for s in data["Swap"])
        swap_tot = sum((s.get("total", 0) or 0) for s in data["Swap"])
    swap_pct = (swap_used / swap_tot * 100.0) if swap_tot > 0 else 0.0
    swap_disp = f"{format_bytes(swap_used)} / {format_bytes(swap_tot)} ({swap_pct:.0f}%)" if swap_tot > 0 else "Disabled"

    d_used = lv.get("disk_used", 0)
    d_tot = lv.get("disk_tot", 0)
    d_avail = lv.get("disk_avail", 0)
    d_pct = lv.get("disk_pct", 0.0)
    if d_tot == 0 and isinstance(data.get("Disk"), list) and data["Disk"]:
        rd = next((d for d in data["Disk"] if d.get("mountpoint") == "/"), data["Disk"][0])
        b = rd.get("bytes", {})
        d_tot = b.get("total", 0) or 0
        d_avail = b.get("free", 0) or 0
        d_used = max(0, d_tot - d_avail)
        d_pct = (d_used / d_tot * 100.0) if d_tot > 0 else 0.0
    disk_disp = f"{format_bytes(d_used)} / {format_bytes(d_tot)} ({d_pct:.0f}% · {format_bytes(d_avail)} free)" if d_tot > 0 else "N/A"

    temp_c = lv.get("temp_c")
    if temp_c is None:
        temp_c = probe_thermal_c()
    bat_cap = lv.get("bat_cap")
    bat_st = lv.get("bat_status", "")
    if bat_cap is None and isinstance(data.get("Battery"), list) and data["Battery"]:
        b0 = data["Battery"][0]
        bat_cap = float(b0.get("capacity") or 0.0)
        raw_st = b0.get("status", [])
        bat_st = ", ".join(raw_st) if isinstance(raw_st, list) else str(raw_st or "Present")
    env_hw_parts: list[str] = []
    if temp_c is not None:
        env_hw_parts.append(f"{temp_c:.1f}°C")
    if bat_cap is not None:
        env_hw_parts.append(f"Battery {bat_cap:.0f}% ({bat_st or 'Present'})")
    power_disp = " · ".join(env_hw_parts)

    # NETWORK
    ifname = lv.get("net_iface") or ""
    net_conn = bool(lv.get("net_connected", False))
    rx_bps = float(lv.get("net_rx_bps", 0.0))
    tx_bps = float(lv.get("net_tx_bps", 0.0))
    link_desc = lv.get("net_link_desc") or ""
    ipv4 = ""
    lip_list = data.get("LocalIp", [])
    if isinstance(lip_list, list) and lip_list:
        matched = next(
            (x for x in lip_list if ifname and x.get("name") == ifname),
            next((x for x in lip_list if x.get("defaultRoute")), lip_list[0]),
        )
        if not ifname:
            ifname = matched.get("name", "")
        ipv4 = matched.get("ipv4", "")
    if ifname and not link_desc:
        link_desc, status_word = probe_network_details(ifname)
        net_conn = status_word == "ONLINE"
    elif not link_desc:
        link_desc = "ONLINE" if net_conn else "DISCONNECTED"

    # Unified fixed separator column across all rows
    all_labels = [
        "OS", "Kernel", "Desktop", "Shell", "Uptime",
        "CPU", "GPU", "RAM", "Swap", "Storage",
        "Interface", "Status", "Download", "Upload", "IP",
    ]
    if compact_rows:
        all_labels.append("Load")
    if power_disp:
        all_labels.append("Thermal" if temp_c is not None else "Power")
    max_lbl_w = max(vis_width(lbl) for lbl in all_labels)
    icon_slot_w = 0 if asc else 3
    sep_col = 2 + icon_slot_w + max_lbl_w + 2
    avail_val_w = max(18, panel_w - (sep_col + 2))

    def format_row(glyph: str, label: str, val_styled: str, g_rgb=None, s_rgb=None) -> str:
        gr = g_rgb or PALETTE["kali_blue"]
        sr = s_rgb or PALETTE["midnight_blue"]
        padded_lbl = pad_vis(label, max_lbl_w)
        if asc:
            left_s = f"  {stylist.paint(padded_lbl, lbl_col, bold=True)}  "
        else:
            gw = vis_width(glyph)
            gpad = " " * max(1, icon_slot_w - gw)
            left_s = f"  {stylist.paint(glyph, gr, bold=True)}{gpad}{stylist.paint(padded_lbl, lbl_col, bold=True)}  "
        if vis_width(left_s) < sep_col:
            left_s += " " * (sep_col - vis_width(left_s))
        prefix = f"{left_s}{stylist.paint(vsep_ch, sr)} "
        if vis_width(val_styled) > avail_val_w:
            v_plain = ANSI_RE.sub("", val_styled)
            return f"{prefix}{stylist.paint(truncate_plain(v_plain, avail_val_w, not asc), val_col)}"
        return f"{prefix}{val_styled}"

    def section_hdr(title: str, glyph: str, accent_rgb) -> str:
        if asc:
            return stylist.paint(f"  {title}", accent_rgb, bold=True)
        g_part = stylist.paint(glyph, accent_rgb, bold=True)
        t_part = stylist.gradient_text(title, HEADING_STOPS, bold=True)
        return f"  {g_part} {t_part}"

    id_line = (
        "  "
        + stylist.paint(ic["user"] + " ", PALETTE["magenta"], bold=True)
        + stylist.paint(user, PALETTE["cyan"], bold=True)
        + stylist.paint("@", PALETTE["muted"])
        + stylist.paint(host_name, PALETTE["violet"], bold=True)
        + (f"  {stylist.paint('ROOT', PALETTE['crimson'], bold=True)}" if uid == 0 else "")
    )

    sys_lines = [
        section_hdr("SYSTEM", ic["system"], PALETTE["cyan"]),
        format_row(ic["system"], "OS", stylist.paint(os_disp, val_col, bold=True), PALETTE["cyan"], PALETTE["kali_blue"]),
        format_row(ic["kernel"], "Kernel", stylist.paint(kern_str, val_col), PALETTE["kali_blue"], PALETTE["midnight_blue"]),
        format_row(ic["desktop"], "Desktop", stylist.paint(de_wm, sec_val_col), PALETTE["violet"], PALETTE["dark_indigo"]),
        format_row(ic["shell"], "Shell", stylist.paint(sh_str, PALETTE["cyan"], bold=True), PALETTE["magenta"], PALETTE["kali_blue"]),
        format_row(ic["uptime"], "Uptime", stylist.paint(up_str, sec_val_col), PALETTE["kali_blue"], PALETTE["dark_indigo"]),
    ]

    hw_lines = [
        section_hdr("HARDWARE", ic["hardware"], PALETTE["violet"]),
        format_row(ic["cpu"], "CPU", stylist.paint(cpu_disp, val_col), PALETTE["kali_blue"], PALETTE["kali_blue"]),
        format_row(ic["gpu"], "GPU", stylist.paint(gpu_disp, val_col if gpu_extras else sec_val_col), PALETTE["magenta"], PALETTE["dark_indigo"]),
        format_row(ic["ram"], "RAM", stylist.paint(ram_disp, PALETTE["cyan"] if mem_pct < 80 else PALETTE["yellow"], bold=True), PALETTE["cyan"], PALETTE["kali_blue"]),
        format_row(ic["swap"], "Swap", stylist.paint(swap_disp, sec_val_col), PALETTE["dark_purple"], PALETTE["dark_indigo"]),
        format_row(ic["disk"], "Storage", stylist.paint(disk_disp, sec_val_col), PALETTE["kali_blue"], PALETTE["midnight_blue"]),
    ]
    if power_disp:
        p_lbl = "Thermal" if temp_c is not None else "Power"
        p_ic = ic["thermal"] if temp_c is not None else ic["battery"]
        hw_lines.append(format_row(p_ic, p_lbl, stylist.paint(power_disp, sec_val_col), PALETTE["violet"], PALETTE["dark_indigo"]))

    gauges: list[tuple[str, float | None, str, bool]] = [
        ("RAM", mem_pct if mem_tot > 0 else None, "memory", True),
        ("CPU", float(cpu_pct) if cpu_pct is not None else None, "cpu", False),
    ]
    if gpu_util is not None:
        gauges.append(("GPU", float(gpu_util), "gpu", False))
    if swap_tot > 0:
        gauges.append(("SWAP", swap_pct, "swap", False))
    if d_tot > 0:
        gauges.append(("DISK", d_pct, "storage", False))
    if bat_cap is not None and len(gauges) < 5:
        gauges.append(("PWR", bat_cap, "power", False))

    if compact_rows:
        g_parts = []
        for lbl, pct, kind, prom in gauges:
            if pct is None:
                continue
            _stops, accent_rgb, pct_rgb = metric_palette(kind, pct)
            if asc:
                dial = "(*)" if pct >= 88 else ("(o)" if pct >= 50 else ("(.)" if pct >= 15 else "( )"))
            else:
                dial = "○" if pct <= 4 else ("◔" if pct <= 32 else ("◑" if pct <= 62 else ("◕" if pct <= 90 else "●")))
            g_parts.append(
                f"{stylist.paint(dial, accent_rgb, bold=True)} {stylist.paint(lbl, PALETTE['cyan'] if prom else PALETTE['light_gray'], bold=True)} {stylist.paint(f'{int(round(pct))}%', pct_rgb, bold=True)}"
            )
        if g_parts:
            joined = ""
            for gp in g_parts:
                cand = f"{joined}  {gp}" if joined else gp
                if vis_width(cand) <= avail_val_w:
                    joined = cand
                else:
                    break
            hw_lines.append(format_row(ic["ram"], "Load", joined or g_parts[0], PALETTE["cyan"], PALETTE["kali_blue"]))
        gauge_lines: list[str] = []
    else:
        gauge_lines = render_circular_gauge_cluster(
            gauges,
            panel_w,
            stylist,
            indent="  ",
            large=large_gauges,
            max_gap=8 if large_gauges else 5,
        )
        hw_lines.append("")
        hw_lines.extend(gauge_lines)

    if net_conn and ifname:
        iface_val = stylist.paint(ifname, PALETTE["cyan"], bold=True)
        st_val = stylist.paint(f"ONLINE · {link_desc}", PALETTE["green"], bold=True)
        dl_val = stylist.paint(_fmt_bps(rx_bps), PALETTE["cyan"], bold=True)
        ul_val = stylist.paint(_fmt_bps(tx_bps), PALETTE["violet"], bold=True)
        ip_val = stylist.paint(ipv4, PALETTE["white"], bold=True) if (show_ip and ipv4) else stylist.paint("REDACTED (--show-ip)", PALETTE["muted"])
    else:
        iface_val = stylist.paint(ifname or "none", PALETTE["muted"])
        st_val = stylist.paint("DISCONNECTED", PALETTE["crimson"], bold=True)
        dl_val = stylist.paint("0 B/s", PALETTE["muted"])
        ul_val = stylist.paint("0 B/s", PALETTE["muted"])
        ip_val = stylist.paint("N/A", PALETTE["muted"])

    net_lines = [
        section_hdr("NETWORK", ic["network"], PALETTE["magenta"]),
        format_row(ic["iface"], "Interface", iface_val, PALETTE["cyan"], PALETTE["kali_blue"]),
        format_row(ic["wifi"], "Status", st_val, PALETTE["magenta"], PALETTE["dark_indigo"]),
        format_row(ic["download"], "Download", dl_val, PALETTE["cyan"], PALETTE["midnight_blue"]),
        format_row(ic["upload"], "Upload", ul_val, PALETTE["violet"], PALETTE["dark_indigo"]),
        format_row(ic["ip"], "IP", ip_val, PALETTE["kali_blue"], PALETTE["kali_blue"]),
    ]

    return {
        "identity": [id_line],
        "system": sys_lines,
        "hardware": hw_lines,
        "network": net_lines,
        "gauges": gauge_lines,
    }


def build_console_panel(
    data: dict,
    panel_w: int,
    stylist: Stylist,
    show_ip: bool,
    live: dict | None = None,
    compact_rows: bool = False,
) -> list[str]:
    """Build consolidated 3-section console (SYSTEM, HARDWARE, NETWORK) with bold titles/labels."""
    secs = build_console_sections(data, panel_w, stylist, show_ip, live=live, compact_rows=compact_rows)
    lines: list[str] = []
    lines.extend(secs["identity"])
    if not compact_rows:
        lines.append("")
    lines.extend(secs["system"])
    if not compact_rows:
        lines.append("")
    lines.extend(secs["hardware"])
    if not compact_rows:
        lines.append("")
    lines.extend(secs["network"])
    return lines


def main() -> int:
    if len(sys.argv) < 9:
        sys.stderr.write("Usage: dashboard.py <layout> <theme> <color_mode> <icon_mode> <logo_scheme> <cols> <show_ip> <dragon_path>\n")
        return 2

    layout = sys.argv[1]
    theme = sys.argv[2]
    color_mode = sys.argv[3]
    icon_mode = sys.argv[4]
    logo_scheme = sys.argv[5]
    cols = max(40, int(sys.argv[6]))
    show_ip = sys.argv[7] in ("true", "1", "yes")
    dragon_path = sys.argv[8]

    raw = sys.stdin.read().strip()
    try:
        ff_json = json.loads(raw) if raw else []
    except Exception as exc:
        sys.stderr.write(f"Error parsing Fastfetch telemetry JSON: {exc}\n")
        return 1

    data = extract_data(ff_json)
    stylist = Stylist(color_mode, theme, icon_mode)

    dragon_raw = []
    if dragon_path and os.path.isfile(dragon_path) and layout not in ("info", "minimal"):
        with open(dragon_path, "r", encoding="utf-8") as fh:
            dragon_raw = [ln.rstrip("\n") for ln in fh]

    dragon_w = max((len(l) for l in dragon_raw), default=0)
    if dragon_raw and dragon_w > 0:
        dragon_raw = [ln.ljust(dragon_w, "\u2800") for ln in dragon_raw]

    # Top vertical breathing padding
    sys.stdout.write("\n")

    if dragon_raw and layout in ("full", "compact"):
        gap = 4 if cols >= (dragon_w + 72) else 3
        avail_panel = cols - dragon_w - gap - 2
        if avail_panel < 44:
            layout = "top"
        else:
            panel_w = min(72, avail_panel)
            dash_lines = build_console_panel(data, panel_w, stylist, show_ip)
            dragon_colored = colorize_dragon(dragon_raw, logo_scheme, stylist)
            d_top_pad = max(0, (len(dash_lines) - len(dragon_colored)) // 2)
            p_top_pad = max(0, (len(dragon_colored) - len(dash_lines)) // 2)
            total_h = max(len(dragon_colored) + d_top_pad, len(dash_lines) + p_top_pad)
            blank_d = "\u2800" * dragon_w
            neg_gap = " " * gap
            comp_lines: list[str] = []
            for row_idx in range(total_h):
                d_idx = row_idx - d_top_pad
                p_idx = row_idx - p_top_pad
                left_s = dragon_colored[d_idx] if 0 <= d_idx < len(dragon_colored) else blank_d
                right_s = dash_lines[p_idx] if 0 <= p_idx < len(dash_lines) else ""
                if right_s:
                    comp_lines.append(f"{left_s}{neg_gap}{right_s}")
                else:
                    comp_lines.append(left_s)
            comp_w = max((vis_width(ln) for ln in comp_lines), default=0)
            left_margin = " " * max(1, (cols - comp_w) // 2)
            for ln in comp_lines:
                sys.stdout.write(f"{left_margin}{ln}\n")
            sys.stdout.write("\n")
            return 0

    if dragon_raw and layout == "top":
        dragon_colored = colorize_dragon(dragon_raw, logo_scheme, stylist)
        panel_w = min(76, max(38, cols - 2))
        pad_d = " " * max(1, (cols - dragon_w) // 2)
        for ln in dragon_colored:
            sys.stdout.write(f"{pad_d}{ln}\n")
        sys.stdout.write("\n")
        dash_lines = build_console_panel(data, panel_w, stylist, show_ip)
        pad_p = " " * max(1, (cols - panel_w) // 2)
        for ln in dash_lines:
            sys.stdout.write(f"{pad_p}{ln}\n")
        sys.stdout.write("\n")
        return 0

    panel_w = min(76, max(38, cols - 2))
    dash_lines = build_console_panel(data, panel_w, stylist, show_ip)
    pad_p = " " * max(1, (cols - panel_w) // 2)
    for ln in dash_lines:
        sys.stdout.write(f"{pad_p}{ln}\n")
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
