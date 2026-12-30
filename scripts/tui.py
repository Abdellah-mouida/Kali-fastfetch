#!/usr/bin/env python3
"""Kali Fastfetch V3 — Full-Screen Interactive Animated Cybersecurity TUI."""

from dataclasses import dataclass, field
import fcntl
import math
import os
import select
import signal
import struct
import sys
import termios
import time
import tty

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

from dashboard import (  # noqa: E402
    ANSI_RE,
    HEADING_STOPS,
    ICONS,
    LOGO_GRADIENT_STOPS,
    PALETTE,
    SPINE_STOPS,
    Stylist,
    build_console_panel,
    colorize_dragon,
    format_bytes,
    format_uptime,
    lerp,
    pad_vis,
    render_diamond_meter,
    sample_spectrum,
    truncate_plain,
    vis_width,
)
from telemetry import TelemetryStore, format_rate, sparkline  # noqa: E402

PRELAUNCH_TEXT = (
    "\n"
    "KALI FASTFETCH V3\n"
    "\n"
    "Real-Time Cybersecurity Workstation Monitor\n"
    "Press Q at any time to quit and return to your terminal.\n"
    "\n"
    "Initializing...\n"
)


@dataclass
class TuiState:
    share_dir: str
    color_mode: str = "truecolor"
    icon_mode: str = "nerd"
    logo_scheme: str = "gradient"
    theme: str = "cyber"
    speed: str = "normal"
    show_ip: bool = False
    mode: str = "normal"  # "normal" (default) | "animated"
    paused: bool = False  # pauses visual animations only; telemetry continues independently
    show_help: bool = False
    tick: int = 0
    normal_scroll: int = 0
    ff_data: dict = field(default_factory=dict)
    live: dict = field(default_factory=dict)
    dragon_full: list[str] = field(default_factory=list)
    dragon_compact: list[str] = field(default_factory=list)


def get_term_size() -> tuple[int, int]:
    try:
        packed = fcntl.ioctl(sys.stdout.fileno(), termios.TIOCGWINSZ, b"\x00" * 8)
        rows, cols, _, _ = struct.unpack("HHHH", packed)
        if cols >= 20 and rows >= 10:
            return cols, rows
    except Exception:
        pass
    cols = int(os.environ.get("COLUMNS", "80") or 80)
    rows = int(os.environ.get("LINES", "24") or 24)
    return max(40, cols), max(14, rows)


def read_key(fd: int, timeout: float) -> str | None:
    """Read a single keypress immediately; distinguish standalone ESC from CSI arrows."""
    try:
        r, _, _ = select.select([fd], [], [], max(0.0, timeout))
    except (OSError, ValueError, InterruptedError):
        return None
    if not r:
        return None
    try:
        ch = os.read(fd, 1)
    except OSError:
        return None
    if not ch:
        return None
    if ch == b"\x03":
        return "CTRL_C"
    if ch == b"\x1b":
        try:
            r2, _, _ = select.select([fd], [], [], 0.03)
        except (OSError, ValueError, InterruptedError):
            r2 = []
        if not r2:
            return "ESC"
        try:
            seq = os.read(fd, 8)
        except OSError:
            return "ESC"
        if seq.startswith(b"[A") or seq.startswith(b"OA"):
            return "UP"
        if seq.startswith(b"[B") or seq.startswith(b"OB"):
            return "DOWN"
        if seq.startswith(b"[5~"):
            return "PGUP"
        if seq.startswith(b"[6~"):
            return "PGDN"
        return "ESC"
    if ch in (b"\r", b"\n"):
        return "ENTER"
    if ch == b" ":
        return "SPACE"
    try:
        return ch.decode("utf-8", errors="ignore")
    except Exception:
        return None


def prelaunch_notice(timeout_s: float = 0.45, stream=None, in_fd: int | None = None) -> bool:
    """Show brief V3 exit notice in the normal terminal before entering alt-screen."""
    out = stream if stream is not None else sys.stdout
    out.write(PRELAUNCH_TEXT)
    out.flush()

    fd = in_fd if in_fd is not None else (sys.stdin.fileno() if sys.stdin.isatty() else None)
    if fd is None or timeout_s <= 0:
        return True

    old_attrs = None
    try:
        if os.isatty(fd):
            old_attrs = termios.tcgetattr(fd)
            tty.setcbreak(fd)
        deadline = time.monotonic() + timeout_s
        while True:
            rem = deadline - time.monotonic()
            if rem <= 0:
                return True
            key = read_key(fd, min(rem, 0.05))
            if key is None:
                continue
            if key in ("q", "Q", "CTRL_C"):
                return False
            if key in ("SPACE", "ENTER"):
                return True
    finally:
        if old_attrs is not None:
            try:
                termios.tcsetattr(fd, termios.TCSADRAIN, old_attrs)
            except termios.error:
                pass


def load_dragon_assets(share_dir: str) -> tuple[list[str], list[str]]:
    def _read(rel: str) -> list[str]:
        p = os.path.join(share_dir, "assets", rel)
        if not os.path.isfile(p):
            return []
        with open(p, "r", encoding="utf-8") as fh:
            lines = [ln.rstrip("\n") for ln in fh]
        w = max((len(x) for x in lines), default=0)
        return [x.ljust(w, "\u2800") for x in lines] if w > 0 else lines

    return _read("kali-dragon.txt"), _read("kali-dragon-compact.txt")


def _fit_line(s: str, width: int, ascii_mode: bool = False) -> str:
    if width <= 0:
        return ""
    vw = vis_width(s)
    if vw == width:
        return s
    if vw < width:
        return s + (" " * (width - vw))
    plain = ANSI_RE.sub("", s)
    return pad_vis(truncate_plain(plain, width, not ascii_mode), width)


def _center_text(s: str, width: int) -> str:
    vw = vis_width(s)
    if vw >= width:
        return s
    left = (width - vw) // 2
    right = width - vw - left
    return (" " * left) + s + (" " * right)


def _merge_live_into_ff(state: TuiState) -> dict:
    """Overlay latest real-time /proc & /sys telemetry onto Fastfetch JSON snapshot."""
    ff = dict(state.ff_data)
    lv = state.live or {}
    if lv:
        ff["CPUUsage"] = [lv.get("cpu_pct", 0.0)]
        if lv.get("mem_tot", 0) > 0:
            ff["Memory"] = {"used": lv["mem_used"], "total": lv["mem_tot"]}
        if lv.get("swap_tot", 0) > 0:
            ff["Swap"] = [{"used": lv["swap_used"], "total": lv["swap_tot"]}]
        if lv.get("disk_tot", 0) > 0:
            prev_disk = ff.get("Disk")
            fs_type = ""
            if isinstance(prev_disk, list) and prev_disk:
                fs_type = prev_disk[0].get("filesystem", "")
            ff["Disk"] = [{
                "mountpoint": "/",
                "filesystem": fs_type,
                "bytes": {
                    "total": lv["disk_tot"],
                    "free": lv.get("disk_avail", max(0, lv["disk_tot"] - lv["disk_used"])),
                },
            }]
        if lv.get("bat_cap") is not None:
            ff["Battery"] = [{"capacity": lv["bat_cap"], "status": [lv.get("bat_status", "Present")]}]
    return ff


def _render_neon_dragon(
    lines: list[str],
    tick: int,
    scheme: str,
    stylist: Stylist,
) -> list[str]:
    """Render Kali dragon at its exact intrinsic width with smooth neon violet/blue glow (no glitch)."""
    if not lines:
        return []
    d_h = len(lines)
    d_w = max(len(ln) for ln in lines)
    if stylist.color_mode == "none":
        return lines
    if scheme in ("cyan", "blue", "violet", "mono"):
        col_map = {
            "cyan": PALETTE["cyan"],
            "blue": PALETTE["kali_blue"],
            "violet": PALETTE["violet"],
            "mono": PALETTE["white"],
        }
        return [stylist.paint(ln, col_map[scheme], bold=True) for ln in lines]

    if stylist.color_mode != "truecolor":
        return colorize_dragon(lines, scheme, stylist)

    pulse_y = (tick * 0.35) % max(1, d_h + 10) - 5
    out: list[str] = []
    for dy, raw_ln in enumerate(lines):
        ty = dy / max(1, d_h - 1)
        dist = abs(dy - pulse_y)
        glow = max(0.0, 1.0 - dist / 4.0) * 0.24
        parts: list[str] = []
        last_rgb = None
        for x, ch in enumerate(raw_ln):
            if ch in (" ", "\u2800"):
                parts.append(ch)
                continue
            tx = x / max(1, d_w - 1)
            t = max(0.0, min(1.0, ty * 0.78 + tx * 0.22))
            br, bg, bb = sample_spectrum(t, LOGO_GRADIENT_STOPS)
            rgb = (lerp(br, 54, glow), lerp(bg, 165, glow), lerp(bb, 255, glow))
            if rgb != last_rgb:
                parts.append(stylist.fg(rgb, bold=(t > 0.30 or glow > 0.08)))
                last_rgb = rgb
            parts.append(ch)
        if last_rgb is not None:
            parts.append(stylist.rst())
        out.append("".join(parts))
    return out


def _colorize_animated_dragon(
    lines: list[str],
    pane_w: int,
    pane_h: int,
    tick: int,
    scheme: str,
    stylist: Stylist,
) -> list[str]:
    if not lines:
        return [" " * pane_w for _ in range(pane_h)]

    d_h = len(lines)
    d_w = max(len(l) for l in lines)
    pad_l = max(0, (pane_w - d_w) // 2)
    top_pad = max(0, (pane_h - d_h) // 2)

    pulse_y = (tick * 0.45) % max(1, d_h + 8) - 4
    out: list[str] = []
    for row in range(pane_h):
        dy = row - top_pad
        if dy < 0 or dy >= d_h:
            out.append(" " * pane_w)
            continue
        raw_ln = lines[dy]
        if pane_w < d_w:
            start = max(0, (d_w - pane_w) // 2)
            raw_ln = raw_ln[start : start + pane_w]
        if stylist.color_mode == "none":
            out.append(_fit_line((" " * pad_l) + raw_ln, pane_w, stylist.ascii_mode))
            continue

        ty = dy / max(1, d_h - 1)
        if scheme in ("cyan", "blue", "violet", "mono"):
            col_map = {
                "cyan": PALETTE["cyan"],
                "blue": PALETTE["kali_blue"],
                "violet": PALETTE["violet"],
                "mono": PALETTE["white"],
            }
            colored = stylist.paint(raw_ln, col_map[scheme], bold=True)
            out.append(_fit_line((" " * pad_l) + colored, pane_w, stylist.ascii_mode))
            continue

        if stylist.color_mode != "truecolor":
            rgb = sample_spectrum(ty, LOGO_GRADIENT_STOPS)
            colored = stylist.paint(raw_ln, rgb, bold=(ty > 0.35))
            out.append(_fit_line((" " * pad_l) + colored, pane_w, stylist.ascii_mode))
            continue

        parts = [" " * pad_l]
        last_rgb = None
        dist = abs(dy - pulse_y)
        glow = max(0.0, 1.0 - dist / 3.2) * 0.28
        for x, ch in enumerate(raw_ln):
            if ch in (" ", "\u2800"):
                parts.append(ch)
                continue
            tx = x / max(1, len(raw_ln) - 1)
            t = max(0.0, min(1.0, ty * 0.78 + tx * 0.22))
            br, bg, bb = sample_spectrum(t, LOGO_GRADIENT_STOPS)
            rgb = (lerp(br, 0, glow), lerp(bg, 215, glow), lerp(bb, 255, glow))
            if rgb != last_rgb:
                parts.append(stylist.fg(rgb, bold=(t > 0.30 or glow > 0.1)))
                last_rgb = rgb
            parts.append(ch)
        if last_rgb is not None:
            parts.append(stylist.rst())
        out.append(_fit_line("".join(parts), pane_w, stylist.ascii_mode))
    return out


def render_left_identity(width: int, height: int, state: TuiState, stylist: Stylist) -> list[str]:
    if width <= 0 or height <= 0:
        return []
    asc = stylist.ascii_mode
    dot = "*" if asc else "◈"
    pulse_on = (state.tick // 6) % 2 == 0
    beacon = stylist.paint(dot if pulse_on else ("o" if asc else "◇"), PALETTE["cyan"] if pulse_on else PALETTE["violet"], bold=pulse_on)

    title_res = state.ff_data.get("Title", {})
    user = title_res.get("userName") or os.environ.get("USER", "kali")
    host = title_res.get("hostName") or os.uname().nodename

    head = (
        f" {beacon} "
        + stylist.gradient_text("KALI FASTFETCH V3", [PALETTE["violet"], PALETTE["kali_blue"], PALETTE["cyan"]], bold=True)
        + f"  {stylist.paint(f'{user}@{host}', PALETTE['muted'])}"
    )
    hz = "=" if asc else "━"
    rule = " " + stylist.gradient_text(hz * max(4, width - 2), [PALETTE["deep_violet"], PALETTE["kali_blue"], PALETTE["cyan"]])

    dragon_src = state.dragon_full if (state.dragon_full and width >= 90 and height >= 37) else (state.dragon_compact or state.dragon_full)
    art_h = max(1, height - 4)
    art_lines = _colorize_animated_dragon(dragon_src, width, art_h, state.tick, state.logo_scheme, stylist)

    wave_chars = "-=+*" if asc else "─═━≡"
    w_idx = (state.tick // 2) % len(wave_chars)
    phase_str = f"{'PAUSED' if state.paused else 'MATRIX ACTIVE'} · {wave_chars[w_idx] * 3}"
    foot = _center_text(
        stylist.paint("KALI // IDENTITY", PALETTE["violet"], bold=True)
        + stylist.paint("  ·  ", PALETTE["rule"])
        + stylist.paint(phase_str, PALETTE["kali_blue"] if not state.paused else PALETTE["yellow"]),
        width,
    )

    lines = [_fit_line(head, width, asc), _fit_line(rule, width, asc)]
    lines.extend(art_lines[:art_h])
    while len(lines) < height - 1:
        lines.append(" " * width)
    lines.append(_fit_line(foot, width, asc))
    return lines[:height]


def render_cyber_ops(
    width: int,
    height: int,
    tick: int,
    paused: bool,
    live: dict,
    ff_data: dict,
    stylist: Stylist,
) -> list[str]:
    """Center workstation pane: topology packets, live sparklines, hex/matrix stream, & local diagnostics."""
    if width <= 0 or height <= 0:
        return []
    asc = stylist.ascii_mode
    hz = "-" if asc else "─"
    lines: list[str] = []

    def add(s: str) -> None:
        if len(lines) < height:
            lines.append(_fit_line(s, width, asc))

    # Header
    hdr = (
        f" {stylist.paint('[OP]', PALETTE['magenta'], bold=True)} "
        + stylist.gradient_text("CYBER OPERATIONS", HEADING_STOPS, bold=True)
        + " "
        + stylist.gradient_text(hz * max(2, width - 24), [PALETTE["kali_blue"], PALETTE["dark_indigo"], PALETTE["rule"]])
    )
    add(hdr)

    # 1. Animated Network Topology & Moving Packet Flow
    iface = live.get("net_iface") or "lo"
    pkt_span = max(4, min(10, (width - 30) // 2))
    pos_a = tick % pkt_span
    pos_b = (pkt_span - 1) - (tick % pkt_span)

    def link_line(pos: int, rev: bool = False) -> str:
        ch_pkt = ">" if (asc and not rev) else ("<" if asc else ("▸" if not rev else "◂"))
        wire = "-" if asc else "─"
        buf = []
        for i in range(pkt_span):
            if i == pos:
                buf.append(stylist.paint(ch_pkt, PALETTE["cyan"], bold=True))
            else:
                buf.append(stylist.paint(wire, PALETTE["dark_indigo"]))
        return "".join(buf)

    node_pulse = ((tick // 4) % 2) == 0
    nd_col = PALETTE["green"] if node_pulse else PALETTE["cyan"]
    dot = "*" if asc else "●"
    add(f" {stylist.paint('TOPOLOGY', PALETTE['kali_blue'], bold=True)}  {stylist.paint(dot, nd_col, bold=True)} {stylist.paint('LOCAL BUS', PALETTE['muted'])}")
    topo1 = (
        f" {stylist.paint('[CORE]', PALETTE['violet'], bold=True)}"
        + link_line(pos_a, False)
        + stylist.paint(f"[{iface[:8]}]", PALETTE["cyan"], bold=True)
        + link_line(pos_b, True)
        + stylist.paint("[SYS]", PALETTE["kali_blue"], bold=True)
    )
    add(topo1)
    if height >= 20:
        topo2 = (
            f" {stylist.paint('[PROC]', PALETTE['dark_purple'], bold=True)}"
            + link_line((pos_a + 2) % pkt_span, False)
            + stylist.paint("[MEM]", PALETTE["magenta"], bold=True)
            + link_line((pos_b + 1) % pkt_span, True)
            + stylist.paint("[IO]", PALETTE["kali_blue"], bold=True)
        )
        add(topo2)
    add("")

    # 2. Live Activity Sparklines (real /proc data)
    add(f" {stylist.paint('LIVE ACTIVITY', PALETTE['kali_blue'], bold=True)}  {stylist.paint('LOCAL TELEMETRY', PALETTE['muted'])}")
    sp_w = max(8, min(22, width - 25))
    cpu_pct = live.get("cpu_pct", 0.0)
    mem_pct = live.get("mem_pct", 0.0)
    rx_kbps = live.get("net_rx_kbps", 0.0)
    tx_kbps = live.get("net_tx_kbps", 0.0)
    rx_hist = live.get("net_rx_hist", [rx_kbps])
    net_hi = max(64.0, max(rx_hist or [0.0]))

    cpu_sp = stylist.paint(sparkline(live.get("cpu_hist", [cpu_pct]), sp_w, asc, 100.0), PALETTE["cyan"], bold=True)
    mem_sp = stylist.paint(sparkline(live.get("mem_hist", [mem_pct]), sp_w, asc, 100.0), PALETTE["violet"], bold=True)
    net_sp = stylist.paint(sparkline(rx_hist, sp_w, asc, net_hi), PALETTE["kali_blue"], bold=True)

    add(f"  {stylist.paint('CPU', PALETTE['muted'])}  {cpu_sp}  {stylist.paint(f'{cpu_pct:4.1f}%', PALETTE['white'], bold=True)}")
    add(f"  {stylist.paint('RAM', PALETTE['muted'])}  {mem_sp}  {stylist.paint(f'{mem_pct:4.1f}%', PALETTE['white'], bold=True)}")
    add(f"  {stylist.paint('NET', PALETTE['muted'])}  {net_sp}  {stylist.paint(f'{rx_kbps:4.0f}K/{tx_kbps:3.0f}K', PALETTE['light_gray'])}")
    add("")

    # 3. Hex / Binary & Matrix Stream + Simulated Workstation Diagnostics
    cursor = "_" if asc else ("▌" if (tick // 5) % 2 == 0 else " ")
    hex_rows = max(3, min(8, (height - len(lines) - 5) // 2))
    add(f" {stylist.paint('HEX // MATRIX STREAM', PALETTE['violet'], bold=True)}  {stylist.paint('SIMULATED', PALETTE['rule'])}")
    seed_chars = "0123456789ABCDEF"
    mat_chars = "01#%*+:" if asc else "01アイウエオカキクケコ◈◇"
    for r in range(hex_rows):
        phase = (tick // 2) + r * 3
        addr = f"0x{(0x7F00 + ((phase * 16) % 0x0FF0)):04X}"
        words = []
        for c in range(4):
            v = ((phase * 37 + c * 53 + r * 19) % 256)
            words.append(f"{v:02X}")
        hex_str = " ".join(words)
        col_rain = "".join(mat_chars[(phase + k * 5 + r) % len(mat_chars)] for k in range(max(4, min(12, width - 26))))
        row_s = (
            f"  {stylist.paint(addr, PALETTE['dark_purple'])}"
            f" {stylist.paint(hex_str, PALETTE['kali_blue'] if r % 2 == 0 else PALETTE['midnight_blue'])}"
            f"  {stylist.paint(col_rain, PALETTE['dark_indigo'] if r % 2 else PALETTE['violet'])}"
        )
        add(row_s)

    if len(lines) < height - 2:
        add("")
        add(f" {stylist.paint('WORKSTATION LOG', PALETTE['cyan'], bold=True)}  {stylist.paint('DIAGNOSTIC FEED', PALETTE['rule'])}")
        kern = ff_data.get("Kernel", {}).get("release", os.uname().release)
        loadavg = live.get("loadavg", "0.00 0.00 0.00")
        diag_pool = [
            f"[PROC] loadavg {loadavg}",
            f"[NET ] iface={iface} rx={rx_kbps:.1f}KB/s tx={tx_kbps:.1f}KB/s",
            f"[SYS ] kernel {kern[:24]}",
            f"[MEM ] pressure={mem_pct:.1f}% cpu={cpu_pct:.1f}%",
            f"[SYNC] local telemetry loop {'PAUSED' if paused else 'ACTIVE'}",
            f"[TUI ] line-diff compositor locked",
        ]
        rot = (tick // 12) % len(diag_pool)
        rem = height - len(lines)
        for i in range(rem):
            msg = diag_pool[(rot + i) % len(diag_pool)]
            is_last = i == rem - 1
            col = PALETTE["light_gray"] if not is_last else PALETTE["cyan"]
            suffix = f" {stylist.paint(cursor, PALETTE['magenta'], bold=True)}" if is_last else ""
            add(f"  {stylist.paint(msg, col)}{suffix}")

    while len(lines) < height:
        lines.append(" " * width)
    return lines[:height]


def render_right_intel(width: int, height: int, state: TuiState, stylist: Stylist) -> list[str]:
    if width <= 0 or height <= 0:
        return []
    ff = _merge_live_into_ff(state)

    panel = build_console_panel(ff, max(32, width - 1), stylist, state.show_ip)
    if len(panel) > height:
        # Drop trailing blank spacer lines gracefully when height is tight
        compact_panel = [ln for ln in panel if ln.strip()]
        panel = compact_panel[:height] if len(compact_panel) > height else compact_panel
    out = [_fit_line(ln, width, stylist.ascii_mode) for ln in panel[:height]]
    while len(out) < height:
        out.append(" " * width)
    return out[:height]


def render_footer(cols: int, state: TuiState, stylist: Stylist) -> str:
    asc = stylist.ascii_mode
    dot = "*" if asc else "●"
    clock = time.strftime("%H:%M:%S")
    if state.mode == "normal":
        st_lbl = "ANIM PAUSED · TELEMETRY LIVE" if state.paused else "MONITORING"
        st_col = PALETTE["yellow"] if state.paused else PALETTE["green"]
        hint_txt = "a animated · space pause · r refresh · h help · q quit"
    else:
        st_lbl = "PAUSED" if state.paused else "LIVE"
        st_col = PALETTE["yellow"] if state.paused else PALETTE["green"]
        hint_txt = "q quit · n normal · space pause · h help"

    left = (
        f" {stylist.paint(dot, st_col)} "
        + stylist.dim("KALI FASTFETCH V3", (92, 88, 148))
        + stylist.dim(f" · {st_lbl} · {clock}", (76, 74, 122))
    )
    if cols < 72:
        hint_txt = "a anim · h help · q quit" if state.mode == "normal" else "n norm · h help · q quit"
    hint = stylist.dim(hint_txt + " ", (76, 74, 122))

    lw = vis_width(left)
    hw = vis_width(hint)
    if lw + hw + 1 <= cols:
        gap = cols - lw - hw
        return left + (" " * gap) + hint
    return _fit_line(hint if cols < 48 else left, cols, asc)


def overlay_help(base_lines: list[str], cols: int, rows: int, state: TuiState, stylist: Stylist) -> list[str]:
    asc = stylist.ascii_mode
    box_w = min(cols - 4, 56)
    if box_w < 30 or rows < 12:
        return base_lines

    tl, tr, bl, br = ("+", "+", "+", "+") if asc else ("╭", "╮", "╰", "╯")
    hz, vt = ("-", "|") if asc else ("─", "│")
    inner_w = box_w - 2

    items = [
        ("Q / Ctrl+C", "Quit and restore terminal"),
        ("N", "Normal View (static layout)"),
        ("A", "Animated View (V3 TUI dashboard)"),
        ("Space", "Pause or resume animations"),
        ("R", "Refresh system telemetry"),
        ("H / Esc", "Toggle or close Help overlay"),
        ("Up/Dn / j/k", "Scroll Normal View if taller"),
    ]

    modal: list[str] = []
    title = " KALI FASTFETCH V3 // CONTROLS "
    pad_t = max(0, inner_w - len(title))
    modal.append(stylist.paint(tl + hz * (pad_t // 2), PALETTE["violet"]) + stylist.paint(title, PALETTE["cyan"], bold=True) + stylist.paint(hz * (pad_t - pad_t // 2) + tr, PALETTE["violet"]))
    modal.append(stylist.paint(vt, PALETTE["violet"]) + (" " * inner_w) + stylist.paint(vt, PALETTE["violet"]))

    for k, desc in items:
        row_txt = f"  {stylist.paint(f'{k:<12}', PALETTE['cyan'], bold=True)} {stylist.paint(desc, PALETTE['white'])}"
        row_fit = _fit_line(row_txt, inner_w, asc)
        modal.append(stylist.paint(vt, PALETTE["violet"]) + row_fit + stylist.paint(vt, PALETTE["violet"]))

    modal.append(stylist.paint(vt, PALETTE["violet"]) + (" " * inner_w) + stylist.paint(vt, PALETTE["violet"]))
    meta = f"  Mode: {state.mode.upper()}  Theme: {state.theme}  Icons: {state.icon_mode}"
    modal.append(stylist.paint(vt, PALETTE["violet"]) + _fit_line(stylist.paint(meta, PALETTE["muted"]), inner_w, asc) + stylist.paint(vt, PALETTE["violet"]))
    modal.append(stylist.paint(bl + hz * inner_w + br, PALETTE["violet"]))

    out = list(base_lines)
    top_y = max(0, (rows - 1 - len(modal)) // 2)
    left_x = max(0, (cols - box_w) // 2)
    for i, m_ln in enumerate(modal):
        y = top_y + i
        if 0 <= y < rows - 1:
            out[y] = _fit_line((" " * left_x) + m_ln, cols, asc)
    return out


def _build_normal_intel(panel_w: int, state: TuiState, stylist: Stylist) -> list[str]:
    """Build real-time Normal View intelligence panel with fixed clock and dedicated subsystem cards."""
    ic = ICONS[stylist.icon_mode]
    asc = stylist.ascii_mode
    hz = "-" if asc else "─"
    heavy_hz = "=" if asc else "━"
    vsep_ch = "|" if asc else "│"

    ff = _merge_live_into_ff(state)
    lv = state.live or {}
    lbl_col = PALETTE["muted"]
    val_col = PALETTE["white"]
    sec_val_col = PALETTE["light_gray"]
    rule_col = PALETTE["rule"]

    # Identity + Clock
    title_res = ff.get("Title", {})
    user = title_res.get("userName") or os.environ.get("USER", "kali")
    host_name = title_res.get("hostName") or os.uname().nodename
    uid = title_res.get("userId", 1000)

    os_res = ff.get("OS", {})
    os_name = os_res.get("prettyName") or os_res.get("name") or "Kali GNU/Linux"
    kern_res = ff.get("Kernel", {})
    kern_rel = kern_res.get("release", os.uname().release)
    kern_arch = kern_res.get("architecture", os.uname().machine)
    kern_str = f"{kern_res.get('name', 'Linux')} {kern_rel}".strip()
    up_ms = (lv.get("uptime_sec", 0) * 1000) if lv.get("uptime_sec") else ff.get("Uptime", {}).get("uptime", 0)
    up_str = format_uptime(up_ms)
    sh_res = ff.get("Shell", {})
    sh_name = sh_res.get("prettyName") or os.path.basename(os.environ.get("SHELL", "sh"))
    sh_ver = sh_res.get("version", "")
    sh_str = f"{sh_name} {sh_ver}".strip()

    clock_hms = time.strftime("%H:%M:%S")
    date_str = time.strftime("%Y-%m-%d")

    # CPU
    cpu_res = ff.get("CPU", {})
    cpu_model = (cpu_res.get("cpu") or "CPU").replace("(R)", "").replace("(TM)", "").replace("  ", " ").strip()
    cores_l = cpu_res.get("cores", {}).get("logical") or os.cpu_count()
    cpu_pct = float(lv.get("cpu_pct", 0.0))
    loadavg = lv.get("loadavg", "0.00 0.00 0.00")

    # Memory & Swap
    mem_used = lv.get("mem_used") or ff.get("Memory", {}).get("used", 0) or 0
    mem_tot = lv.get("mem_tot") or ff.get("Memory", {}).get("total", 0) or 0
    mem_pct = (mem_used / mem_tot * 100.0) if mem_tot > 0 else 0.0
    mem_txt = f"{format_bytes(mem_used)} / {format_bytes(mem_tot)}" if mem_tot > 0 else "N/A"

    swap_used = lv.get("swap_used", 0)
    swap_tot = lv.get("swap_tot", 0)
    if swap_tot == 0 and isinstance(ff.get("Swap"), list) and ff["Swap"]:
        swap_used = sum((s.get("used", 0) or 0) for s in ff["Swap"])
        swap_tot = sum((s.get("total", 0) or 0) for s in ff["Swap"])
    swap_pct = (swap_used / swap_tot * 100.0) if swap_tot > 0 else 0.0
    swap_txt = f"{format_bytes(swap_used)} / {format_bytes(swap_tot)}" if swap_tot > 0 else "Disabled"

    # GPU
    gpu_list = ff.get("GPU", [])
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
    gpu_parts: list[str] = []
    if gpu_util is not None:
        gpu_parts.append(f"Util {gpu_util:.0f}%")
    if gpu_vram_u is not None and gpu_vram_t:
        gpu_parts.append(f"VRAM {format_bytes(gpu_vram_u)}/{format_bytes(gpu_vram_t)}")
    if gpu_freq is not None:
        gpu_parts.append(f"Clk {gpu_freq}/{gpu_max} MHz" if gpu_max else f"Clk {gpu_freq} MHz")
    if gpu_temp is not None:
        gpu_parts.append(f"{gpu_temp:.0f}°C")
    gpu_telemetry_str = " · ".join(gpu_parts) if gpu_parts else "Driver active (live counters unavailable)"

    # Storage
    d_used = lv.get("disk_used", 0)
    d_tot = lv.get("disk_tot", 0)
    d_avail = lv.get("disk_avail", 0)
    d_pct = lv.get("disk_pct", 0.0)
    if d_tot == 0 and isinstance(ff.get("Disk"), list) and ff["Disk"]:
        rd = next((d for d in ff["Disk"] if d.get("mountpoint") == "/"), ff["Disk"][0])
        b = rd.get("bytes", {})
        d_tot = b.get("total", 0) or 0
        d_avail = b.get("free", 0) or 0
        d_used = max(0, d_tot - d_avail)
        d_pct = (d_used / d_tot * 100.0) if d_tot > 0 else 0.0
    disk_kbps = float(lv.get("disk_kbps", 0.0))
    d_txt = f"{format_bytes(d_used)} / {format_bytes(d_tot)}" if d_tot > 0 else "N/A"
    d_free_txt = f"{format_bytes(d_avail)} free · I/O {format_rate(disk_kbps * 1024.0)}" if d_tot > 0 else "N/A"

    # Network
    ifname = lv.get("net_iface") or ""
    net_conn = bool(lv.get("net_connected", False))
    rx_bps = float(lv.get("net_rx_bps", 0.0))
    tx_bps = float(lv.get("net_tx_bps", 0.0))
    link_desc = lv.get("net_link_desc") or ("ONLINE" if net_conn else "DISCONNECTED")
    ipv4 = ""
    lip_list = ff.get("LocalIp", [])
    if isinstance(lip_list, list) and lip_list:
        matched = next((x for x in lip_list if x.get("name") == ifname), next((x for x in lip_list if x.get("defaultRoute")), lip_list[0]))
        if not ifname:
            ifname = matched.get("name", "")
        ipv4 = matched.get("ipv4", "")

    bat_cap = lv.get("bat_cap")
    bat_st = lv.get("bat_status", "")

    # Unified fixed separator column across all rows
    all_labels = ["OS", "Host", "Kernel", "Model", "Load", "Usage", "Device", "Telemetry", "Root /", "I/O", "Link", "Traffic", "IP"]
    if bat_cap is not None:
        all_labels.append("Power")
    max_lbl_w = max(vis_width(x) for x in all_labels)
    icon_slot_w = 0 if asc else 3
    sep_col = 2 + icon_slot_w + max_lbl_w + 2
    avail_val_w = max(18, panel_w - (sep_col + 2))
    meter_segs = 10 if avail_val_w >= 46 else (8 if avail_val_w >= 30 else 6)
    sp_w = max(5, min(10, avail_val_w - 36)) if avail_val_w >= 42 else 0

    def frow(glyph: str, label: str, val_styled: str, g_rgb=None, s_rgb=None) -> str:
        gr = g_rgb or PALETTE["kali_blue"]
        sr = s_rgb or PALETTE["midnight_blue"]
        padded_lbl = pad_vis(label, max_lbl_w)
        if asc:
            left_s = f"  {stylist.paint(padded_lbl, lbl_col)}  "
        else:
            gw = vis_width(glyph)
            gpad = " " * max(1, icon_slot_w - gw)
            left_s = f"  {stylist.paint(glyph, gr, bold=True)}{gpad}{stylist.paint(padded_lbl, lbl_col)}  "
        if vis_width(left_s) < sep_col:
            left_s += " " * (sep_col - vis_width(left_s))
        prefix = f"{left_s}{stylist.paint(vsep_ch, sr)} "
        if vis_width(val_styled) > avail_val_w:
            v_plain = ANSI_RE.sub("", val_styled)
            return f"{prefix}{stylist.paint(truncate_plain(v_plain, avail_val_w, not asc), val_col)}"
        return f"{prefix}{val_styled}"

    def sec_hdr(title: str, glyph: str, accent_rgb, tag: str = "") -> str:
        if asc:
            t_str = stylist.paint(f"  [{title}]", accent_rgb, bold=True)
            tag_str = f" {stylist.paint(tag, lbl_col)}" if tag else ""
            rem = max(2, panel_w - vis_width(t_str) - vis_width(tag_str) - 1)
            return f"{t_str}{tag_str} {stylist.paint(hz * rem, rule_col)}"
        g_part = stylist.paint(glyph, accent_rgb, bold=True)
        t_part = stylist.gradient_text(title, HEADING_STOPS, bold=True)
        tag_part = f" {stylist.paint(tag, lbl_col)}" if tag else ""
        head_l = f"  {g_part} {t_part}{tag_part}"
        rem = max(2, panel_w - vis_width(head_l) - 1)
        rule = stylist.gradient_text(hz * rem, [PALETTE["kali_blue"], PALETTE["dark_indigo"], PALETTE["rule"]])
        return f"{head_l} {rule}"

    lines: list[str] = []

    # ── Masthead + Dedicated Fixed Digital Clock ──────────────────
    priv_badge = (
        stylist.paint("ROOT", PALETTE["red"], bold=True)
        if uid == 0
        else stylist.paint("KALI LIVE", PALETTE["green"], bold=True)
    )
    # Dedicated digital clock formatted cleanly for terminal legibility
    clock_badge = (
        stylist.paint("◷ " if not asc else "", PALETTE["violet"])
        + stylist.paint(f"{clock_hms}", PALETTE["cyan"], bold=True)
        + stylist.paint(f" · {date_str}", PALETTE["muted"])
    )
    id_left = (
        "  "
        + stylist.paint(ic["user"] + " ", PALETTE["magenta"], bold=True)
        + stylist.paint(user, PALETTE["cyan"], bold=True)
        + stylist.paint("@", lbl_col)
        + stylist.paint(host_name, PALETTE["violet"], bold=True)
        + (f"  {stylist.paint(vsep_ch, rule_col)}  {priv_badge}" if panel_w >= 64 else "")
    )
    r_gap = max(1, panel_w - vis_width(id_left) - vis_width(clock_badge))
    lines.append(f"{id_left}{' ' * r_gap}{clock_badge}")
    lines.append("  " + stylist.gradient_text(heavy_hz * max(8, panel_w - 2), [PALETTE["deep_violet"], PALETTE["violet"], PALETTE["kali_blue"], PALETTE["cyan"]]))
    lines.append("")

    # ── SYSTEM IDENTITY (compact) ─────────────────────────────────
    lines.append(sec_hdr("SYSTEM", ic["system"], PALETTE["cyan"]))
    lines.append(frow(ic["system"], "OS", stylist.paint(f"{os_name} ({kern_arch})", val_col, bold=True), PALETTE["cyan"], PALETTE["kali_blue"]))
    lines.append(frow(ic["kernel"], "Kernel", stylist.paint(f"{kern_str} · {sh_str} · up {up_str}", sec_val_col), PALETTE["kali_blue"], PALETTE["dark_indigo"]))
    lines.append("")

    # ── CPU ───────────────────────────────────────────────────────
    cpu_sp = f" {stylist.paint(sparkline(lv.get('cpu_hist', [cpu_pct]), sp_w, asc, 100.0), PALETTE['cyan'], bold=True)}" if sp_w > 0 else ""
    cpu_detail = f"{cpu_sp.lstrip()} {stylist.paint(loadavg, lbl_col)}".strip()
    lines.append(sec_hdr("CPU", ic["cpu"], PALETTE["kali_blue"], f"{cores_l}c" if cores_l else ""))
    lines.append(frow(ic["cpu"], "Model", stylist.paint(cpu_model, val_col), PALETTE["kali_blue"], PALETTE["kali_blue"]))
    lines.append(frow(ic["cpu"], "Load", render_diamond_meter(cpu_pct, meter_segs, stylist, "cpu", detail=cpu_detail), PALETTE["violet"], PALETTE["dark_indigo"]))
    lines.append("")

    # ── MEMORY (RAM) ──────────────────────────────────────────────
    mem_sp = f" {stylist.paint(sparkline(lv.get('mem_hist', [mem_pct]), sp_w, asc, 100.0), PALETTE['violet'], bold=True)}" if sp_w > 0 else ""
    lines.append(sec_hdr("MEMORY", ic["ram"], PALETTE["violet"], "RAM"))
    lines.append(frow(ic["ram"], "Usage", render_diamond_meter(mem_pct, meter_segs, stylist, "memory", detail=f"{stylist.paint(mem_txt, sec_val_col)}{mem_sp}") if mem_tot > 0 else stylist.paint("N/A", lbl_col), PALETTE["cyan"], PALETTE["kali_blue"]))
    lines.append("")

    # ── GPU ───────────────────────────────────────────────────────
    lines.append(sec_hdr("GPU", ic["gpu"], PALETTE["magenta"]))
    lines.append(frow(ic["gpu"], "Device", stylist.paint(gpu_name, val_col), PALETTE["magenta"], PALETTE["dark_indigo"]))
    lines.append(frow(ic["gpu"], "Telemetry", stylist.paint(gpu_telemetry_str, PALETTE["cyan"] if gpu_parts else lbl_col), PALETTE["violet"], PALETTE["kali_blue"]))
    lines.append("")

    # ── SWAP ──────────────────────────────────────────────────────
    lines.append(sec_hdr("SWAP", ic["ram"], PALETTE["dark_purple"]))
    lines.append(frow(ic["ram"], "Usage", render_diamond_meter(swap_pct, meter_segs, stylist, "swap", detail=stylist.paint(swap_txt, sec_val_col)) if swap_tot > 0 else stylist.paint("Disabled", lbl_col), PALETTE["kali_blue"], PALETTE["dark_indigo"]))
    lines.append("")

    # ── STORAGE ───────────────────────────────────────────────────
    lines.append(sec_hdr("STORAGE", ic["disk"], PALETTE["cyan"], "/"))
    lines.append(frow(ic["disk"], "Root /", render_diamond_meter(d_pct, meter_segs, stylist, "storage", detail=stylist.paint(d_txt, sec_val_col)) if d_tot > 0 else stylist.paint("N/A", lbl_col), PALETTE["violet"], PALETTE["kali_blue"]))
    lines.append(frow(ic["disk"], "I/O", stylist.paint(d_free_txt, sec_val_col), PALETTE["kali_blue"], PALETTE["dark_indigo"]))
    if bat_cap is not None:
        lines.append(frow(ic["battery"], "Power", render_diamond_meter(bat_cap, meter_segs, stylist, "power", detail=stylist.paint(bat_st or "Present", sec_val_col)), PALETTE["cyan"], PALETTE["kali_blue"]))
    lines.append("")

    # ── NETWORK ───────────────────────────────────────────────────
    lines.append(sec_hdr("NETWORK", ic["network"], PALETTE["crimson"], "LIVE"))
    if net_conn and ifname:
        link_val = f"{stylist.paint(ifname, PALETTE['cyan'], bold=True)} {stylist.paint('·', rule_col)} {stylist.paint(link_desc, PALETTE['green'], bold=True)}"
        traffic_val = (
            stylist.paint("RX ", lbl_col)
            + stylist.paint(format_rate(rx_bps), PALETTE["cyan"], bold=True)
            + stylist.paint("  TX ", lbl_col)
            + stylist.paint(format_rate(tx_bps), PALETTE["violet"], bold=True)
        )
        ip_disp = stylist.paint(ipv4, PALETTE["cyan"], bold=True) if (state.show_ip and ipv4) else stylist.paint("REDACTED (--show-ip)", lbl_col)
        lines.append(frow(ic["iface"], "Link", link_val, PALETTE["cyan"], PALETTE["kali_blue"]))
        lines.append(frow(ic["wifi"], "Traffic", traffic_val, PALETTE["magenta"], PALETTE["dark_indigo"]))
        lines.append(frow(ic["ip"], "IP", ip_disp, PALETTE["violet"], PALETTE["kali_blue"]))
    else:
        lines.append(frow(ic["iface"], "Link", stylist.paint(f"{ifname + ' · ' if ifname else ''}DISCONNECTED", PALETTE["yellow"], bold=True), PALETTE["crimson"], PALETTE["dark_indigo"]))
        lines.append(frow(ic["wifi"], "Traffic", stylist.paint("RX 0 B/s  TX 0 B/s", lbl_col), PALETTE["muted"], PALETTE["dark_indigo"]))

    return lines


def render_normal_view(cols: int, rows: int, state: TuiState, stylist: Stylist) -> list[str]:
    """Render default centered Normal View: Neon animated Kali logo + real-time telemetry cards."""
    body_h = max(1, rows - 1)
    asc = stylist.ascii_mode

    # Pick panel width & dragon size so the unified composition fits cleanly inside cols x body_h
    panel_w = min(74, max(38, cols - 4))
    dragon_src: list[str] = []
    if state.dragon_full and cols >= 152 and body_h >= 34:
        dragon_src = state.dragon_full
    elif state.dragon_compact and cols >= 104 and body_h >= 24:
        dragon_src = state.dragon_compact

    composition: list[str] = []
    if dragon_src:
        dw = max(len(x) for x in dragon_src)
        gap = 4 if cols >= (dw + 78) else 3
        pw = min(72, cols - dw - gap - 4)
        if pw >= 44:
            panel = _build_normal_intel(pw, state, stylist)
            if len(panel) <= body_h - 2 or len(dragon_src) >= len(panel):
                d_col = _render_neon_dragon(dragon_src, state.tick, state.logo_scheme, stylist)
                d_top = max(0, (len(panel) - len(d_col)) // 2)
                p_top = max(0, (len(d_col) - len(panel)) // 2)
                tot_h = max(len(d_col) + d_top, len(panel) + p_top)
                blank_d = "\u2800" * dw
                sp_gap = " " * max(1, gap // 2)
                for r in range(tot_h):
                    di, pi = r - d_top, r - p_top
                    ls = d_col[di] if 0 <= di < len(d_col) else blank_d
                    rs = pad_vis(panel[pi], pw) if 0 <= pi < len(panel) else (" " * pw)
                    sp_rgb = sample_spectrum(r / max(1, tot_h - 1), SPINE_STOPS)
                    sp = stylist.paint("|" if asc else "│", sp_rgb)
                    composition.append(f"{ls}{sp_gap}{sp}{sp_gap}{rs}")
            else:
                # Tight vertical terminal: keep all sections visible cleanly on two balanced columns if wide, or compact panel
                compact_panel = [ln for ln in panel if ln.strip()]
                if len(compact_panel) <= body_h - 2:
                    d_col = _render_neon_dragon(dragon_src, state.tick, state.logo_scheme, stylist)
                    d_top = max(0, (len(compact_panel) - len(d_col)) // 2)
                    p_top = max(0, (len(d_col) - len(compact_panel)) // 2)
                    tot_h = max(len(d_col) + d_top, len(compact_panel) + p_top)
                    blank_d = "\u2800" * dw
                    sp_gap = " " * max(1, gap // 2)
                    for r in range(tot_h):
                        di, pi = r - d_top, r - p_top
                        ls = d_col[di] if 0 <= di < len(d_col) else blank_d
                        rs = pad_vis(compact_panel[pi], pw) if 0 <= pi < len(compact_panel) else (" " * pw)
                        sp_rgb = sample_spectrum(r / max(1, tot_h - 1), SPINE_STOPS)
                        sp = stylist.paint("|" if asc else "│", sp_rgb)
                        composition.append(f"{ls}{sp_gap}{sp}{sp_gap}{rs}")

    if not composition:
        panel = _build_normal_intel(panel_w, state, stylist)
        if state.dragon_compact and body_h >= len(panel) + len(state.dragon_compact) + 4 and cols >= 56:
            d_col = _render_neon_dragon(state.dragon_compact, state.tick, state.logo_scheme, stylist)
            composition.extend(d_col)
            composition.append("")
        composition.extend([pad_vis(ln, panel_w) for ln in panel])

    # Center entire composition horizontally inside viewport
    comp_w = max((vis_width(ln) for ln in composition), default=0)
    left_pad = max(0, (cols - comp_w) // 2)
    centered_comp = [(" " * left_pad) + ln for ln in composition]

    # Center vertically with guaranteed >=1 blank line above and below when height allows
    if len(centered_comp) + 2 <= body_h:
        top_pad = max(1, (body_h - len(centered_comp)) // 2)
        visible = ([" " * cols] * top_pad) + centered_comp
        while len(visible) < body_h:
            visible.append(" " * cols)
        state.normal_scroll = 0
    else:
        padded = [""] + centered_comp + [""]
        max_scroll = max(0, len(padded) - body_h)
        state.normal_scroll = max(0, min(state.normal_scroll, max_scroll))
        visible = padded[state.normal_scroll : state.normal_scroll + body_h]
        while len(visible) < body_h:
            visible.append(" " * cols)

    out = [_fit_line(ln, cols, asc) for ln in visible[:body_h]]
    out.append(render_footer(cols, state, stylist))
    return out


def render_frame(cols: int, rows: int, state: TuiState) -> list[str]:
    stylist = Stylist(state.color_mode, state.theme, state.icon_mode)
    if state.mode == "normal":
        lines = render_normal_view(cols, rows, state, stylist)
        return overlay_help(lines, cols, rows, state, stylist) if state.show_help else lines

    body_h = max(4, rows - 1)
    asc = stylist.ascii_mode
    v_div_char = "|" if asc else "│"

    if cols >= 132 and body_h >= 24:
        # 3-Pane Workstation: Left Identity | Center Cyber Ops | Right Live Intelligence
        left_w = max(34, min(58, int(cols * 0.34)))
        mid_w = max(34, min(52, int(cols * 0.31)))
        right_w = max(36, cols - left_w - mid_w - 2)
        if left_w + mid_w + right_w + 2 > cols:
            left_w = max(28, cols - mid_w - right_w - 2)

        left_col = render_left_identity(left_w, body_h, state, stylist)
        mid_col = render_cyber_ops(mid_w, body_h, state.tick, state.paused, state.live, state.ff_data, stylist)
        right_col = render_right_intel(right_w, body_h, state, stylist)

        lines = []
        for y in range(body_h):
            sp_rgb = sample_spectrum(y / max(1, body_h - 1), SPINE_STOPS)
            sep = stylist.paint(v_div_char, sp_rgb)
            lines.append(_fit_line(f"{left_col[y]}{sep}{mid_col[y]}{sep}{right_col[y]}", cols, asc))
    elif cols >= 88 and body_h >= 20:
        # 2-Pane Medium Layout: Left Identity+Ops | Right Live Intelligence
        left_w = max(34, min(52, int(cols * 0.44)))
        right_w = max(36, cols - left_w - 1)
        id_h = max(10, body_h // 2)
        ops_h = body_h - id_h
        left_top = render_left_identity(left_w, id_h, state, stylist)
        left_bot = render_cyber_ops(left_w, ops_h, state.tick, state.paused, state.live, state.ff_data, stylist)
        left_col = left_top + left_bot
        right_col = render_right_intel(right_w, body_h, state, stylist)

        lines = []
        for y in range(body_h):
            sp_rgb = sample_spectrum(y / max(1, body_h - 1), SPINE_STOPS)
            sep = stylist.paint(v_div_char, sp_rgb)
            lines.append(_fit_line(f"{left_col[y]}{sep}{right_col[y]}", cols, asc))
    elif cols >= 56 and body_h >= 18:
        # Stacked Narrow Layout: Compact Cyber Ops Header + Live System Intel
        ops_h = min(8, max(5, body_h // 3))
        intel_h = body_h - ops_h
        top_part = render_cyber_ops(cols, ops_h, state.tick, state.paused, state.live, state.ff_data, stylist)
        bot_part = render_right_intel(cols, intel_h, state, stylist)
        lines = top_part + bot_part
    else:
        # Ultra-Narrow Safe Layout
        lines = render_right_intel(cols, body_h, state, stylist)

    lines = lines[:body_h]
    while len(lines) < body_h:
        lines.append(" " * cols)
    lines.append(render_footer(cols, state, stylist))
    return overlay_help(lines, cols, rows, state, stylist) if state.show_help else lines


def _run_boot_sequence(
    cols: int,
    rows: int,
    state: TuiState,
    store: TelemetryStore,
    in_fd: int | None,
    speed_scale: float,
    show_scan: bool,
) -> bool:
    """Brief animated boot sequence inside alt-screen. Returns False if user pressed Q."""
    stylist = Stylist(state.color_mode, state.theme, state.icon_mode)
    dragon = state.dragon_compact or state.dragon_full
    steps = 10
    for step in range(1, steps + 1):
        if in_fd is not None:
            k = read_key(in_fd, 0.0)
            if k in ("q", "Q", "CTRL_C"):
                return False
            if k in ("SPACE", "ENTER"):
                return True

        ff_snap, live_snap = store.snapshot()
        state.ff_data = ff_snap
        state.live = live_snap
        prog = step / float(steps)

        buf = ["\033[H"]
        d_h = min(len(dragon), max(6, rows - 10))
        vis_d = int(math.ceil(d_h * prog))
        top_pad = max(1, (rows - d_h - 8) // 2)
        buf.append("\033[K\n" * top_pad)
        for y in range(d_h):
            if y < vis_d:
                rgb = sample_spectrum(y / max(1, d_h - 1), LOGO_GRADIENT_STOPS)
                if show_scan and abs(y - (vis_d - 1)) <= 1:
                    rgb = PALETTE["cyan"]
                pad = " " * max(0, (cols - len(dragon[y])) // 2)
                ln = pad + stylist.paint(dragon[y][: max(1, cols - 2)], rgb, bold=True)
                buf.append(_fit_line(ln, cols, stylist.ascii_mode) + "\033[K\n")
            else:
                buf.append("\033[K\n")

        cpu_m = ff_snap.get("CPU", {}).get("cpu", "Detecting CPU...")
        ifname = live_snap.get("net_iface") or "lo"
        mem_tot = live_snap.get("mem_tot", 0)
        boot_msgs = [
            f"[INIT] Kali Fastfetch V3 · Viewport {cols}x{rows}",
            f"[HW  ] {str(cpu_m)[:max(12, cols - 16)]}",
            f"[NET ] Interface {ifname} · local telemetry active",
            f"[MEM ] {format_bytes(mem_tot) if mem_tot else 'Probing...'} · monitor synchronized",
        ]
        shown = max(1, int(math.ceil(prog * len(boot_msgs))))
        buf.append("\033[K\n")
        for msg in boot_msgs[:shown]:
            buf.append(_fit_line(_center_text(stylist.paint(msg, PALETTE["cyan"]), cols), cols, stylist.ascii_mode) + "\033[K\n")
        buf.append("\033[J")
        sys.stdout.write("".join(buf))
        sys.stdout.flush()
        time.sleep(0.065 * speed_scale)
    return True


def run_tui(
    share_dir: str,
    real_fastfetch_bin: str,
    layout: str = "auto",
    theme: str = "cyber",
    color_mode: str = "truecolor",
    icon_mode: str = "nerd",
    logo_scheme: str = "gradient",
    speed: str = "normal",
    show_ip: bool = False,
    show_boot: bool = True,
    show_scan: bool = True,
    init_view: str = "normal",
) -> int:
    speed_scale = {"fast": 0.55, "slow": 1.45}.get(speed, 1.0)
    mode_init = "animated" if init_view == "animated" else "normal"
    notice_wait = 0.08 if (mode_init == "normal" or not show_boot) else (0.20 if speed == "fast" else 0.45)

    # 1. Pre-launch exit instructions in normal terminal (abortable with Q)
    if not prelaunch_notice(timeout_s=notice_wait):
        return 0

    dragon_full, dragon_compact = load_dragon_assets(share_dir)
    store = TelemetryStore(real_fastfetch_bin=real_fastfetch_bin, refresh_interval=15.0)
    store.start()

    state = TuiState(
        share_dir=share_dir,
        color_mode=color_mode,
        icon_mode=icon_mode,
        logo_scheme=logo_scheme,
        theme=theme,
        speed=speed,
        show_ip=show_ip,
        mode=mode_init,
        dragon_full=dragon_full,
        dragon_compact=dragon_compact,
    )

    in_fd = sys.stdin.fileno() if sys.stdin.isatty() else None
    old_attrs = None
    resized = True
    stop_flag = False

    def _on_sig(_signum, _frame):
        nonlocal stop_flag
        stop_flag = True

    def _on_winch(_signum, _frame):
        nonlocal resized
        resized = True

    prev_int = signal.signal(signal.SIGINT, _on_sig)
    prev_term = signal.signal(signal.SIGTERM, _on_sig)
    prev_hup = signal.signal(signal.SIGHUP, _on_sig)
    prev_winch = signal.signal(signal.SIGWINCH, _on_winch)

    in_alt = False
    try:
        if in_fd is not None:
            old_attrs = termios.tcgetattr(in_fd)
            tty.setcbreak(in_fd)

        sys.stdout.write("\033[?1049h\033[?25l\033[H\033[2J")
        sys.stdout.flush()
        in_alt = True

        cols, rows = get_term_size()
        if show_boot and mode_init == "animated":
            if not _run_boot_sequence(cols, rows, state, store, in_fd, speed_scale, show_scan):
                return 0
            sys.stdout.write("\033[H\033[2J")
            sys.stdout.flush()

        prev_lines: list[str] = []
        last_sample = 0.0
        frame_dt = 0.085 * speed_scale

        while not stop_flag:
            t_start = time.monotonic()
            if resized:
                cols, rows = get_term_size()
                prev_lines = []
                sys.stdout.write("\033[H\033[2J")
                resized = False

            # Real-time telemetry updates (~1s) independently of animation pause
            if (t_start - last_sample) >= 0.9:
                store.sample_live()
                last_sample = t_start

            ff_snap, live_snap = store.snapshot()
            state.ff_data = ff_snap
            state.live = live_snap

            new_lines = render_frame(cols, rows, state)
            out_chunks = []
            for y, ln in enumerate(new_lines):
                if y >= len(prev_lines) or prev_lines[y] != ln:
                    out_chunks.append(f"\033[{y + 1};1H{ln}\033[K")
            if out_chunks:
                sys.stdout.write("".join(out_chunks))
                sys.stdout.flush()
            prev_lines = new_lines

            if not state.paused:
                state.tick += 1

            elapsed = time.monotonic() - t_start
            wait_s = max(0.02, frame_dt - elapsed)
            key = read_key(in_fd, wait_s) if in_fd is not None else None
            if key is None:
                if in_fd is None:
                    time.sleep(wait_s)
                continue

            if key in ("q", "Q", "CTRL_C"):
                break
            elif key in ("h", "H"):
                state.show_help = not state.show_help
                prev_lines = []
            elif key == "ESC":
                if state.show_help:
                    state.show_help = False
                    prev_lines = []
            elif key in ("n", "N"):
                state.mode = "normal"
                state.normal_scroll = 0
                state.show_help = False
                prev_lines = []
                sys.stdout.write("\033[H\033[2J")
            elif key in ("a", "A"):
                state.mode = "animated"
                state.show_help = False
                prev_lines = []
                sys.stdout.write("\033[H\033[2J")
            elif key == "SPACE":
                state.paused = not state.paused
            elif key in ("r", "R"):
                store.trigger_refresh()
                last_sample = t_start
            elif state.mode == "normal":
                if key in ("DOWN", "j", "J"):
                    state.normal_scroll += 1
                elif key in ("UP", "k", "K"):
                    state.normal_scroll = max(0, state.normal_scroll - 1)
                elif key == "PGDN":
                    state.normal_scroll += max(1, rows - 3)
                elif key == "PGUP":
                    state.normal_scroll = max(0, state.normal_scroll - max(1, rows - 3))
    finally:
        store.stop()
        if old_attrs is not None and in_fd is not None:
            try:
                termios.tcsetattr(in_fd, termios.TCSADRAIN, old_attrs)
            except termios.error:
                pass
        sys.stdout.write("\033[0m\033[?25h")
        if in_alt:
            sys.stdout.write("\033[?1049l")
        sys.stdout.flush()
        signal.signal(signal.SIGINT, prev_int)
        signal.signal(signal.SIGTERM, prev_term)
        signal.signal(signal.SIGHUP, prev_hup)
        signal.signal(signal.SIGWINCH, prev_winch)
    return 0


def main() -> int:
    if len(sys.argv) < 12:
        sys.stderr.write(
            "Usage: tui.py <share_dir> <real_fastfetch> <layout> <theme> <color_mode> "
            "<icon_mode> <logo_scheme> <speed> <show_ip> <show_boot> <show_scan> [init_view]\n"
        )
        return 2
    return run_tui(
        share_dir=sys.argv[1],
        real_fastfetch_bin=sys.argv[2],
        layout=sys.argv[3],
        theme=sys.argv[4],
        color_mode=sys.argv[5],
        icon_mode=sys.argv[6],
        logo_scheme=sys.argv[7],
        speed=sys.argv[8],
        show_ip=sys.argv[9] in ("true", "1", "yes"),
        show_boot=sys.argv[10] in ("true", "1", "yes"),
        show_scan=sys.argv[11] in ("true", "1", "yes"),
        init_view=sys.argv[12] if len(sys.argv) > 12 else "normal",
    )


if __name__ == "__main__":
    raise SystemExit(main())
