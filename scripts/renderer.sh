#!/bin/sh

kf_setup_colors() {
  KFF_RESET=
  KFF_BLUE=
  KFF_CYAN=
  KFF_GREEN=
  KFF_AMBER=
  KFF_TEXT=
  if [ -t 1 ] && [ -z "${NO_COLOR:-}" ] && [ "${TERM:-}" != "dumb" ]; then
    KFF_RESET=$(printf '\033[0m')
    KFF_BLUE=$(printf '\033[38;2;54;123;245m')
    KFF_CYAN=$(printf '\033[38;2;0;215;255m')
    KFF_GREEN=$(printf '\033[38;2;50;213;131m')
    KFF_AMBER=$(printf '\033[38;2;255;181;71m')
    KFF_TEXT=$(printf '\033[38;2;230;241;255m')
  fi
}

kf_status() {
  label=$1
  message=$2
  printf '%s[%s]%s %s\n' "$KFF_GREEN" "$label" "$KFF_RESET" "$message"
}
