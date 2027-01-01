#!/usr/bin/env python3
"""Kali Fastfetch V3.2.4 — Centered & Full-Screen Live Workstation TUI."""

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
    LOGO_GRADIENT_STOPS,
    PALETTE,
    Stylist,
    build_console_panel,
    build_console_sections,
    colorize_dragon,
    lerp,
    pad_vis,
    sample_spectrum,
    truncate_plain,
    vis_width,
)
from telemetry import TelemetryStore  # noqa: E402

APP_VERSION = "3.2.4"

PRELAUNCH_TEXT = (
    "\n"
    f"KALI FASTFETCH V{APP_VERSION}\n"
    "\n"
    "Press Q at any time to quit and return to your terminal.\n"
    "\n"
    "Initializing...\n"
)

# Clean 3x5 pixel matrix rendered via Unicode half-blocks (3 terminal rows tall, zero clutter)
_CLOCK_DIGITS = {
    "0": ["111", "101", "101", "101", "111"],
    "1": ["010", "110", "010", "010", "111"],
    "2": ["111", "001", "111", "100", "111"],
    "3": ["111", "001", "111", "001", "111"],
    "4": ["101", "101", "111", "001", "001"],
    "5": ["111", "100", "111", "001", "111"],
    "6": ["111", "100", "111", "101", "111"],
    "7": ["111", "001", "001", "001", "001"],
    "8": ["111", "101", "111", "101", "111"],
    "9": ["111", "101", "111", "001", "111"],
    ":": ["0", "1", "0", "1", "0"],
}

# Cyclic neon wave stops: Deep Violet -> Dark Purple -> Dark Indigo -> Midnight Blue -> Electric Blue -> Cyan -> Midnight Blue -> Dark Indigo -> Deep Violet
_NEON_CYCLE_STOPS = [
    (59, 21, 120),   # Deep violet    #3B1578
    (91, 33, 182),   # Dark purple    #5B21B6
    (49, 46, 129),   # Dark indigo    #312E81
    (29, 64, 158),   # Midnight blue  #1D409E
    (54, 123, 245),  # Electric blue  #367BF5
    (0, 215, 255),   # Cyan highlight #00D7FF
    (54, 123, 245),  # Electric blue
    (29, 64, 158),   # Midnight blue
    (49, 46, 129),   # Dark indigo
    (59, 21, 120),   # Deep violet (seamless wrap)
]


@dataclass
class TuiState:
    share_dir: str
    color_mode: str = "truecolor"
    icon_mode: str = "nerd"
    logo_scheme: str = "gradient"
    theme: str = "cyber"
    speed: str = "normal"
    show_ip: bool = False
    show_help: bool = False
    fullscreen: bool = False
    tick: int = 0
    scroll: int = 0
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
    try:
        return ch.decode("utf-8", errors="ignore")
    except Exception:
        return None


def prelaunch_notice(timeout_s: float = 0.25, stream=None, in_fd: int | None = None) -> bool:
    """Show brief V3.2.4 exit notice in the normal terminal before entering alt-screen."""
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
            if key == "ENTER":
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


def render_animated_kali_logo(
    lines: list[str],
    tick: int,
    scheme: str,
    stylist: Stylist,
) -> list[str]:
    """Render the Kali dragon with a continuous, smoothly interpolated neon gradient flow.

    Colors flow smoothly through Deep Violet -> Dark Purple -> Dark Indigo -> Midnight Blue ->
    Electric Blue -> Cyan with subtle neon glow highlights while preserving exact artwork shape.
    """
    if not lines:
        return []
    d_h = len(lines)
    d_w = max(len(ln) for ln in lines)
    if stylist.color_mode == "none":
        return lines

    # Smooth cyclic phase that advances visibly on every animation frame
    phase = (tick * 0.032) % 1.0
    wave_ang = tick * 0.14

    if scheme in ("cyan", "blue", "violet", "mono"):
        base_map = {
            "cyan": PALETTE["cyan"],
            "blue": PALETTE["kali_blue"],
            "violet": PALETTE["violet"],
            "mono": PALETTE["white"],
        }
        base_rgb = base_map[scheme]
        if stylist.color_mode != "truecolor":
            return [stylist.paint(ln, base_rgb, bold=True) for ln in lines]
        out_scheme: list[str] = []
        for dy, raw_ln in enumerate(lines):
            ty = dy / max(1, d_h - 1)
            glow = 0.5 + 0.5 * math.sin(wave_ang - ty * 5.0)
            rgb = (
                lerp(base_rgb[0], 0 if scheme != "mono" else 255, glow * 0.25),
                lerp(base_rgb[1], 215 if scheme != "mono" else 255, glow * 0.25),
                lerp(base_rgb[2], 255, glow * 0.25),
            )
            out_scheme.append(stylist.paint(raw_ln, rgb, bold=(glow > 0.45)))
        return out_scheme

    if stylist.color_mode != "truecolor":
        # Smoothly shift 256/ANSI row bands over time so gradient visibly flows on 256-color terminals too
        out_256: list[str] = []
        for dy, raw_ln in enumerate(lines):
            ty = dy / max(1, d_h - 1)
            t = (ty * 0.72 + phase) % 1.0
            rgb = sample_spectrum(t, _NEON_CYCLE_STOPS)
            out_256.append(stylist.paint(raw_ln, rgb, bold=(0.35 < t < 0.78)))
        return out_256

    out: list[str] = []
    for dy, raw_ln in enumerate(lines):
        ty = dy / max(1, d_h - 1)
        parts: list[str] = []
        last_rgb = None
        for x, ch in enumerate(raw_ln):
            if ch in (" ", "\u2800"):
                parts.append(ch)
                continue
            tx = x / max(1, d_w - 1)
            # Flowing diagonal neon phase + smooth traveling cyan/electric-blue crest
            spatial = ty * 0.68 + tx * 0.32
            t_flow = (spatial - phase) % 1.0
            br, bg, bb = sample_spectrum(t_flow, _NEON_CYCLE_STOPS)

            # Subtle traveling neon glow crest (smooth sine envelope, no flashing)
            crest = max(0.0, math.sin(wave_ang - (ty * 4.2 + tx * 2.4))) ** 2
            glow = crest * 0.32
            rgb = (
                lerp(br, 0, glow * 0.45),
                lerp(bg, 215, glow * 0.75),
                lerp(bb, 255, glow * 0.90),
            )
            if rgb != last_rgb:
                parts.append(stylist.fg(rgb, bold=(crest > 0.35 or (0.35 < t_flow < 0.72))))
                last_rgb = rgb
            parts.append(ch)
        if last_rgb is not None:
            parts.append(stylist.rst())
        out.append("".join(parts))
    return out


def render_large_clock(hms: str, cols: int, stylist: Stylist) -> list[str]:
    """Render a large, clean, date-free digital clock (HH:MM:SS) in neon violet-to-blue-to-cyan."""
    if stylist.ascii_mode or cols < 32:
        spaced = " ".join(hms)
        txt = stylist.gradient_text(spaced, [PALETTE["violet"], PALETTE["kali_blue"], PALETTE["cyan"]], bold=True)
        return [_center_text(txt, cols)]

    raw_rows = ["", "", ""]
    for idx, ch in enumerate(hms):
        glyph = _CLOCK_DIGITS.get(ch, _CLOCK_DIGITS["0"]) + ["0" * len(_CLOCK_DIGITS.get(ch, _CLOCK_DIGITS["0"])[0])]
        sep = " " if idx < len(hms) - 1 else ""
        for r in range(3):
            top = glyph[r * 2]
            bot = glyph[r * 2 + 1]
            seg = []
            for t_px, b_px in zip(top, bot):
                if t_px == "1" and b_px == "1":
                    seg.append("█")
                elif t_px == "1":
                    seg.append("▀")
                elif b_px == "1":
                    seg.append("▄")
                else:
                    seg.append(" ")
            raw_rows[r] += "".join(seg) + sep

    stops = [PALETTE["violet"], PALETTE["kali_blue"], PALETTE["cyan"]]
    styled_rows: list[str] = []
    for r, row_s in enumerate(raw_rows):
        if stylist.color_mode == "truecolor":
            parts: list[str] = []
            last_rgb = None
            n = max(1, len(row_s) - 1)
            for i, ch in enumerate(row_s):
                if ch == " ":
                    parts.append(" ")
                    continue
                t = max(0.0, min(1.0, (i / n) * 0.8 + r * 0.1))
                rgb = sample_spectrum(t, stops)
                if rgb != last_rgb:
                    parts.append(stylist.fg(rgb, bold=True))
                    last_rgb = rgb
                parts.append(ch)
            if last_rgb is not None:
                parts.append(stylist.rst())
            styled = "".join(parts)
        else:
            styled = stylist.paint(row_s, PALETTE["cyan"] if r == 1 else PALETTE["kali_blue"], bold=True)
        styled_rows.append(_center_text(styled, cols))
    return styled_rows


def render_footer(cols: int, stylist: Stylist) -> str:
    hint_txt = (
        f"KALI FASTFETCH V{APP_VERSION}  ·  f fullscreen · r refresh · h help · q quit"
        if cols >= 70
        else "f full · r refresh · h help · q quit"
    )
    return _center_text(stylist.dim(hint_txt, (84, 80, 134)), cols)


def overlay_help(base_lines: list[str], cols: int, rows: int, state: TuiState, stylist: Stylist) -> list[str]:
    asc = stylist.ascii_mode
    box_w = min(cols - 4, 58)
    if box_w < 30 or rows < 12:
        return base_lines

    tl, tr, bl, br = ("+", "+", "+", "+") if asc else ("╭", "╮", "╰", "╯")
    hz, vt = ("-", "|") if asc else ("─", "│")
    inner_w = box_w - 2

    items = [
        ("F", "Toggle Full-Screen / Centered layout"),
        ("Q / Ctrl+C", "Quit and restore terminal"),
        ("R", "Refresh system telemetry"),
        ("H", "Show or toggle Help overlay"),
        ("Esc", "Close Help overlay"),
        ("Up/Dn / j/k", "Scroll view on small terminals"),
    ]

    modal: list[str] = []
    title = f" KALI FASTFETCH V{APP_VERSION} // CONTROLS "
    pad_t = max(0, inner_w - len(title))
    modal.append(
        stylist.paint(tl + hz * (pad_t // 2), PALETTE["violet"])
        + stylist.paint(title, PALETTE["cyan"], bold=True)
        + stylist.paint(hz * (pad_t - pad_t // 2) + tr, PALETTE["violet"])
    )
    modal.append(stylist.paint(vt, PALETTE["violet"]) + (" " * inner_w) + stylist.paint(vt, PALETTE["violet"]))

    for k, desc in items:
        row_txt = f"  {stylist.paint(f'{k:<12}', PALETTE['cyan'], bold=True)} {stylist.paint(desc, PALETTE['white'])}"
        row_fit = _fit_line(row_txt, inner_w, asc)
        modal.append(stylist.paint(vt, PALETTE["violet"]) + row_fit + stylist.paint(vt, PALETTE["violet"]))

    modal.append(stylist.paint(vt, PALETTE["violet"]) + (" " * inner_w) + stylist.paint(vt, PALETTE["violet"]))
    layout_lbl = "Full-Screen" if state.fullscreen else "Centered"
    meta = f"  Layout: {layout_lbl}  Theme: {state.theme}  Icons: {state.icon_mode}"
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


def _compose_side_by_side(left_col: list[str], right_col: list[str], left_w: int, gap_w: int, right_w: int, blank_left_ch: str = " ") -> list[str]:
    l_top = max(0, (len(right_col) - len(left_col)) // 2)
    r_top = max(0, (len(left_col) - len(right_col)) // 2)
    tot_h = max(len(left_col) + l_top, len(right_col) + r_top)
    blank_l = blank_left_ch * left_w
    neg_gap = " " * gap_w
    out: list[str] = []
    for r in range(tot_h):
        li, ri = r - l_top, r - r_top
        ls = pad_vis(left_col[li], left_w) if 0 <= li < len(left_col) else blank_l
        rs = pad_vis(right_col[ri], right_w) if 0 <= ri < len(right_col) else (" " * right_w)
        out.append(f"{ls}{neg_gap}{rs}")
    return out


def _render_fullscreen_body(cols: int, body_h: int, ff: dict, state: TuiState, stylist: Stylist) -> list[str]:
    """Distribute logo, SYSTEM, HARDWARE (with large circular gauges), and NETWORK across full viewport."""
    outer = 2 if cols >= 80 else 1
    usable_w = max(36, cols - outer * 2)

    dragon_src: list[str] = []
    if state.dragon_full and cols >= 134 and body_h >= 33:
        dragon_src = state.dragon_full
    elif state.dragon_compact and cols >= 84 and body_h >= 20:
        dragon_src = state.dragon_compact

    if dragon_src:
        dw = max(len(x) for x in dragon_src)
        d_col = render_animated_kali_logo(dragon_src, state.tick, state.logo_scheme, stylist)
        gap_d = max(4, min(10, (usable_w - dw) // 16))
        rem_w = usable_w - dw - gap_d
        if rem_w >= 86 and body_h >= 20:
            # 2-column info region beside the animated dragon:
            # Left info col: Identity + SYSTEM + NETWORK; Right info col: HARDWARE + large gauges
            col_gap = max(3, min(8, rem_w // 18))
            col1_w = max(38, int((rem_w - col_gap) * 0.45))
            col2_w = max(44, rem_w - col_gap - col1_w)
            compact_rows = body_h < 27
            large_gauges = body_h >= 28 and col2_w >= 46
            s1 = build_console_sections(ff, col1_w, stylist, state.show_ip, live=state.live, compact_rows=compact_rows, large_gauges=False)
            s2 = build_console_sections(ff, col2_w, stylist, state.show_ip, live=state.live, compact_rows=compact_rows, large_gauges=large_gauges)
            mid_gap = max(1, (len(d_col) - len(s1["identity"]) - len(s1["system"]) - len(s1["network"])) // 2) if body_h >= 26 else 1
            col1 = s1["identity"] + ([""] * max(1, min(3, mid_gap // 2))) + s1["system"] + ([""] * max(1, min(4, mid_gap))) + s1["network"]
            col2 = s2["hardware"]
            info_block = _compose_side_by_side(col1, col2, col1_w, col_gap, col2_w, blank_left_ch=" ")
            body_lines = _compose_side_by_side(d_col, info_block, dw, gap_d, col1_w + col_gap + col2_w, blank_left_ch="\u2800")
            body_lines = [(" " * outer) + ln for ln in body_lines]
        elif rem_w >= 40:
            # Wide enough for dragon + panel; expand gap and panel width to fill full viewport cleanly
            extra_w = max(0, rem_w - 68)
            gap_d = min(14, gap_d + extra_w // 4)
            panel_w = usable_w - dw - gap_d
            sec_gap = 2 if body_h >= 38 else 1
            large_gauges = body_h >= 34 and panel_w >= 54
            secs = build_console_sections(ff, panel_w, stylist, state.show_ip, live=state.live, compact_rows=False, large_gauges=large_gauges)
            panel = (
                secs["identity"]
                + ([""] * sec_gap)
                + secs["system"]
                + ([""] * sec_gap)
                + secs["hardware"]
                + ([""] * sec_gap)
                + secs["network"]
            )
            if len(panel) > body_h and large_gauges:
                secs = build_console_sections(ff, panel_w, stylist, state.show_ip, live=state.live, compact_rows=False, large_gauges=False)
                panel = (
                    secs["identity"]
                    + ([""] * sec_gap)
                    + secs["system"]
                    + ([""] * sec_gap)
                    + secs["hardware"]
                    + ([""] * sec_gap)
                    + secs["network"]
                )
            if len(panel) > body_h:
                panel = secs["identity"] + [""] + secs["system"] + [""] + secs["hardware"] + [""] + secs["network"]
            if len(panel) > body_h:
                secs = build_console_sections(ff, panel_w, stylist, state.show_ip, live=state.live, compact_rows=True)
                panel = secs["identity"] + [""] + secs["system"] + [""] + secs["hardware"] + [""] + secs["network"]
            if len(panel) > body_h:
                panel = secs["identity"] + secs["system"] + secs["hardware"] + secs["network"]
            if len(panel) > body_h:
                panel = panel[:body_h]
            body_lines = _compose_side_by_side(d_col, panel, dw, gap_d, panel_w, blank_left_ch="\u2800")
            body_lines = [(" " * outer) + ln for ln in body_lines]
        else:
            dragon_src = []

    if not dragon_src:
        if usable_w >= 88:
            # 2-column full-width layout (with optional compact dragon centered above)
            col_gap = max(4, min(10, usable_w // 14))
            col1_w = max(38, int((usable_w - col_gap) * 0.45))
            col2_w = max(44, usable_w - col_gap - col1_w)
            compact_rows = body_h < 22
            large_gauges = body_h >= 24 and col2_w >= 46
            s1 = build_console_sections(ff, col1_w, stylist, state.show_ip, live=state.live, compact_rows=compact_rows, large_gauges=False)
            s2 = build_console_sections(ff, col2_w, stylist, state.show_ip, live=state.live, compact_rows=compact_rows, large_gauges=large_gauges)
            col1 = s1["identity"] + [""] + s1["system"] + ["", ""] + s1["network"]
            col2 = s2["hardware"]
            grid = _compose_side_by_side(col1, col2, col1_w, col_gap, col2_w, blank_left_ch=" ")
            body_lines = []
            if state.dragon_compact and body_h >= len(grid) + len(state.dragon_compact) + 2:
                d_col = render_animated_kali_logo(state.dragon_compact, state.tick, state.logo_scheme, stylist)
                d_w = max(len(x) for x in state.dragon_compact)
                d_pad = " " * max(0, (cols - d_w) // 2)
                body_lines.extend([d_pad + ln for ln in d_col])
                body_lines.append("")
            body_lines.extend([(" " * outer) + ln for ln in grid])
        else:
            # Compact width (e.g. 80x28): try standard circular gauges first, fall back to tight spacing before shrinking gauges
            secs = build_console_sections(ff, usable_w, stylist, state.show_ip, live=state.live, compact_rows=False, large_gauges=False)
            panel = secs["identity"] + [""] + secs["system"] + [""] + secs["hardware"] + [""] + secs["network"]
            if len(panel) > body_h:
                panel = secs["identity"] + secs["system"] + secs["hardware"] + secs["network"]
            if len(panel) > body_h:
                secs = build_console_sections(ff, usable_w, stylist, state.show_ip, live=state.live, compact_rows=True)
                panel = secs["identity"] + [""] + secs["system"] + [""] + secs["hardware"] + [""] + secs["network"]
            if len(panel) > body_h:
                panel = secs["identity"] + secs["system"] + secs["hardware"] + secs["network"]
            body_lines = []
            if state.dragon_compact and body_h >= len(panel) + len(state.dragon_compact) + 2 and cols >= 56:
                d_col = render_animated_kali_logo(state.dragon_compact, state.tick, state.logo_scheme, stylist)
                d_w = max(len(x) for x in state.dragon_compact)
                d_pad = " " * max(0, (cols - d_w) // 2)
                body_lines.extend([d_pad + ln for ln in d_col])
                body_lines.append("")
            body_lines.extend([(" " * outer) + pad_vis(ln, usable_w) for ln in panel])

    return body_lines


def render_frame(cols: int, rows: int, state: TuiState) -> list[str]:
    """Render the live Kali Fastfetch V3.2.4 dashboard (Centered or Full-Screen)."""
    stylist = Stylist(state.color_mode, state.theme, state.icon_mode)
    asc = stylist.ascii_mode

    clock_hms = time.strftime("%H:%M:%S")
    clock_lines = render_large_clock(clock_hms, cols, stylist) if rows >= 18 else []
    clock_h = len(clock_lines)
    clock_gap = 1 if clock_h > 0 and rows >= 24 else 0
    footer_h = 1
    body_h = max(4, rows - footer_h - clock_h - clock_gap)

    ff = _merge_live_into_ff(state)

    if state.fullscreen:
        centered_comp = _render_fullscreen_body(cols, body_h, ff, state, stylist)
    else:
        dragon_src: list[str] = []
        if state.dragon_full and cols >= 146 and body_h >= 33:
            dragon_src = state.dragon_full
        elif state.dragon_compact and cols >= 96 and body_h >= 20:
            dragon_src = state.dragon_compact

        composition: list[str] = []
        if dragon_src:
            dw = max(len(x) for x in dragon_src)
            gap = 5 if cols >= (dw + 78) else 3
            pw = min(72, cols - dw - gap - 4)
            if pw >= 42:
                compact_rows = body_h < 30
                panel = build_console_panel(ff, pw, stylist, state.show_ip, live=state.live, compact_rows=compact_rows)
                if len(panel) > body_h - 2 and not compact_rows:
                    panel = build_console_panel(ff, pw, stylist, state.show_ip, live=state.live, compact_rows=True)
                if len(panel) > body_h and body_h >= 24:
                    panel = panel[:body_h]
                d_col = render_animated_kali_logo(dragon_src, state.tick, state.logo_scheme, stylist)
                composition = _compose_side_by_side(d_col, panel, dw, gap, pw, blank_left_ch="\u2800")

        if not composition:
            panel_w = min(74, max(36, cols - 4))
            compact_rows = body_h < 28
            panel = build_console_panel(ff, panel_w, stylist, state.show_ip, live=state.live, compact_rows=compact_rows)
            if state.dragon_compact and body_h >= len(panel) + len(state.dragon_compact) + 3 and cols >= 56:
                d_col = render_animated_kali_logo(state.dragon_compact, state.tick, state.logo_scheme, stylist)
                d_w = max(len(x) for x in state.dragon_compact)
                d_pad = " " * max(0, (panel_w - d_w) // 2)
                composition.extend([d_pad + ln for ln in d_col])
                composition.append("")
            composition.extend([pad_vis(ln, panel_w) for ln in panel])

        comp_w = max((vis_width(ln) for ln in composition), default=0)
        left_pad = max(0, (cols - comp_w) // 2)
        centered_comp = [(" " * left_pad) + ln for ln in composition]

    if len(centered_comp) + 2 <= body_h:
        top_pad = max(1, (body_h - len(centered_comp)) // 2)
        visible = ([" " * cols] * top_pad) + centered_comp
        while len(visible) < body_h:
            visible.append(" " * cols)
        state.scroll = 0
    elif len(centered_comp) <= body_h:
        top_pad = max(0, (body_h - len(centered_comp)) // 2)
        visible = ([" " * cols] * top_pad) + centered_comp
        while len(visible) < body_h:
            visible.append(" " * cols)
        state.scroll = 0
    else:
        padded = [""] + centered_comp + [""]
        max_scroll = max(0, len(padded) - body_h)
        state.scroll = max(0, min(state.scroll, max_scroll))
        visible = padded[state.scroll : state.scroll + body_h]
        while len(visible) < body_h:
            visible.append(" " * cols)

    out = [_fit_line(ln, cols, asc) for ln in visible[:body_h]]
    for _ in range(clock_gap):
        out.append(" " * cols)
    for cln in clock_lines:
        out.append(_fit_line(cln, cols, asc))
    out.append(render_footer(cols, stylist))
    return overlay_help(out, cols, rows, state, stylist) if state.show_help else out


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
) -> int:
    speed_scale = {"fast": 0.65, "slow": 1.35}.get(speed, 1.0)
    notice_wait = 0.20 if not show_boot else 0.55

    in_fd = sys.stdin.fileno() if sys.stdin.isatty() else None
    old_attrs = None
    in_alt = False
    store = None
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

    try:
        if in_fd is not None:
            old_attrs = termios.tcgetattr(in_fd)
            tty.setcbreak(in_fd)

        if not prelaunch_notice(timeout_s=notice_wait, in_fd=in_fd):
            return 0

        dragon_full, dragon_compact = load_dragon_assets(share_dir)
        store = TelemetryStore(real_fastfetch_bin=real_fastfetch_bin, refresh_interval=15.0)
        store.start()

        if in_fd is not None:
            pending = read_key(in_fd, 0.0)
            if pending in ("q", "Q", "CTRL_C"):
                return 0

        state = TuiState(
            share_dir=share_dir,
            color_mode=color_mode,
            icon_mode=icon_mode,
            logo_scheme=logo_scheme,
            theme=theme,
            speed=speed,
            show_ip=show_ip,
            dragon_full=dragon_full,
            dragon_compact=dragon_compact,
        )

        sys.stdout.write("\033[?1049h\033[?25l\033[H\033[2J")
        sys.stdout.flush()
        in_alt = True

        cols, rows = get_term_size()
        prev_lines: list[str] = []
        last_sample = 0.0
        frame_dt = 0.08 * speed_scale

        while not stop_flag:
            t_start = time.monotonic()
            if resized:
                cols, rows = get_term_size()
                prev_lines = []
                sys.stdout.write("\033[H\033[2J")
                resized = False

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
            elif key in ("f", "F"):
                state.fullscreen = not state.fullscreen
                state.scroll = 0
                prev_lines = []
            elif key in ("h", "H"):
                state.show_help = not state.show_help
                prev_lines = []
            elif key == "ESC":
                if state.show_help:
                    state.show_help = False
                    prev_lines = []
            elif key in ("r", "R"):
                store.trigger_refresh()
                last_sample = t_start
            elif key in ("DOWN", "j", "J"):
                state.scroll += 1
            elif key in ("UP", "k", "K"):
                state.scroll = max(0, state.scroll - 1)
            elif key == "PGDN":
                state.scroll += max(1, rows - 3)
            elif key == "PGUP":
                state.scroll = max(0, state.scroll - max(1, rows - 3))
    finally:
        if store is not None:
            store.stop()
        if old_attrs is not None and in_fd is not None:
            try:
                termios.tcsetattr(in_fd, termios.TCSADRAIN, old_attrs)
            except termios.error:
                pass
        if in_alt:
            sys.stdout.write("\033[0m\033[?25h\033[?1049l")
        else:
            sys.stdout.write("\033[0m")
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
            "<icon_mode> <logo_scheme> <speed> <show_ip> <show_boot> <show_scan>\n"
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
    )


if __name__ == "__main__":
    raise SystemExit(main())
