#!/bin/sh
set -eu

ROOT=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
TMP_BASE=$(mktemp -d /tmp/opencode/kff-inst-XXXXXX 2>/dev/null || mktemp -d /tmp/kff-inst-XXXXXX)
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

# 1. Missing dependency handling (mock PATH without fastfetch)
MOCK_BIN="$TMP_BASE/mock-bin"
mkdir -p "$MOCK_BIN"
for tool in sh awk cp mkdir rm cat date basename dirname grep sed chmod rmdir printf; do
  _t=$(command -v "$tool" || true)
  [ -n "$_t" ] && ln -sf "$_t" "$MOCK_BIN/$tool"
done

FAKE_HOME1="$TMP_BASE/home1"
mkdir -p "$FAKE_HOME1"
set +e
HOME="$FAKE_HOME1" XDG_CONFIG_HOME="$FAKE_HOME1/.config" XDG_DATA_HOME="$FAKE_HOME1/.local/share" \
  PATH="$MOCK_BIN" SHELL="/bin/zsh" "$ROOT/install.sh" >"$TMP_BASE/miss.out" 2>"$TMP_BASE/miss.err"
rc=$?
set -e
assert_ok "Missing fastfetch exits 127" test "$rc" -eq 127
assert_ok "Missing fastfetch prints guidance" grep -qi "fastfetch" "$TMP_BASE/miss.err"

# 2. Full install with pre-existing Fastfetch config + Zsh PATH addition
FAKE_HOME2="$TMP_BASE/home2"
mkdir -p "$FAKE_HOME2/.config/fastfetch"
printf '{"custom":"user-original"}\n' > "$FAKE_HOME2/.config/fastfetch/config.jsonc"
printf '# existing zshrc\n' > "$FAKE_HOME2/.zshrc"

assert_ok "Installer succeeds with existing config" env \
  HOME="$FAKE_HOME2" \
  XDG_CONFIG_HOME="$FAKE_HOME2/.config" \
  XDG_DATA_HOME="$FAKE_HOME2/.local/share" \
  SHELL="/bin/zsh" \
  "$ROOT/install.sh" --add-path --yes >/dev/null

assert_ok "CLI binary installed in ~/.local/bin/kalifastfetch" test -x "$FAKE_HOME2/.local/bin/kalifastfetch"
assert_ok "Dashboard renderer installed" test -x "$FAKE_HOME2/.local/share/kalifastfetch/scripts/dashboard.py"
assert_ok "Icon detector installed" test -x "$FAKE_HOME2/.local/share/kalifastfetch/scripts/icons.sh"
assert_ok "User config created at ~/.config/kalifastfetch/config.conf" test -f "$FAKE_HOME2/.config/kalifastfetch/config.conf"
assert_ok "Original config backed up" sh -c 'ls "$1"/*/config.jsonc >/dev/null 2>&1' _ "$FAKE_HOME2/.config/fastfetch/backups"
assert_ok "PATH added to ~/.zshrc" grep -F '$HOME/.local/bin' "$FAKE_HOME2/.zshrc"

# 3. Idempotency: customize user config and re-run installer
printf '\nKFF_THEME="amoled"\n' >> "$FAKE_HOME2/.config/kalifastfetch/config.conf"
assert_ok "Re-running installer is idempotent" env \
  HOME="$FAKE_HOME2" \
  XDG_CONFIG_HOME="$FAKE_HOME2/.config" \
  XDG_DATA_HOME="$FAKE_HOME2/.local/share" \
  SHELL="/bin/zsh" \
  "$ROOT/install.sh" --add-path --yes >/dev/null

assert_ok "User config customizations preserved on reinstall" grep -q 'KFF_THEME="amoled"' "$FAKE_HOME2/.config/kalifastfetch/config.conf"
assert_ok "PATH not duplicated in ~/.zshrc" sh -c '[ "$(grep -c "\$HOME/.local/bin" "$1")" -eq 1 ]' _ "$FAKE_HOME2/.zshrc"

# 4. Installed CLI runs cleanly from isolated HOME
assert_ok "Installed kalifastfetch --check runs" env \
  HOME="$FAKE_HOME2" \
  XDG_CONFIG_HOME="$FAKE_HOME2/.config" \
  XDG_DATA_HOME="$FAKE_HOME2/.local/share" \
  "$FAKE_HOME2/.local/bin/kalifastfetch" --check >/dev/null

# 5. Uninstall restores original Fastfetch config & preserves backups
assert_ok "Uninstaller runs cleanly" env \
  HOME="$FAKE_HOME2" \
  XDG_CONFIG_HOME="$FAKE_HOME2/.config" \
  XDG_DATA_HOME="$FAKE_HOME2/.local/share" \
  "$ROOT/uninstall.sh" >/dev/null

assert_ok "CLI removed after uninstall" test ! -e "$FAKE_HOME2/.local/bin/kalifastfetch"
assert_ok "Share dir removed after uninstall" test ! -e "$FAKE_HOME2/.local/share/kalifastfetch"
assert_ok "Original Fastfetch config restored" grep -q '"user-original"' "$FAKE_HOME2/.config/fastfetch/config.jsonc"
assert_ok "Backups directory preserved" test -d "$FAKE_HOME2/.config/fastfetch/backups"

# 6. Uninstaller must NOT delete unrelated Fastfetch config
FAKE_HOME3="$TMP_BASE/home3"
mkdir -p "$FAKE_HOME3/.config/fastfetch"
printf '{"unrelated":"keep-me"}\n' > "$FAKE_HOME3/.config/fastfetch/config.jsonc"
assert_ok "Uninstaller skips unrelated Fastfetch config" env \
  HOME="$FAKE_HOME3" \
  XDG_CONFIG_HOME="$FAKE_HOME3/.config" \
  XDG_DATA_HOME="$FAKE_HOME3/.local/share" \
  "$ROOT/uninstall.sh" >/dev/null
assert_ok "Unrelated Fastfetch config untouched" grep -q '"keep-me"' "$FAKE_HOME3/.config/fastfetch/config.jsonc"

printf '\nInstaller tests: %s passed, %s failed\n' "$PASS" "$FAIL"
[ "$FAIL" -eq 0 ]
