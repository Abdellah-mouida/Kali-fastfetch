#!/bin/sh
set -eu

SCRIPT_DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
CONFIG_HOME=${XDG_CONFIG_HOME:-"$HOME/.config"}
CONFIG_DIR="$CONFIG_HOME/fastfetch"
BIN_DIR="$HOME/.local/bin"
STAMP=$(date +%Y%m%d-%H%M%S)
BACKUP_DIR="$CONFIG_DIR/backups/$STAMP"
CONFIG_FILE="$CONFIG_DIR/config.jsonc"
LOGO_FILE="$CONFIG_DIR/kali-fastfetch.txt"
SPIN_FILE="$BIN_DIR/kali-fastfetch-spin"

if ! command -v fastfetch >/dev/null 2>&1; then
  printf '%s\n' 'Fastfetch is not installed.' 'On Kali, install it with: sudo apt update && sudo apt install fastfetch' >&2
  exit 127
fi

for source_file in "$SCRIPT_DIR/config.jsonc" "$SCRIPT_DIR/assets/kali-fastfetch.txt" "$SCRIPT_DIR/bin/kali-fastfetch-spin"; do
  if [ ! -f "$source_file" ]; then
    printf 'Missing package file: %s\n' "$source_file" >&2
    exit 1
  fi
done

mkdir -p "$CONFIG_DIR" "$BIN_DIR"

backup_file() {
  source_path=$1
  if [ -e "$source_path" ]; then
    mkdir -p "$BACKUP_DIR"
    cp -p "$source_path" "$BACKUP_DIR/$(basename "$source_path")"
  fi
}

restore_file() {
  target_path=$1
  backup_path="$BACKUP_DIR/$(basename "$target_path")"
  if [ -f "$backup_path" ]; then
    cp -p "$backup_path" "$target_path"
  else
    rm -f "$target_path"
  fi
}

backup_file "$CONFIG_FILE"
backup_file "$LOGO_FILE"
backup_file "$SPIN_FILE"

cp "$SCRIPT_DIR/config.jsonc" "$CONFIG_FILE"
cp "$SCRIPT_DIR/assets/kali-fastfetch.txt" "$LOGO_FILE"
cp "$SCRIPT_DIR/bin/kali-fastfetch-spin" "$SPIN_FILE"
chmod 755 "$SPIN_FILE"

if ! fastfetch --config "$CONFIG_FILE" >/dev/null 2>&1; then
  printf '%s\n' 'Fastfetch could not load the installed configuration; restoring previous files.' >&2
  restore_file "$CONFIG_FILE"
  restore_file "$LOGO_FILE"
  restore_file "$SPIN_FILE"
  exit 1
fi

printf '%s\n' '' 'Kalifastfetch installed successfully.' 'Run: fastfetch' 'Animated dragon: ~/.local/bin/kali-fastfetch-spin'
printf 'Backups: %s\n' "$BACKUP_DIR"
case ":$PATH:" in
  *":$BIN_DIR:"*) printf '%s\n' 'The animation command is also available as: kali-fastfetch-spin' ;;
  *) printf 'To use the short command in Zsh, add this to ~/.zshrc:\nexport PATH="$BIN_DIR:$PATH"\n' ;;
esac
