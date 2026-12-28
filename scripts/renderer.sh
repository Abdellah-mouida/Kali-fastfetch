#!/bin/sh
# KaliFastfetch terminal capability detection, color engine, and layout renderer.
# Pure POSIX sh — safe to source from sh, dash, bash, or zsh.

kff_is_tty() {
  [ -t 1 ]
}

kff_term_size() {
  KFF_COLS="${COLUMNS:-}"
  KFF_LINES="${LINES:-}"

  if [ -z "$KFF_COLS" ] || [ -z "$KFF_LINES" ]; then
    if [ -t 1 ] && [ -r /dev/tty ] && command -v stty >/dev/null 2>&1; then
      _kff_stty=$( { stty size </dev/tty; } 2>/dev/null || true )
      if [ -n "$_kff_stty" ]; then
        KFF_LINES=${_kff_stty%% *}
        KFF_COLS=${_kff_stty##* }
      fi
    fi
  fi

  if [ -z "$KFF_COLS" ] && command -v tput >/dev/null 2>&1; then
    KFF_COLS=$(tput cols 2>/dev/null || true)
  fi
  if [ -z "$KFF_LINES" ] && command -v tput >/dev/null 2>&1; then
    KFF_LINES=$(tput lines 2>/dev/null || true)
  fi

  case "$KFF_COLS" in
    ''|*[!0-9]*) KFF_COLS=80 ;;
  esac
  case "$KFF_LINES" in
    ''|*[!0-9]*) KFF_LINES=24 ;;
  esac
  [ "$KFF_COLS" -lt 20 ] && KFF_COLS=80
  [ "$KFF_LINES" -lt 10 ] && KFF_LINES=24
  export KFF_COLS KFF_LINES
}

kff_detect_color() {
  _kff_req="${KFF_COLOR:-auto}"

  if [ -n "${NO_COLOR:-}" ] || [ "${TERM:-}" = "dumb" ] || [ "$_kff_req" = "off" ] || [ "$_kff_req" = "none" ]; then
    KFF_COLOR_MODE="none"
    export KFF_COLOR_MODE
    return 0
  fi

  case "$_kff_req" in
    truecolor|24bit)
      KFF_COLOR_MODE="truecolor"
      export KFF_COLOR_MODE
      return 0
      ;;
    256)
      KFF_COLOR_MODE="256"
      export KFF_COLOR_MODE
      return 0
      ;;
    ansi|16)
      KFF_COLOR_MODE="ansi"
      export KFF_COLOR_MODE
      return 0
      ;;
  esac

  case "${COLORTERM:-}" in
    truecolor|24bit)
      KFF_COLOR_MODE="truecolor"
      export KFF_COLOR_MODE
      return 0
      ;;
  esac

  case "${TERM:-}" in
    *-direct|*-truecolor|gnome*|xterm-kitty|alacritty*|wezterm*|foot*|tmux-256color)
      if [ "${TERM:-}" = "xterm-256color" ] || [ "${TERM:-}" = "screen-256color" ]; then
        KFF_COLOR_MODE="256"
      else
        KFF_COLOR_MODE="truecolor"
      fi
      ;;
    *256color*)
      KFF_COLOR_MODE="256"
      ;;
    '')
      KFF_COLOR_MODE="none"
      ;;
    *)
      if command -v tput >/dev/null 2>&1; then
        _kff_tc=$(tput colors 2>/dev/null || printf '8')
        case "$_kff_tc" in
          ''|*[!0-9]*) _kff_tc=8 ;;
        esac
        if [ "$_kff_tc" -ge 256 ]; then
          KFF_COLOR_MODE="256"
        elif [ "$_kff_tc" -ge 8 ]; then
          KFF_COLOR_MODE="ansi"
        else
          KFF_COLOR_MODE="none"
        fi
      else
        KFF_COLOR_MODE="ansi"
      fi
      ;;
  esac

  # GNOME Terminal sets COLORTERM=truecolor, handled above.
  # On xterm-256color without COLORTERM under VTE, check VTE_VERSION.
  if [ "$KFF_COLOR_MODE" = "256" ] && [ -n "${VTE_VERSION:-}" ]; then
    case "$VTE_VERSION" in
      *[!0-9]*) ;;
      *)
        if [ "$VTE_VERSION" -ge 3600 ]; then
          KFF_COLOR_MODE="truecolor"
        fi
        ;;
    esac
  fi

  export KFF_COLOR_MODE
}

kff_can_animate() {
  [ -t 1 ] || return 1
  [ "${TERM:-}" != "dumb" ] || return 1
  [ -z "${NO_COLOR:-}" ] || return 1
  [ "${KFF_COLOR_MODE:-auto}" != "none" ] || return 1
  return 0
}

kff_select_layout() {
  kff_term_size
  _kff_lay="${KFF_LAYOUT:-auto}"
  case "$_kff_lay" in
    full|compact|top|minimal)
      KFF_RESOLVED_LAYOUT="$_kff_lay"
      ;;
    *)
      if [ "${TERM:-}" = "dumb" ]; then
        KFF_RESOLVED_LAYOUT="minimal"
      elif [ "$KFF_COLS" -ge 146 ] && [ "$KFF_LINES" -ge 34 ]; then
        KFF_RESOLVED_LAYOUT="full"
      elif [ "$KFF_COLS" -ge 104 ] && [ "$KFF_LINES" -ge 22 ]; then
        KFF_RESOLVED_LAYOUT="compact"
      elif [ "$KFF_COLS" -ge 60 ]; then
        KFF_RESOLVED_LAYOUT="top"
      else
        KFF_RESOLVED_LAYOUT="minimal"
      fi
      ;;
  esac
  export KFF_RESOLVED_LAYOUT
}

kff_esc_reset() {
  [ "${KFF_COLOR_MODE:-none}" = "none" ] && return 0
  printf '\033[0m'
}

kff_esc_bold() {
  [ "${KFF_COLOR_MODE:-none}" = "none" ] && return 0
  printf '\033[1m'
}

kff_esc_rgb() {
  _kff_r=$1
  _kff_g=$2
  _kff_b=$3
  case "${KFF_COLOR_MODE:-none}" in
    truecolor)
      printf '\033[38;2;%s;%s;%sm' "$_kff_r" "$_kff_g" "$_kff_b"
      ;;
    256)
      # Map Kali palette accents cleanly to xterm-256 palette
      if [ "$_kff_r" -lt 40 ] && [ "$_kff_g" -gt 180 ]; then
        printf '\033[38;5;45m'
      elif [ "$_kff_r" -lt 90 ] && [ "$_kff_b" -gt 200 ]; then
        printf '\033[38;5;33m'
      elif [ "$_kff_r" -gt 140 ] && [ "$_kff_b" -gt 220 ] && [ "$_kff_g" -lt 170 ]; then
        printf '\033[38;5;141m'
      elif [ "$_kff_r" -gt 200 ] && [ "$_kff_g" -gt 200 ]; then
        printf '\033[38;5;255m'
      elif [ "$_kff_g" -gt 190 ] && [ "$_kff_r" -lt 80 ]; then
        printf '\033[38;5;48m'
      elif [ "$_kff_r" -gt 200 ] && [ "$_kff_g" -gt 150 ]; then
        printf '\033[38;5;215m'
      elif [ "$_kff_r" -gt 200 ] && [ "$_kff_g" -lt 120 ]; then
        printf '\033[38;5;204m'
      else
        printf '\033[38;5;111m'
      fi
      ;;
    ansi)
      if [ "$_kff_r" -lt 40 ] && [ "$_kff_g" -gt 180 ]; then
        printf '\033[96m'
      elif [ "$_kff_r" -lt 90 ] && [ "$_kff_b" -gt 200 ]; then
        printf '\033[94m'
      elif [ "$_kff_r" -gt 140 ] && [ "$_kff_b" -gt 220 ] && [ "$_kff_g" -lt 170 ]; then
        printf '\033[95m'
      elif [ "$_kff_g" -gt 190 ] && [ "$_kff_r" -lt 80 ]; then
        printf '\033[92m'
      elif [ "$_kff_r" -gt 200 ] && [ "$_kff_g" -gt 150 ]; then
        printf '\033[93m'
      elif [ "$_kff_r" -gt 200 ] && [ "$_kff_g" -lt 120 ]; then
        printf '\033[91m'
      else
        printf '\033[97m'
      fi
      ;;
  esac
}

# Render a text artwork file with a smooth vertical gradient for Fastfetch --data-raw or --logo
kff_render_gradient_art() {
  _kff_art_file=$1
  _kff_scheme=${2:-gradient}
  _kff_mode=${KFF_COLOR_MODE:-truecolor}

  [ -r "$_kff_art_file" ] || return 1

  if [ "$_kff_mode" = "none" ]; then
    cat "$_kff_art_file"
    return 0
  fi

  awk -v scheme="$_kff_scheme" -v mode="$_kff_mode" '
    { lines[NR] = $0; n = NR }
    END {
      if (n == 0) exit 0
      for (i = 1; i <= n; i++) {
        t = (n > 1) ? (i - 1) / (n - 1) : 0
        if (scheme == "cyan") {
          r = 0; g = 215; b = 255
        } else if (scheme == "blue") {
          r = 54; g = 123; b = 245
        } else if (scheme == "violet") {
          r = 167; g = 139; b = 250
        } else if (scheme == "mono") {
          r = 230; g = 241; b = 255
        } else {
          # Smooth 5-stop spectrum: Crimson #E11D48 -> Magenta #D946EF -> Violet #8B5CF6 -> Blue #367BF5 -> Cyan #00D7FF
          if (t <= 0.25) {
            u = t / 0.25
            r = int(225 + (217 - 225) * u)
            g = int(29 + (70 - 29) * u)
            b = int(72 + (239 - 72) * u)
          } else if (t <= 0.50) {
            u = (t - 0.25) / 0.25
            r = int(217 + (139 - 217) * u)
            g = int(70 + (92 - 70) * u)
            b = int(239 + (246 - 239) * u)
          } else if (t <= 0.75) {
            u = (t - 0.50) / 0.25
            r = int(139 + (54 - 139) * u)
            g = int(92 + (123 - 92) * u)
            b = int(246 + (245 - 246) * u)
          } else {
            u = (t - 0.75) / 0.25
            r = int(54 + (0 - 54) * u)
            g = int(123 + (215 - 123) * u)
            b = int(245 + (255 - 245) * u)
          }
        }
        if (mode == "truecolor") {
          printf "\033[1;38;2;%d;%d;%dm%s\033[0m\n", r, g, b, lines[i]
        } else if (mode == "256") {
          if (t < 0.20) c = 197
          else if (t < 0.42) c = 165
          else if (t < 0.62) c = 135
          else if (t < 0.82) c = 33
          else c = 45
          if (scheme == "cyan") c = 45
          else if (scheme == "blue") c = 33
          else if (scheme == "violet") c = 135
          else if (scheme == "mono") c = 255
          printf "\033[1;38;5;%dm%s\033[0m\n", c, lines[i]
        } else {
          if (t < 0.30) c = 91
          else if (t < 0.60) c = 95
          else if (t < 0.82) c = 94
          else c = 96
          if (scheme == "cyan") c = 96
          else if (scheme == "blue") c = 94
          else if (scheme == "violet") c = 95
          else if (scheme == "mono") c = 97
          printf "\033[1;%dm%s\033[0m\n", c, lines[i]
        }
      }
    }
  ' "$_kff_art_file"
}

kff_render_wordmark() {
  _kff_wm_file=$1
  [ -r "$_kff_wm_file" ] || return 1
  kff_render_gradient_art "$_kff_wm_file" "${KFF_LOGO_COLOR:-gradient}"
}
