#!/bin/sh
# KaliFastfetch icon capability detection (Nerd Font / Unicode / ASCII).
# Pure POSIX sh — safe to source from sh, dash, bash, or zsh.

kff_is_utf8_locale() {
  _kff_loc="${LC_ALL:-${LC_CTYPE:-${LANG:-}}}"
  case "$_kff_loc" in
    *UTF-8*|*utf-8*|*UTF8*|*utf8*) return 0 ;;
    *) return 1 ;;
  esac
}

kff_has_nerd_font() {
  command -v fc-list >/dev/null 2>&1 || return 1
  fc-list : family 2>/dev/null | grep -qiE 'Nerd Font|Symbols Nerd|NFM$|NFP$| NF$'
}

kff_detect_icons() {
  _kff_ireq="${KFF_ICONS:-auto}"

  if [ "${TERM:-}" = "dumb" ]; then
    KFF_ICON_MODE="ascii"
    export KFF_ICON_MODE
    return 0
  fi

  case "$_kff_ireq" in
    nerd|unicode|ascii)
      if [ "$_kff_ireq" != "ascii" ] && ! kff_is_utf8_locale; then
        KFF_ICON_MODE="ascii"
      else
        KFF_ICON_MODE="$_kff_ireq"
      fi
      export KFF_ICON_MODE
      return 0
      ;;
  esac

  if ! kff_is_utf8_locale; then
    KFF_ICON_MODE="ascii"
  elif kff_has_nerd_font; then
    KFF_ICON_MODE="nerd"
  else
    KFF_ICON_MODE="unicode"
  fi
  export KFF_ICON_MODE
}
