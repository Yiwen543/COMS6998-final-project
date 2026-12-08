#!/usr/bin/env bash
set -euo pipefail

# Single reproducible command for M4 demand-driven proof construction
# (pilot + frozen 224-request matrix + locked 16x16 FIFO holdout + independent audits).
# Usage:
#   bash scripts/run_m4_demand_driven_all.sh [OUT_ROOT] [REPEATS]
# Example:
#   PY=/opt/homebrew/bin/python3 Z3_PYTHONPATH=/opt/homebrew/opt/z3/lib/python3.14/site-packages \
#     bash scripts/run_m4_demand_driven_all.sh results/milestone4/repro-run 5

OUT_ROOT="${1:-results/milestone4/repro-$(date +%Y%m%d-%H%M%S)}"
REPEATS="${2:-5}"
PY="${PY:-/opt/homebrew/bin/python3}"
Z3_PYTHONPATH="${Z3_PYTHONPATH:-/opt/homebrew/opt/z3/lib/python3.14/site-packages}"
export PYTHONDONTWRITEBYTECODE=1
export PYTHONPATH="${Z3_PYTHONPATH}${PYTHONPATH:+:${PYTHONPATH}}"
export PATH="/opt/homebrew/bin:$HOME/.cargo/bin:$PATH"

if [ -e "$OUT_ROOT" ]; then
  echo "Refusing to overwrite existing output directory: $OUT_ROOT" >&2
  exit 1
fi
mkdir -p "$OUT_ROOT"

echo "[1/6] Building locked Rust binaries (offline release into build/m4-cargo-target)..."
CARGO_TARGET="${CARGO_TARGET_DIR:-build/m4-cargo-target}"
CARGO_TARGET_DIR="$CARGO_TARGET" cargo test --locked --offline --manifest-path egraph/Cargo.toml --bin egg_demand_planner --bin egg_regression_forms
CARGO_TARGET_DIR="$CARGO_TARGET" cargo build --locked --offline --release --manifest-path egraph/Cargo.toml --bin egg_regression_forms --bin egg_demand_planner
LEGACY_BIN="${CARGO_TARGET}/release/egg_regression_forms"
PLANNER_BIN="${CARGO_TARGET}/release/egg_demand_planner"

echo "[2/6] Running targeted unit, negative, and control tests..."
M4_PLANNER_BIN="$PLANNER_BIN" M4_LEGACY_BIN="$LEGACY_BIN" "$PY" -m unittest tests/test_egg_demand_proof.py tests/test_egg_dependency_reuse.py -v

echo "[3/6] Running small auditable pilot (portfolio-09, ladder; ${REPEATS} interleaved repeats) + independent audit..."
"$PY" scripts/run_egg_demand_proof.py \
  --legacy-binary "$LEGACY_BIN" \
  --planner-binary "$PLANNER_BIN" \
  --workloads portfolio-09,ladder \
  --repeats "$REPEATS" \
  --output "$OUT_ROOT/pilot"
"$PY" scripts/audit_egg_demand_proof.py \
  --run-dir "$OUT_ROOT/pilot" \
  --output "$OUT_ROOT/pilot/audit.json"

echo "[4/6] Running frozen 224-request matrix (${REPEATS} interleaved repeats) + independent audit..."
"$PY" scripts/run_egg_demand_proof.py \
  --legacy-binary "$LEGACY_BIN" \
  --planner-binary "$PLANNER_BIN" \
  --workloads matrix \
  --repeats "$REPEATS" \
  --output "$OUT_ROOT/matrix"
"$PY" scripts/audit_egg_demand_proof.py \
  --run-dir "$OUT_ROOT/matrix" \
  --output "$OUT_ROOT/matrix/audit.json"

echo "[5/6] Running locked 16-entry x 16-bit FIFO stall-monitor holdout (${REPEATS} interleaved repeats + audit)..."
"$PY" scripts/run_fifo16x16_holdout.py \
  --legacy-binary "$LEGACY_BIN" \
  --planner-binary "$PLANNER_BIN" \
  --repeats "$REPEATS" \
  --output "$OUT_ROOT/fifo16x16-holdout"

echo "[6/6] Generating consolidated summary..."
"$PY" scripts/summarize_m4_demand_driven.py \
  --pilot "$OUT_ROOT/pilot" \
  --matrix "$OUT_ROOT/matrix" \
  --holdout "$OUT_ROOT/fifo16x16-holdout" \
  --output "$OUT_ROOT/summary.json"

echo "Done. All outputs written under $OUT_ROOT"
