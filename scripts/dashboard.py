#!/usr/bin/env python3
"""KaliFastfetch Hacker Mode Dashboard Renderer.

Consumes structured JSON telemetry produced by Fastfetch and renders a
bordered, icon-aligned cybersecurity dashboard alongside the Kali dragon.
"""

import json
import os
import re
import sys

ANSI_RE = re.compile(r"\x1b\[[0-9;]*m")

PALETTE = {
    "black": (0, 0, 0),
    "surface": (8, 11, 18),
    "blue": (54, 123, 245),
    "cyan": (0, 215, 255),
    "light_blue": (143, 203, 255),
    "violet": (167, 139, 250),
    "green": (50, 213, 131),
    "amber": (255, 181, 71),
    "red": (255, 90, 112),
    "text": (230, 241, 255),
    "muted": (129, 149, 174),
}

ICONS = {
    "nerd": {
        "identity": "󰀄",
        "host": "󰌢",
        "os": "󰣇",
        "kernel": "󰒋",
        "shell": "󰆍",
        "desktop": "󰇄",
        "cpu": "󰻠",
        "gpu": "󰢮",
        "ram": "󰍛",
        "disk": "󰋊",
        "network": "󰖟",
        "battery": "󰁹",
        "uptime": "󰥔",
        "packages": "󰏖",
        "theme": "󰏘",
        "security": "󰒃",
        "dot": "●",
    },
    "unicode": {
        "identity": "◈",
        "host": "▣",
        "os": "◆",
        "kernel": "◎",
        "shell": "▸",
        "desktop": "▤",
        "cpu": "◈",
        "gpu": "◇",
        "ram": "▥",
        "disk": "◫",
        "network": "⇄",
        "battery": "⏻",
        "uptime": "◷",
        "packages": "▫",
        "theme": "◐",
        "security": "◊",
        "dot": "●",
    },
    "ascii": {
        "identity": "[U]",
        "host": "[H]",
        "os": "[O]",
        "kernel": "[K]",
        "shell": "[$]",
        "desktop": "[D]",
        "cpu": "[C]",
        "gpu": "[G]",
        "ram": "[M]",
        "disk": "[S]",
        "network": "[N]",
        "battery": "[B]",
        "uptime": "[T]",
        "packages": "[P]",
        "theme": "[A]",
        "security": "[#]",
        "dot": "*",
    },
}


def vis_len(s: str) -> int:
    return len(ANSI_RE.sub("", s))


def truncate_vis(s: str, max_len: int) -> str:
    if max_len <= 0:
        return ""
    plain = ANSI_RE.sub("", s)
    if len(plain) <= max_len:
        return s
    if max_len <= 2:
        return plain[:max_len]
    # Re-truncate plain cleanly when ANSI clipping would be unsafe
    return plain[: max_len - 1] + ("…" if max_len > 3 and not plain.isascii() else ".")


class Stylist:
    def __init__(self, color_mode: str, theme: str, icon_mode: str):
        self.color_mode = color_mode
        self.theme = theme
        self.icon_mode = icon_mode
        self.ascii_box = icon_mode == "ascii"

    def fg(self, rgb, bold: bool = False) -> str:
        if self.color_mode == "none":
            return ""
        r, g, b = rgb
        prefix = "1;" if bold else ""
        if self.color_mode == "truecolor":
            return f"\x1b[{prefix}38;2;{r};{g};{b}m"
        if self.color_mode == "256":
            c = self._to_256(r, g, b)
            return f"\x1b[{prefix}38;5;{c}m"
        c = self._to_ansi(r, g, b)
        return f"\x1b[{prefix}{c}m"

    def rst(self) -> str:
        return "" if self.color_mode == "none" else "\x1b[0m"

    def paint(self, text: str, rgb, bold: bool = False) -> str:
        if self.color_mode == "none" or not text:
            return text
        return f"{self.fg(rgb, bold)}{text}{self.rst()}"

    @staticmethod
    def _to_256(r: int, g: int, b: int) -> int:
        if r < 40 and g > 180:
            return 45
        if r < 90 and b > 200:
            return 33
        if r > 140 and b > 220 and g < 170:
            return 141
        if g > 190 and r < 80:
            return 48
        if r > 200 and g > 150 and b < 120:
            return 215
        if r > 200 and g < 120:
            return 204
        if r > 200 and g > 200:
            return 255
        if r < 145 and g < 165 and b < 190:
            return 103
        return 111

    @staticmethod
    def _to_ansi(r: int, g: int, b: int) -> int:
        if r < 40 and g > 180:
            return 96
        if r < 90 and b > 200:
            return 94
        if r > 140 and b > 220 and g < 170:
            return 95
        if g > 190 and r < 80:
            return 92
        if r > 200 and g > 150 and b < 120:
            return 93
        if r > 200 and g < 120:
            return 91
        if r < 145 and g < 165 and b < 190:
            return 37
        return 97


def lerp(a: int, b: int, t: float) -> int:
    t = max(0.0, min(1.0, t))
    return int(a + (b - a) * t)


def colorize_dragon(lines: list[str], scheme: str, stylist: Stylist) -> list[str]:
    if not lines:
        return []
    if stylist.color_mode == "none":
        return lines
    n = len(lines)
    out = []
    for i, line in enumerate(lines):
        t = i / max(1, n - 1)
        if scheme == "cyan":
            rgb = PALETTE["cyan"]
        elif scheme == "blue":
            rgb = PALETTE["blue"]
        elif scheme == "violet":
            rgb = PALETTE["violet"]
        elif scheme == "mono":
            rgb = PALETTE["text"]
        else:
            if t <= 0.5:
                u = t * 2.0
                rgb = (lerp(0, 54, u), lerp(215, 123, u), lerp(255, 245, u))
            else:
                u = (t - 0.5) * 2.0
                rgb = (lerp(54, 167, u), lerp(123, 139, u), lerp(245, 250, u))
        out.append(stylist.paint(line, rgb, bold=True))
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


def threshold_color(pct: float, invert: bool = False):
    if invert:
        if pct >= 50:
            return PALETTE["green"]
        if pct >= 25:
            return PALETTE["amber"]
        return PALETTE["red"]
    if pct < 50:
        return PALETTE["green"]
    if pct < 80:
        return PALETTE["amber"]
    return PALETTE["red"]


def render_bar(pct: float, width: int, stylist: Stylist, invert: bool = False) -> str:
    pct_clamped = max(0.0, min(100.0, pct))
    filled = int(round((pct_clamped / 100.0) * width))
    empty = width - filled
    if stylist.ascii_box:
        ch_fill, ch_empty = "#", "-"
    elif stylist.theme == "amoled":
        ch_fill, ch_empty = "━", "─"
    else:
        ch_fill, ch_empty = "█", "░"
    col = threshold_color(pct_clamped, invert=invert)
    bar_str = stylist.paint(ch_fill * filled, col, bold=True) + stylist.paint(ch_empty * empty, PALETTE["muted"])
    pct_str = stylist.paint(f"{int(round(pct_clamped)):3d}%", col, bold=True)
    if stylist.ascii_box:
        return f"[{bar_str}] {pct_str}"
    return f"{stylist.paint('[', PALETTE['muted'])}{bar_str}{stylist.paint(']', PALETTE['muted'])} {pct_str}"


def build_box(num: str, icon: str, title: str, rows: list[tuple[str, str]], width: int, stylist: Stylist) -> list[str]:
    border_rgb = PALETTE["muted"] if stylist.theme == "amoled" else PALETTE["blue"]
    title_rgb = PALETTE["text"] if stylist.theme == "amoled" else PALETTE["light_blue"]
    icon_rgb = PALETTE["cyan"]

    if stylist.ascii_box:
        tl, tr, bl, br, hz, vt = "+", "+", "+", "+", "-", "|"
    else:
        tl, tr, bl, br, hz, vt = "┌", "┐", "└", "┘", "─", "│"

    inner_w = max(32, width - 2)
    header_plain = f"{hz} [{num}] {icon} {title} "
    fill_len = max(1, inner_w - len(header_plain))
    top_line = (
        stylist.paint(tl + hz + " ", border_rgb)
        + stylist.paint(f"[{num}]", PALETTE["violet"], bold=True)
        + " "
        + stylist.paint(icon, icon_rgb, bold=True)
        + " "
        + stylist.paint(title, title_rgb, bold=True)
        + " "
        + stylist.paint(hz * fill_len + tr, border_rgb)
    )

    lines = [top_line]
    left_edge = stylist.paint(vt, border_rgb)
    right_edge = stylist.paint(vt, border_rgb)

    for left_part, right_part in rows:
        l_vis = vis_len(left_part)
        r_vis = vis_len(right_part)
        usable = inner_w - 2  # 1 space padding left & right
        if l_vis + 1 + r_vis > usable:
            avail_l = max(12, usable - r_vis - 1) if r_vis < usable - 14 else usable
            if l_vis > avail_l:
                left_part = truncate_vis(left_part, avail_l)
                l_vis = vis_len(left_part)
            if l_vis + 1 + r_vis > usable:
                right_part = truncate_vis(right_part, max(0, usable - l_vis - 1))
                r_vis = vis_len(right_part)
        gap = max(1, usable - l_vis - r_vis) if right_part else max(0, usable - l_vis)
        content = f" {left_part}{' ' * gap}{right_part} "
        # Exact pad in case of rounding
        pad_fix = inner_w - vis_len(content)
        if pad_fix > 0:
            content += " " * pad_fix
        lines.append(f"{left_edge}{content}{right_edge}")

    bot_line = stylist.paint(bl + (hz * inner_w) + br, border_rgb)
    lines.append(bot_line)
    return lines


def clean_theme_name(raw: str) -> str:
    if not raw:
        return ""
    # Pick GTK part if Qt+GTK combined, strip bracket noise for cleaner display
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


def build_dashboard(data: dict, panel_w: int, stylist: Stylist, show_ip: bool) -> list[str]:
    ic = ICONS[stylist.icon_mode]
    lbl_w = 10 if panel_w >= 54 else 8
    bar_w = 10 if panel_w >= 58 else 8

    def mk_label(glyph: str, color, name: str) -> str:
        g_part = stylist.paint(glyph, color, bold=True)
        n_pad = f"{name:<{lbl_w}}"
        return f"{g_part} {stylist.paint(n_pad, PALETTE['light_blue'], bold=True)}"

    # [01] IDENTITY // ACCESS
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

    sh_res = data.get("Shell", {})
    sh_name = sh_res.get("prettyName") or sh_res.get("exeName") or "sh"
    sh_ver = sh_res.get("version", "")
    user_shell = title_res.get("userShell") or os.environ.get("SHELL", "")
    user_shell_name = os.path.basename(user_shell) if user_shell else ""
    if sh_name in ("sh", "dash") and user_shell_name and user_shell_name != sh_name:
        sh_str = user_shell_name
    else:
        sh_str = f"{sh_name} {sh_ver}".strip()

    term_res = data.get("Terminal", {})
    term_name = term_res.get("prettyName") or term_res.get("processName") or ""
    if term_name in ("kalifastfetch", "sh", "dash", ""):
        term_name = os.environ.get("TERM_PROGRAM") or os.environ.get("TERM", "")
    sh_term = f"{sh_str} ({term_name})" if term_name else sh_str

    wm_res = data.get("WM", {})
    proto = wm_res.get("protocolName") or os.environ.get("XDG_SESSION_TYPE", "").upper()
    sess_str = detect_session_label()
    if proto:
        sess_str = f"{sess_str} · {proto}"

    user_disp = (
        stylist.paint(user, PALETTE["cyan"], bold=True)
        + stylist.paint("@", PALETTE["muted"])
        + stylist.paint(host_name, PALETTE["violet"], bold=True)
    )
    priv_badge = (
        stylist.paint("ROOT", PALETTE["red"], bold=True)
        if uid == 0
        else stylist.paint("AUTHENTICATED", PALETTE["green"], bold=True)
    )

    sec1_rows = [
        (f"{mk_label(ic['identity'], PALETTE['cyan'], 'USER')} {user_disp}", priv_badge if panel_w >= 54 else ""),
        (f"{mk_label(ic['os'], PALETTE['blue'], 'PLATFORM')} {stylist.paint(f'{os_name} ({kern_arch})' if kern_arch else os_name, PALETTE['text'])}", ""),
        (f"{mk_label(ic['kernel'], PALETTE['violet'], 'KERNEL')} {stylist.paint(kern_str, PALETTE['text'])}", ""),
        (f"{mk_label(ic['shell'], PALETTE['cyan'], 'SHELL')} {stylist.paint(sh_term, PALETTE['text'])}", ""),
        (f"{mk_label(ic['security'], PALETTE['green'], 'SESSION')} {stylist.paint(sess_str, PALETTE['light_blue'])}", ""),
    ]

    # [02] SYSTEM // ENVIRONMENT
    host_res = data.get("Host", {})
    host_model = " ".join(x for x in [host_res.get("family", ""), host_res.get("name", "")] if x).strip() or host_res.get("vendor", "Generic Host")

    up_ms = data.get("Uptime", {}).get("uptime", 0)
    up_str = format_uptime(up_ms)
    pkgs_all = data.get("Packages", {}).get("all")
    up_pkg = f"{up_str} · {pkgs_all} pkgs" if pkgs_all is not None else up_str

    de_res = data.get("DE", {})
    de_str = f"{de_res.get('prettyName', '')} {de_res.get('version', '')}".strip()
    wm_str = wm_res.get("prettyName", "")
    de_wm = " / ".join(x for x in [de_str, wm_str] if x) or "Headless / TTY"

    disp_list = data.get("Display", [])
    disp_str = "Headless"
    if isinstance(disp_list, list) and disp_list:
        d0 = disp_list[0]
        out = d0.get("output", {})
        w, h, hz = out.get("width"), out.get("height"), out.get("refreshRate")
        if w and h:
            hz_txt = f" @ {int(round(hz))}Hz" if hz else ""
            disp_str = f"{w}x{h}{hz_txt}"

    gtk_theme = clean_theme_name(data.get("Theme", {}).get("theme2") or data.get("Theme", {}).get("theme1", ""))
    icon_theme = clean_theme_name(data.get("Icons", {}).get("icons2") or data.get("Icons", {}).get("icons1", ""))
    theme_disp = " · ".join(x for x in [gtk_theme, icon_theme] if x) or "Default"

    sec2_rows = [
        (f"{mk_label(ic['host'], PALETTE['light_blue'], 'HOST')} {stylist.paint(host_model, PALETTE['text'])}", ""),
        (f"{mk_label(ic['uptime'], PALETTE['amber'], 'UPTIME')} {stylist.paint(up_pkg, PALETTE['text'])}", ""),
        (f"{mk_label(ic['desktop'], PALETTE['cyan'], 'DESKTOP')} {stylist.paint(de_wm, PALETTE['text'])}", ""),
        (f"{mk_label(ic['desktop'], PALETTE['blue'], 'DISPLAY')} {stylist.paint(disp_str, PALETTE['text'])}", ""),
        (f"{mk_label(ic['theme'], PALETTE['violet'], 'THEME')} {stylist.paint(theme_disp, PALETTE['text'])}", ""),
    ]

    # [03] HARDWARE // PROCESSING
    cpu_res = data.get("CPU", {})
    cpu_name = (cpu_res.get("cpu") or "Unknown CPU").replace("(R)", "").replace("(TM)", "").replace("  ", " ").strip()
    cores_l = cpu_res.get("cores", {}).get("logical")
    if cores_l:
        cpu_name = f"{cpu_name} ({cores_l}c)"

    cpu_usage_list = data.get("CPUUsage", [])
    cpu_pct = None
    if isinstance(cpu_usage_list, list) and cpu_usage_list:
        vals = [float(v) for v in cpu_usage_list if isinstance(v, (int, float))]
        if vals:
            cpu_pct = sum(vals) / len(vals)

    gpu_list = data.get("GPU", [])
    gpu_str = "None detected"
    gpu_badge = ""
    if isinstance(gpu_list, list) and gpu_list:
        g0 = gpu_list[0]
        gpu_str = " ".join(x for x in [g0.get("vendor", ""), g0.get("name", "")] if x).strip() or "GPU"
        gpu_badge = stylist.paint("DETECTED", PALETTE["light_blue"], bold=True)

    sec3_rows = [
        (f"{mk_label(ic['cpu'], PALETTE['cyan'], 'CPU')} {stylist.paint(cpu_name, PALETTE['text'])}", stylist.paint("ACTIVE", PALETTE["green"], bold=True) if panel_w >= 54 else ""),
    ]
    if cpu_pct is not None:
        sec3_rows.append((f"{mk_label(ic['cpu'], PALETTE['light_blue'], 'UTIL')} {stylist.paint('Core Mean', PALETTE['muted'])}", render_bar(cpu_pct, bar_w, stylist)))
    sec3_rows.append((f"{mk_label(ic['gpu'], PALETTE['violet'], 'GPU')} {stylist.paint(gpu_str, PALETTE['text'])}", gpu_badge if panel_w >= 54 else ""))

    # [04] MEMORY // RESOURCE MONITOR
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

    sec4_rows = [
        (f"{mk_label(ic['ram'], PALETTE['cyan'], 'RAM')} {stylist.paint(mem_txt, PALETTE['text'])}", render_bar(mem_pct, bar_w, stylist) if mem_tot > 0 else ""),
        (f"{mk_label(ic['ram'], PALETTE['blue'], 'SWAP')} {stylist.paint(swap_txt, PALETTE['text'])}", render_bar(swap_pct, bar_w, stylist) if swap_tot > 0 else ""),
    ]

    # [05] STORAGE // FILESYSTEM
    disk_list = data.get("Disk", [])
    root_disk = None
    if isinstance(disk_list, list) and disk_list:
        root_disk = next((d for d in disk_list if d.get("mountpoint") == "/"), disk_list[0])

    sec5_rows = []
    if root_disk:
        b = root_disk.get("bytes", {})
        d_tot = b.get("total", 0) or 0
        d_free = b.get("free", 0) or 0
        d_used = max(0, d_tot - d_free)
        d_pct = (d_used / d_tot * 100.0) if d_tot > 0 else 0.0
        fs_type = root_disk.get("filesystem", "")
        d_txt = f"{format_bytes(d_used)}/{format_bytes(d_tot)}" + (f" ({fs_type})" if fs_type and panel_w >= 56 else "")
        sec5_rows.append((f"{mk_label(ic['disk'], PALETTE['cyan'], 'ROOT /')} {stylist.paint(d_txt, PALETTE['text'])}", render_bar(d_pct, bar_w, stylist)))
    else:
        sec5_rows.append((f"{mk_label(ic['disk'], PALETTE['cyan'], 'ROOT /')} {stylist.paint('Unavailable', PALETTE['muted'])}", ""))

    bat_list = data.get("Battery", [])
    if isinstance(bat_list, list) and bat_list:
        b0 = bat_list[0]
        cap = float(b0.get("capacity") or 0.0)
        st = ", ".join(b0.get("status", [])) or "Present"
        sec5_rows.append((f"{mk_label(ic['battery'], PALETTE['green'], 'POWER')} {stylist.paint(st, PALETTE['text'])}", render_bar(cap, bar_w, stylist, invert=True)))

    # [06] NETWORK // INTERFACES (privacy-safe by default)
    lip_list = data.get("LocalIp", [])
    if isinstance(lip_list, list) and lip_list:
        iface = next((x for x in lip_list if x.get("defaultRoute")), lip_list[0])
        ifname = iface.get("name", "eth0")
        ipv4 = iface.get("ipv4", "")
        ip_label = ipv4 if (show_ip and ipv4) else "IP REDACTED"
        net_val = f"{ifname} · {ip_label}"
        net_badge = stylist.paint("ONLINE", PALETTE["green"], bold=True)
    else:
        net_val = "No active link"
        net_badge = stylist.paint("OFFLINE", PALETTE["amber"], bold=True)

    sec6_rows = [
        (f"{mk_label(ic['network'], PALETTE['cyan'], 'IFACE')} {stylist.paint(net_val, PALETTE['text'])}", net_badge),
    ]

    out = []
    out.extend(build_box("01", ic["identity"], "IDENTITY // ACCESS", sec1_rows, panel_w, stylist))
    out.extend(build_box("02", ic["os"], "SYSTEM // ENVIRONMENT", sec2_rows, panel_w, stylist))
    out.extend(build_box("03", ic["cpu"], "HARDWARE // PROCESSING", sec3_rows, panel_w, stylist))
    out.extend(build_box("04", ic["ram"], "MEMORY // RESOURCE MONITOR", sec4_rows, panel_w, stylist))
    out.extend(build_box("05", ic["disk"], "STORAGE // FILESYSTEM", sec5_rows, panel_w, stylist))
    out.extend(build_box("06", ic["network"], "NETWORK // INTERFACES", sec6_rows, panel_w, stylist))

    # Subtle AMOLED palette strip
    swatches = [
        PALETTE["blue"],
        PALETTE["cyan"],
        PALETTE["light_blue"],
        PALETTE["violet"],
        PALETTE["green"],
        PALETTE["amber"],
        PALETTE["red"],
        PALETTE["text"],
    ]
    dots = "  ".join(stylist.paint(ic["dot"], c, bold=True) for c in swatches)
    tag = stylist.paint("AMOLED // KALI", PALETTE["muted"])
    out.append(f"  {dots}   {tag}")
    return out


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
        dragon_raw = [ln.ljust(dragon_w) for ln in dragon_raw]

    if dragon_raw and layout in ("full", "compact"):
        gap = 2
        avail_panel = cols - dragon_w - gap - 1
        if avail_panel < 46:
            layout = "top"
        else:
            panel_w = min(70, avail_panel)
            dash_lines = build_dashboard(data, panel_w, stylist, show_ip)
            dragon_colored = colorize_dragon(dragon_raw, logo_scheme, stylist)
            d_top_pad = max(0, (len(dash_lines) - len(dragon_colored)) // 2)
            p_top_pad = max(0, (len(dragon_colored) - len(dash_lines)) // 2)
            total_h = max(len(dragon_colored) + d_top_pad, len(dash_lines) + p_top_pad)
            blank_d = " " * dragon_w
            spacer = " " * gap
            for row_idx in range(total_h):
                d_idx = row_idx - d_top_pad
                p_idx = row_idx - p_top_pad
                left_s = dragon_colored[d_idx] if 0 <= d_idx < len(dragon_colored) else blank_d
                right_s = dash_lines[p_idx] if 0 <= p_idx < len(dash_lines) else ""
                if right_s:
                    sys.stdout.write(f" {left_s}{spacer}{right_s}\n")
                else:
                    sys.stdout.write(f" {left_s}\n")
            return 0

    if dragon_raw and layout == "top":
        dragon_colored = colorize_dragon(dragon_raw, logo_scheme, stylist)
        pad_d = " " * max(0, (cols - dragon_w) // 2)
        for ln in dragon_colored:
            sys.stdout.write(f"{pad_d}{ln}\n")
        sys.stdout.write("\n")

    panel_w = min(76, max(40, cols - 2))
    dash_lines = build_dashboard(data, panel_w, stylist, show_ip)
    for ln in dash_lines:
        sys.stdout.write(f" {ln}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
