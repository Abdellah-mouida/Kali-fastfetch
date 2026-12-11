#!/bin/sh
set -eu

SCRIPT_DIR=$(CDPATH= cd -P "$(dirname "$0")" && pwd)
DATA_HOME=${XDG_DATA_HOME:-"$HOME/.local/share"}
APP_DIR="$DATA_HOME/kalifastfetch"
BACKUP_DIR="$DATA_HOME/kalifastfetch-backups"
BIN_DIR="$HOME/.local/bin"
COMMAND="$BIN_DIR/kalifastfetch"
STAMP=$(date +%Y%m%d-%H%M%S)
STAGE="$DATA_HOME/.kalifastfetch-stage-$$"

if ! command -v fastfetch >/dev/null 2>&1; then
  printf '%s\n' 'Fastfetch is required but was not found.' 'On Kali, install it with: sudo apt update && sudo apt install fastfetch' >&2
  exit 127
fi

for required in assets/kali-dragon.txt assets/kali-wordmark.txt config/config.jsonc config/config-compact.jsonc config/themes/amoled.jsonc scripts/animation.sh scripts/system-info.sh scripts/startup.sh scripts/renderer.sh bin/kalifastfetch VERSION; do
  if [ ! -f "$SCRIPT_DIR/$required" ]; then
    printf 'Package file is missing: %s\n' "$required" >&2
    exit 1
  fi
done

mkdir -p "$DATA_HOME" "$BACKUP_DIR" "$BIN_DIR"
while [ -e "$BACKUP_DIR/$STAMP-data" ] || [ -e "$BACKUP_DIR/$STAMP-command" ]; do
  STAMP="$STAMP-1"
done

cleanup() {
  rm -rf "$STAGE"
}
trap cleanup EXIT HUP INT TERM

mkdir "$STAGE"
cp -R "$SCRIPT_DIR/assets" "$SCRIPT_DIR/config" "$SCRIPT_DIR/scripts" "$SCRIPT_DIR/bin" "$STAGE/"
cp "$SCRIPT_DIR/VERSION" "$STAGE/VERSION"
chmod 755 "$STAGE/bin/kalifastfetch" "$STAGE/scripts/"*.sh

if ! fastfetch --config "$STAGE/config/config.jsonc" --logo-type none >/dev/null 2>&1; then
  printf '%s\n' 'Fastfetch rejected the packaged configuration; no installation was changed.' >&2
  exit 1
fi

if [ -e "$APP_DIR" ]; then
  mv "$APP_DIR" "$BACKUP_DIR/$STAMP-data"
fi
if [ -e "$COMMAND" ]; then
  cp -p "$COMMAND" "$BACKUP_DIR/$STAMP-command"
fi

mv "$STAGE" "$APP_DIR"
cp "$SCRIPT_DIR/bin/kalifastfetch" "$COMMAND"
chmod 755 "$COMMAND"

printf '\n%s\n' 'KaliFastfetch installed successfully.'
printf 'Application: %s\nCommand: %s\n' "$APP_DIR" "$COMMAND"
printf 'Backups: %s\n' "$BACKUP_DIR"
case ":$PATH:" in
  *":$BIN_DIR:"*) printf '%s\n' 'Run: kalifastfetch' ;;
  *) printf 'Add this to your Zsh or Bash profile if needed: export PATH="%s:$PATH"\n' "$BIN_DIR" ;;
esac
