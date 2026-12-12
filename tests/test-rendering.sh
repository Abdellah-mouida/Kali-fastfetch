#!/bin/sh
set -eu

ROOT=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
CLI="$ROOT/bin/kalifastfetch"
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

# 1. Argument handling
assert_ok "--help exits 0" sh -c '"$1" --help >/dev/null' _ "$CLI"
assert_ok "--version outputs KaliFastfetch" sh -c '"$1" --version | grep -q "KaliFastfetch"' _ "$CLI"
assert_ok "--check outputs diagnostics" sh -c '"$1" --check | grep -q "Environment Diagnostics"' _ "$CLI"

set +e
"$CLI" --unknown-flag >/dev/null 2>&1
rc_bad=$?
"$CLI" --theme >/dev/null 2>&1
rc_miss=$?
set -e
assert_ok "Unknown option exits 2" test "$rc_bad" -eq 2
assert_ok "Missing option value exits 2" test "$rc_miss" -eq 2

# 2. NO_COLOR and TERM=dumb behavior
NO_COLOR=1 "$CLI" --logo > "$TMP_BASE/nocolor.logo"
assert_ok "NO_COLOR=1 --logo emits zero ANSI escape bytes" python3 -c "import sys; d=open(sys.argv[1],'rb').read(); assert b'\x1b' not in d" "$TMP_BASE/nocolor.logo"

NO_COLOR=1 "$CLI" --static > "$TMP_BASE/nocolor.static"
assert_ok "NO_COLOR=1 --static emits zero SGR color codes" python3 -c "import re,sys; d=open(sys.argv[1],'r',encoding='utf-8',errors='replace').read(); assert not re.search(r'\x1b\[[0-9;]*m', d)" "$TMP_BASE/nocolor.static"

assert_ok "TERM=dumb falls back to static cleanly" sh -c 'TERM=dumb "$1" --animate >/dev/null' _ "$CLI"

# 3. Modes: --info, --compact, --theme amoled
assert_ok "--info runs cleanly" sh -c '"$1" --info >/dev/null' _ "$CLI"
assert_ok "--compact --static runs cleanly" sh -c '"$1" --compact --static >/dev/null' _ "$CLI"
assert_ok "--theme amoled --static runs cleanly" sh -c '"$1" --theme amoled --static >/dev/null' _ "$CLI"

# 4. Responsive layout selection across terminal dimensions
assert_ok "Layout selects minimal for 50x18" sh -c 'COLUMNS=50 LINES=18 "$1" --check | grep -q "Auto layout     : minimal"' _ "$CLI"
assert_ok "Layout selects top for 75x24" sh -c 'COLUMNS=75 LINES=24 "$1" --check | grep -q "Auto layout     : top"' _ "$CLI"
assert_ok "Layout selects compact for 115x26" sh -c 'COLUMNS=115 LINES=26 "$1" --check | grep -q "Auto layout     : compact"' _ "$CLI"
assert_ok "Layout selects full for 160x44" sh -c 'COLUMNS=160 LINES=44 "$1" --check | grep -q "Auto layout     : full"' _ "$CLI"

# 5. Missing logo graceful fallback
MOCK_HOME="$TMP_BASE/home"
mkdir -p "$MOCK_HOME/.local/share/kalifastfetch/assets" \
  "$MOCK_HOME/.local/share/kalifastfetch/scripts" \
  "$MOCK_HOME/.local/share/kalifastfetch/config/themes" \
  "$MOCK_HOME/.local/bin" \
  "$MOCK_HOME/.config/fastfetch" \
  "$MOCK_HOME/.config/kalifastfetch"
cp "$ROOT/bin/kalifastfetch" "$MOCK_HOME/.local/bin/kalifastfetch"
cp "$ROOT/scripts/"*.sh "$MOCK_HOME/.local/share/kalifastfetch/scripts/"
cp "$ROOT/config/config.jsonc" "$MOCK_HOME/.local/share/kalifastfetch/config/config.jsonc"
cp "$ROOT/config/themes/"*.jsonc "$MOCK_HOME/.local/share/kalifastfetch/config/themes/"
cp "$ROOT/config/config.jsonc" "$MOCK_HOME/.config/fastfetch/config.jsonc"
# Intentionally omit kali-dragon.txt & kali-dragon-compact.txt to test fallback
assert_ok "Missing dragon asset falls back cleanly without crashing" env \
  HOME="$MOCK_HOME" XDG_DATA_HOME="$MOCK_HOME/.local/share" XDG_CONFIG_HOME="$MOCK_HOME/.config" \
  "$MOCK_HOME/.local/bin/kalifastfetch" --static >/dev/null 2>&1

# 6. Zsh invocation compatibility
if command -v zsh >/dev/null 2>&1; then
  assert_ok "Runs cleanly inside zsh" zsh -c 'HOME="$1" XDG_CONFIG_HOME="$1/.config" XDG_DATA_HOME="$1/.local/share" "$2" --static >/dev/null' _ "$TMP_BASE/zshhome" "$CLI"
fi

# 7. Real PTY animation & Ctrl+C (SIGINT) recovery test
assert_ok "PTY animation completes, cleans up alt-screen & cursor" python3 - "$CLI" <<'EOF'
import fcntl, os, pty, select, signal, struct, subprocess, sys, termios, time

cli = sys.argv[1]

def run_pty(interrupt_after=None):
    master, slave = pty.openpty()
    fcntl.ioctl(slave, termios.TIOCSWINSZ, struct.pack("HHHH", 44, 160, 0, 0))
    env = os.environ.copy()
    env["TERM"] = "xterm-256color"
    env["COLORTERM"] = "truecolor"
    env.pop("NO_COLOR", None)
    env.pop("COLUMNS", None)
    env.pop("LINES", None)
    p = subprocess.Popen([cli, "--animate", "--speed", "fast"], stdin=slave, stdout=slave, stderr=slave, env=env, start_new_session=True, close_fds=True)
    os.close(slave)
    t0 = time.time()
    sent_int = False
    chunks = []
    while True:
        if interrupt_after is not None and not sent_int and (time.time() - t0) >= interrupt_after:
            os.killpg(p.pid, signal.SIGINT)
            sent_int = True
        r, _, _ = select.select([master], [], [], 0.05)
        if r:
            try:
                data = os.read(master, 65536)
            except OSError:
                break
            if not data:
                break
            chunks.append(data)
        elif p.poll() is not None:
            while True:
                r2, _, _ = select.select([master], [], [], 0.02)
                if not r2:
                    break
                try:
                    d2 = os.read(master, 65536)
                except OSError:
                    break
                if not d2:
                    break
                chunks.append(d2)
            break
    os.close(master)
    rc = p.wait()
    out = b"".join(chunks).decode("utf-8", errors="replace")
    return rc, out

rc, out = run_pty(interrupt_after=None)
assert rc == 0, f"Expected rc 0, got {rc}"
assert "\x1b[?1049h" in out and "\x1b[?1049l" in out, "Missing alt-screen enter/exit"
assert "\x1b[?25h" in out, "Cursor was not restored"
assert "SYSTEM PROFILE LOADED" in out, "Missing final scan phase"

rc_int, out_int = run_pty(interrupt_after=0.35)
assert rc_int != 0, "Expected non-zero exit after SIGINT"
assert "\x1b[?25h" in out_int, "Cursor was not restored after SIGINT"
assert "\x1b[?1049l" in out_int, "Alt-screen was not exited after SIGINT"
EOF

printf '\nRendering tests: %s passed, %s failed\n' "$PASS" "$FAIL"
[ "$FAIL" -eq 0 ]
