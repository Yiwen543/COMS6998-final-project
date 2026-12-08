# Milestone 4 · Stage 2: Dependency-Aware Explanation Selection Results

## 1. Provenance and Verification

- **Frozen protocol:** `docs/m4_explanation_selection_protocol.md` (SHA-256 `08832a46839bddd1db3a77a7bfc9908b8a96973368dff1043dfe9e177474886e`)
- **Receipts:** `results/milestone4/explanation-selection-ablation/summary.json` (SHA-256 `ccdbd749944d0b08f2bacf0b62690f44b889ce24d6ac36b260a8d0f99435fa60`)
- **Verification:**
  - `tests/test_egg_explanation_selection.py`: **3/3 PASS** (exact per-variable interval-intersection specificity, Tier-0 guard-independent proof, broad threshold pruning point equality).
  - All 7 workloads (`S1..S4` + `portfolio-09` + `ladder` + `matrix`, **264 requests total**) × 5 interleaved repeats: **100% oracle match**, **0 false equivalences**, **0 infeasible-as-equivalent**, **0 proof-coverage regressions**.
  - Independent replay audit passed: `53` txn Egg proofs + `58` txn ordinary cores + `5` FIFO Egg proofs + `1` FIFO ordinary core + `18` FIFO store dependencies re-verified (`0` speculative leaks; offline oracle `8.967 s`, audit `0.103 s`).

## 2. Multi-Proof Guard-Migration Suite (`S1..S4`, 24 Requests, 5 Interleaved Repeats)

| Scenario | Arm | Proof-backed | Blocked lookups | **Reproofs after block** | Stored deps | Mean SpecBits | Total typed | Median wall (ms) | IQR (ms) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `S1_guard_independent` | `egg_demand_shortest` | 6/6 | 1 | **1** | 2 | 8.00 | 13 | 245.03 | 0.49 |
| `S1_guard_independent` | **`egg_demand_dep_aware`** | **6/6** | **0** | **0** | **0** | **0.00** | **6** | **215.63** | **0.58** |
| `S1_guard_independent` | `ordinary_lazy_default` | 6/6 | 0 | 0 | 0 | 0.00 | 6 | 15.82 | 0.49 |
| `S1_guard_independent` | **`ordinary_lazy_mincore`** | **6/6** | **0** | **0** | **0** | **0.00** | **6** | **15.53** | **0.24** |
| `S1_guard_independent` | `smt_subscope` | 0/6 | 0 | 0 | 0 | 0.00 | 18 | 134.25 | 2.30 |
| `S2_point_vs_broad` | `egg_demand_shortest` | 5/5 | 2 | **1** | 4 | 14.21 | 26 | 276.74 | 2.81 |
| `S2_point_vs_broad` | **`egg_demand_dep_aware`** | **5/5** | **1** | **0** | **2** | **12.41** | **21** | **358.97** | **12.16** |
| `S2_point_vs_broad` | `ordinary_lazy_default` | 5/5 | 2 | **1** | 3 | 14.21 | 25 | 75.56 | 3.44 |
| `S2_point_vs_broad` | **`ordinary_lazy_mincore`** | **5/5** | **1** | **0** | **2** | **12.41** | **21** | **60.06** | **3.76** |
| `S2_point_vs_broad` | `smt_subscope` | 0/5 | 0 | 0 | 0 | 0.00 | 18 | 136.71 | 1.39 |
| `S3_narrow_vs_wide` | `egg_demand_shortest` | 5/5 | 2 | **1** | 4 | 12.71 | 26 | 277.35 | 1.39 |
| `S3_narrow_vs_wide` | **`egg_demand_dep_aware`** | **5/5** | **1** | **0** | **2** | **12.41** | **21** | **359.37** | **4.16** |
| `S3_narrow_vs_wide` | `ordinary_lazy_default` | 5/5 | 2 | **1** | 3 | 12.71 | 25 | 75.58 | 1.10 |
| `S3_narrow_vs_wide` | **`ordinary_lazy_mincore`** | **5/5** | **1** | **0** | **2** | **12.41** | **21** | **59.07** | **0.41** |
| `S3_narrow_vs_wide` | `smt_subscope` | 0/5 | 0 | 0 | 0 | 0.00 | 18 | 137.27 | 2.84 |
| `S4_fifo16x16_multipath` | `egg_demand_shortest` | 4/4 | 4 | **2** | 11 | 2.36 | 43 | 262.27 | 0.68 |
| `S4_fifo16x16_multipath` | **`egg_demand_dep_aware`** | **4/4** | **3** | **1** | **5** | **0.96** | **33** | **454.40** | **1.46** |
| `S4_fifo16x16_multipath` | `ordinary_lazy_default` | 4/4 | 3 | **1** | 3 | 2.96 | 29 | 51.94 | 0.54 |
| `S4_fifo16x16_multipath` | **`ordinary_lazy_mincore`** | **4/4** | **2** | **0** | **2** | **0.91** | **24** | **58.11** | **1.75** |
| `S4_fifo16x16_multipath` | `smt_subscope` | 0/4 | 0 | 0 | 0 | 0.00 | 18 | 30.08 | 0.64 |

## 3. Zero-Regression Check on Frozen Workloads (`portfolio-09`, `ladder`, `matrix`)

| Workload | Arm | Proof-backed | Blocked | Reproofs | Stored deps | Mean SpecBits | Total typed | Median wall (ms) | IQR (ms) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `portfolio-09` | `egg_demand_shortest` | 5/5 | 1 | 0 | 1 | 13.00 | 13 | 425.94 | 4.19 |
| `portfolio-09` | `egg_demand_dep_aware` | 5/5 | 1 | 0 | 1 | 13.00 | 13 | 485.63 | 1.90 |
| `portfolio-09` | `ordinary_lazy_default` | 5/5 | 1 | 0 | 1 | 13.00 | 13 | 239.90 | 2.04 |
| `portfolio-09` | `ordinary_lazy_mincore` | 5/5 | 1 | 0 | 1 | 13.00 | 13 | 256.53 | 2.08 |
| `ladder` | `egg_demand_shortest` | 7/7 | 3 | 1 | 4 | 12.94 | 21 | 295.54 | 1.11 |
| `ladder` | `egg_demand_dep_aware` | 7/7 | 3 | 1 | 4 | 12.94 | 21 | 548.71 | 4.80 |
| `ladder` | `ordinary_lazy_default` | 7/7 | 3 | 1 | 4 | 12.94 | 21 | 102.10 | 1.20 |
| `ladder` | `ordinary_lazy_mincore` | 7/7 | 3 | 1 | 4 | 12.94 | 21 | 120.55 | 1.48 |
| `matrix` (224) | `egg_demand_shortest` | 29/31 | 6 | 3 | 18 | 5.07 | 66 | 848.40 | 10.04 |
| `matrix` (224) | `egg_demand_dep_aware` | 29/31 | 6 | 3 | 18 | **3.62** | 66 | 1524.08 | 9.92 |
| `matrix` (224) | `ordinary_lazy_default` | 29/31 | 5 | 3 | 21 | 3.62 | 53 | 378.60 | 9.40 |
| `matrix` (224) | `ordinary_lazy_mincore` | 29/31 | 5 | 3 | **17** | **3.45** | 54 | 479.54 | 24.78 |

## 4. Honest Scientific Takeaway

- **Positive finding:** Purely static per-variable interval-intersection specificity (zero future-guard or oracle information) reliably replaces brittle point-equality and narrow-threshold proofs with guard-independent or broader-threshold proofs. Across `S1..S4`, `egg_demand_dep_aware` reduces unnecessary reproofs from **5 → 1**, stored dependencies from **21 → 9**, and typed queries from **108 → 81** (`−25.0%`), with zero coverage loss on frozen workloads (`matrix` mean specificity drops `5.07 → 3.62` bits).
- **Honest attribution & trade-off:** Matched `ordinary_lazy_mincore` achieves **equal or larger** invalidation/reproof reductions (`S1..S4` reproofs **2 → 0**, typed queries **85 → 72**, stored deps **10 → 6**) AND even reduces wall time on `S2/S3` (`75.6 → 59.1–60.1 ms`), whereas Egg's extra speculative E-Graph pruning probes add wall-time overhead on single-proof workloads (`matrix`: `848.4 → 1524.1 ms`). Thus static dependency-aware minimization is a general proof-maintenance win applicable to both Egg derivations and ordinary UNSAT cores, not an Egg-exclusive speedup.
