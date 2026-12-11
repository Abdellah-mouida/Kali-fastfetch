#!/bin/sh
set -eu

SCRIPT_DIR=$(CDPATH= cd -P "$(dirname "$0")" && pwd)
PROJECT_DIR=$(CDPATH= cd -P "$SCRIPT_DIR/.." && pwd)
DRAGON=${1:-"$PROJECT_DIR/assets/kali-dragon.txt"}
WORDMARK="$PROJECT_DIR/assets/kali-wordmark.txt"

. "$SCRIPT_DIR/renderer.sh"
kf_setup_colors

if [ ! -r "$DRAGON" ] || [ ! -r "$WORDMARK" ]; then
  printf '%s\n' 'KaliFastfetch artwork is missing. Re-run install.sh.' >&2
  exit 1
fi

if [ ! -t 1 ] || [ -n "${NO_COLOR:-}" ] || [ "${TERM:-}" = "dumb" ]; then
  cat "$WORDMARK"
  exit 0
fi

case "${KALIFASTFETCH_SPEED:-normal}" in
  fast) delay=0.008 ;;
  slow) delay=0.070 ;;
  *) delay=0.025 ;;
esac

cursor_off=$(printf '\033[?25l')
cursor_on=$(printf '\033[?25h')
cleanup() {
  printf '%s' "$KFF_RESET"
  printf '%s' "$cursor_on"
}
trap cleanup EXIT HUP INT TERM

printf '%sKALIFASTFETCH // BOOT SEQUENCE%s\n' "$KFF_CYAN" "$KFF_RESET"
kf_status "OK" "Terminal capabilities checked"
kf_status "OK" "Kali artwork loaded"
kf_status "OK" "System profile prepared"
printf '\n%s[ KALI DRAGON REVEAL ]%s\n' "$KFF_BLUE" "$KFF_RESET"
printf '%s' "$cursor_off"

while IFS= read -r line || [ -n "$line" ]; do
  printf '%s%s%s\n' "$KFF_CYAN" "$line" "$KFF_RESET"
  sleep "$delay"
done < "$DRAGON"

printf '\n%s' "$KFF_BLUE"
cat "$WORDMARK"
printf '%s' "$KFF_RESET"
printf '%s[ OK ] SYSTEM PROFILE LOADED%s\n\n' "$KFF_GREEN" "$KFF_RESET"
