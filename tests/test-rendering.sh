#!/bin/sh
set -eu

ROOT=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
CLI="$ROOT/bin/fastfetch"
TMP_BASE=$(mktemp -d /tmp/opencode/kff-rend-XXXXXX 2>/dev/null || mktemp -d /tmp/kff-rend-XXXXXX)
trap 'rm -rf "$TMP_BASE"' EXIT

PASS=0
FAIL=0

assert_ok() {
  desc=$1
  shift
  if "$@"; then
    printf '[PASS] %s\n' "$desc"
    PASS=$((PASS + 1))
  else
    printf '[FAIL] %s\n' "$desc" >&2
    FAIL=$((FAIL + 1))
  fi
}

# 1. Single fastfetch entrypoint, V3.2.3 version, & recursion-safe native pass-through
assert_ok "bin/fastfetch is executable and bin/kalifastfetch is removed" sh -c 'test -x "$1" && test ! -e "$2"' _ "$CLI" "$ROOT/bin/kalifastfetch"
assert_ok "--help exits 0" sh -c '"$1" --help >/dev/null' _ "$CLI"
assert_ok "--version outputs Kali Fastfetch V3.2.3" sh -c '"$1" --version | grep -q "Kali Fastfetch V3.2.3"' _ "$CLI"
assert_ok "--check outputs diagnostics" sh -c '"$1" --check | grep -q "Environment Diagnostics"' _ "$CLI"
assert_ok "Native pass-through (-s OS --format json) avoids recursion and TUI" sh -c 'PATH="$1/bin:$PATH" "$2" -s OS --format json | python3 -c "import json,sys; d=json.load(sys.stdin); assert isinstance(d,list) and d and d[0].get(\"type\")==\"OS\""' _ "$ROOT" "$CLI"
assert_ok "Non-TTY pipe runs statically without alt-screen or pre-launch notice" sh -c 'NO_COLOR=1 "$1" | python3 -c "import sys; d=sys.stdin.read(); assert \"\x1b[?1049h\" not in d and \"Initializing...\" not in d and \"SYSTEM\" in d"' _ "$CLI"
assert_ok "Non-Kali /etc/os-release blocks launch with --no-kali instruction" python3 - "$CLI" "$TMP_BASE" <<'EOF'
import os, subprocess, sys
cli, tmp = sys.argv[1], sys.argv[2]
fake_os = os.path.join(tmp, "os-release-ubuntu")
with open(fake_os, "w", encoding="utf-8") as fh:
    fh.write('ID=ubuntu\nNAME="Ubuntu"\nPRETTY_NAME="Ubuntu 24.04"\n')
env = os.environ.copy()
env["KFF_OS_RELEASE"] = fake_os
p = subprocess.run([cli, "--static"], env=env, capture_output=True, text=True)
assert p.returncode == 1, f"Expected exit 1 on non-Kali, got {p.returncode}"
assert "Sorry, this system is not running Kali Linux." in (p.stdout + p.stderr)
assert "fastfetch --no-kali" in (p.stdout + p.stderr)
p_bypass = subprocess.run([cli, "--no-kali", "--static", "--no-color"], env=env, capture_output=True, text=True)
assert p_bypass.returncode == 0, f"Expected exit 0 with --no-kali, got {p_bypass.returncode}: {p_bypass.stderr}"
assert "SYSTEM" in p_bypass.stdout and "HARDWARE" in p_bypass.stdout
EOF

set +e
"$CLI" --unknown-flag >/dev/null 2>&1
rc_bad=$?
"$CLI" --theme >/dev/null 2>&1
rc_miss=$?
"$CLI" --animate >/dev/null 2>&1
rc_anim=$?
set -e
assert_ok "Unknown option exits 2" test "$rc_bad" -eq 2
assert_ok "Missing option value exits 2" test "$rc_miss" -eq 2
assert_ok "Removed --animate flag exits 2" test "$rc_anim" -eq 2

# 2. NO_COLOR and TERM=dumb behavior
NO_COLOR=1 "$CLI" --logo > "$TMP_BASE/nocolor.logo"
assert_ok "NO_COLOR=1 --logo emits zero ANSI escape bytes" python3 -c "import sys; d=open(sys.argv[1],'rb').read(); assert b'\x1b' not in d" "$TMP_BASE/nocolor.logo"

NO_COLOR=1 "$CLI" --static > "$TMP_BASE/nocolor.static"
assert_ok "NO_COLOR=1 --static emits zero SGR color codes" python3 -c "import re,sys; d=open(sys.argv[1],'r',encoding='utf-8',errors='replace').read(); assert not re.search(r'\x1b\[[0-9;]*m', d)" "$TMP_BASE/nocolor.static"

TERM=dumb "$CLI" --static > "$TMP_BASE/dumb.out"
assert_ok "TERM=dumb falls back to static ASCII 3-section console" sh -c 'grep -q "SYSTEM" "$1" && grep -q "HARDWARE" "$1" && grep -q "NETWORK" "$1" && ! grep -q "ENVIRONMENT" "$1"' _ "$TMP_BASE/dumb.out"

# 3. Consolidated 3-section Console, vertical padding, global separator column, zero rectangular bars, and privacy default
"$CLI" --info --no-color > "$TMP_BASE/info.out"
assert_ok "Console contains top/bottom blank padding, 3 consolidated sections, and zero rectangular bars" python3 - "$TMP_BASE/info.out" <<'EOF'
import sys
txt = open(sys.argv[1], "r", encoding="utf-8").read()
for marker in ("SYSTEM", "HARDWARE", "NETWORK"):
    assert marker in txt, f"Missing console section: {marker}"
for forbidden in ("ENVIRONMENT", "KALI LIVE", "█", "▓", "▒", "░", "◆", "◈", "◇", "━━━", "───"):
    assert forbidden not in txt, f"Unexpected obsolete element: {forbidden}"
lines = txt.splitlines()
assert lines[0] == "", f"Expected empty top padding line, got {lines[0]!r}"
assert lines[-1] == "", f"Expected empty bottom padding line, got {lines[-1]!r}"
for sec in ("SYSTEM", "HARDWARE", "NETWORK"):
    idx = next(i for i, ln in enumerate(lines) if sec in ln)
    assert idx > 0 and not lines[idx - 1].strip(), f"Expected blank spacing line before {sec}"
EOF

assert_ok "Privacy default redacts local IP address" grep -q "REDACTED (--show-ip)" "$TMP_BASE/info.out"

# 4. Icon modes & fallbacks (nerd, unicode, ascii) + global separator column + circular gauges + 80-col safety
for mode in nerd unicode ascii; do
  TERM=xterm-256color COLUMNS=80 LINES=40 "$CLI" --info --icons "$mode" --no-color > "$TMP_BASE/box-$mode.out"
  assert_ok "Icon mode '$mode' aligns global separator column, renders circular gauges, and fits <= 80 cols" python3 - "$TMP_BASE/box-$mode.out" "$mode" <<'EOF'
import sys
raw_lines = [ln.rstrip("\n") for ln in open(sys.argv[1], "r", encoding="utf-8")]
assert raw_lines[0] == "" and raw_lines[-1] == "", "Expected top and bottom empty padding lines"
lines = [ln for ln in raw_lines if ln.strip()]
mode = sys.argv[2]
sep_char = "|" if mode == "ascii" else "│"
assert max(len(ln) for ln in lines) <= 80, f"Exceeded 80 columns: {max(len(ln) for ln in lines)}"

kv_lines = [ln for ln in lines if sep_char in ln]
assert len(kv_lines) >= 14, f"Expected >= 14 key/value rows, got {len(kv_lines)}"
sep_cols = {ln.index(sep_char) for ln in kv_lines}
assert len(sep_cols) == 1, f"Global separator column misaligned: {sep_cols}"

txt = "\n".join(lines)
assert "RAM" in txt and "CPU" in txt
if mode == "ascii":
    assert "(" in txt and "%" in txt
else:
    assert any(0x2800 <= ord(ch) <= 0x28FF for ch in txt), "Expected Braille circular gauges"
EOF
done

assert_ok "Nerd icon mode renders MDI glyphs" sh -c 'grep -q "󰣇" "$1" && grep -q "󰻠" "$1" && grep -q "󰖟" "$1"' _ "$TMP_BASE/box-nerd.out"
assert_ok "Unicode fallback renders geometric icons" sh -c 'grep -q "✦" "$1" && grep -q "◎" "$1" && grep -q "⇄" "$1"' _ "$TMP_BASE/box-unicode.out"
assert_ok "ASCII fallback renders ASCII headers" sh -c 'grep -q "SYSTEM" "$1" && grep -q "HARDWARE" "$1"' _ "$TMP_BASE/box-ascii.out"

assert_ok "Truecolor mode emits dark-violet/blue spectrum, bold labels, and clean ANSI reset" python3 - "$CLI" <<'EOF'
import os, re, subprocess, sys
env = os.environ.copy()
env["TERM"] = "xterm-256color"
env["COLORTERM"] = "truecolor"
env["COLUMNS"] = "160"
env["LINES"] = "44"
env.pop("NO_COLOR", None)
out_static = subprocess.check_output([sys.argv[1], "--static", "--icons", "nerd"], env=env, text=True)
rgbs = {(int(r), int(g), int(b)) for r, g, b in re.findall(r"\x1b\[(?:1;)?38;2;(\d+);(\d+);(\d+)m", out_static)}
assert any(45 <= r <= 95 and g <= 45 and 115 <= b <= 190 for r, g, b in rgbs), f"Missing deep violet/purple logo tones: {sorted(rgbs)[:10]}"
assert any(25 <= r <= 55 and 40 <= g <= 75 and 120 <= b <= 170 for r, g, b in rgbs), "Missing dark indigo/midnight blue logo tones"
assert (54, 123, 245) in rgbs, "Missing electric blue accent"
assert (0, 215, 255) in rgbs, "Missing cyan highlight"
assert out_static.splitlines()[0] == "", "Expected empty top line in static output"
assert out_static.splitlines()[-1] == "", "Expected empty bottom line in static output"
assert out_static.rstrip("\n").endswith("\x1b[0m"), "Output did not end with ANSI reset"
EOF

# 5. Narrow terminal (52 cols) and 160x44 unified side-by-side layout (no divider spine between logo and info)
assert_ok "Narrow 52-col layout stays within width and preserves top/bottom padding" python3 - "$CLI" <<'EOF'
import os, subprocess, sys
env = os.environ.copy()
env["TERM"] = "xterm-256color"
env["COLUMNS"] = "52"
env["LINES"] = "30"
out = subprocess.check_output([sys.argv[1], "--static", "--no-color"], env=env, text=True)
raw_lines = out.splitlines()
assert raw_lines[0] == "" and raw_lines[-1] == "", "Expected top and bottom empty padding lines"
lines = [ln for ln in raw_lines if ln.strip()]
assert lines and max(len(ln) for ln in lines) <= 52, f"Exceeded 52 cols: {max(len(ln) for ln in lines)}"
EOF

assert_ok "160x44 full side-by-side uses negative-space separation and aligns info separator column" python3 - "$CLI" <<'EOF'
import os, subprocess, sys
env = os.environ.copy()
env["TERM"] = "xterm-256color"
env["COLUMNS"] = "160"
env["LINES"] = "44"
out = subprocess.check_output([sys.argv[1], "--static", "--no-color", "--icons", "nerd"], env=env, text=True)
lines = out.splitlines()
assert lines[0] == "" and lines[-1] == "", "Expected top and bottom empty padding lines"
assert max(len(ln) for ln in lines) <= 160, f"Exceeded 160 cols: {max(len(ln) for ln in lines)}"
kv_sep_cols = {ln.index("│") for ln in lines if "│" in ln}
assert len(kv_sep_cols) == 1, f"Side-by-side label separator column misaligned: {kv_sep_cols}"
EOF

assert_ok "--compact --static runs cleanly" sh -c '"$1" --compact --static >/dev/null' _ "$CLI"
assert_ok "--theme amoled --static runs cleanly" sh -c '"$1" --theme amoled --static >/dev/null' _ "$CLI"
assert_ok "--raw-fastfetch --static runs cleanly" sh -c '"$1" --raw-fastfetch --static >/dev/null' _ "$CLI"

# 6. Responsive layout selection across terminal dimensions
assert_ok "Layout selects minimal for 50x18" sh -c 'TERM=xterm-256color COLUMNS=50 LINES=18 "$1" --check | grep -q "Auto layout     : minimal"' _ "$CLI"
assert_ok "Layout selects top for 75x24" sh -c 'TERM=xterm-256color COLUMNS=75 LINES=24 "$1" --check | grep -q "Auto layout     : top"' _ "$CLI"
assert_ok "Layout selects compact for 115x26" sh -c 'TERM=xterm-256color COLUMNS=115 LINES=26 "$1" --check | grep -q "Auto layout     : compact"' _ "$CLI"
assert_ok "Layout selects full for 160x44" sh -c 'TERM=xterm-256color COLUMNS=160 LINES=44 "$1" --check | grep -q "Auto layout     : full"' _ "$CLI"

# 7. Missing logo graceful fallback
MOCK_HOME="$TMP_BASE/home"
mkdir -p "$MOCK_HOME/.local/share/kalifastfetch/assets" \
  "$MOCK_HOME/.local/share/kalifastfetch/scripts" \
  "$MOCK_HOME/.local/share/kalifastfetch/config/themes" \
  "$MOCK_HOME/.local/bin" \
  "$MOCK_HOME/.config/fastfetch" \
  "$MOCK_HOME/.config/kalifastfetch"
cp "$ROOT/bin/fastfetch" "$MOCK_HOME/.local/bin/fastfetch"
cp "$ROOT/scripts/"*.sh "$ROOT/scripts/dashboard.py" "$MOCK_HOME/.local/share/kalifastfetch/scripts/"
cp "$ROOT/config/config.jsonc" "$MOCK_HOME/.local/share/kalifastfetch/config/config.jsonc"
cp "$ROOT/config/themes/"*.jsonc "$MOCK_HOME/.local/share/kalifastfetch/config/themes/"
cp "$ROOT/config/config.jsonc" "$MOCK_HOME/.config/fastfetch/config.jsonc"
assert_ok "Missing dragon asset falls back cleanly without crashing" env \
  HOME="$MOCK_HOME" XDG_DATA_HOME="$MOCK_HOME/.local/share" XDG_CONFIG_HOME="$MOCK_HOME/.config" \
  "$MOCK_HOME/.local/bin/fastfetch" --static >/dev/null 2>&1

# 8. Zsh invocation compatibility
if command -v zsh >/dev/null 2>&1; then
  assert_ok "Runs cleanly inside zsh" zsh -c 'HOME="$1" XDG_CONFIG_HOME="$1/.config" XDG_DATA_HOME="$1/.local/share" "$2" --static >/dev/null' _ "$TMP_BASE/zshhome" "$CLI"
fi

# 9. Real PTY TUI test: pre-launch Q abort + single centered dashboard controls (R, H, Esc, SIGWINCH, Q)
assert_ok "PTY TUI handles pre-launch Q abort and single-view lifecycle cleanly" python3 - "$CLI" <<'EOF'
import fcntl, os, pty, re, select, signal, struct, subprocess, sys, tempfile, termios, time

cli = sys.argv[1]

with tempfile.TemporaryDirectory() as tmp_home:
    env = os.environ.copy()
    env["HOME"] = tmp_home
    env["XDG_CONFIG_HOME"] = os.path.join(tmp_home, ".config")
    env["XDG_DATA_HOME"] = os.path.join(tmp_home, ".local", "share")
    env["TERM"] = "xterm-256color"
    env["COLORTERM"] = "truecolor"
    env.pop("NO_COLOR", None)
    env.pop("COLUMNS", None)
    env.pop("LINES", None)

    # Pre-launch notice + Q abort without alt-screen
    m1, s1 = pty.openpty()
    fcntl.ioctl(s1, termios.TIOCSWINSZ, struct.pack("HHHH", 44, 160, 0, 0))
    p1 = subprocess.Popen([cli], stdin=s1, stdout=s1, stderr=s1, env=env, close_fds=True)
    os.close(s1)
    chunks1 = []
    sent_q = False
    t0 = time.time()
    while True:
        r, _, _ = select.select([m1], [], [], 0.02)
        if r:
            try:
                d = os.read(m1, 65536)
            except OSError:
                break
            if not d:
                break
            chunks1.append(d)
            if not sent_q and b"Press Q at any time to quit" in b"".join(chunks1):
                os.write(m1, b"q")
                sent_q = True
        if sent_q and p1.poll() is not None:
            break
        if p1.poll() is not None:
            break
        if time.time() - t0 > 6:
            p1.kill()
            break
    os.close(m1)
    rc1 = p1.wait()
    out1 = b"".join(chunks1).decode("utf-8", errors="replace")
    assert rc1 == 0, f"Pre-launch Q abort rc={rc1}"
    assert "KALI FASTFETCH V3.2.3" in out1 and "Press Q at any time to quit" in out1
    assert "\x1b[?1049h" not in out1, "Entered alt-screen after pre-launch Q"

    # Full interactive session: F (Full-Screen toggle), H (Help), Esc (Close Help), R (Refresh), SIGWINCH, Q (Quit)
    m2, s2 = pty.openpty()
    fcntl.ioctl(s2, termios.TIOCSWINSZ, struct.pack("HHHH", 46, 160, 0, 0))
    p2 = subprocess.Popen([cli, "--speed", "fast"], stdin=s2, stdout=s2, stderr=s2, env=env, close_fds=True)
    os.close(s2)
    chunks2 = []
    stage = 0
    t_stage = time.time()
    t_start = time.time()
    while True:
        r, _, _ = select.select([m2], [], [], 0.04)
        if r:
            try:
                d = os.read(m2, 65536)
            except OSError:
                break
            if not d:
                break
            chunks2.append(d)
        now = time.time()
        all_txt = b"".join(chunks2).decode("utf-8", errors="replace")
        if stage == 0 and ("SYSTEM" in all_txt or (now - t_start) > 1.8):
            stage = 1; t_stage = now
        elif stage == 1 and (now - t_stage) > 0.25:
            os.write(m2, b"f")
            stage = 2; t_stage = now
        elif stage == 2 and (now - t_stage) > 0.25:
            os.write(m2, b"h")
            stage = 3; t_stage = now
        elif stage == 3 and (now - t_stage) > 0.25:
            os.write(m2, b"\x1b")
            stage = 4; t_stage = now
        elif stage == 4 and (now - t_stage) > 0.25:
            os.write(m2, b"r")
            fcntl.ioctl(m2, termios.TIOCSWINSZ, struct.pack("HHHH", 32, 115, 0, 0))
            os.kill(p2.pid, signal.SIGWINCH)
            stage = 5; t_stage = now
        elif stage == 5 and (now - t_stage) > 0.35:
            os.write(m2, b"q")
            stage = 6; t_stage = now
        elif p2.poll() is not None:
            break
        elif (now - t_start) > 8.0:
            p2.kill()
            break
    os.close(m2)
    rc2 = p2.wait()
    out2 = b"".join(chunks2).decode("utf-8", errors="replace")
    plain2 = re.sub(r"\x1b\[[0-9;?]*[A-Za-z]", "", out2)
    assert rc2 == 0, f"Expected TUI rc 0, got {rc2}"
    assert "\x1b[?1049h" in out2 and "\x1b[?1049l" in out2, "Missing alt-screen enter/exit"
    assert "\x1b[?25h" in out2, "Cursor was not restored"
    for sec in ("SYSTEM", "HARDWARE", "NETWORK"):
        assert sec in plain2, f"Missing consolidated section: {sec}"
    for removed in ("CYBER OPERATIONS", "ENVIRONMENT", "KALI LIVE", "a animated", "space pause"):
        assert removed not in plain2, f"Removed feature leaked into TUI: {removed}"
    assert "KALI FASTFETCH V3.2.3 // CONTROLS" in plain2, "H did not open Help overlay"
    assert "Layout: Full-Screen" in plain2, "F did not toggle Full-Screen layout"
    assert "f fullscreen · r refresh · h help · q quit" in plain2, "Subtle footer missing"
EOF

printf '\nRendering tests: %s passed, %s failed\n' "$PASS" "$FAIL"
[ "$FAIL" -eq 0 ]
