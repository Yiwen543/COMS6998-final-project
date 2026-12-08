#!/usr/bin/env bash
set -euo pipefail

root=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
if [[ $# -ne 1 ]]; then
  echo "Usage: $0 NEW_OUTPUT_DIRECTORY" >&2
  exit 2
fi
output=$1
mkdir "$output"
export PATH="/opt/homebrew/bin:$PATH"
export PYTHONPATH="${Z3_PYTHONPATH:-/opt/homebrew/opt/z3/lib/python3.14/site-packages}"
python=${PYTHON:-/opt/homebrew/bin/python3}
"$python" "$root/audit_equivalence.py" "$output/audit"
"$python" "$root/check_probe.py" "$output/checks"
control_status=0
"$python" "$root/run_probe.py" "$output/formal-controls" --mode controls || control_status=$?
"$python" "$root/run_probe.py" "$output/screen"
if [[ $control_status -ne 0 ]]; then
  "$python" - "$output/formal-controls/trials.jsonl" <<'PY_CHECK'
import json
import sys

with open(sys.argv[1]) as stream:
    rows = list(map(json.loads, stream))
assert len(rows) == 15
assert all(r["status"] == ("FAIL" if r["mutate"] else "PASS")
           for r in rows if r["mode"] != "induction")
assert all(r["status"] in ("PASS", "TIMEOUT") for r in rows if r["mode"] == "induction")
PY_CHECK
fi
