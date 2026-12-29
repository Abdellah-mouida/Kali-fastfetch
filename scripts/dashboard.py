#!/usr/bin/env python3
"""KaliFastfetch Cybersecurity Console Renderer.

Renders live Fastfetch JSON telemetry and local Linux sysfs/procfs probes
with:
- Dark Violet -> Dark Indigo -> Midnight Blue -> Electric Blue -> Cyan depth
- Luminous gradient section headings with selective magenta & crimson accents
- One mathematically fixed separator column using terminal display widths
- Radial + segmented diamond geometric resource meters
- Top and bottom vertical breathing lines at every terminal width
"""

import json
import os
import re
import shutil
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
    (0, 215, 255),   # Cyan highlight #00D7FF
    (54, 123, 245),  # Electric blue  #367BF5
    (139, 92, 246),  # Luminous violet #8B5CF6
    (217, 70, 239),  # Magenta        #D946EF
    (225, 29, 72),   # Crimson accent #E11D48
]

# Structural Spine Spectrum (matches logo depth with subtle luminance)
SPINE_STOPS = [
    (74, 29, 138),   # Dark purple    #4A1D8A
    (49, 46, 129),   # Dark indigo    #312E81
    (54, 123, 245),  # Electric blue  #367BF5
    (139, 92, 246),  # Violet         #8B5CF6
    (0, 215, 255),   # Cyan           #00D7FF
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
    "muted": (124, 143, 168),        # #7C8FA8
    "dim_track": (60, 72, 98),       # #3C4862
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
        "env": "󰆍",
        "user": "󰀄",
        "host": "󰌢",
        "kernel": "󰒋",
        "uptime": "󰥔",
        "desktop": "󰇄",
        "wm": "󰒃",
        "shell": "󰆍",
        "cpu": "󰻠",
        "gpu": "󰢮",
        "ram": "󰍛",
        "disk": "󰋊",
        "battery": "󰁹",
        "iface": "󰖟",
        "wifi": "󰤨",
        "ip": "󰩟",
        "theme": "󰏘",
        "packages": "󰏖",
        "term": "󰆍",
        "display": "󰍹",
        "dot": "◆",
    },
    "unicode": {
        "system": "◆",
        "hardware": "◈",
        "network": "⇄",
        "env": "▸",
        "user": "◈",
        "host": "▣",
        "kernel": "◎",
        "uptime": "◷",
        "desktop": "▤",
        "wm": "◊",
        "shell": "▸",
        "cpu": "◈",
        "gpu": "◇",
        "ram": "▥",
        "disk": "◫",
        "battery": "⏻",
        "iface": "⇄",
        "wifi": "◉",
        "ip": "◎",
        "theme": "◐",
        "packages": "▫",
        "term": "▸",
        "display": "▭",
        "dot": "◆",
    },
    "ascii": {
        "system": "",
        "hardware": "",
        "network": "",
        "env": "",
        "user": "[U]",
        "host": "[H]",
        "kernel": "[K]",
        "uptime": "[T]",
        "desktop": "[D]",
        "wm": "[W]",
        "shell": "[$]",
        "cpu": "[C]",
        "gpu": "[G]",
        "ram": "[M]",
        "disk": "[S]",
        "battery": "[B]",
        "iface": "[N]",
        "wifi": "[~]",
        "ip": "[@]",
        "theme": "[A]",
        "packages": "[P]",
        "term": "[>]",
        "display": "[R]",
        "dot": "*",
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
            r, g, b = rgb or (76, 74, 122)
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
            return 197  # crimson
        if r > 180 and b > 200 and g < 120:
            return 165  # magenta
        if r < 70 and g < 50 and b >= 110:
            return 54   # deep violet / indigo
        if r < 50 and g < 90 and b >= 140:
            return 19   # midnight blue
        if r > 120 and b > 210 and g < 150:
            return 135  # violet
        if r < 40 and g > 180:
            return 45   # cyan
        if r < 90 and b > 200:
            return 33   # electric blue
        if g > 190 and r < 80:
            return 48   # green
        if r > 200 and g > 150 and b < 120:
            return 215  # yellow
        if r > 200 and g < 120:
            return 204  # red
        if r > 210 and g > 210:
            return 255  # white
        if r > 160 and g > 180:
            return 251  # light gray
        if r < 85 and g < 95:
            return 239  # dim track
        return 103      # muted gray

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

        # Subtle horizontal depth modulation across non-blank Braille cells
        # keeps silhouette intact while mixing dark indigo/violet shadows with electric blue/cyan edges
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
        return f"{gib:.0f}G"
    if gib >= 10:
        return f"{gib:.1f}G"
    return f"{gib:.2f}G"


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
    """Return (gradient_stops, dial_color, pct_color) tailored to each resource's meaning."""
    if kind in ("memory", "swap"):
        if pct < 50:
            return (
                [PALETTE["dark_indigo"], PALETTE["midnight_blue"], PALETTE["kali_blue"], PALETTE["cyan"]],
                PALETTE["cyan"],
                PALETTE["light_gray"],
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
            PALETTE["red"],
            PALETTE["red"],
        )

    if kind == "storage":
        # Storage uses capacity-appropriate thresholds (75% warn, 90% critical)
        if pct < 75:
            return (
                [PALETTE["midnight_blue"], PALETTE["kali_blue"], PALETTE["cyan"]],
                PALETTE["kali_blue"],
                PALETTE["light_gray"],
            )
        if pct < 90:
            return (
                [PALETTE["dark_purple"], PALETTE["violet"], PALETTE["magenta"]],
                PALETTE["yellow"],
                PALETTE["yellow"],
            )
        return (
            [PALETTE["crimson"], PALETTE["red"]],
            PALETTE["red"],
            PALETTE["red"],
        )

    if kind == "power":
        # Battery is inverted: high charge is healthy cyan/blue, low charge is crimson/red
        if pct >= 60:
            return (
                [PALETTE["midnight_blue"], PALETTE["kali_blue"], PALETTE["cyan"]],
                PALETTE["green"],
                PALETTE["cyan"],
            )
        if pct >= 25:
            return (
                [PALETTE["dark_purple"], PALETTE["violet"], PALETTE["kali_blue"]],
                PALETTE["yellow"],
                PALETTE["yellow"],
            )
        return (
            [PALETTE["magenta"], PALETTE["crimson"], PALETTE["red"]],
            PALETTE["red"],
            PALETTE["red"],
        )

    # CPU Load
    if pct < 45:
        return (
            [PALETTE["dark_indigo"], PALETTE["midnight_blue"], PALETTE["kali_blue"], PALETTE["cyan"]],
            PALETTE["cyan"],
            PALETTE["light_gray"],
        )
    if pct < 80:
        return (
            [PALETTE["dark_purple"], PALETTE["violet"], PALETTE["magenta"], PALETTE["kali_blue"]],
            PALETTE["violet"],
            PALETTE["cyan"],
        )
    return (
        [PALETTE["magenta"], PALETTE["crimson"], PALETTE["red"]],
        PALETTE["red"],
        PALETTE["red"],
    )


def render_diamond_meter(
    pct: float,
    segments: int,
    stylist: Stylist,
    kind: str,
    detail: str = "",
) -> str:
    """Render a radial dial + segmented diamond geometric meter:

    Truecolor/Unicode: ◕ ◆◆◆◆◆◆◈◇  84% · 3.11G / 3.71G
    ASCII fallback:    (o) ######..  84% | 3.11G / 3.71G
    """
    pct_clamped = max(0.0, min(100.0, pct))
    stops, dial_col, pct_col = metric_palette(kind, pct_clamped)

    if stylist.ascii_mode:
        if pct_clamped >= 88:
            dial = "(*)"
        elif pct_clamped >= 50:
            dial = "(o)"
        elif pct_clamped >= 15:
            dial = "(.)"
        else:
            dial = "( )"
        filled = int(round((pct_clamped / 100.0) * segments))
        gauge = "#" * filled + "." * (segments - filled)
        pct_str = f"{int(round(pct_clamped)):3d}%"
        meter = f"{dial} {gauge}  {pct_str}"
        if detail:
            meter = f"{meter} · {detail}"
        return meter

    # Radial quarter-circle dial (Option A)
    if pct_clamped <= 4:
        dial_ch = "○"
    elif pct_clamped <= 32:
        dial_ch = "◔"
    elif pct_clamped <= 62:
        dial_ch = "◑"
    elif pct_clamped <= 90:
        dial_ch = "◕"
    else:
        dial_ch = "●"

    # Segmented diamond geometric gauge (Option B + C) with half-step precision (◈)
    exact_cells = (pct_clamped / 100.0) * segments
    full_cells = int(exact_cells)
    rem = exact_cells - full_cells
    has_half = (rem >= 0.35) and (full_cells < segments)
    if rem >= 0.80 and full_cells < segments:
        full_cells += 1
        has_half = False
    empty_cells = max(0, segments - full_cells - (1 if has_half else 0))

    glyph_parts = []
    if stylist.color_mode == "truecolor":
        for i in range(full_cells):
            rgb = sample_spectrum(i / max(1, segments - 1), stops)
            glyph_parts.append(stylist.fg(rgb, bold=True) + "◆")
        if has_half:
            rgb = sample_spectrum(full_cells / max(1, segments - 1), stops)
            glyph_parts.append(stylist.fg(rgb, bold=False) + "◈")
        if empty_cells > 0:
            glyph_parts.append(stylist.fg(PALETTE["dim_track"]) + ("◇" * empty_cells))
        glyph_parts.append(stylist.rst())
        gauge = "".join(glyph_parts)
    else:
        filled_s = ("◆" * full_cells) + ("◈" if has_half else "")
        gauge = stylist.paint(filled_s, dial_col, bold=True) + stylist.paint("◇" * empty_cells, PALETTE["dim_track"])

    dial_str = stylist.paint(dial_ch, dial_col, bold=True)
    pct_str = stylist.paint(f"{int(round(pct_clamped)):3d}%", pct_col, bold=True)
    meter = f"{dial_str} {gauge}  {pct_str}"
    if detail:
        sep = stylist.paint("·", PALETTE["rule"])
        meter = f"{meter} {sep} {detail}"
    return meter


def clean_theme_name(raw: str) -> str:
    if not raw:
        return ""
    parts = [p.strip() for p in raw.split(",")]
    gtk_parts = [p for p in parts if "GTK" in p]
    picked = gtk_parts[0] if gtk_parts else parts[-1]
    return re.sub(r"\s*\[.*?\]", "", picked).strip()


def extract_data(ff_json: list[dict]) -> dict:
    data = {}
    for entry in ff_json:
        t = entry.get("type")
        if t and "result" in entry:
            data[t] = entry["result"]
    return data


def detect_session_label() -> str:
    if os.environ.get("SSH_TTY") or os.environ.get("SSH_CONNECTION"):
        return "SSH / REMOTE"
    if sys.stdout.isatty():
        return "LOCAL / INTERACTIVE"
    return "LOCAL / PIPE"


def probe_network_details(ifname: str) -> tuple[str, str]:
    if not ifname:
        return ("No active link", "OFFLINE")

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
                        return (f"CONNECTED · {pct}% ({sig_dbm} dBm)", "ONLINE")
        except (OSError, ValueError, IndexError):
            pass
        return ("CONNECTED", "ONLINE" if operstate == "up" else operstate.upper())

    speed_path = f"/sys/class/net/{ifname}/speed"
    if os.path.isfile(speed_path):
        try:
            with open(speed_path, "r", encoding="utf-8") as fh:
                spd = int(fh.read().strip())
                if spd > 0:
                    return (f"CONNECTED · {spd} Mbps", "ONLINE" if operstate == "up" else operstate.upper())
        except (OSError, ValueError):
            pass

    return (operstate.upper(), "ONLINE" if operstate == "up" else operstate.upper())


def probe_dev_tools(max_items: int = 6) -> str:
    candidates = [
        ("python3", f"python {sys.version_info.major}.{sys.version_info.minor}"),
        ("go", "go"),
        ("rustc", "rust"),
        ("node", "node"),
        ("gcc", "gcc"),
        ("git", "git"),
        ("docker", "docker"),
        ("nmap", "nmap"),
        ("msfconsole", "msf"),
    ]
    found = [label for binary, label in candidates if shutil.which(binary)]
    if not found:
        return "Standard POSIX"
    return " · ".join(found[:max_items])


def build_console_panel(data: dict, panel_w: int, stylist: Stylist, show_ip: bool) -> list[str]:
    """Build the unified information panel with ONE FIXED SEPARATOR COLUMN across all sections."""
    ic = ICONS[stylist.icon_mode]
    hz = "-" if stylist.ascii_mode else "─"
    heavy_hz = "=" if stylist.ascii_mode else "━"
    vsep_ch = "|" if stylist.ascii_mode else "│"

    lbl_col = PALETTE["muted"]
    val_col = PALETTE["white"]
    sec_val_col = PALETTE["light_gray"]
    rule_col = PALETTE["rule"]

    # Collect live telemetry
    title_res = data.get("Title", {})
    user = title_res.get("userName") or os.environ.get("USER", "user")
    host_name = title_res.get("hostName") or os.uname().nodename
    uid = title_res.get("userId", 1000)

    os_res = data.get("OS", {})
    os_name = os_res.get("prettyName") or os_res.get("name") or "Linux"
    kern_res = data.get("Kernel", {})
    kern_rel = kern_res.get("release", "")
    kern_arch = kern_res.get("architecture", "")
    kern_str = f"{kern_res.get('name', 'Linux')} {kern_rel}".strip()
    os_disp = f"{os_name} ({kern_arch})" if kern_arch else os_name

    up_str = format_uptime(data.get("Uptime", {}).get("uptime", 0))
    host_res = data.get("Host", {})
    host_model = " ".join(x for x in [host_res.get("family", ""), host_res.get("name", "")] if x).strip() or host_res.get("vendor", "Generic Host")
    up_disp = f"{up_str} · {host_model}" if panel_w >= 54 else up_str

    wm_res = data.get("WM", {})
    de_res = data.get("DE", {})
    de_str = f"{de_res.get('prettyName', '')} {de_res.get('version', '')}".strip()
    wm_str = wm_res.get("prettyName", "")
    proto = wm_res.get("protocolName") or os.environ.get("XDG_SESSION_TYPE", "")
    de_wm = " / ".join(x for x in [de_str, wm_str] if x) or "Headless / TTY"
    if proto and panel_w >= 54:
        de_wm = f"{de_wm} ({proto})"

    sh_res = data.get("Shell", {})
    sh_name = sh_res.get("prettyName") or sh_res.get("exeName") or "sh"
    sh_ver = sh_res.get("version", "")
    user_shell = title_res.get("userShell") or os.environ.get("SHELL", "")
    user_shell_name = os.path.basename(user_shell) if user_shell else ""
    if sh_name in ("sh", "dash") and user_shell_name and user_shell_name != sh_name:
        sh_str = user_shell_name
    else:
        sh_str = f"{sh_name} {sh_ver}".strip()

    cpu_res = data.get("CPU", {})
    cpu_base = (cpu_res.get("cpu") or "Unknown CPU").replace("(R)", "").replace("(TM)", "").replace("  ", " ").strip()
    cores_l = cpu_res.get("cores", {}).get("logical")
    cpu_name = f"{cpu_base} ({cores_l}c)" if (cores_l and panel_w >= 58) else cpu_base
    cpu_usage_list = data.get("CPUUsage", [])
    cpu_pct = None
    if isinstance(cpu_usage_list, list) and cpu_usage_list:
        vals = [float(v) for v in cpu_usage_list if isinstance(v, (int, float))]
        if vals:
            cpu_pct = sum(vals) / len(vals)

    gpu_list = data.get("GPU", [])
    gpu_str = "None detected"
    gpu_active = False
    if isinstance(gpu_list, list) and gpu_list:
        g0 = gpu_list[0]
        gpu_str = " ".join(x for x in [g0.get("vendor", ""), g0.get("name", "")] if x).strip() or "GPU"
        gpu_active = True

    mem_res = data.get("Memory", {})
    mem_tot = mem_res.get("total", 0) or 0
    mem_used = mem_res.get("used", 0) or 0
    mem_pct = (mem_used / mem_tot * 100.0) if mem_tot > 0 else 0.0
    mem_txt = f"{format_bytes(mem_used)} / {format_bytes(mem_tot)}" if mem_tot > 0 else "N/A"

    swap_list = data.get("Swap", [])
    swap_used = sum((s.get("used", 0) or 0) for s in swap_list) if isinstance(swap_list, list) else 0
    swap_tot = sum((s.get("total", 0) or 0) for s in swap_list) if isinstance(swap_list, list) else 0
    swap_pct = (swap_used / swap_tot * 100.0) if swap_tot > 0 else 0.0
    swap_txt = f"{format_bytes(swap_used)} / {format_bytes(swap_tot)}" if swap_tot > 0 else "Disabled"

    disk_list = data.get("Disk", [])
    root_disk = next((d for d in disk_list if d.get("mountpoint") == "/"), disk_list[0]) if isinstance(disk_list, list) and disk_list else None
    d_tot = d_used = 0
    d_pct = 0.0
    d_txt = ""
    if root_disk:
        b = root_disk.get("bytes", {})
        d_tot = b.get("total", 0) or 0
        d_free = b.get("free", 0) or 0
        d_used = max(0, d_tot - d_free)
        d_pct = (d_used / d_tot * 100.0) if d_tot > 0 else 0.0
        fs_type = root_disk.get("filesystem", "")
        d_txt = f"{format_bytes(d_used)} / {format_bytes(d_tot)}" + (f" · {fs_type}" if fs_type and panel_w >= 62 else "")

    bat_list = data.get("Battery", [])
    bat_cap = None
    bat_st = ""
    if isinstance(bat_list, list) and bat_list:
        b0 = bat_list[0]
        bat_cap = float(b0.get("capacity") or 0.0)
        bat_st = ", ".join(b0.get("status", [])) or "Present"

    lip_list = data.get("LocalIp", [])
    ifname = ""
    ipv4 = ""
    conn_desc = ""
    net_state = "OFFLINE"
    if isinstance(lip_list, list) and lip_list:
        iface = next((x for x in lip_list if x.get("defaultRoute")), lip_list[0])
        ifname = iface.get("name", "eth0")
        ipv4 = iface.get("ipv4", "")
        conn_desc, net_state = probe_network_details(ifname)

    term_res = data.get("Terminal", {})
    term_name = term_res.get("prettyName") or term_res.get("processName") or ""
    if term_name in ("kalifastfetch", "sh", "dash", ""):
        term_name = os.environ.get("TERM_PROGRAM") or os.environ.get("TERM", "tty")
    disp_list = data.get("Display", [])
    disp_str = ""
    if isinstance(disp_list, list) and disp_list:
        out_d = disp_list[0].get("output", {})
        dw, dh, dhz = out_d.get("width"), out_d.get("height"), out_d.get("refreshRate")
        if dw and dh:
            hz_txt = f" @ {int(round(dhz))}Hz" if dhz else ""
            disp_str = f"{dw}x{dh}{hz_txt}"
    term_disp = f"{term_name} · {disp_str}" if disp_str else term_name

    gtk_theme = clean_theme_name(data.get("Theme", {}).get("theme2") or data.get("Theme", {}).get("theme1", ""))
    icon_theme = clean_theme_name(data.get("Icons", {}).get("icons2") or data.get("Icons", {}).get("icons1", ""))
    theme_disp = " · ".join(x for x in [gtk_theme, icon_theme] if x) or "Default"
    pkgs_all = data.get("Packages", {}).get("all")
    pkg_str = f"{pkgs_all} installed" if pkgs_all is not None else "Unknown"

    # 1. Measure maximum label display width across EVERY row in the entire panel
    active_labels = [
        "OS", "Kernel", "Uptime", "Desktop", "Shell",
        "CPU", "GPU", "Memory", "Swap",
        "Interface", "IP Address", "Wi-Fi",
        "Terminal", "Theme", "Packages", "Toolchain",
    ]
    if cpu_pct is not None:
        active_labels.append("CPU Load")
    if root_disk:
        active_labels.append("Storage")
    if bat_cap is not None:
        active_labels.append("Power")

    max_label_w = max(vis_width(lbl) for lbl in active_labels)
    # Fixed column geometry:
    #   "  " (2) + [icon + "  " (3, or 0 in ASCII)] + padded_label(max_label_w) + "  " (2) + "│" (1) + " " (1)
    icon_slot_w = 0 if stylist.ascii_mode else 3
    sep_col = 2 + icon_slot_w + max_label_w + 2
    val_start = sep_col + 2  # "│ "
    avail_val_w = max(18, panel_w - val_start)

    meter_segs = 10 if avail_val_w >= 40 else (8 if avail_val_w >= 30 else 6)
    if avail_val_w < 44 and gtk_theme:
        theme_disp = gtk_theme
    if root_disk and avail_val_w < 42:
        d_txt = f"{format_bytes(d_used)} / {format_bytes(d_tot)}"

    def format_row(glyph: str, label: str, val_styled: str, glyph_rgb=None, sep_rgb=None, badge_styled: str = "") -> str:
        g_rgb = glyph_rgb or PALETTE["kali_blue"]
        s_rgb = sep_rgb or PALETTE["midnight_blue"]
        padded_lbl = pad_vis(label, max_label_w)
        if stylist.ascii_mode:
            prefix_left = f"  {stylist.paint(padded_lbl, lbl_col)}  "
        else:
            g_w = vis_width(glyph)
            g_pad = " " * max(1, icon_slot_w - g_w)
            prefix_left = f"  {stylist.paint(glyph, g_rgb, bold=True)}{g_pad}{stylist.paint(padded_lbl, lbl_col)}  "

        # Guarantee prefix_left occupies exactly `sep_col` terminal display cells
        if vis_width(prefix_left) < sep_col:
            prefix_left += " " * (sep_col - vis_width(prefix_left))
        prefix = f"{prefix_left}{stylist.paint(vsep_ch, s_rgb)} "

        if badge_styled:
            b_vis = vis_width(badge_styled)
            v_vis = vis_width(val_styled)
            if v_vis + 2 + b_vis <= avail_val_w:
                gap = avail_val_w - v_vis - b_vis
                return f"{prefix}{val_styled}{' ' * gap}{badge_styled}"
            max_v = max(8, avail_val_w - b_vis - 2)
            v_plain = ANSI_RE.sub("", val_styled)
            trunc = stylist.paint(truncate_plain(v_plain, max_v, not stylist.ascii_mode), val_col)
            gap = max(1, avail_val_w - vis_width(trunc) - b_vis)
            return f"{prefix}{trunc}{' ' * gap}{badge_styled}"

        if vis_width(val_styled) > avail_val_w:
            v_plain = ANSI_RE.sub("", val_styled)
            return f"{prefix}{stylist.paint(truncate_plain(v_plain, avail_val_w, not stylist.ascii_mode), val_col)}"
        return f"{prefix}{val_styled}"

    def section_header(num: str, glyph: str, title: str, accent_glyph) -> list[str]:
        if stylist.ascii_mode:
            head = stylist.paint(f"  [{num}] {title}", PALETTE["kali_blue"], bold=True)
            rule = f"  {stylist.paint(hz * max(10, panel_w - 2), rule_col)}"
            return [head, rule]
        # Luminous heading: dark indigo bracket -> vivid accent glyph -> shiny gradient title -> subtle dark rule
        num_part = stylist.paint(f"[{num}]", PALETTE["violet"], bold=True)
        g_part = stylist.paint(glyph, accent_glyph, bold=True)
        t_part = stylist.gradient_text(title, HEADING_STOPS, bold=True)
        head_left = f"  {num_part} {g_part} {t_part}"
        rem = max(4, panel_w - vis_width(head_left) - 1)
        rule = stylist.gradient_text(hz * rem, [PALETTE["kali_blue"], PALETTE["dark_indigo"], PALETTE["rule"]])
        return [f"{head_left} {rule}"]

    # ── Masthead ─────────────────────────────────────────────────
    priv_badge = (
        stylist.paint("● ROOT", PALETTE["red"], bold=True)
        if uid == 0
        else stylist.paint("● AUTHENTICATED", PALETTE["green"], bold=True)
    )
    sess_badge = stylist.paint(detect_session_label(), lbl_col)
    identity_left = (
        "  "
        + stylist.paint(ic["user"] + " ", PALETTE["magenta"], bold=True)
        + stylist.paint(user, PALETTE["cyan"], bold=True)
        + stylist.paint("@", lbl_col)
        + stylist.paint(host_name, PALETTE["violet"], bold=True)
        + (f"  {stylist.paint(vsep_ch, rule_col)}  {sess_badge}" if panel_w >= 62 else "")
    )
    r_pad = max(1, panel_w - vis_width(identity_left) - vis_width(priv_badge))
    masthead = f"{identity_left}{' ' * r_pad}{priv_badge}" if panel_w >= 48 else identity_left
    top_rule = "  " + stylist.gradient_text(heavy_hz * max(10, panel_w - 2), [PALETTE["deep_violet"], PALETTE["violet"], PALETTE["kali_blue"], PALETTE["cyan"]])

    lines: list[str] = [masthead, top_rule, ""]

    # ── [01] SYSTEM ──────────────────────────────────────────────
    lines.extend(section_header("01", ic["system"], "SYSTEM", PALETTE["cyan"]))
    lines.append(format_row(ic["system"], "OS", stylist.paint(os_disp, val_col, bold=True), PALETTE["cyan"], PALETTE["kali_blue"]))
    lines.append(format_row(ic["kernel"], "Kernel", stylist.paint(kern_str, val_col), PALETTE["kali_blue"], PALETTE["kali_blue"]))
    lines.append(format_row(ic["uptime"], "Uptime", stylist.paint(up_disp, sec_val_col), PALETTE["violet"], PALETTE["dark_indigo"]))
    lines.append(format_row(ic["desktop"], "Desktop", stylist.paint(de_wm, val_col), PALETTE["magenta"], PALETTE["dark_indigo"]))
    lines.append(format_row(ic["shell"], "Shell", stylist.paint(sh_str, PALETTE["cyan"], bold=True), PALETTE["crimson"], PALETTE["kali_blue"]))
    lines.append("")

    # ── [02] HARDWARE ────────────────────────────────────────────
    lines.extend(section_header("02", ic["hardware"], "HARDWARE", PALETTE["violet"]))
    lines.append(format_row(ic["cpu"], "CPU", stylist.paint(cpu_name, val_col), PALETTE["kali_blue"], PALETTE["kali_blue"], stylist.paint("ACTIVE", PALETTE["green"], bold=True) if panel_w >= 58 else ""))
    if cpu_pct is not None:
        lines.append(format_row(ic["cpu"], "CPU Load", render_diamond_meter(cpu_pct, meter_segs, stylist, "cpu"), PALETTE["violet"], PALETTE["dark_indigo"]))
    lines.append(format_row(ic["gpu"], "GPU", stylist.paint(gpu_str, val_col), PALETTE["magenta"], PALETTE["dark_indigo"], stylist.paint("ACTIVE", PALETTE["green"], bold=True) if (gpu_active and panel_w >= 58) else ""))
    lines.append(format_row(ic["ram"], "Memory", render_diamond_meter(mem_pct, meter_segs, stylist, "memory", detail=stylist.paint(mem_txt, sec_val_col)) if mem_tot > 0 else stylist.paint("N/A", lbl_col), PALETTE["cyan"], PALETTE["kali_blue"]))
    lines.append(format_row(ic["ram"], "Swap", render_diamond_meter(swap_pct, meter_segs, stylist, "swap", detail=stylist.paint(swap_txt, sec_val_col)) if swap_tot > 0 else stylist.paint("Disabled", lbl_col), PALETTE["kali_blue"], PALETTE["dark_indigo"]))
    if root_disk:
        lines.append(format_row(ic["disk"], "Storage", render_diamond_meter(d_pct, meter_segs, stylist, "storage", detail=stylist.paint(d_txt, sec_val_col)), PALETTE["violet"], PALETTE["kali_blue"]))
    if bat_cap is not None:
        lines.append(format_row(ic["battery"], "Power", render_diamond_meter(bat_cap, meter_segs, stylist, "power", detail=stylist.paint(bat_st, sec_val_col)), PALETTE["cyan"], PALETTE["kali_blue"]))
    lines.append("")

    # ── [03] NETWORK ─────────────────────────────────────────────
    lines.extend(section_header("03", ic["network"], "NETWORK", PALETTE["magenta"]))
    if ifname:
        state_col = PALETTE["green"] if net_state == "ONLINE" else PALETTE["yellow"]
        iface_val = f"{stylist.paint(ifname, PALETTE['cyan'], bold=True)} {stylist.paint('·', rule_col)} {stylist.paint(net_state, state_col, bold=True)}"
        ip_disp = stylist.paint(ipv4, PALETTE["cyan"], bold=True) if (show_ip and ipv4) else stylist.paint("IP REDACTED (--show-ip)", lbl_col)
        link_col = PALETTE["green"] if "CONNECTED" in conn_desc else PALETTE["yellow"]
        lines.append(format_row(ic["iface"], "Interface", iface_val, PALETTE["cyan"], PALETTE["kali_blue"]))
        lines.append(format_row(ic["ip"], "IP Address", ip_disp, PALETTE["violet"], PALETTE["dark_indigo"]))
        lines.append(format_row(ic["wifi"], "Wi-Fi", stylist.paint(conn_desc, link_col, bold=True), PALETTE["magenta"], PALETTE["kali_blue"]))
    else:
        lines.append(format_row(ic["iface"], "Interface", stylist.paint("No active default route", sec_val_col), PALETTE["crimson"], PALETTE["dark_indigo"], stylist.paint("OFFLINE", PALETTE["yellow"], bold=True)))
    lines.append("")

    # ── [04] ENVIRONMENT ─────────────────────────────────────────
    lines.extend(section_header("04", ic["env"], "ENVIRONMENT", PALETTE["crimson"]))
    lines.append(format_row(ic["term"], "Terminal", stylist.paint(term_disp, val_col), PALETTE["kali_blue"], PALETTE["kali_blue"]))
    lines.append(format_row(ic["theme"], "Theme", stylist.paint(theme_disp, sec_val_col), PALETTE["violet"], PALETTE["dark_indigo"]))
    lines.append(format_row(ic["packages"], "Packages", stylist.paint(pkg_str, val_col), PALETTE["magenta"], PALETTE["dark_indigo"]))
    lines.append(format_row(ic["env"], "Toolchain", stylist.paint(probe_dev_tools(4 if avail_val_w < 42 else 6), PALETTE["cyan"]), PALETTE["cyan"], PALETTE["kali_blue"]))
    lines.append("")

    # ── Coordinated Spectrum Footer ──────────────────────────────
    swatches = [
        PALETTE["deep_violet"],
        PALETTE["dark_purple"],
        PALETTE["dark_indigo"],
        PALETTE["midnight_blue"],
        PALETTE["kali_blue"],
        PALETTE["cyan"],
        PALETTE["magenta"],
        PALETTE["crimson"],
    ]
    dots = " ".join(stylist.paint(ic["dot"], c, bold=True) for c in swatches)
    tag = stylist.gradient_text("KALI // WORKSTATION V3", [PALETTE["violet"], PALETTE["kali_blue"], PALETTE["cyan"]], bold=True)
    left_foot = f"  {stylist.paint(heavy_hz * 2, PALETTE['dark_purple'])} {dots} "
    right_foot = f" {tag} {stylist.paint(heavy_hz * 2, PALETTE['cyan'])}"
    mid_len = max(2, panel_w - vis_width(left_foot) - vis_width(right_foot))
    mid_rule = stylist.gradient_text(heavy_hz * mid_len, [PALETTE["dark_indigo"], PALETTE["kali_blue"], PALETTE["violet"]])
    lines.append(f"{left_foot}{mid_rule}{right_foot}")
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

    # Top vertical padding: one completely empty line before first visible element
    sys.stdout.write("\n")

    if dragon_raw and layout in ("full", "compact"):
        gap = 3 if cols >= (dragon_w + 68) else 2
        avail_panel = cols - dragon_w - gap - 2
        if avail_panel < 46:
            layout = "top"
        else:
            panel_w = min(72, avail_panel)
            dash_lines = build_console_panel(data, panel_w, stylist, show_ip)
            dragon_colored = colorize_dragon(dragon_raw, logo_scheme, stylist)
            d_top_pad = max(0, (len(dash_lines) - len(dragon_colored)) // 2)
            p_top_pad = max(0, (len(dragon_colored) - len(dash_lines)) // 2)
            total_h = max(len(dragon_colored) + d_top_pad, len(dash_lines) + p_top_pad)
            blank_d = "\u2800" * dragon_w
            left_gap = " " * max(1, gap // 2)
            right_gap = " " * max(1, gap - len(left_gap))
            for row_idx in range(total_h):
                d_idx = row_idx - d_top_pad
                p_idx = row_idx - p_top_pad
                left_s = dragon_colored[d_idx] if 0 <= d_idx < len(dragon_colored) else blank_d
                right_s = dash_lines[p_idx] if 0 <= p_idx < len(dash_lines) else ""
                if 0 <= p_idx < len(dash_lines):
                    spine_rgb = sample_spectrum(p_idx / max(1, len(dash_lines) - 1), SPINE_STOPS)
                    spine = stylist.paint("│" if not stylist.ascii_mode else "|", spine_rgb)
                    if right_s:
                        sys.stdout.write(f" {left_s}{left_gap}{spine}{right_gap}{right_s}\n")
                    else:
                        sys.stdout.write(f" {left_s}{left_gap}{spine}\n")
                else:
                    sys.stdout.write(f" {left_s}\n")
            # Bottom vertical padding: one completely empty line after last visible element
            sys.stdout.write("\n")
            return 0

    if dragon_raw and layout == "top":
        dragon_colored = colorize_dragon(dragon_raw, logo_scheme, stylist)
        panel_w = min(76, max(38, cols - 2))
        pad_d = " " * max(1, (panel_w - dragon_w) // 2)
        for ln in dragon_colored:
            sys.stdout.write(f"{pad_d}{ln}\n")
        sys.stdout.write("\n")
        dash_lines = build_console_panel(data, panel_w, stylist, show_ip)
        for ln in dash_lines:
            sys.stdout.write(f" {ln}\n")
        sys.stdout.write("\n")
        return 0

    panel_w = min(76, max(38, cols - 2))
    dash_lines = build_console_panel(data, panel_w, stylist, show_ip)
    for ln in dash_lines:
        sys.stdout.write(f" {ln}\n")
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
