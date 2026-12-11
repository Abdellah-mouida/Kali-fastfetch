#!/bin/sh
set -eu
ROOT=$(CDPATH= cd -P "$(dirname "$0")/.." && pwd)
find "$ROOT" -type f \( -name '*.sh' -o -path "$ROOT/bin/kalifastfetch" \) -print | while IFS= read -r file; do
  sh -n "$file"
done
printf '%s\n' 'PASS: POSIX shell syntax'
