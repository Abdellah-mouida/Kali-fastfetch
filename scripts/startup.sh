#!/bin/sh
# KaliFastfetch startup orchestrator.

kff_startup_run() {
  _kff_share_dir=$1
  _kff_cfg_dir=$2
  _kff_action=$3
  _kff_layout_opt=$4
  _kff_theme=$5
  _kff_speed=$6
  _kff_logo_scheme=$7
  _kff_show_boot=$8
  _kff_show_scan=$9

  kff_detect_color
  kff_detect_icons
  kff_probe_system

  KFF_LAYOUT="$_kff_layout_opt"
  kff_select_layout

  case "$_kff_action" in
    logo)
      if [ "$KFF_COLS" -ge 94 ]; then
        _kff_asset="$_kff_share_dir/assets/kali-dragon.txt"
      else
        _kff_asset="$_kff_share_dir/assets/kali-dragon-compact.txt"
      fi
      if [ ! -r "$_kff_asset" ]; then
        printf 'Error: logo asset not found: %s\n' "$_kff_asset" >&2
        return 1
      fi
      printf '\n'
      kff_render_gradient_art "$_kff_asset" "$_kff_logo_scheme"
      if [ -r "$_kff_share_dir/assets/kali-wordmark.txt" ]; then
        printf '\n'
        kff_render_wordmark "$_kff_share_dir/assets/kali-wordmark.txt"
      fi
      printf '\n'
      return 0
      ;;
    info)
      kff_run_fastfetch "$_kff_share_dir" "$_kff_cfg_dir" "info" "$_kff_theme" "$_kff_logo_scheme" "$KFF_ICON_MODE" "${KFF_SHOW_IP:-false}" "${KFF_RAW_FASTFETCH:-false}"
      return $?
      ;;
    tui|tui_normal|tui_animated|animate)
      _kff_init_view="normal"
      if [ "$_kff_action" = "tui_animated" ] || [ "$_kff_action" = "animate" ]; then
        _kff_init_view="animated"
      fi
      if kff_can_animate && command -v python3 >/dev/null 2>&1 && [ -r "$_kff_share_dir/scripts/tui.py" ]; then
        _kff_real_ff=$(kff_resolve_real_fastfetch "$_kff_share_dir" "${KFF_SELF_PATH:-}" 2>/dev/null || true)
        if [ -z "$_kff_real_ff" ]; then
          printf 'Error: fastfetch telemetry binary not found.\n' >&2
          return 127
        fi
        python3 "$_kff_share_dir/scripts/tui.py" \
          "$_kff_share_dir" \
          "$_kff_real_ff" \
          "$KFF_RESOLVED_LAYOUT" \
          "$_kff_theme" \
          "${KFF_COLOR_MODE:-truecolor}" \
          "$KFF_ICON_MODE" \
          "$_kff_logo_scheme" \
          "$_kff_speed" \
          "${KFF_SHOW_IP:-false}" \
          "$_kff_show_boot" \
          "$_kff_show_scan" \
          "$_kff_init_view"
        return $?
      fi
      if kff_can_animate; then
        kff_run_animation "$_kff_share_dir" "$_kff_speed" "$_kff_show_boot" "$_kff_show_scan" "$_kff_logo_scheme"
      fi
      kff_run_fastfetch "$_kff_share_dir" "$_kff_cfg_dir" "$KFF_RESOLVED_LAYOUT" "$_kff_theme" "$_kff_logo_scheme" "$KFF_ICON_MODE" "${KFF_SHOW_IP:-false}" "${KFF_RAW_FASTFETCH:-false}"
      return $?
      ;;
    static|*)
      kff_run_fastfetch "$_kff_share_dir" "$_kff_cfg_dir" "$KFF_RESOLVED_LAYOUT" "$_kff_theme" "$_kff_logo_scheme" "$KFF_ICON_MODE" "${KFF_SHOW_IP:-false}" "${KFF_RAW_FASTFETCH:-false}"
      return $?
      ;;
  esac
}
