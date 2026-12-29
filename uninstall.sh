#!/bin/sh
# Kali Fastfetch V3 POSIX uninstaller
set -eu

XDG_CONF=${XDG_CONFIG_HOME:-"$HOME/.config"}
XDG_DATA=${XDG_DATA_HOME:-"$HOME/.local/share"}

FF_CFG_DIR="$XDG_CONF/fastfetch"
KFF_CFG_DIR="$XDG_CONF/kalifastfetch"
KFF_SHARE_DIR="$XDG_DATA/kalifastfetch"
BIN_DIR="$HOME/.local/bin"

FF_CFG_FILE="$FF_CFG_DIR/config.jsonc"
KFF_CFG_FILE="$KFF_CFG_DIR/config.conf"
KFF_BIN_FILE="$BIN_DIR/fastfetch"
LEGACY_BIN_FILE="$BIN_DIR/kalifastfetch"
MANIFEST_FILE="$KFF_SHARE_DIR/.manifest"

if [ -t 1 ] && [ -z "${NO_COLOR:-}" ] && [ "${TERM:-}" != "dumb" ]; then
  C_CYAN='\033[1;36m'
  C_GREEN='\033[1;32m'
  C_YELLOW='\033[1;33m'
  C_RST='\033[0m'
else
  C_CYAN='' C_GREEN='' C_YELLOW='' C_RST=''
fi

HAD_PREV_FF_CFG=0
ORIG_BACKUP_DIR=""
if [ -r "$MANIFEST_FILE" ]; then
  HAD_PREV_FF_CFG=$(awk -F= '/^HAD_PREV_FF_CFG=/{print $2; exit}' "$MANIFEST_FILE" 2>/dev/null || printf '0')
  ORIG_BACKUP_DIR=$(awk -F= '/^ORIG_BACKUP_DIR=/{print $2; exit}' "$MANIFEST_FILE" 2>/dev/null || true)
fi

removed_count=0
restored_count=0

if [ -f "$KFF_BIN_FILE" ] && head -c 256 "$KFF_BIN_FILE" 2>/dev/null | grep -q "Kali Fastfetch\|KaliFastfetch"; then
  rm -f "$KFF_BIN_FILE"
  printf '%b[REMOVED]%b  %s\n' "$C_GREEN" "$C_RST" "$KFF_BIN_FILE"
  removed_count=$((removed_count + 1))
fi

if [ -f "$LEGACY_BIN_FILE" ]; then
  rm -f "$LEGACY_BIN_FILE"
  printf '%b[REMOVED]%b  %s\n' "$C_GREEN" "$C_RST" "$LEGACY_BIN_FILE"
  removed_count=$((removed_count + 1))
fi

if [ -f "$KFF_CFG_FILE" ]; then
  rm -f "$KFF_CFG_FILE"
  printf '%b[REMOVED]%b  %s\n' "$C_GREEN" "$C_RST" "$KFF_CFG_FILE"
  removed_count=$((removed_count + 1))
fi
rmdir "$KFF_CFG_DIR" 2>/dev/null || true

# Only remove or restore Fastfetch config if it belongs to Kali Fastfetch
if [ -f "$FF_CFG_FILE" ]; then
  if grep -F 'kalifastfetch' "$FF_CFG_FILE" >/dev/null 2>&1; then
    if [ "$HAD_PREV_FF_CFG" = "1" ] && [ -n "$ORIG_BACKUP_DIR" ] && [ -f "$ORIG_BACKUP_DIR/config.jsonc" ]; then
      cp -p "$ORIG_BACKUP_DIR/config.jsonc" "$FF_CFG_FILE"
      printf '%b[RESTORED]%b %s <- %s/config.jsonc\n' "$C_CYAN" "$C_RST" "$FF_CFG_FILE" "$ORIG_BACKUP_DIR"
      restored_count=$((restored_count + 1))
    else
      rm -f "$FF_CFG_FILE"
      printf '%b[REMOVED]%b  %s\n' "$C_GREEN" "$C_RST" "$FF_CFG_FILE"
      removed_count=$((removed_count + 1))
    fi
  else
    printf '%b[SKIPPED]%b  %s (not managed by Kali Fastfetch)\n' "$C_YELLOW" "$C_RST" "$FF_CFG_FILE"
  fi
elif [ "$HAD_PREV_FF_CFG" = "1" ] && [ -n "$ORIG_BACKUP_DIR" ] && [ -f "$ORIG_BACKUP_DIR/config.jsonc" ]; then
  mkdir -p "$FF_CFG_DIR"
  cp -p "$ORIG_BACKUP_DIR/config.jsonc" "$FF_CFG_FILE"
  printf '%b[RESTORED]%b %s <- %s/config.jsonc\n' "$C_CYAN" "$C_RST" "$FF_CFG_FILE" "$ORIG_BACKUP_DIR"
  restored_count=$((restored_count + 1))
fi

if [ -d "$KFF_SHARE_DIR" ]; then
  rm -rf "$KFF_SHARE_DIR"
  printf '%b[REMOVED]%b  %s\n' "$C_GREEN" "$C_RST" "$KFF_SHARE_DIR"
  removed_count=$((removed_count + 1))
fi

printf '\nUninstall summary: %s item(s) removed, %s file(s) restored.\n' "$removed_count" "$restored_count"
if [ -d "$FF_CFG_DIR/backups" ]; then
  printf 'User backups preserved at: %s/backups\n' "$FF_CFG_DIR"
fi
