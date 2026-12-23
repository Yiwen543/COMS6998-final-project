# Scripts Inventory, Reproduction Commands & `B5_code.zip` Guide

> **Branch Requirement:** All commands below run from branch **`p4`** (`git fetch origin && git checkout p4`). All Phase 1, 1.5, 2, and M4 Stages 0–2 commands require **zero API keys and zero network access**.

---

## 1. Pinned Local Environment Setup

```bash
# Verified macOS arm64 (Apple Silicon) toolchain:
# - Homebrew Python 3.15.2 + Z3 5.1.0 Python bindings
# - Rust 1.99.0 / Cargo 1.99.0 (offline cache with locked egg 0.11.0)
# - Yosys 0.70+post, yosys-smtbmc, Verilator 5.050, Icarus Verilog 12.0

export PATH="/opt/homebrew/bin:$PATH"
export PY="/opt/homebrew/bin/python3"
export PYTHONPATH="/opt/homebrew/opt/z3/lib/python3.14/site-packages"
export CARGO_TARGET_DIR="$PWD/build/verif-rewrite-cargo-target"
```

---

## 2. Complete Script & Module Inventory (on Branch `p4`)

### A. Phase 2 — Automated Proof-Carrying Word-Level RTL Rewriter (`verif_rtl_rewrite/phase2_egraph/`)
| File | Role in Pipeline |
| :--- | :--- |
| `engine/src/main.rs` | Persistent JSON-lines Rust `egg 0.11.0` worker: instantiates 7 width/sign-guarded word-level rewrite templates, runs fresh E-graph saturation (`12` iters / `20,000` nodes / `2 s`), extracts minimum verification-cost shared DAG ($c(\texttt{mul}_w)=16+w^2$), and outputs flat congruence explanations. |
| `rtl_ir.py` | Yosys RTLIL JSON frontend & synthesizable Verilog emitter: locks module port ABI, `$dff` registers, `posedge clk`, and sync reset; encodes combinational cones into typed $\mathbb{BV}_w$ S-expressions; emits cycle-locked `D_verif.sv` with explicit shared `wire` declarations. |
| `rewriter.py` | Trusted proof-carrying coordinator: validates untrusted `egg` congruence edges, constructs unsimplified `QF_BV` SMT-LIB obligations (forbidding literal `(assert false)`), invokes Z3 CLI, emits `D_verif.sv` + `proof.json`, and calls `replay_checker.py`. |
| `order_proof.py` | Local $W$-step bit-prefix multiplication monotonicity and nonnegative square-order VC generator with algebraically checked inverse abstraction. |
| `replay_checker.py` | Standalone out-of-process auditor: re-elaborates `D_raw.sv` and `D_verif.sv` from scratch via Yosys, checks SHA-256 parity of reconstructed `local.smt2`, and replays all local + endpoint VCs via Z3 CLI. |
| `negatives.py` | Automated 10-case directed negative-control suite (width truncation, signed/unsigned mixing, even modular stride, zero/wrapped scale, signed square, uncertified edge, clock/register/reset tampering). |
| `benchmark.py` / `finish_b.py` | Serial rotated dual-encoding (`cfg_default` + `cfg_stbv_noincr`) benchmark runner across 16/24/32 bits (3× repeats at W32), Verilator lint, 264-cycle Icarus simulation, cover/mutation controls, and exact-cut `SOM-only` completeness probes. |
| `datapaths.sv` / `properties.sv` | Synthesizable RTL and implementation-independent formal monitors for `energy_elim` and `scale_cmp` (reusing `fir` and `alias` from `verif_rtl_rewrite/rtl/datapaths.sv` and `phase1_5/properties.sv`). |
| `holdout.sv` / `holdout_properties.sv` | Hash-frozen (`holdout.sha256`) unseen 6-tap signed symmetric FIR (`fir6_datapath`) and antisymmetric zero-cancellation formal spec. |
| `run_phase2.sh` / `run_step_b.sh` | Single-command end-to-end reproduction entrypoints. |

### B. Phase 1 & Phase 1.5 — Feasibility Probes & De-Biased Gates (`verif_rtl_rewrite/`)
| File | Role in Pipeline |
| :--- | :--- |
| `run_phase1.sh` / `run_probe.py` | Phase 1 75-trial screen across 5 families (`fir`, `mcm`, `poly`, `satmac`, `alias`) × 3 widths × 5 arms. |
| `audit_equivalence.py` / `check_probe.py` | Phase 1 RTLIL state-cut equivalence auditor, Verilator lint, Icarus cycle replay, and 7 negative controls. |
| `diagnostics/solver_replay.py` / `layout_probe.py` | Post-Phase-1 root-cause probes exposing the `write_smt2 -stbv --noincr` recovery on `satmac` (`TO → 0.556 s`) and pipeline reference alignment on `poly`. |
| `phase1_5/run.py` / `proof_chain.py` / `replay_audit.py` | Phase 1.5 de-biased independent-property screen, dual-encoding baseline portfolio, unsimplified Z3 CLI proof-chain generator (`249` steps), and `clean_gate.py` / `decision.py`. |

### C. M4 Stages 0–3 — Proof-Carrying Soundness Engine (`scripts/`, `egraph/src/bin/`, `tests/`)
| File | Role in Pipeline |
| :--- | :--- |
| `egraph/src/bin/egg_demand_planner.rs` | Isolated speculative `egg` planner (`cand-` prefix enforcement; rejects pre-certified flags). |
| `egraph/src/bin/egg_persistent_worker.rs` | Persistent stdio JSON-lines Rust `egg` worker with per-request fresh E-graph isolation and internal micro-timers. |
| `scripts/egg_demand_proof.py` | Demand-driven obligation certifier (`egg_demand_triage` and `ordinary_lazy_triage`) + CEGAR SAT-premise pruning. |
| `scripts/run_m4_demand_driven_all.sh` | Single-command runner for M4 Stage 0 (`portfolio-09`, `ladder`, 224-request `matrix`, `fifo16x16_holdout`) + standalone `audit_egg_demand_proof.py`. |
| `scripts/run_m4_worker_ablation.py` | M4 Stage 1 2×2 subprocess vs persistent worker factorial benchmark (`8.88×` matrix speedup). |
| `scripts/egg_explanation_selection.py` / `run_m4_explanation_selection.py` | M4 Stage 2 exact per-variable unsigned interval-intersection specificity selector (`S1..S4` + frozen workloads). |
| `scripts/egg_m4_concise_feedback.py` / `run_m4_concise_live.py` / `audit_m4_concise_live.py` | M4 Stage 3 concise 2-step localized feedback generator, `$5.00`-capped `gpt-6.1-sol` runner, and offline zero-API auditor. |

### D. Poster & Publication Figures (`poster/`)
| File | Role in Pipeline |
| :--- | :--- |
| `poster/make_poster_figures.py` | Generates IEEE Times Roman vector figures `poster/figures/fig1_architecture.pdf` and `poster/figures/fig2_results.pdf` (ready for `\includegraphics` in `B5_report.pdf`!). |
| `poster/build_poster.sh` | Rebuilds figures, `poster.html`, `COMS6998_B5_Poster.pdf` (36"×48" Portrait), and preview PNG. |

---

## 3. Exact Commands for the Artifact Appendix (Smoke Test & Central Results)

### 3.1 Fast Smoke Test (< 45 seconds, Zero API Keys)
Builds the Rust `egg` workers offline, runs Rust + Python unit tests (including negative controls), and executes one standalone end-to-end 32-bit `alias` rewrite + out-of-process Z3 CLI replay:

```bash
export PATH="/opt/homebrew/bin:$PATH"
export PYTHONPATH="/opt/homebrew/opt/z3/lib/python3.14/site-packages"

# 1. Build M4 and Phase 2 persistent Rust egg workers
CARGO_TARGET_DIR="$PWD/build/m4-cargo-target" \
  cargo build --release --locked --offline \
  --manifest-path egraph/Cargo.toml \
  --bin egg_regression_forms --bin egg_demand_planner --bin egg_persistent_worker

CARGO_TARGET_DIR="$PWD/build/verif-rewrite-cargo-target" \
  cargo build --release --locked --offline \
  --manifest-path verif_rtl_rewrite/phase2_egraph/engine/Cargo.toml

# 2. Run M4 unit & isolation tests (19/19 Python tests)
/opt/homebrew/bin/python3 -m unittest \
  tests/test_egg_dependency_reuse.py \
  tests/test_egg_demand_proof.py \
  tests/test_egg_persistent_worker.py \
  tests/test_egg_explanation_selection.py \
  tests/test_m4_concise_live.py

# 3. Run 10/10 Phase 2 directed negative controls + standalone replay check
/opt/homebrew/bin/python3 verif_rtl_rewrite/phase2_egraph/negatives.py \
  verif_rtl_rewrite/phase2_egraph/results/preflight-v2 \
  /tmp/b5-smoke-negatives

/opt/homebrew/bin/python3 verif_rtl_rewrite/phase2_egraph/replay_checker.py \
  verif_rtl_rewrite/phase2_egraph/holdout.sv \
  verif_rtl_rewrite/phase2_egraph/results/preflight-v2/fir6-32/rewrite \
  /tmp/b5-smoke-fir6-replay
```
**Expected Smoke Output:** All `19` unit tests print `OK`; `negatives.py` rejects all `10/10` faulty rewrites/ABIs; `replay_checker.py` exits `0` and writes `/tmp/b5-smoke-fir6-replay/receipt.json` with `"status": "PASS"`.

### 3.2 Central Result 1 — Phase 2 End-to-End Automated RTL Rewriting (`Table III` & `Fig. 2a/b`, ~55 min)
```bash
bash verif_rtl_rewrite/phase2_egraph/run_phase2.sh /tmp/b5-phase2-repro
```
Reproduces Step A qualification, builds the Rust worker, automatically rewrites all 5 families (`alias`, `fir`, held-out `fir6`, `scale_cmp`, `energy_elim`) across 16/24/32 bits, replays all `4,974` Z3 CLI obligations, runs lint/Icarus/cover/mutation/negative checks, and executes 3× rotated W32 dual-portfolio BMC-8 + $k$-induction comparisons. Archived reference receipts: `verif_rtl_rewrite/phase2_egraph/benchmark_receipts.csv` and `verif_rtl_rewrite/phase2_egraph/results.md`.

### 3.3 Central Result 2 — M4 Demand-Driven & Persistent Worker Ablations (`Fig. 2c`, ~2.5 min)
```bash
PY=/opt/homebrew/bin/python3 \
Z3_PYTHONPATH=/opt/homebrew/opt/z3/lib/python3.14/site-packages \
bash scripts/run_m4_demand_driven_all.sh /tmp/b5-m4-demand-repro 5

PYTHONPATH=/opt/homebrew/opt/z3/lib/python3.14/site-packages \
/opt/homebrew/bin/python3 scripts/run_m4_worker_ablation.py \
  --legacy-binary build/m4-cargo-target/release/egg_regression_forms \
  --planner-binary build/m4-cargo-target/release/egg_demand_planner \
  --worker-binary build/m4-cargo-target/release/egg_persistent_worker \
  --output /tmp/b5-m4-worker-repro --repeats 5
```

### 3.4 Regenerating Paper / Poster Vector Figures (< 5 seconds)
```bash
MPLCONFIGDIR=/tmp/mplconfig .venv/bin/python poster/make_poster_figures.py
```
Outputs `poster/figures/fig1_architecture.pdf` and `poster/figures/fig2_results.pdf`.

---

## 4. Packaging Checklist for `B5_code.zip` and `B5_website.zip`

1. **`B5_code.zip`:** Export from branch `p4` excluding `.venv/`, `build/`, `.git/`, `egraph/target/`, and any `private` directories (`git archive --format=zip --prefix=B5_code/ p4 -o B5_code.zip`, adding a top-level `README.md` copied from Sections 1 & 3 above). Verify zero API keys (`rg -i "sk-" B5_code/` returns empty).
2. **`B5_website.zip`:** Create a clean static folder with `index.html` at the top level containing the paper abstract, `fig1_architecture.svg`, `fig2_results.svg`, the Four-Regime & W32 Unbounded Proof interactive/static tables, links to `B5_report.pdf` and `B5_poster.pdf`, and BibTeX citation.
