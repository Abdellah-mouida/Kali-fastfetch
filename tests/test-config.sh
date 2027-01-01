#!/bin/sh
set -eu

ROOT=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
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

# 1. POSIX sh syntax check & Python AST check
for f in \
  "$ROOT/install.sh" \
  "$ROOT/uninstall.sh" \
  "$ROOT/bin/fastfetch" \
  "$ROOT/scripts/animation.sh" \
  "$ROOT/scripts/icons.sh" \
  "$ROOT/scripts/renderer.sh" \
  "$ROOT/scripts/startup.sh" \
  "$ROOT/scripts/system-info.sh"
do
  assert_ok "POSIX sh -n syntax: $(basename -- "$f")" sh -n "$f"
done

for pyf in "$ROOT/scripts/dashboard.py" "$ROOT/scripts/telemetry.py" "$ROOT/scripts/tui.py"; do
  assert_ok "Python3 AST syntax: $(basename -- "$pyf")" python3 -c "import ast,sys; ast.parse(open(sys.argv[1], encoding='utf-8').read())" "$pyf"
done

assert_ok "Legacy bin/kalifastfetch is removed" test ! -e "$ROOT/bin/kalifastfetch"
assert_ok "V3.2.3 version synchronized across entrypoint, tui, installer, and changelog" sh -c 'grep -q "KFF_VERSION=\"3.2.3\"" "$1/bin/fastfetch" && grep -q "APP_VERSION = \"3.2.3\"" "$1/scripts/tui.py" && grep -q "KFF_VERSION=\"3.2.3\"" "$1/install.sh" && grep -q "## \[3.2.3\]" "$1/CHANGELOG.md"' _ "$ROOT"

# 2. Zsh syntax compatibility check if zsh is installed
if command -v zsh >/dev/null 2>&1; then
  for f in "$ROOT/bin/fastfetch" "$ROOT/scripts/"*.sh; do
    assert_ok "Zsh syntax check: $(basename -- "$f")" zsh -n "$f"
  done
fi

# 3. Assets validation (UTF-8, exact 33-line dragon, compact 20-line dragon, spaced wordmark)
assert_ok "Primary dragon asset exists and has 33 lines" sh -c '[ "$(wc -l < "$1")" -eq 33 ]' _ "$ROOT/assets/kali-dragon.txt"
assert_ok "Compact dragon asset exists and has 20 lines" sh -c '[ "$(wc -l < "$1")" -eq 20 ]' _ "$ROOT/assets/kali-dragon-compact.txt"
assert_ok "Wordmark asset exists and has 6 lines" sh -c '[ "$(wc -l < "$1")" -eq 6 ]' _ "$ROOT/assets/kali-wordmark.txt"

assert_ok "Assets are valid UTF-8 and contain Braille artwork" python3 - "$ROOT/assets/kali-dragon.txt" "$ROOT/assets/kali-dragon-compact.txt" <<'EOF'
import sys
for path in sys.argv[1:]:
    data = open(path, 'r', encoding='utf-8').read()
    assert any(0x2800 <= ord(ch) <= 0x28FF for ch in data), f"No Braille chars in {path}"
EOF

# 4. No old personal branding anywhere in project files (excluding tests/test-config.sh itself)
assert_ok "No personal branding (Zeroox / ZERO OX) in project files" python3 - "$ROOT" <<'EOF'
import os, sys
root = sys.argv[1]
bad = ("zeroox", "zero ox")
for dirpath, dirnames, filenames in os.walk(root):
    dirnames[:] = [d for d in dirnames if d not in (".git", ".superpowers")]
    for name in filenames:
        full = os.path.join(dirpath, name)
        rel = os.path.relpath(full, root)
        if rel == "tests/test-config.sh":
            continue
        try:
            txt = open(full, "r", encoding="utf-8").read().lower()
        except Exception:
            continue
        for token in bad:
            assert token not in txt, f"Found forbidden branding '{token}' in {rel}"
EOF

# 5. JSONC syntax + Fastfetch execution validation
for cfg in "$ROOT/config/config.jsonc" "$ROOT/config/themes/"*.jsonc; do
  assert_ok "Valid JSON structure: $(basename -- "$cfg")" python3 -c "import json,sys; json.load(open(sys.argv[1], encoding='utf-8'))" "$cfg"
  if command -v fastfetch >/dev/null 2>&1; then
    assert_ok "Fastfetch loads $(basename -- "$cfg")" sh -c 'fastfetch --config "$1" --logo "$2" --pipe true >/dev/null 2>&1' _ "$cfg" "$ROOT/assets/kali-dragon.txt"
  fi
done

printf '\nConfig tests: %s passed, %s failed\n' "$PASS" "$FAIL"
[ "$FAIL" -eq 0 ]
