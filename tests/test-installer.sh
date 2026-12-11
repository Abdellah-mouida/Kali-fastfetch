#!/bin/sh
set -eu
ROOT=$(CDPATH= cd -P "$(dirname "$0")/.." && pwd)
TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT HUP INT TERM
mkdir -p "$TMP/home/.local/bin" "$TMP/home/.local/share/kalifastfetch" "$TMP/mockbin"
printf '%s\n' 'previous-data' > "$TMP/home/.local/share/kalifastfetch/previous.txt"
printf '%s\n' 'previous-command' > "$TMP/home/.local/bin/kalifastfetch"
cat > "$TMP/mockbin/fastfetch" <<'MOCK'
#!/bin/sh
printf '%s\n' 'Fastfetch mock 1.0'
MOCK
chmod 755 "$TMP/mockbin/fastfetch"
HOME="$TMP/home" PATH="$TMP/mockbin:$PATH" XDG_DATA_HOME="$TMP/home/.local/share" sh "$ROOT/install.sh" >/dev/null
[ -f "$TMP/home/.local/share/kalifastfetch/assets/kali-dragon.txt" ]
[ -x "$TMP/home/.local/bin/kalifastfetch" ]
[ -f "$TMP/home/.local/share/kalifastfetch-backups/"*-data/previous.txt ]
HOME="$TMP/home" XDG_DATA_HOME="$TMP/home/.local/share" sh "$ROOT/uninstall.sh" >/dev/null
[ -f "$TMP/home/.local/share/kalifastfetch/previous.txt" ]
[ -f "$TMP/home/.local/bin/kalifastfetch" ]
printf '%s\n' 'PASS: isolated install, backup, and restore'
