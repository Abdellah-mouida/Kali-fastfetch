#!/bin/sh
set -eu

APP_HOME=${KALIFASTFETCH_HOME:-"${XDG_DATA_HOME:-"$HOME/.local/share"}/kalifastfetch"}
CONFIG="$APP_HOME/config/config.jsonc"
DRAGON="$APP_HOME/assets/kali-dragon.txt"

if ! command -v fastfetch >/dev/null 2>&1; then
  printf '%s\n' 'KaliFastfetch requires Fastfetch.' 'Install it with: sudo apt install fastfetch' >&2
  exit 127
fi
if [ ! -r "$CONFIG" ] || [ ! -r "$DRAGON" ]; then
  printf '%s\n' 'KaliFastfetch installation is incomplete. Re-run install.sh.' >&2
  exit 1
fi

exec fastfetch --config "$CONFIG" --logo "$DRAGON"
