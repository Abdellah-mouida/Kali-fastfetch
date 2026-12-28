#!/usr/bin/env python3
"""KaliFastfetch Cybersecurity Console Renderer.

Transforms live Fastfetch JSON telemetry and local Linux sysfs/procfs probes
into a unified Kali Linux workstation console aligned with the Kali dragon.
"""

import json
import os
import re
import shutil
import sys

ANSI_RE = re.compile(r"\x1b\[[0-9;]*m")

# Cohesive Kali-inspired AMOLED palette:
# - Kali Blue: primary headings & identity accents
# - Cyan: secondary technical & network highlights
# - White / Light Gray: primary readable values
# - Muted Gray: labels, rules, and secondary metadata
# - Green / Yellow / Red: semantic health & threshold indicators
PALETTE = {
    "kali_blue": (54, 123, 245),   # #367BF5
    "cyan": (0, 215, 255),         # #00D7FF
    "white": (230, 241, 255),      # #E6F1FF
    "light_gray": (186, 202, 222), # #BACADE
    "muted": (129, 149, 174),      # #8195AE
    "rule": (68, 88, 114),         # #445872
    "violet": (167, 139, 250),     # #A78BFA (subtle dragon gradient tail)
    "green": (50, 213, 131),       # #32D583
    "yellow": (255, 181, 71),      # #FFB547
    "red": (255, 90, 112),         # #FF5A70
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
        "shell": "󰆍",
        "cpu": "󰻠",
        "gpu": "󰢮",
        "ram": "󰍛",
        "disk": "󰋊",
        "battery": "󰁹",
        "iface": "󰖟",
        "wifi": "󰤨",
        "security": "󰒃",
        "theme": "󰏘",
        "packages": "󰏖",
        "term": "󰆍",
        "dot": "●",
        "marker": "◆",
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
        "shell": "▸",
        "cpu": "◈",
        "gpu": "◇",
        "ram": "▥",
        "disk": "◫",
        "battery": "⏻",
        "iface": "⇄",
        "wifi": "◉",
        "security": "◊",
        "theme": "◐",
        "packages": "▫",
        "term": "▸",
        "dot": "●",
        "marker": "◆",
    },
    "ascii": {
        "system": "[SYS]",
        "hardware": "[HW]",
        "network": "[NET]",
        "env": "[ENV]",
        "user": "[U]",
        "host": "[H]",
        "kernel": "[K]",
        "uptime": "[T]",
        "desktop": "[D]",
        "shell": "[$]",
        "cpu": "[C]",
        "gpu": "[G]",
        "ram": "[M]",
        "disk": "[S]",
        "battery": "[B]",
        "iface": "[N]",
        "wifi": "[W]",
        "security": "[#]",
        "theme": "[A]",
        "packages": "[P]",
        "term": "[>]",
        "dot": "*",
        "marker": ">",
    },
}


def vis_len(s: str) -> int:
    return len(ANSI_RE.sub("", s))


def truncate_plain(s: str, max_len: int, unicode_ok: bool = True) -> str:
    if max_len <= 0:
        return ""
    plain = ANSI_RE.sub("", s)
    if len(plain) <= max_len:
        return s
    if max_len <= 2:
        return plain[:max_len]
    ell = "…" if (unicode_ok and max_len > 3) else "."
    return plain[: max_len - 1] + ell


class Stylist:
    def __init__(self, color_mode: str, theme: str, icon_mode: str):
        self.color_mode = color_mode
        self.theme = theme
        self.icon_mode = icon_mode
        self.ascii_mode = icon_mode == "ascii"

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
        if r > 210 and g > 210:
            return 255
        if r > 160 and g > 180:
            return 251
        if r < 90 and g < 105:
            return 240
        return 103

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
            return 90 if r < 90 else 37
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
            rgb = PALETTE["kali_blue"]
        elif scheme == "violet":
            rgb = PALETTE["violet"]
        elif scheme == "mono":
            rgb = PALETTE["white"]
        else:
            if t <= 0.55:
                u = t / 0.55
                rgb = (lerp(0, 54, u), lerp(215, 123, u), lerp(255, 245, u))
            else:
                u = (t - 0.55) / 0.45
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
            return PALETTE["yellow"]
        return PALETTE["red"]
    if pct < 50:
        return PALETTE["green"]
    if pct < 80:
        return PALETTE["yellow"]
    return PALETTE["red"]


def render_bar(pct: float, width: int, stylist: Stylist, invert: bool = False) -> str:
    pct_clamped = max(0.0, min(100.0, pct))
    filled = int(round((pct_clamped / 100.0) * width))
    empty = width - filled
    if stylist.ascii_mode:
        ch_fill, ch_empty = "#", "-"
    elif stylist.theme == "amoled":
        ch_fill, ch_empty = "━", "─"
    else:
        ch_fill, ch_empty = "█", "░"
    col = threshold_color(pct_clamped, invert=invert)
    bar_str = stylist.paint(ch_fill * filled, col, bold=True) + stylist.paint(ch_empty * empty, PALETTE["rule"])
    pct_str = stylist.paint(f"{int(round(pct_clamped)):3d}%", col, bold=True)
    return f"{stylist.paint('[', PALETTE['muted'])}{bar_str}{stylist.paint(']', PALETTE['muted'])} {pct_str}"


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
    """Read real link state and wireless telemetry from sysfs/procfs."""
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

    is_wireless = os.path.isdir(f"/sys/class/net/{ifname}/wireless")
    if is_wireless:
        # Parse /proc/net/wireless for genuine signal strength
        try:
            with open("/proc/net/wireless", "r", encoding="utf-8") as fh:
                for ln in fh.readlines()[2:]:
                    cols = ln.split()
                    if cols and cols[0].rstrip(":") == ifname:
                        link_val = float(cols[2].rstrip("."))
                        sig_dbm = int(float(cols[3].rstrip(".")))
                        pct = max(0, min(100, int(round(link_val / 70.0 * 100.0))))
                        return (f"Wi-Fi · Signal {pct}% ({sig_dbm} dBm)", "ONLINE")
        except (OSError, ValueError, IndexError):
            pass
        return ("Wi-Fi · Connected", "ONLINE" if operstate == "up" else operstate.upper())

    speed_path = f"/sys/class/net/{ifname}/speed"
    if os.path.isfile(speed_path):
        try:
            with open(speed_path, "r", encoding="utf-8") as fh:
                spd = int(fh.read().strip())
                if spd > 0:
                    return (f"Wired · {spd} Mbps", "ONLINE" if operstate == "up" else operstate.upper())
        except (OSError, ValueError):
            pass

    return (f"Link {operstate.upper()}", "ONLINE" if operstate == "up" else operstate.upper())


def probe_dev_tools() -> str:
    """Detect real development and security tools available on PATH."""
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
    return " · ".join(found[:6])


def build_console_panel(data: dict, panel_w: int, stylist: Stylist, show_ip: bool) -> list[str]:
    """Render an open-framed, 4-section cybersecurity console aligned to ~31-33 rows."""
    ic = ICONS[stylist.icon_mode]
    hz = "-" if stylist.ascii_mode else "─"
    heavy_hz = "=" if stylist.ascii_mode else "━"
    rail = "|" if stylist.ascii_mode else "│"

    accent_head = PALETTE["kali_blue"]
    accent_sec = PALETTE["cyan"]
    lbl_col = PALETTE["muted"]
    val_col = PALETTE["white"]
    sec_val_col = PALETTE["light_gray"]
    rule_col = PALETTE["rule"]

    lbl_w = 10 if panel_w >= 54 else 8
    bar_w = 10 if panel_w >= 58 else 8

    # Helpers to format consistent rows inside the unified panel
    def format_row(glyph: str, label: str, val_styled: str, right_styled: str = "", glyph_col=None) -> str:
        g_col = glyph_col or PALETTE["muted"]
        if stylist.ascii_mode:
            prefix = stylist.paint(f"  {label:<{lbl_w}}", lbl_col)
        else:
            prefix = f"  {stylist.paint(glyph, g_col)}  {stylist.paint(f'{label:<{lbl_w}}', lbl_col)}"
        left = f"{prefix} {val_styled}"
        if right_styled:
            l_vis = vis_len(left)
            r_vis = vis_len(right_styled)
            if l_vis + 2 + r_vis > panel_w:
                max_val = max(8, panel_w - vis_len(prefix) - 1 - r_vis - 2)
                val_plain = ANSI_RE.sub("", val_styled)
                if len(val_plain) > max_val:
                    left = f"{prefix} {stylist.paint(truncate_plain(val_plain, max_val, not stylist.ascii_mode), val_col)}"
                    l_vis = vis_len(left)
            gap = max(1, panel_w - l_vis - r_vis)
            return f"{left}{' ' * gap}{right_styled}"
        if vis_len(left) > panel_w:
            p_vis = vis_len(prefix) + 1
            val_plain = ANSI_RE.sub("", val_styled)
            return f"{prefix} {stylist.paint(truncate_plain(val_plain, max(6, panel_w - p_vis), not stylist.ascii_mode), val_col)}"
        return left

    def section_header(num: str, glyph: str, title: str) -> str:
        if stylist.ascii_mode:
            head_left = stylist.paint(f"[{num}] {title}", accent_head, bold=True)
        else:
            head_left = (
                stylist.paint(f"[{num}]", accent_sec, bold=True)
                + " "
                + stylist.paint(glyph, accent_head, bold=True)
                + " "
                + stylist.paint(title, accent_head, bold=True)
            )
        rem = max(3, panel_w - vis_len(head_left) - 1)
        return f"{head_left} {stylist.paint(hz * rem, rule_col)}"

    # Gather live Fastfetch telemetry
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

    up_str = format_uptime(data.get("Uptime", {}).get("uptime", 0))
    wm_res = data.get("WM", {})
    de_res = data.get("DE", {})
    de_str = f"{de_res.get('prettyName', '')} {de_res.get('version', '')}".strip()
    wm_str = wm_res.get("prettyName", "")
    proto = wm_res.get("protocolName") or os.environ.get("XDG_SESSION_TYPE", "")
    de_wm = " / ".join(x for x in [de_str, wm_str] if x) or "Headless / TTY"
    if proto and panel_w >= 56:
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

    host_res = data.get("Host", {})
    host_model = " ".join(x for x in [host_res.get("family", ""), host_res.get("name", "")] if x).strip() or host_res.get("vendor", "Generic Host")

    # Masthead anchored at the top of the panel
    priv_badge = (
        stylist.paint("ROOT", PALETTE["red"], bold=True)
        if uid == 0
        else stylist.paint("AUTHENTICATED", PALETTE["green"], bold=True)
    )
    sess_badge = stylist.paint(detect_session_label(), lbl_col)
    identity_left = (
        stylist.paint(ic["user"] + " ", accent_sec, bold=True)
        + stylist.paint(user, accent_sec, bold=True)
        + stylist.paint("@", lbl_col)
        + stylist.paint(host_name, accent_head, bold=True)
        + (f"  {stylist.paint(rail, rule_col)}  {sess_badge}" if panel_w >= 62 else "")
    )
    r_pad = max(1, panel_w - vis_len(identity_left) - vis_len(priv_badge))
    masthead = f"{identity_left}{' ' * r_pad}{priv_badge}" if panel_w >= 48 else identity_left
    top_rule = stylist.paint(heavy_hz * panel_w, accent_head)

    lines: list[str] = [masthead, top_rule, ""]

    # ── 01 · SYSTEM ──────────────────────────────────────────────
    lines.append(section_header("01", ic["system"], "SYSTEM"))
    os_disp = f"{os_name} ({kern_arch})" if kern_arch else os_name
    lines.append(format_row(ic["system"], "OS", stylist.paint(os_disp, val_col, bold=True)))
    lines.append(format_row(ic["kernel"], "Kernel", stylist.paint(kern_str, val_col)))
    lines.append(format_row(ic["uptime"], "Uptime", stylist.paint(up_str, val_col), stylist.paint(host_model, sec_val_col) if panel_w >= 54 else ""))
    lines.append(format_row(ic["desktop"], "DE / WM", stylist.paint(de_wm, val_col)))
    lines.append(format_row(ic["shell"], "Shell", stylist.paint(sh_str, val_col)))
    lines.append("")

    # ── 02 · HARDWARE ────────────────────────────────────────────
    lines.append(section_header("02", ic["hardware"], "HARDWARE"))
    cpu_res = data.get("CPU", {})
    cpu_base = (cpu_res.get("cpu") or "Unknown CPU").replace("(R)", "").replace("(TM)", "").replace("  ", " ").strip()
    cores_l = cpu_res.get("cores", {}).get("logical")
    cpu_name = f"{cpu_base} ({cores_l}c)" if (cores_l and panel_w >= 62) else cpu_base
    cpu_usage_list = data.get("CPUUsage", [])
    cpu_pct = None
    if isinstance(cpu_usage_list, list) and cpu_usage_list:
        vals = [float(v) for v in cpu_usage_list if isinstance(v, (int, float))]
        if vals:
            cpu_pct = sum(vals) / len(vals)
    cpu_right = render_bar(cpu_pct, bar_w, stylist) if cpu_pct is not None else stylist.paint("ACTIVE", PALETTE["green"], bold=True)
    lines.append(format_row(ic["cpu"], "CPU", stylist.paint(cpu_name, val_col), cpu_right))

    gpu_list = data.get("GPU", [])
    gpu_str = "None detected"
    gpu_right = ""
    if isinstance(gpu_list, list) and gpu_list:
        g0 = gpu_list[0]
        gpu_str = " ".join(x for x in [g0.get("vendor", ""), g0.get("name", "")] if x).strip() or "GPU"
        gpu_right = stylist.paint("ACTIVE", PALETTE["green"], bold=True)
    lines.append(format_row(ic["gpu"], "GPU", stylist.paint(gpu_str, val_col), gpu_right if panel_w >= 54 else ""))

    mem_res = data.get("Memory", {})
    mem_tot = mem_res.get("total", 0) or 0
    mem_used = mem_res.get("used", 0) or 0
    mem_pct = (mem_used / mem_tot * 100.0) if mem_tot > 0 else 0.0
    mem_txt = f"{format_bytes(mem_used)} / {format_bytes(mem_tot)}" if mem_tot > 0 else "N/A"
    lines.append(format_row(ic["ram"], "Memory", stylist.paint(mem_txt, val_col), render_bar(mem_pct, bar_w, stylist) if mem_tot > 0 else ""))

    swap_list = data.get("Swap", [])
    swap_used = sum((s.get("used", 0) or 0) for s in swap_list) if isinstance(swap_list, list) else 0
    swap_tot = sum((s.get("total", 0) or 0) for s in swap_list) if isinstance(swap_list, list) else 0
    swap_pct = (swap_used / swap_tot * 100.0) if swap_tot > 0 else 0.0
    swap_txt = f"{format_bytes(swap_used)} / {format_bytes(swap_tot)}" if swap_tot > 0 else "Disabled"
    lines.append(format_row(ic["ram"], "Swap", stylist.paint(swap_txt, sec_val_col), render_bar(swap_pct, bar_w, stylist) if swap_tot > 0 else ""))

    disk_list = data.get("Disk", [])
    root_disk = next((d for d in disk_list if d.get("mountpoint") == "/"), disk_list[0]) if isinstance(disk_list, list) and disk_list else None
    if root_disk:
        b = root_disk.get("bytes", {})
        d_tot = b.get("total", 0) or 0
        d_free = b.get("free", 0) or 0
        d_used = max(0, d_tot - d_free)
        d_pct = (d_used / d_tot * 100.0) if d_tot > 0 else 0.0
        fs_type = root_disk.get("filesystem", "")
        d_txt = f"{format_bytes(d_used)} / {format_bytes(d_tot)}" + (f" ({fs_type})" if fs_type and panel_w >= 56 else "")
        lines.append(format_row(ic["disk"], "Storage", stylist.paint(d_txt, val_col), render_bar(d_pct, bar_w, stylist)))

    bat_list = data.get("Battery", [])
    if isinstance(bat_list, list) and bat_list:
        b0 = bat_list[0]
        cap = float(b0.get("capacity") or 0.0)
        st = ", ".join(b0.get("status", [])) or "Present"
        lines.append(format_row(ic["battery"], "Power", stylist.paint(st, sec_val_col), render_bar(cap, bar_w, stylist, invert=True)))
    lines.append("")

    # ── 03 · NETWORK ─────────────────────────────────────────────
    lines.append(section_header("03", ic["network"], "NETWORK"))
    lip_list = data.get("LocalIp", [])
    if isinstance(lip_list, list) and lip_list:
        iface = next((x for x in lip_list if x.get("defaultRoute")), lip_list[0])
        ifname = iface.get("name", "eth0")
        ipv4 = iface.get("ipv4", "")
        conn_desc, net_state = probe_network_details(ifname)
        state_col = PALETTE["green"] if net_state == "ONLINE" else PALETTE["yellow"]
        ip_disp = ipv4 if (show_ip and ipv4) else "IP REDACTED (--show-ip)"
        lines.append(format_row(ic["iface"], "Interface", stylist.paint(ifname, accent_sec, bold=True), stylist.paint(net_state, state_col, bold=True)))
        lines.append(format_row(ic["wifi"], "Link", stylist.paint(conn_desc, val_col)))
        lines.append(format_row(ic["security"], "Local IP", stylist.paint(ip_disp, sec_val_col if not show_ip else accent_sec)))
    else:
        lines.append(format_row(ic["iface"], "Interface", stylist.paint("No active default route", sec_val_col), stylist.paint("OFFLINE", PALETTE["yellow"], bold=True)))
    lines.append("")

    # ── 04 · ENVIRONMENT ─────────────────────────────────────────
    lines.append(section_header("04", ic["env"], "ENVIRONMENT"))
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

    lines.append(format_row(ic["term"], "Terminal", stylist.paint(term_disp, val_col)))
    lines.append(format_row(ic["theme"], "Theme", stylist.paint(theme_disp, sec_val_col)))
    lines.append(format_row(ic["packages"], "Packages", stylist.paint(pkg_str, val_col)))
    lines.append(format_row(ic["env"], "Toolchain", stylist.paint(probe_dev_tools(), accent_sec)))
    lines.append("")

    # Palette & unified console footer
    swatches = [
        PALETTE["kali_blue"],
        PALETTE["cyan"],
        PALETTE["white"],
        PALETTE["muted"],
        PALETTE["green"],
        PALETTE["yellow"],
        PALETTE["red"],
    ]
    dots = "  ".join(stylist.paint(ic["dot"], c, bold=True) for c in swatches)
    tag = stylist.paint("KALI // CONSOLE", lbl_col)
    left_foot = f"{stylist.paint(heavy_hz * 2, accent_head)} {dots} "
    right_foot = f" {tag} {stylist.paint(heavy_hz * 2, accent_head)}"
    mid_len = max(2, panel_w - vis_len(left_foot) - vis_len(right_foot))
    lines.append(f"{left_foot}{stylist.paint(heavy_hz * mid_len, rule_col)}{right_foot}")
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
        # Pad short dragon lines with Braille Blank (U+2800) so glyph advance widths match
        dragon_raw = [ln.ljust(dragon_w, "\u2800") for ln in dragon_raw]

    if dragon_raw and layout in ("full", "compact"):
        gap = 3 if cols >= (dragon_w + 68) else 2
        avail_panel = cols - dragon_w - gap - 2  # 1 leading space + 1 safety margin <= cols
        if avail_panel < 46:
            layout = "top"
        else:
            panel_w = min(68, avail_panel)
            dash_lines = build_console_panel(data, panel_w, stylist, show_ip)
            dragon_colored = colorize_dragon(dragon_raw, logo_scheme, stylist)
            d_top_pad = max(0, (len(dash_lines) - len(dragon_colored)) // 2)
            p_top_pad = max(0, (len(dragon_colored) - len(dash_lines)) // 2)
            total_h = max(len(dragon_colored) + d_top_pad, len(dash_lines) + p_top_pad)
            blank_d = "\u2800" * dragon_w
            spine = stylist.paint("│" if not stylist.ascii_mode else "|", PALETTE["rule"])
            left_gap = " " * max(1, gap // 2)
            right_gap = " " * max(1, gap - len(left_gap))
            for row_idx in range(total_h):
                d_idx = row_idx - d_top_pad
                p_idx = row_idx - p_top_pad
                left_s = dragon_colored[d_idx] if 0 <= d_idx < len(dragon_colored) else blank_d
                right_s = dash_lines[p_idx] if 0 <= p_idx < len(dash_lines) else ""
                if 0 <= p_idx < len(dash_lines):
                    if right_s:
                        sys.stdout.write(f" {left_s}{left_gap}{spine}{right_gap}{right_s}\n")
                    else:
                        sys.stdout.write(f" {left_s}{left_gap}{spine}\n")
                else:
                    sys.stdout.write(f" {left_s}\n")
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
        return 0

    panel_w = min(76, max(38, cols - 2))
    dash_lines = build_console_panel(data, panel_w, stylist, show_ip)
    for ln in dash_lines:
        sys.stdout.write(f" {ln}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
