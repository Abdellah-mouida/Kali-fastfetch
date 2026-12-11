#!/bin/sh
set -eu

DATA_HOME=${XDG_DATA_HOME:-"$HOME/.local/share"}
APP_DIR="$DATA_HOME/kalifastfetch"
BACKUP_DIR="$DATA_HOME/kalifastfetch-backups"
COMMAND="$HOME/.local/bin/kalifastfetch"

if [ -e "$APP_DIR" ]; then
  rm -rf "$APP_DIR"
  printf 'Removed: %s\n' "$APP_DIR"
fi
if [ -e "$COMMAND" ]; then
  rm -f "$COMMAND"
  printf 'Removed: %s\n' "$COMMAND"
fi

latest_data=
latest_command=
for candidate in "$BACKUP_DIR/"*-data; do
  [ -d "$candidate" ] || continue
  latest_data=$candidate
done
for candidate in "$BACKUP_DIR/"*-command; do
  [ -f "$candidate" ] || continue
  latest_command=$candidate
done

if [ -n "$latest_data" ]; then
  mv "$latest_data" "$APP_DIR"
  printf 'Restored previous application data: %s\n' "$APP_DIR"
fi
if [ -n "$latest_command" ]; then
  mkdir -p "$(dirname "$COMMAND")"
  cp -p "$latest_command" "$COMMAND"
  printf 'Restored previous command: %s\n' "$COMMAND"
fi

printf '%s\n' 'KaliFastfetch uninstall complete. Backup files were retained.'
