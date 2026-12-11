#!/bin/sh
set -eu

APP_HOME=${KALIFASTFETCH_HOME:-"${XDG_DATA_HOME:-"$HOME/.local/share"}/kalifastfetch"}
sh "$APP_HOME/scripts/animation.sh" "$APP_HOME/assets/kali-dragon.txt"
exec sh "$APP_HOME/scripts/system-info.sh"
