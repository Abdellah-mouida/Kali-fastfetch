#!/bin/sh
# KaliFastfetch dynamic system probe & Fastfetch execution layer.

kff_probe_system() {
  KFF_SYS_USER=$(id -un 2>/dev/null || printf '%s' "${USER:-kali}")
  KFF_SYS_HOST=$(hostname 2>/dev/null || uname -n 2>/dev/null || printf 'localhost')
  KFF_SYS_KERNEL=$(uname -r 2>/dev/null || printf 'unknown')
  KFF_SYS_ARCH=$(uname -m 2>/dev/null || printf 'unknown')

  if [ -r /etc/os-release ]; then
    # shellcheck disable=SC1091
    KFF_SYS_OS=$(awk -F= '/^PRETTY_NAME=/{gsub(/"/,"",$2); print $2; exit}' /etc/os-release 2>/dev/null || printf 'Linux')
    KFF_SYS_DISTRO_ID=$(awk -F= '/^ID=/{gsub(/"/,"",$2); print $2; exit}' /etc/os-release 2>/dev/null || printf 'linux')
  else
    KFF_SYS_OS=$(uname -s 2>/dev/null || printf 'Linux')
    KFF_SYS_DISTRO_ID="linux"
  fi

  KFF_SYS_SHELL=$(basename -- "${SHELL:-sh}" 2>/dev/null || printf 'sh')
  export KFF_SYS_USER KFF_SYS_HOST KFF_SYS_KERNEL KFF_SYS_ARCH KFF_SYS_OS KFF_SYS_DISTRO_ID KFF_SYS_SHELL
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

  if ! command -v fastfetch >/dev/null 2>&1; then
    printf '%s\n' 'Error: fastfetch is not installed.' 'On Kali Linux: sudo apt update && sudo apt install fastfetch' >&2
    return 127
  fi

  _kff_cfg_file=$(kff_resolve_theme_file "$_kff_share_dir" "$_kff_cfg_dir" "$_kff_theme" "$_kff_mode")
  if [ ! -r "$_kff_cfg_file" ]; then
    printf 'Error: configuration file not found: %s\n' "$_kff_cfg_file" >&2
    return 1
  fi

  _kff_pipe_flag="false"
  if [ "${KFF_COLOR_MODE:-none}" = "none" ] || ! kff_is_tty; then
    _kff_pipe_flag="true"
  fi

  if [ "$_kff_mode" = "info" ] || [ "$_kff_mode" = "minimal" ]; then
    exec fastfetch --config "$_kff_cfg_file" --logo none --pipe "$_kff_pipe_flag"
  fi

  if [ "$_kff_mode" = "full" ]; then
    _kff_logo_asset="$_kff_share_dir/assets/kali-dragon.txt"
  else
    _kff_logo_asset="$_kff_share_dir/assets/kali-dragon-compact.txt"
  fi

  if [ ! -r "$_kff_logo_asset" ]; then
    printf 'Warning: dragon artwork missing (%s); running info-only fallback.\n' "$_kff_logo_asset" >&2
    exec fastfetch --config "$_kff_cfg_file" --logo none --pipe "$_kff_pipe_flag"
  fi

  if [ "${KFF_COLOR_MODE:-none}" = "none" ]; then
    if [ "$_kff_mode" = "top" ]; then
      exec fastfetch --config "$_kff_cfg_file" --logo-type file --logo "$_kff_logo_asset" --logo-position top --pipe true
    else
      exec fastfetch --config "$_kff_cfg_file" --logo-type file --logo "$_kff_logo_asset" --pipe true
    fi
  fi

  _kff_colored_logo=$(kff_render_gradient_art "$_kff_logo_asset" "$_kff_logo_scheme")
  if [ "$_kff_mode" = "top" ]; then
    exec fastfetch --config "$_kff_cfg_file" --logo-type data-raw --logo "$_kff_colored_logo" --logo-position top --pipe "$_kff_pipe_flag"
  else
    exec fastfetch --config "$_kff_cfg_file" --logo-type data-raw --logo "$_kff_colored_logo" --pipe "$_kff_pipe_flag"
  fi
}
