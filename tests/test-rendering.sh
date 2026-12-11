#!/bin/sh
set -eu
ROOT=$(CDPATH= cd -P "$(dirname "$0")/.." && pwd)
TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT HUP INT TERM
mkdir -p "$TMP/bin"
cat > "$TMP/bin/fastfetch" <<'MOCK'
#!/bin/sh
printf 'MOCK_FASTFETCH'
for arg do printf ' <%s>' "$arg"; done
printf '\n'
MOCK
chmod 755 "$TMP/bin/fastfetch"
output=$(PATH="$TMP/bin:$PATH" KALIFASTFETCH_HOME="$ROOT" sh "$ROOT/bin/kalifastfetch" --static)
case "$output" in *'--config'*'--logo'*) ;; *) printf '%s\n' 'FAIL: static mode arguments' >&2; exit 1 ;; esac
output=$(PATH="$TMP/bin:$PATH" KALIFASTFETCH_HOME="$ROOT" sh "$ROOT/bin/kalifastfetch" --info)
case "$output" in *'--logo-type'*'none'*) ;; *) printf '%s\n' 'FAIL: info mode logo handling' >&2; exit 1 ;; esac
output=$(KALIFASTFETCH_HOME="$ROOT" sh "$ROOT/bin/kalifastfetch" --logo)
case "$output" in *'⠈⠉'*) ;; *) printf '%s\n' 'FAIL: dragon artwork missing' >&2; exit 1 ;; esac
printf '%s\n' 'PASS: CLI rendering modes'
