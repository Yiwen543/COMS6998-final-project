#!/bin/bash
set -euo pipefail

here=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
if [ "$#" -ne 1 ]; then
    echo "Usage: $0 NEW_OUT_DIR" >&2
    exit 2
fi
mkdir -- "$1"
out=$(CDPATH= cd -- "$1" && pwd)
export PATH="/opt/homebrew/bin:$PATH"
export PYTHONPATH="/opt/homebrew/opt/z3/lib/python3.14/site-packages${PYTHONPATH:+:$PYTHONPATH}"
python=${REGIME4_PYTHON:-/opt/homebrew/bin/python3}
"$python" "$here/step_a.py" "$out/timing"
"$python" "$here/gate_a.py" "$out/timing" "$out/step-a"
if "$python" -c 'import json,sys; sys.exit(not json.load(open(sys.argv[1]))["go"])' "$out/step-a/decision.json"; then
    export CARGO_TARGET_DIR="$(git -C "$here" rev-parse --show-toplevel)/build/verif-rewrite-cargo-target"
    "$here/run_step_b.sh" "$out"
else
    echo "Step A NO-GO. Decision at $out/step-a/decision.json."
fi
