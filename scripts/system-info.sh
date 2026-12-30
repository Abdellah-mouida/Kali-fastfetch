#!/bin/sh
# KaliFastfetch dynamic system probe & Fastfetch execution layer.

kff_resolve_real_fastfetch() {
  _kff_share_dir=${1:-${KFF_SHARE_DIR:-}}
  _kff_self_path=${2:-${KFF_SELF_PATH:-}}
  _kff_self_real=""
  if [ -n "$_kff_self_path" ] && command -v readlink >/dev/null 2>&1; then
    _kff_self_real=$(readlink -f "$_kff_self_path" 2>/dev/null || printf '%s' "$_kff_self_path")
  else
    _kff_self_real=$_kff_self_path
  fi

  _kff_is_real_bin() {
    _cand=$1
    [ -n "$_cand" ] && [ -x "$_cand" ] && [ ! -d "$_cand" ] || return 1
    if command -v readlink >/dev/null 2>&1; then
      _cand_real=$(readlink -f "$_cand" 2>/dev/null || printf '%s' "$_cand")
    else
      _cand_real=$_cand
    fi
    if [ -n "$_kff_self_real" ] && [ "$_cand_real" = "$_kff_self_real" ]; then
      return 1
    fi
    if head -c 256 "$_cand" 2>/dev/null | grep -q "Kali Fastfetch V3\|KaliFastfetch"; then
      return 1
    fi
    return 0
  }

  if [ -n "$_kff_share_dir" ] && _kff_is_real_bin "$_kff_share_dir/libexec/fastfetch"; then
    KFF_REAL_FASTFETCH="$_kff_share_dir/libexec/fastfetch"
    export KFF_REAL_FASTFETCH
    printf '%s\n' "$KFF_REAL_FASTFETCH"
    return 0
  fi

  _kff_old_ifs=$IFS
  IFS=':'
  for _kff_dir in ${PATH:-}; do
    [ -n "$_kff_dir" ] || continue
    if _kff_is_real_bin "$_kff_dir/fastfetch"; then
      IFS=$_kff_old_ifs
      KFF_REAL_FASTFETCH="$_kff_dir/fastfetch"
      export KFF_REAL_FASTFETCH
      printf '%s\n' "$KFF_REAL_FASTFETCH"
      return 0
    fi
  done
  IFS=$_kff_old_ifs

  for _kff_sys_cand in /usr/bin/fastfetch /bin/fastfetch /usr/local/bin/fastfetch; do
    if _kff_is_real_bin "$_kff_sys_cand"; then
      KFF_REAL_FASTFETCH="$_kff_sys_cand"
      export KFF_REAL_FASTFETCH
      printf '%s\n' "$KFF_REAL_FASTFETCH"
      return 0
    fi
  done

  return 1
}

kff_probe_system() {
  KFF_SYS_USER=$(id -un 2>/dev/null || printf '%s' "${USER:-kali}")
  KFF_SYS_HOST=$(hostname 2>/dev/null || uname -n 2>/dev/null || printf 'localhost')
  KFF_SYS_KERNEL=$(uname -r 2>/dev/null || printf 'unknown')
  KFF_SYS_ARCH=$(uname -m 2>/dev/null || printf 'unknown')

  _kff_os_rel=${KFF_OS_RELEASE:-/etc/os-release}
  if [ -r "$_kff_os_rel" ]; then
    KFF_SYS_OS=$(awk -F= '/^PRETTY_NAME=/{gsub(/"/,"",$2); print $2; exit}' "$_kff_os_rel" 2>/dev/null || printf 'Linux')
    KFF_SYS_DISTRO_ID=$(awk -F= '/^ID=/{gsub(/"/,"",$2); print tolower($2); exit}' "$_kff_os_rel" 2>/dev/null || printf 'linux')
    KFF_SYS_DISTRO_LIKE=$(awk -F= '/^ID_LIKE=/{gsub(/"/,"",$2); print tolower($2); exit}' "$_kff_os_rel" 2>/dev/null || printf '')
  else
    KFF_SYS_OS=$(uname -s 2>/dev/null || printf 'Linux')
    KFF_SYS_DISTRO_ID="linux"
    KFF_SYS_DISTRO_LIKE=""
  fi

  KFF_SYS_SHELL=$(basename -- "${SHELL:-sh}" 2>/dev/null || printf 'sh')
  export KFF_SYS_USER KFF_SYS_HOST KFF_SYS_KERNEL KFF_SYS_ARCH KFF_SYS_OS KFF_SYS_DISTRO_ID KFF_SYS_DISTRO_LIKE KFF_SYS_SHELL
}

kff_is_kali_linux() {
  _kff_os_rel=${KFF_OS_RELEASE:-/etc/os-release}
  [ -r "$_kff_os_rel" ] || return 1
  _id=$(awk -F= '/^ID=/{gsub(/"/,"",$2); print tolower($2); exit}' "$_kff_os_rel" 2>/dev/null || true)
  _name=$(awk -F= '/^NAME=/{gsub(/"/,"",$2); print tolower($2); exit}' "$_kff_os_rel" 2>/dev/null || true)
  _pretty=$(awk -F= '/^PRETTY_NAME=/{gsub(/"/,"",$2); print tolower($2); exit}' "$_kff_os_rel" 2>/dev/null || true)
  case "$_id" in
    kali|kali-linux) return 0 ;;
  esac
  case "$_name $_pretty" in
    *"kali gnu/linux"*|*"kali linux"*) return 0 ;;
  esac
  return 1
}

kff_resolve_theme_file() {
  _kff_share_dir=$1
  _kff_cfg_dir=$2
  _kff_theme=${3:-cyber}
  _kff_layout=${4:-full}

  if [ "$_kff_layout" = "compact" ] || [ "$_kff_layout" = "top" ]; then
    if [ "$_kff_theme" = "cyber" ] || [ "$_kff_theme" = "compact" ]; then
      if [ -r "$_kff_share_dir/config/themes/kali-compact.jsonc" ]; then
        printf '%s\n' "$_kff_share_dir/config/themes/kali-compact.jsonc"
        return 0
      elif [ -r "$_kff_share_dir/themes/kali-compact.jsonc" ]; then
        printf '%s\n' "$_kff_share_dir/themes/kali-compact.jsonc"
        return 0
      fi
    fi
  fi

  case "$_kff_theme" in
    amoled|kali-amoled)
      _kff_cand="$_kff_share_dir/config/themes/kali-amoled.jsonc"
      ;;
    compact|kali-compact)
      _kff_cand="$_kff_share_dir/config/themes/kali-compact.jsonc"
      ;;
    cyber|kali-cyber|'')
      _kff_cand="$_kff_share_dir/config/themes/kali-cyber.jsonc"
      ;;
    *)
      if [ -r "$_kff_theme" ]; then
        printf '%s\n' "$_kff_theme"
        return 0
      fi
      _kff_cand="$_kff_share_dir/config/themes/kali-${_kff_theme}.jsonc"
      ;;
  esac

  if [ -r "$_kff_cand" ]; then
    printf '%s\n' "$_kff_cand"
  elif [ -r "$_kff_share_dir/themes/$(basename -- "$_kff_cand")" ]; then
    printf '%s\n' "$_kff_share_dir/themes/$(basename -- "$_kff_cand")"
  elif [ -r "$_kff_cfg_dir/config.jsonc" ]; then
    printf '%s\n' "$_kff_cfg_dir/config.jsonc"
  else
    printf '%s\n' "$_kff_share_dir/config/config.jsonc"
  fi
}

kff_run_fastfetch() {
  _kff_share_dir=$1
  _kff_cfg_dir=$2
  _kff_mode=${3:-full}          # full | compact | top | minimal | info
  _kff_theme=${4:-cyber}
  _kff_logo_scheme=${5:-gradient}
  _kff_icon_mode=${6:-${KFF_ICON_MODE:-nerd}}
  _kff_show_ip=${7:-${KFF_SHOW_IP:-false}}
  _kff_raw=${8:-${KFF_RAW_FASTFETCH:-false}}

  _kff_real_ff=$(kff_resolve_real_fastfetch "$_kff_share_dir" "${KFF_SELF_PATH:-}" 2>/dev/null || true)
  if [ -z "$_kff_real_ff" ]; then
    printf '%s\n' 'Error: fastfetch telemetry binary is not installed.' 'On Kali Linux: sudo apt update && sudo apt install fastfetch' >&2
    return 127
  fi

  _kff_logo_asset=""
  if [ "$_kff_mode" != "info" ] && [ "$_kff_mode" != "minimal" ]; then
    if [ "$_kff_mode" = "full" ]; then
      _kff_logo_asset="$_kff_share_dir/assets/kali-dragon.txt"
    else
      _kff_logo_asset="$_kff_share_dir/assets/kali-dragon-compact.txt"
    fi
    if [ ! -r "$_kff_logo_asset" ]; then
      printf 'Warning: dragon artwork missing (%s); running info-only fallback.\n' "$_kff_logo_asset" >&2
      _kff_logo_asset=""
    fi
  fi

  # Primary Hacker Mode Dashboard path (Fastfetch JSON telemetry -> modular renderer)
  if [ "$_kff_raw" != "true" ] && command -v python3 >/dev/null 2>&1 && [ -r "$_kff_share_dir/scripts/dashboard.py" ]; then
    _kff_modules="title:os:host:kernel:uptime:packages:shell:display:de:wm:theme:icons:font:terminal:terminalfont:cpu:cpuusage:gpu:memory:swap:disk:battery:localip"
    _kff_ff_json=$("$_kff_real_ff" -s "$_kff_modules" --format json 2>/dev/null || true)
    if [ -n "$_kff_ff_json" ]; then
      printf '%s\n' "$_kff_ff_json" | python3 "$_kff_share_dir/scripts/dashboard.py" \
        "$_kff_mode" \
        "$_kff_theme" \
        "${KFF_COLOR_MODE:-truecolor}" \
        "$_kff_icon_mode" \
        "$_kff_logo_scheme" \
        "${KFF_COLS:-80}" \
        "$_kff_show_ip" \
        "$_kff_logo_asset"
      return $?
    fi
  fi

  # Fallback to direct Fastfetch config rendering if python3 is unavailable or --raw-fastfetch
  _kff_cfg_file=$(kff_resolve_theme_file "$_kff_share_dir" "$_kff_cfg_dir" "$_kff_theme" "$_kff_mode")
  if [ ! -r "$_kff_cfg_file" ]; then
    printf 'Error: configuration file not found: %s\n' "$_kff_cfg_file" >&2
    return 1
  fi

  _kff_pipe_flag="false"
  if [ "${KFF_COLOR_MODE:-none}" = "none" ] || ! kff_is_tty; then
    _kff_pipe_flag="true"
  fi

  if [ -z "$_kff_logo_asset" ]; then
    exec "$_kff_real_ff" --config "$_kff_cfg_file" --logo none --pipe "$_kff_pipe_flag"
  fi

  if [ "${KFF_COLOR_MODE:-none}" = "none" ]; then
    if [ "$_kff_mode" = "top" ]; then
      exec "$_kff_real_ff" --config "$_kff_cfg_file" --logo-type file --logo "$_kff_logo_asset" --logo-position top --pipe true
    else
      exec "$_kff_real_ff" --config "$_kff_cfg_file" --logo-type file --logo "$_kff_logo_asset" --pipe true
    fi
  fi

  _kff_colored_logo=$(kff_render_gradient_art "$_kff_logo_asset" "$_kff_logo_scheme")
  if [ "$_kff_mode" = "top" ]; then
    exec "$_kff_real_ff" --config "$_kff_cfg_file" --logo-type data-raw --logo "$_kff_colored_logo" --logo-position top --pipe "$_kff_pipe_flag"
  else
    exec "$_kff_real_ff" --config "$_kff_cfg_file" --logo-type data-raw --logo "$_kff_colored_logo" --pipe "$_kff_pipe_flag"
  fi
}
