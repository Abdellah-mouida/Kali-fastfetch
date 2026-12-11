#!/bin/sh
set -eu

CONFIG_HOME=${XDG_CONFIG_HOME:-"$HOME/.config"}
CONFIG_DIR="$CONFIG_HOME/fastfetch"
CONFIG_FILE="$CONFIG_DIR/config.jsonc"
LOGO_FILE="$CONFIG_DIR/kali-fastfetch.txt"
SPIN_FILE="$HOME/.local/bin/kali-fastfetch-spin"

removed=0
for target in "$CONFIG_FILE" "$LOGO_FILE" "$SPIN_FILE"; do
  if [ -f "$target" ]; then
    rm -f "$target"
    printf 'Removed: %s\n' "$target"
    removed=$((removed + 1))
  fi
done

printf '\nRemoved %s Kalifastfetch file(s).\n' "$removed"
printf 'Installer backups, if any, remain in: %s/backups\n' "$CONFIG_DIR"
printf '%s\n' 'To restore an earlier config, copy it back from the newest backup folder.'
