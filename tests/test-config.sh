#!/bin/sh
set -eu
ROOT=$(CDPATH= cd -P "$(dirname "$0")/.." && pwd)
python3 - "$ROOT" <<'PY'
import json
import pathlib
import sys
root = pathlib.Path(sys.argv[1])
for path in sorted((root / "config").rglob("*.jsonc")):
    with path.open(encoding="utf-8") as stream:
        json.load(stream)
    print(f"PASS: {path.relative_to(root)}")
PY
