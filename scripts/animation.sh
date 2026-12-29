#!/bin/sh
# KaliFastfetch finite startup animation engine.
# Renders smooth, low-CPU, flicker-free ANSI/UTF-8 animations with clean Ctrl+C recovery.

_KFF_ORIG_STTY=""
_KFF_IN_ALT=0
_KFF_ANIM_PID=""

kff_anim_cleanup() {
  trap - INT TERM HUP EXIT
  if [ -n "$_KFF_ANIM_PID" ]; then
    kill "$_KFF_ANIM_PID" 2>/dev/null || true
    wait "$_KFF_ANIM_PID" 2>/dev/null || true
    _KFF_ANIM_PID=""
  fi
  printf '\033[0m\033[?25h'
  if [ "$_KFF_IN_ALT" -eq 1 ]; then
    printf '\033[?1049l'
    _KFF_IN_ALT=0
  fi
  if [ -n "$_KFF_ORIG_STTY" ] && [ -t 1 ] && [ -r /dev/tty ]; then
    { stty "$_KFF_ORIG_STTY" </dev/tty; } 2>/dev/null || true
    _KFF_ORIG_STTY=""
  fi
}

kff_anim_abort() {
  kff_anim_cleanup
  exit 130
}

kff_speed_scale() {
  case "${1:-normal}" in
    fast) printf '0.55' ;;
    slow) printf '1.55' ;;
    normal|'') printf '1.0' ;;
    *)
      case "$1" in
        *[!0-9.]*) printf '1.0' ;;
        *) printf '%s' "$1" ;;
      esac
      ;;
  esac
}

kff_anim_posix_fallback() {
  _kff_wm_file=$1
  _kff_dragon_file=$2
  _kff_delay=$3

  printf '\033[H\033[2J'
  if [ -r "$_kff_wm_file" ]; then
    kff_render_gradient_art "$_kff_wm_file" "gradient"
  fi
  printf '\n'
  printf '%s[BOOT]%s Initializing KaliFastfetch...\n' "$(kff_esc_rgb 54 123 245)" "$(kff_esc_reset)"
  sleep "$_kff_delay"
  printf '%s[OK]%s   Terminal capabilities detected (%sx%s, %s)\n' "$(kff_esc_rgb 50 213 131)" "$(kff_esc_reset)" "$KFF_COLS" "$KFF_LINES" "$KFF_COLOR_MODE"
  sleep "$_kff_delay"
  printf '%s[OK]%s   Kali dragon loaded\n' "$(kff_esc_rgb 50 213 131)" "$(kff_esc_reset)"
  sleep "$_kff_delay"
  printf '%s[OK]%s   System telemetry collected (%s)\n' "$(kff_esc_rgb 50 213 131)" "$(kff_esc_reset)" "${KFF_SYS_OS:-Linux}"
  sleep "$_kff_delay"
  printf '%s[OK]%s   Color & animation engines ready\n\n' "$(kff_esc_rgb 50 213 131)" "$(kff_esc_reset)"

  if [ -r "$_kff_dragon_file" ]; then
    kff_render_gradient_art "$_kff_dragon_file" "${KFF_LOGO_COLOR:-gradient}" | while IFS= read -r _kff_line; do
      printf '%s\n' "$_kff_line"
      sleep 0.015
    done
  fi
  sleep "$_kff_delay"
}

kff_run_animation() {
  _kff_share_dir=$1
  _kff_speed=${2:-normal}
  _kff_show_boot=${3:-true}
  _kff_show_scan=${4:-true}
  _kff_logo_scheme=${5:-gradient}

  kff_can_animate || return 0
  kff_term_size

  _kff_wm_file="$_kff_share_dir/assets/kali-wordmark.txt"
  if [ "$KFF_COLS" -ge 94 ] && [ "$KFF_LINES" -ge 40 ]; then
    _kff_dragon_file="$_kff_share_dir/assets/kali-dragon.txt"
    _kff_dragon_label="88x33 Braille HD"
  elif [ "$KFF_COLS" -ge 58 ] && [ "$KFF_LINES" -ge 24 ]; then
    _kff_dragon_file="$_kff_share_dir/assets/kali-dragon-compact.txt"
    _kff_dragon_label="53x20 Braille Compact"
  else
    _kff_dragon_file=""
    _kff_dragon_label="Text Compact"
  fi

  _kff_scale=$(kff_speed_scale "$_kff_speed")

  if [ -t 1 ] && [ -r /dev/tty ] && command -v stty >/dev/null 2>&1; then
    _KFF_ORIG_STTY=$( { stty -g </dev/tty; } 2>/dev/null || true )
    { stty -echo </dev/tty; } 2>/dev/null || true
  fi

  trap 'kff_anim_abort' INT TERM HUP
  trap 'kff_anim_cleanup' EXIT

  printf '\033[?1049h\033[?25l\033[H\033[2J'
  _KFF_IN_ALT=1

  if command -v python3 >/dev/null 2>&1; then
    KFF_ANIM_WM="$_kff_wm_file" \
    KFF_ANIM_DRAGON="$_kff_dragon_file" \
    KFF_ANIM_LABEL="$_kff_dragon_label" \
    KFF_ANIM_SCALE="$_kff_scale" \
    KFF_ANIM_BOOT="$_kff_show_boot" \
    KFF_ANIM_SCAN="$_kff_show_scan" \
    KFF_ANIM_SCHEME="$_kff_logo_scheme" \
    KFF_ANIM_CMODE="$KFF_COLOR_MODE" \
    KFF_ANIM_COLS="$KFF_COLS" \
    KFF_ANIM_LINES="$KFF_LINES" \
    KFF_ANIM_OS="${KFF_SYS_OS:-Linux}" \
    KFF_ANIM_KERN="${KFF_SYS_KERNEL:-unknown}" \
    KFF_ANIM_SPEED="$_kff_speed" \
    python3 - <<'PYEOF' &
import math
import os
import signal
import sys
import time

signal.signal(signal.SIGINT, lambda *_: sys.exit(130))
signal.signal(signal.SIGTERM, lambda *_: sys.exit(130))

cols = max(40, int(os.environ.get("KFF_ANIM_COLS", "80")))
lines = max(18, int(os.environ.get("KFF_ANIM_LINES", "24")))
scale = float(os.environ.get("KFF_ANIM_SCALE", "1.0"))
cmode = os.environ.get("KFF_ANIM_CMODE", "truecolor")
scheme = os.environ.get("KFF_ANIM_SCHEME", "gradient")
show_boot = os.environ.get("KFF_ANIM_BOOT", "true") == "true"
show_scan = os.environ.get("KFF_ANIM_SCAN", "true") == "true"
wm_path = os.environ.get("KFF_ANIM_WM", "")
dragon_path = os.environ.get("KFF_ANIM_DRAGON", "")
dragon_label = os.environ.get("KFF_ANIM_LABEL", "Braille")
sys_os = os.environ.get("KFF_ANIM_OS", "Kali GNU/Linux")
sys_kern = os.environ.get("KFF_ANIM_KERN", "")
speed_name = os.environ.get("KFF_ANIM_SPEED", "normal")

def read_lines(path):
    if not path or not os.path.isfile(path):
        return []
    with open(path, "r", encoding="utf-8") as fh:
        return [ln.rstrip("\n") for ln in fh]

wm = read_lines(wm_path)
dragon = read_lines(dragon_path)

def lerp(a, b, t):
    t = max(0.0, min(1.0, t))
    return int(a + (b - a) * t)

def fg(r, g, b, bold=False):
    prefix = "1;" if bold else ""
    if cmode == "truecolor":
        return f"\033[{prefix}38;2;{r};{g};{b}m"
    if cmode == "256":
        if r < 40 and g > 180:
            c = 45
        elif r < 90 and b > 200:
            c = 33
        elif r > 140 and b > 220 and g < 170:
            c = 141
        elif g > 190 and r < 80:
            c = 48
        elif r > 200 and g > 200:
            c = 255
        else:
            c = 111
        return f"\033[{prefix}38;5;{c}m"
    return f"\033[{prefix}96m"

RST = "\033[0m"

def base_color(t):
    if scheme == "cyan":
        return (0, 215, 255)
    if scheme == "blue":
        return (54, 123, 245)
    if scheme == "violet":
        return (139, 92, 246)
    if scheme == "mono":
        return (230, 241, 255)
    stops = [
        (59, 21, 120),   # Deep violet
        (91, 33, 182),   # Dark purple
        (49, 46, 129),   # Dark indigo
        (29, 64, 158),   # Midnight blue
        (54, 123, 245),  # Electric blue
        (0, 215, 255),   # Cyan highlight
    ]
    t = max(0.0, min(1.0, t))
    scaled = t * (len(stops) - 1)
    idx = min(len(stops) - 2, int(scaled))
    u = scaled - idx
    c0, c1 = stops[idx], stops[idx + 1]
    return (lerp(c0[0], c1[0], u), lerp(c0[1], c1[1], u), lerp(c0[2], c1[2], u))

def center_pad(width):
    return " " * max(0, (cols - width) // 2)

def emit(frame_str):
    sys.stdout.write("\033[H" + frame_str)
    sys.stdout.flush()

# Phase 1 & 2: Wordmark sweep + animated boot checks
wm_w = max((len(l) for l in wm), default=36)
wm_pad = center_pad(wm_w)
sub = "F A S T F E T C H   •   K A L I   L I N U X   E D I T I O N"
sub_pad = center_pad(min(len(sub), cols - 2))
bar_w = min(38, max(20, cols - 24))

checks = [
    ("BOOT", "Initializing Kali Fastfetch V3 (3.0.0)...", (54, 123, 245)),
    ("OK", f"Terminal capabilities detected ({cols}x{lines}, {cmode})", (50, 213, 131)),
    ("OK", f"Kali dragon asset loaded ({dragon_label}, UTF-8)", (50, 213, 131)),
    ("OK", f"System telemetry collected ({sys_os}, {sys_kern})", (50, 213, 131)),
    ("OK", f"Color engine initialized (scheme: {scheme})", (50, 213, 131)),
    ("OK", f"Animation engine ready (speed: {speed_name})", (0, 215, 255)),
]

top_margin = max(1, (lines - (len(wm) + 14)) // 3)
steps_p1 = 16
for step in range(steps_p1 + 1):
    prog = step / float(steps_p1)
    buf = ["\n" * top_margin]
    sweep_x = prog * (wm_w + 10) - 5
    for r_idx, row in enumerate(wm):
        if cols >= wm_w + 2:
            line_out = [wm_pad]
            for c_idx, ch in enumerate(row):
                if ch == " ":
                    line_out.append(" ")
                    continue
                dist = abs(c_idx - sweep_x)
                if c_idx > sweep_x + 4:
                    r, g, b = (24, 38, 62)
                elif dist < 3.5:
                    glow = 1.0 - (dist / 3.5)
                    r, g, b = (lerp(0, 230, glow), lerp(215, 241, glow), 255)
                else:
                    r, g, b = base_color((c_idx / max(1, wm_w)) * 0.7 + r_idx * 0.05)
                line_out.append(fg(r, g, b, bold=True) + ch)
            line_out.append(RST)
            buf.append("".join(line_out) + "\033[K\n")
        else:
            r, g, b = base_color(r_idx / max(1, len(wm) - 1))
            buf.append(fg(r, g, b, bold=True) + "K A L I   F A S T F E T C H"[:cols - 1] + RST + "\033[K\n")
            break

    vis_sub = sub[: int(len(sub) * min(1.0, prog * 1.25))]
    buf.append("\033[K\n")
    buf.append(sub_pad + fg(143, 203, 255, bold=True) + vis_sub[: cols - 2] + RST + "\033[K\n")
    rule = "━" * min(wm_w + 16, cols - 4)
    buf.append(center_pad(len(rule)) + fg(54, 123, 245) + rule + RST + "\033[K\n\n")

    if show_boot:
        shown = int(prog * len(checks)) + 1
        box_pad = center_pad(min(64, cols - 4))
        for idx in range(min(shown, len(checks))):
            tag, msg, col = checks[idx]
            tag_str = f"[{tag:<4}]"
            buf.append(
                box_pad
                + fg(col[0], col[1], col[2], bold=True)
                + tag_str
                + RST
                + "  "
                + fg(230, 241, 255)
                + msg[: max(10, cols - len(box_pad) - 10)]
                + RST
                + "\033[K\n"
            )
        for _ in range(len(checks) - min(shown, len(checks))):
            buf.append("\033[K\n")

        filled = int(round(prog * bar_w))
        pct = int(round(prog * 100))
        bar = "█" * filled + "░" * (bar_w - filled)
        b_pad = center_pad(bar_w + 10)
        buf.append("\033[K\n")
        buf.append(
            b_pad
            + fg(54, 123, 245)
            + "["
            + fg(0, 215, 255, bold=True)
            + bar[:filled]
            + fg(129, 149, 174)
            + bar[filled:]
            + fg(54, 123, 245)
            + "] "
            + fg(143, 203, 255, bold=True)
            + f"{pct:3d}%"
            + RST
            + "\033[K\n"
        )

    buf.append("\033[J")
    emit("".join(buf))
    time.sleep(0.048 * scale)

time.sleep(0.14 * scale)

# Phase 3 & 4: Progressive Kali dragon reveal + luminous scan beam
if dragon:
    d_h = len(dragon)
    d_w = max(len(l) for l in dragon)
    d_pad = center_pad(d_w)
    d_top = max(0, (lines - (d_h + 3)) // 2)

    # Progressive reveal from center outward & top-down
    rev_steps = 12
    for step in range(1, rev_steps + 1):
        p = step / float(rev_steps)
        limit_y = int(math.ceil(d_h * p))
        buf = ["\n" * d_top]
        for y in range(d_h):
            if y < limit_y:
                fade = min(1.0, (limit_y - y) / 4.0)
                br, bg, bb = base_color(y / max(1, d_h - 1))
                r = lerp(8, br, fade)
                g = lerp(11, bg, fade)
                b = lerp(18, bb, fade)
                buf.append(d_pad + fg(r, g, b, bold=(fade > 0.7)) + dragon[y] + RST + "\033[K\n")
            else:
                buf.append("\033[K\n")
        status = f"K A L I   F A S T F E T C H   •   SYNCHRONIZING MATRIX  {int(p * 100):3d}%"
        buf.append("\033[K\n" + center_pad(len(status)) + fg(129, 149, 174) + status[: cols - 2] + RST + "\033[K\033[J")
        emit("".join(buf))
        time.sleep(0.032 * scale)

    # Cyber scan beam sweep
    if show_scan:
        scan_steps = d_h + 6
        for s_pos in range(-2, scan_steps):
            buf = ["\n" * d_top]
            for y in range(d_h):
                br, bg, bb = base_color(y / max(1, d_h - 1))
                dist = abs(y - s_pos)
                if dist < 0.8:
                    r, g, b, bold = (230, 241, 255, True)
                elif dist < 2.2:
                    k = 1.0 - (dist / 2.2)
                    r, g, b = (lerp(br, 0, k), lerp(bg, 215, k), lerp(bb, 255, k))
                    bold = True
                elif dist < 4.0 and y < s_pos:
                    k = 1.0 - (dist / 4.0)
                    r, g, b = (lerp(br, 167, k * 0.6), lerp(bg, 139, k * 0.6), lerp(bb, 250, k * 0.6))
                    bold = False
                else:
                    r, g, b, bold = (br, bg, bb, True)
                buf.append(d_pad + fg(r, g, b, bold=bold) + dragon[y] + RST + "\033[K\n")
            footer = "K A L I   F A S T F E T C H   •   SYSTEM PROFILE LOADED"
            buf.append("\033[K\n" + center_pad(len(footer)) + fg(0, 215, 255, bold=True) + footer[: cols - 2] + RST + "\033[K\033[J")
            emit("".join(buf))
            time.sleep(0.018 * scale)

    time.sleep(0.18 * scale)
PYEOF
    _KFF_ANIM_PID=$!
    wait "$_KFF_ANIM_PID" || _kff_rc=$?
    _KFF_ANIM_PID=""
    if [ "${_kff_rc:-0}" -ne 0 ]; then
      kff_anim_cleanup
      exit "${_kff_rc:-130}"
    fi
  else
    _kff_step_delay=$(awk -v s="$_kff_scale" 'BEGIN { printf "%.3f", 0.14 * s }')
    kff_anim_posix_fallback "$_kff_wm_file" "$_kff_dragon_file" "$_kff_step_delay"
  fi

  kff_anim_cleanup
}
