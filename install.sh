#!/bin/sh
# Kali Fastfetch V3 POSIX installer
set -eu

KFF_VERSION="3.0.0"
SCRIPT_DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
XDG_CONF=${XDG_CONFIG_HOME:-"$HOME/.config"}
XDG_DATA=${XDG_DATA_HOME:-"$HOME/.local/share"}

FF_CFG_DIR="$XDG_CONF/fastfetch"
KFF_CFG_DIR="$XDG_CONF/kalifastfetch"
KFF_SHARE_DIR="$XDG_DATA/kalifastfetch"
KFF_LIBEXEC_DIR="$KFF_SHARE_DIR/libexec"
KFF_LIBEXEC_BIN="$KFF_LIBEXEC_DIR/fastfetch"
BIN_DIR="$HOME/.local/bin"

FF_CFG_FILE="$FF_CFG_DIR/config.jsonc"
KFF_CFG_FILE="$KFF_CFG_DIR/config.conf"
KFF_BIN_FILE="$BIN_DIR/fastfetch"
LEGACY_BIN_FILE="$BIN_DIR/kalifastfetch"
MANIFEST_FILE="$KFF_SHARE_DIR/.manifest"

STAMP=$(date +%Y%m%d-%H%M%S)
BACKUP_DIR="$FF_CFG_DIR/backups/$STAMP"

INSTALL_DEPS=0
ADD_PATH=0
ASSUME_YES=0

usage() {
  cat <<'EOF'
Kali Fastfetch V3 Installer

Usage:
  ./install.sh [OPTIONS]

Options:
  --install-deps   Install Fastfetch (and python3 if missing) via package manager
  --add-path       Add ~/.local/bin to ~/.zshrc or ~/.bashrc if not in PATH
  -y, --yes        Skip interactive confirmation prompts
  -h, --help       Show this help message
EOF
}

while [ $# -gt 0 ]; do
  case "$1" in
    --install-deps) INSTALL_DEPS=1 ;;
    --add-path) ADD_PATH=1 ;;
    -y|--yes) ASSUME_YES=1 ;;
    -h|--help)
      usage
      exit 0
      ;;
    *)
      printf 'Error: unknown option: %s\n' "$1" >&2
      exit 2
      ;;
  esac
  shift
done

if [ -t 1 ] && [ -z "${NO_COLOR:-}" ] && [ "${TERM:-}" != "dumb" ]; then
  C_BLUE='\033[1;34m'
  C_CYAN='\033[1;36m'
  C_GREEN='\033[1;32m'
  C_YELLOW='\033[1;33m'
  C_RED='\033[1;31m'
  C_DIM='\033[2m'
  C_RST='\033[0m'
else
  C_BLUE='' C_CYAN='' C_GREEN='' C_YELLOW='' C_RED='' C_DIM='' C_RST=''
fi

step()  { printf '%b[BOOT]%b %s\n' "$C_BLUE" "$C_RST" "$1"; }
ok()    { printf '%b[OK]%b   %s\n' "$C_GREEN" "$C_RST" "$1"; }
warn()  { printf '%b[WARN]%b %s\n' "$C_YELLOW" "$C_RST" "$1" >&2; }
err()   { printf '%b[ERR]%b  %s\n' "$C_RED" "$C_RST" "$1" >&2; }

detect_os() {
  DISTRO_ID="linux"
  DISTRO_NAME="Linux"
  if [ -r /etc/os-release ]; then
    DISTRO_ID=$(awk -F= '/^ID=/{gsub(/"/,"",$2); print $2; exit}' /etc/os-release 2>/dev/null || printf 'linux')
    DISTRO_NAME=$(awk -F= '/^PRETTY_NAME=/{gsub(/"/,"",$2); print $2; exit}' /etc/os-release 2>/dev/null || printf 'Linux')
  fi
}

suggest_install_cmd() {
  case "$DISTRO_ID" in
    kali|debian|ubuntu|parrot|pop|linuxmint)
      printf 'sudo apt update && sudo apt install -y fastfetch python3'
      ;;
    arch|manjaro|endeavouros)
      printf 'sudo pacman -Sy --noconfirm fastfetch python'
      ;;
    fedora)
      printf 'sudo dnf install -y fastfetch python3'
      ;;
    opensuse*)
      printf 'sudo zypper install -y fastfetch python3'
      ;;
    alpine)
      printf 'sudo apk add fastfetch python3'
      ;;
    *)
      printf 'Install fastfetch and python3 using your distribution package manager'
      ;;
  esac
}

install_fastfetch_deps() {
  _cmd=$(suggest_install_cmd)
  case "$DISTRO_ID" in
    kali|debian|ubuntu|parrot|pop|linuxmint)
      if [ "$(id -u)" -eq 0 ]; then
        apt-get update && apt-get install -y fastfetch python3
      elif command -v sudo >/dev/null 2>&1; then
        sudo apt-get update && sudo apt-get install -y fastfetch python3
      else
        err "Cannot escalate privileges automatically. Run: $_cmd"
        return 1
      fi
      ;;
    arch|manjaro|endeavouros)
      sudo pacman -Sy --noconfirm fastfetch python
      ;;
    fedora)
      sudo dnf install -y fastfetch python3
      ;;
    opensuse*)
      sudo zypper install -y fastfetch python3
      ;;
    alpine)
      sudo apk add fastfetch python3
      ;;
    *)
      err "Automatic dependency installation is not supported on $DISTRO_NAME."
      err "$_cmd"
      return 1
      ;;
  esac
}

is_compiled_fastfetch() {
  _cand=$1
  [ -n "$_cand" ] && [ -x "$_cand" ] && [ ! -d "$_cand" ] || return 1
  if head -c 256 "$_cand" 2>/dev/null | grep -q "Kali Fastfetch\|KaliFastfetch"; then
    return 1
  fi
  return 0
}

find_real_fastfetch() {
  _old_ifs=$IFS
  IFS=':'
  for _dir in ${PATH:-}; do
    [ -n "$_dir" ] || continue
    if is_compiled_fastfetch "$_dir/fastfetch"; then
      IFS=$_old_ifs
      printf '%s\n' "$_dir/fastfetch"
      return 0
    fi
  done
  IFS=$_old_ifs

  if [ -z "${KFF_NO_SYS_FALLBACK:-}" ]; then
    for _sys_cand in /usr/bin/fastfetch /bin/fastfetch /usr/local/bin/fastfetch; do
      if is_compiled_fastfetch "$_sys_cand"; then
        printf '%s\n' "$_sys_cand"
        return 0
      fi
    done
  fi

  if is_compiled_fastfetch "$KFF_LIBEXEC_BIN"; then
    printf '%s\n' "$KFF_LIBEXEC_BIN"
    return 0
  fi
  return 1
}

detect_shell_rc() {
  _shell_name=$(basename -- "${SHELL:-sh}" 2>/dev/null || printf 'sh')
  case "$_shell_name" in
    zsh)
      SHELL_NAME="zsh"
      SHELL_RC="$HOME/.zshrc"
      ;;
    bash)
      SHELL_NAME="bash"
      SHELL_RC="$HOME/.bashrc"
      ;;
    *)
      if [ -f "$HOME/.zshrc" ]; then
        SHELL_NAME="zsh"
        SHELL_RC="$HOME/.zshrc"
      elif [ -f "$HOME/.bashrc" ]; then
        SHELL_NAME="bash"
        SHELL_RC="$HOME/.bashrc"
      else
        SHELL_NAME="$_shell_name"
        SHELL_RC="$HOME/.profile"
      fi
      ;;
  esac
}

append_path_if_missing() {
  _rc=$1
  _export_line='export PATH="$HOME/.local/bin:$PATH"'
  [ -f "$_rc" ] || : > "$_rc"
  if grep -F '$HOME/.local/bin' "$_rc" >/dev/null 2>&1 || grep -F "$BIN_DIR" "$_rc" >/dev/null 2>&1; then
    ok "PATH entry already present in $_rc"
  else
    printf '\n# Added by Kali Fastfetch V3 installer\n%s\n' "$_export_line" >> "$_rc"
    ok "Added ~/.local/bin to PATH in $_rc"
  fi
}

step "Initializing Kali Fastfetch V3 installation..."
detect_os
case "$DISTRO_ID" in
  kali) ok "Detected Kali Linux ($DISTRO_NAME)" ;;
  debian|ubuntu|parrot|arch|fedora|opensuse*|linuxmint|pop|manjaro|endeavouros|alpine)
    ok "Detected compatible Linux distribution: $DISTRO_NAME"
    ;;
  *)
    warn "Unverified Linux distribution ($DISTRO_NAME); proceeding with XDG user installation"
    ;;
esac

REAL_FF=$(find_real_fastfetch || true)
if [ -z "$REAL_FF" ]; then
  err "Missing required dependency: fastfetch"
  _hint=$(suggest_install_cmd)
  printf '  Recommended install command: %s\n' "$_hint" >&2
  if [ "$INSTALL_DEPS" -eq 1 ]; then
    step "Installing fastfetch..."
    install_fastfetch_deps
    REAL_FF=$(find_real_fastfetch || true)
  elif [ -t 0 ] && [ "$ASSUME_YES" -eq 0 ]; then
    printf 'Install fastfetch now using [%s]? [y/N] ' "$_hint"
    read -r _reply || _reply="n"
    case "$_reply" in
      y|Y|yes|YES)
        install_fastfetch_deps
        REAL_FF=$(find_real_fastfetch || true)
        ;;
      *) exit 127 ;;
    esac
  else
    printf '  Re-run with --install-deps or install fastfetch manually first.\n' >&2
    exit 127
  fi
fi
[ -n "$REAL_FF" ] || { err "Could not locate compiled fastfetch binary."; exit 127; }
ok "Fastfetch core verified: $("$REAL_FF" --version 2>/dev/null | head -n 1) ($REAL_FF)"

if command -v python3 >/dev/null 2>&1; then
  ok "V3 TUI backend verified: python3 full-screen TUI + static dashboard"
else
  warn "python3 not found; fastfetch will fall back to static native rendering"
fi

# Verify package contents
for _req in \
  "$SCRIPT_DIR/bin/fastfetch" \
  "$SCRIPT_DIR/config/config.jsonc" \
  "$SCRIPT_DIR/config/kalifastfetch.conf" \
  "$SCRIPT_DIR/config/themes/kali-cyber.jsonc" \
  "$SCRIPT_DIR/config/themes/kali-amoled.jsonc" \
  "$SCRIPT_DIR/config/themes/kali-compact.jsonc" \
  "$SCRIPT_DIR/assets/kali-dragon.txt" \
  "$SCRIPT_DIR/assets/kali-dragon-compact.txt" \
  "$SCRIPT_DIR/assets/kali-wordmark.txt" \
  "$SCRIPT_DIR/scripts/animation.sh" \
  "$SCRIPT_DIR/scripts/dashboard.py" \
  "$SCRIPT_DIR/scripts/icons.sh" \
  "$SCRIPT_DIR/scripts/renderer.sh" \
  "$SCRIPT_DIR/scripts/startup.sh" \
  "$SCRIPT_DIR/scripts/system-info.sh" \
  "$SCRIPT_DIR/scripts/telemetry.py" \
  "$SCRIPT_DIR/scripts/tui.py"
do
  if [ ! -f "$_req" ]; then
    err "Missing package file: $_req"
    exit 1
  fi
done
ok "Package integrity verified"

mkdir -p "$FF_CFG_DIR" "$KFF_CFG_DIR" \
  "$KFF_SHARE_DIR/assets" \
  "$KFF_SHARE_DIR/scripts" \
  "$KFF_SHARE_DIR/config/themes" \
  "$KFF_LIBEXEC_DIR" \
  "$BIN_DIR"

# Preserve original pre-KaliFastfetch backup point & detect V2->V3 upgrade
HAD_PREV_FF_CFG=0
ORIG_BACKUP_DIR=""
PREV_VERSION=""
if [ -r "$MANIFEST_FILE" ]; then
  PREV_VERSION=$(awk -F= '/^VERSION=/{print $2; exit}' "$MANIFEST_FILE" 2>/dev/null || true)
  ORIG_BACKUP_DIR=$(awk -F= '/^ORIG_BACKUP_DIR=/{print $2; exit}' "$MANIFEST_FILE" 2>/dev/null || true)
  HAD_PREV_FF_CFG=$(awk -F= '/^HAD_PREV_FF_CFG=/{print $2; exit}' "$MANIFEST_FILE" 2>/dev/null || printf '0')
fi

if [ -e "$FF_CFG_FILE" ]; then
  if [ -z "$ORIG_BACKUP_DIR" ] && ! grep -F 'kalifastfetch' "$FF_CFG_FILE" >/dev/null 2>&1; then
    while [ -e "$BACKUP_DIR" ]; do
      BACKUP_DIR="${BACKUP_DIR}-1"
    done
    mkdir -p "$BACKUP_DIR"
    cp -p "$FF_CFG_FILE" "$BACKUP_DIR/config.jsonc"
    ok "Backed up existing Fastfetch config to $BACKUP_DIR/config.jsonc"
    ORIG_BACKUP_DIR="$BACKUP_DIR"
    HAD_PREV_FF_CFG=1
  elif ! grep -F 'kalifastfetch' "$FF_CFG_FILE" >/dev/null 2>&1; then
    while [ -e "$BACKUP_DIR" ]; do
      BACKUP_DIR="${BACKUP_DIR}-1"
    done
    mkdir -p "$BACKUP_DIR"
    cp -p "$FF_CFG_FILE" "$BACKUP_DIR/config.jsonc"
    ok "Backed up existing Fastfetch config to $BACKUP_DIR/config.jsonc"
  fi
fi

# Isolate compiled fastfetch binary inside private libexec (never exposed in PATH)
_real_resolved=$(readlink -f "$REAL_FF" 2>/dev/null || printf '%s' "$REAL_FF")
_libexec_resolved=$(readlink -f "$KFF_LIBEXEC_BIN" 2>/dev/null || printf '%s' "$KFF_LIBEXEC_BIN")
if [ "$_real_resolved" != "$_libexec_resolved" ]; then
  cp -f "$REAL_FF" "$KFF_LIBEXEC_BIN"
  chmod 755 "$KFF_LIBEXEC_BIN"
fi
ok "Isolated private telemetry binary: $KFF_LIBEXEC_BIN"

# Install shared assets, scripts, themes, and single `fastfetch` CLI
cp "$SCRIPT_DIR/assets/kali-dragon.txt" "$KFF_SHARE_DIR/assets/kali-dragon.txt"
cp "$SCRIPT_DIR/assets/kali-dragon-compact.txt" "$KFF_SHARE_DIR/assets/kali-dragon-compact.txt"
cp "$SCRIPT_DIR/assets/kali-wordmark.txt" "$KFF_SHARE_DIR/assets/kali-wordmark.txt"

cp "$SCRIPT_DIR/scripts/animation.sh" "$KFF_SHARE_DIR/scripts/animation.sh"
cp "$SCRIPT_DIR/scripts/dashboard.py" "$KFF_SHARE_DIR/scripts/dashboard.py"
cp "$SCRIPT_DIR/scripts/icons.sh" "$KFF_SHARE_DIR/scripts/icons.sh"
cp "$SCRIPT_DIR/scripts/renderer.sh" "$KFF_SHARE_DIR/scripts/renderer.sh"
cp "$SCRIPT_DIR/scripts/startup.sh" "$KFF_SHARE_DIR/scripts/startup.sh"
cp "$SCRIPT_DIR/scripts/system-info.sh" "$KFF_SHARE_DIR/scripts/system-info.sh"
cp "$SCRIPT_DIR/scripts/telemetry.py" "$KFF_SHARE_DIR/scripts/telemetry.py"
cp "$SCRIPT_DIR/scripts/tui.py" "$KFF_SHARE_DIR/scripts/tui.py"
chmod 755 "$KFF_SHARE_DIR/scripts/"*.sh "$KFF_SHARE_DIR/scripts/"*.py

cp "$SCRIPT_DIR/config/config.jsonc" "$KFF_SHARE_DIR/config/config.jsonc"
cp "$SCRIPT_DIR/config/kalifastfetch.conf" "$KFF_SHARE_DIR/config/kalifastfetch.conf"
cp "$SCRIPT_DIR/config/themes/kali-cyber.jsonc" "$KFF_SHARE_DIR/config/themes/kali-cyber.jsonc"
cp "$SCRIPT_DIR/config/themes/kali-amoled.jsonc" "$KFF_SHARE_DIR/config/themes/kali-amoled.jsonc"
cp "$SCRIPT_DIR/config/themes/kali-compact.jsonc" "$KFF_SHARE_DIR/config/themes/kali-compact.jsonc"

cp "$SCRIPT_DIR/bin/fastfetch" "$KFF_BIN_FILE"
chmod 755 "$KFF_BIN_FILE"

if [ -e "$LEGACY_BIN_FILE" ]; then
  rm -f "$LEGACY_BIN_FILE"
  ok "Removed legacy command: $LEGACY_BIN_FILE"
fi

cp "$SCRIPT_DIR/config/config.jsonc" "$FF_CFG_FILE"
if [ ! -e "$KFF_CFG_FILE" ]; then
  cp "$SCRIPT_DIR/config/kalifastfetch.conf" "$KFF_CFG_FILE"
  ok "Created user config: $KFF_CFG_FILE"
else
  case "$PREV_VERSION" in
    2.*)
      if grep -q '^KFF_ANIMATE=false' "$KFF_CFG_FILE" 2>/dev/null; then
        sed 's/^KFF_ANIMATE=false/KFF_ANIMATE=true/' "$KFF_CFG_FILE" > "${KFF_CFG_FILE}.tmp" && mv "${KFF_CFG_FILE}.tmp" "$KFF_CFG_FILE"
        ok "Migrated V2 user config default to V3 animated TUI: $KFF_CFG_FILE"
      else
        ok "Preserved existing user config: $KFF_CFG_FILE"
      fi
      ;;
    *)
      ok "Preserved existing user config: $KFF_CFG_FILE"
      ;;
  esac
fi

# Validate installed Fastfetch configuration via private libexec binary; roll back on error
if ! "$KFF_LIBEXEC_BIN" --config "$FF_CFG_FILE" --pipe true >/dev/null 2>&1; then
  err "Fastfetch validation failed for $FF_CFG_FILE; rolling back."
  if [ -n "$ORIG_BACKUP_DIR" ] && [ -f "$ORIG_BACKUP_DIR/config.jsonc" ]; then
    cp -p "$ORIG_BACKUP_DIR/config.jsonc" "$FF_CFG_FILE"
  elif [ -f "$BACKUP_DIR/config.jsonc" ]; then
    cp -p "$BACKUP_DIR/config.jsonc" "$FF_CFG_FILE"
  else
    rm -f "$FF_CFG_FILE"
  fi
  exit 1
fi

cat > "$MANIFEST_FILE" <<EOF
VERSION=$KFF_VERSION
INSTALLED_AT=$STAMP
HAD_PREV_FF_CFG=$HAD_PREV_FF_CFG
ORIG_BACKUP_DIR=$ORIG_BACKUP_DIR
FF_CFG_FILE=$FF_CFG_FILE
KFF_CFG_FILE=$KFF_CFG_FILE
KFF_BIN_FILE=$KFF_BIN_FILE
KFF_LIBEXEC_BIN=$KFF_LIBEXEC_BIN
KFF_SHARE_DIR=$KFF_SHARE_DIR
EOF

ok "Installed single CLI command: $KFF_BIN_FILE"
ok "Installed Fastfetch config: $FF_CFG_FILE"
ok "Installed assets, themes, and V3 engine: $KFF_SHARE_DIR"

detect_shell_rc
case ":$PATH:" in
  *":$BIN_DIR:"*)
    ok "$BIN_DIR is already in PATH ($SHELL_NAME)"
    ;;
  *)
    if [ "$ADD_PATH" -eq 1 ]; then
      append_path_if_missing "$SHELL_RC"
    else
      warn "$BIN_DIR is not in your current PATH."
      printf '  For %s, add this line to %s:\n' "$SHELL_NAME" "$SHELL_RC"
      printf '    export PATH="$HOME/.local/bin:$PATH"\n'
    fi
    ;;
esac

printf '\n%bKali Fastfetch V3 (%s) installed successfully!%b\n' "$C_CYAN" "$KFF_VERSION" "$C_RST"
printf '  Default V3 TUI : fastfetch\n'
printf '  Static layout  : fastfetch --static\n'
printf '  User settings  : %s\n' "$KFF_CFG_FILE"
if [ -d "$BACKUP_DIR" ]; then
  printf '  Backup saved   : %s\n' "$BACKUP_DIR"
fi
