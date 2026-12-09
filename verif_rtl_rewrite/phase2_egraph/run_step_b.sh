#!/bin/bash
set -euo pipefail
here=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
out=$1
gate=${2:-"$out/step-a/decision.json"}
repo=$(git -C "$here" rev-parse --show-toplevel)
export CARGO_TARGET_DIR="$repo/build/verif-rewrite-cargo-target"
export PATH="/opt/homebrew/bin:$PATH"
export PYTHONPATH="/opt/homebrew/opt/z3/lib/python3.14/site-packages${PYTHONPATH:+:$PYTHONPATH}"
python=${REGIME4_PYTHON:-/opt/homebrew/bin/python3}
families=$("$python" - "$gate" <<'PY'
import json,sys
decision=json.load(open(sys.argv[1]))
assert decision["go"] and len(set(decision["admitted"]))>=3
assert set(decision["admitted"]) <= {"alias","fir","energy_elim","scale_cmp"}
print(" ".join(c for c in ("alias","fir","energy_elim","scale_cmp") if c in decision["admitted"]))
PY
)
read -r -a cases <<< "$families"
cases+=(fir6)
(cd "$here" && shasum -a 256 -c holdout.sha256)
cargo build --offline --locked --release --manifest-path "$here/engine/Cargo.toml" >"$out/cargo-build.log" 2>&1
binary="$CARGO_TARGET_DIR/release/rtl-predicate-egraph"
"$python" "$here/benchmark.py" "$out/preflight" "$binary" --preflight --cases "${cases[@]}"
"$python" "$here/benchmark.py" "$out/end-to-end" "$binary" --cases "${cases[@]}"
"$python" "$here/finish_b.py" "$gate" "$out/end-to-end" "$out/preflight" "$out/validation" "$out/results.md"
