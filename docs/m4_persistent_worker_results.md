# Milestone 4 · Stage 1: Persistent Rust Worker Engineering Ablation Results

## 1. Setup, Provenance, and Invariance Check

- **Protocol:** `docs/m4_persistent_worker_protocol.md` (SHA-256 `3adf8955bc6c32d8e4f308c87dda5e5a711097626193ae18152599e7ec77fd07`)
- **Opt-in worker binary:** `build/m4-cargo-target/release/egg_persistent_worker` (SHA-256 `9149dd4faea4eab307bf7724b40e6b29d69654531678a45818f1dbfd54c97e32`)
- **Receipts:** `results/milestone4/persistent-worker-ablation/summary.json` (SHA-256 `40f5ba6e3c1d577290c1cc9de102ff469002c3d6816407d9371c402a3700b8da`) and `stores.json` (SHA-256 `889f17b35c80994a6693a88b5bef60933310e1a4a6a8f4b5d942e090a2783944`)
- **Strict invariance verified:**
  - `subprocess_worker_store_parity = true` across ALL 4 workloads (`portfolio-09`, `ladder`, `matrix` 224, `fifo16x16_holdout` 16) and ALL 5 interleaved repeats: every classification, proof step, proof ID, typed query count, and final `stores.json` is **100% identical** between `*_subprocess` and `*_worker`.
  - Independent replay audit passed (`38` txn Egg proofs + `10` FIFO Egg proofs + `6` FIFO ordinary cores replayed, `0` false equivalences, `0` speculative leaks).
  - Unit tests (`tests/test_egg_persistent_worker.py` 2/2 PASS + Rust unit tests 2/2 PASS) prove cross-request fresh-E-Graph isolation and strict `prove`/`plan` mode isolation.
  - Worker spawn (`~3 ms`) + readiness ping + shutdown (`~1.3 ms`) are **included** inside every workload's measured wall time (zero warm-worker subsidy).

## 2. 2×2 Factorial Wall-Time Comparison (5 Interleaved Repeats, Median / IQR ms)

| Workload | `egg_dependency_subprocess` | `egg_dependency_worker` | `egg_demand_subprocess` | **`egg_demand_worker`** | `ordinary_lazy_triage` | `smt_subscope` | `smt_xor_only` *(eq-only)* | Demand Worker Speedup vs Demand Subprocess |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `portfolio-09` (1 call) | 858.11 (70.02) | 835.95 (43.76) | 439.28 (13.92) | **428.05 (16.71)** | 238.37 (11.74) | 977.58 (41.82) | 493.63 (22.18) | 1.03× *(1 call only)* |
| `ladder` (2 calls) | 635.44 (10.12) | 415.69 (5.46) | 498.98 (4.25) | **301.55 (8.98)** | 106.42 (5.30) | 161.85 (12.66) | 82.12 (9.22) | **1.65×** (−39.6%) |
| `matrix` (33 calls) | 7896.72 (5.66) | 1332.76 (4.52) | 7381.86 (1.86) | **831.68 (14.60)** | 373.11 (7.06) | 352.74 (5.86) | 177.83 (5.56) | **8.88×** (−88.7%) |
| `fifo16x16` (8 calls) | 2863.18 (233.95) | 1311.26 (66.62) | 1837.96 (21.55) | **397.37 (2.22)** | 119.72 (2.53) | 65.72 (1.18) | 40.76 (0.43) | **4.63×** (−78.4%) |

*Separate timings:* offline fresh oracle `9.380 s`; independent replay audit `0.049 s`.

## 3. Root-Cause Micro-Timing Breakdown (Direct Measurement of the ~200 ms Overhead)

Median internal Rust and IPC micro-timings for `egg_demand_worker` (ms):

| Workload | Calls | Worker spawn | IPC + JSON | Rust parse | **Rust saturate** | Rust explain | Worker shutdown |
|---|---:|---:|---:|---:|---:|---:|---:|
| `portfolio-09` | 1 | 3.07 | 0.23 | 0.17 | **200.34** | 0.69 | 1.33 |
| `ladder` | 2 | 3.22 | 0.32 | 0.22 | **200.23** | 0.46 | 1.32 |
| `matrix` | 33 | 2.97 | 8.38 | 2.06 | **439.45** | 17.35 | 1.34 |
| `fifo16x16` | 8 | 2.98 | 2.91 | 0.77 | **320.12** | 2.06 | 1.34 |

**Key diagnostic finding:** OS process spawn is only **~3.0 ms** and JSON/IPC is only **~0.25 ms/call**. The recurring ~200 ms/process cost observed in M3 Mac results is **not** OS fork/exec or JSON IPC: it occurs inside `rust_saturate_s` on the **first `egg::Runner::run` per OS process** (consistent with `quanta` one-time TSC clock calibration in `egg 0.11.0`, ~200 ms once per process). Notice that 1 call (`portfolio-09`) and 2 calls (`ladder`) both spend `~200.3 ms` total in `rust_saturate_s` (call #2 takes `< 0.2 ms`), and 33 calls on `matrix` spend `439.5 ms` (`~200 ms` one-time init + `~239 ms` real saturation across 33 calls ≈ `7.2 ms/call`).

By amortizing that one-time per-process initialization across all groups in a workload (while still rebuilding a fresh E-Graph on every call), `egg_demand_worker` achieves an **8.88× speedup on `matrix` (`7381.9 → 831.7 ms`)** and a **4.63× speedup on `fifo16x16_holdout` (`1838.0 → 397.4 ms`)** with zero proof changes. Even after removing repeated process init, `ordinary_lazy_triage` (`373.1 ms` on `matrix`, `119.7 ms` on `fifo16x16`) remains ~2.2×–3.3× faster (or ~1.7× faster if excluding the single remaining 200 ms worker init), because propositional Z3 avoids both the one-time 200 ms `egg` timer init and E-Graph saturation.
