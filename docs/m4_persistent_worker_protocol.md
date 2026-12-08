# Frozen Protocol: M4 Persistent Rust Worker Engineering Ablation

## 1. Purpose and Positioning

Prior M4 demand-driven results showed that `egg_demand_triage` cut typed fact queries by 94.5%–99.5% (`matrix`: 476→26; `portfolio-09`: 399→1), yet on `matrix` (224 requests, 33 native calls) inclusive median wall time remained `7321.6 ms` because ~95.6% (`~7345 ms`) was spent in 33 separate Rust subprocess invocations (~210 ms/call on macOS arm64).

This is an **engineering transport ablation**, not a new equivalence algorithm or incremental E-Graph:
- **Question:** When process-spawn overhead is removed via a persistent per-workload Rust worker that still builds a **fresh E-Graph from scratch on every request**, how do `egg_demand_worker` and `egg_dependency_worker` compare in inclusive wall time (and micro-timing breakdown) against `egg_demand_subprocess`, `ordinary_lazy_triage`, `smt_subscope`, and `smt_xor_only`?
- **Strict invariance requirement:** Every classification, proof step, proof ID, used dependency, typed query count, and final `stores.json` produced by a persistent-worker arm MUST be **100% identical** to its corresponding subprocess arm (modulo harmless internal e-node/e-class IDs if any; on same host/binary, exact proof steps and stores must match).

## 2. Architecture and Isolation Guarantees

- **Opt-in binary:** `egraph/src/bin/egg_persistent_worker.rs` (leaves `egg_regression_forms.rs` and `egg_demand_planner.rs` byte-for-byte unchanged).
- **Protocol:** Newline-delimited JSON over `stdin`/`stdout` with explicit flush per response:
  - `{"cmd": "ping"}` → readiness handshake
  - `{"cmd": "prove", "request": <exact egg_regression_forms payload>}` → certified ground rules only (`proof_status == "unsat"`)
  - `{"cmd": "plan", "request": <exact egg_demand_planner payload>}` → speculative candidate rules only (`cand-` prefix, `proof_status == "speculative"`, returns `mode == "candidate_plan"`)
  - `{"cmd": "shutdown"}` → clean exit
- **Fresh E-Graph per request:** Each `prove` or `plan` call constructs a brand-new `Runner::<Bool, ()>::default()` (20 iters, 20,000 enodes, 5 s inner limit, `TargetsMerged` hook) and drops it completely before reading the next line. Zero E-Graph state, e-classes, or rules persist across requests.
- **No warm-worker subsidy:** For every workload and every repeat, a fresh worker process is spawned **inside** the arm's measured wall-time timer (including readiness handshake) and shut down **inside** the measured wall-time timer. First-call cost is never excluded.

## 3. Factorial Arms and Workloads

All 4 frozen M4 workloads (`portfolio-09` 6 reqs, `ladder` 10 reqs, `matrix` 224 reqs, `fifo16x16_holdout` 16 reqs), 5 interleaved repeats with rotated arm order, median/IQR inclusive wall time:

1. `egg_dependency_subprocess` (full discovery + 1-process-per-group `egg_regression_forms`)
2. `egg_dependency_worker` (full discovery + persistent `egg_persistent_worker` `prove`)
3. `egg_demand_subprocess` (demand-driven + 1-process-per-group `egg_demand_planner`)
4. `egg_demand_worker` (demand-driven + persistent `egg_persistent_worker` `plan`)
5. `ordinary_lazy_triage` (demand-driven ordinary/core, 0 Rust processes)
6. `smt_subscope` (direct incremental QF_BV bidirectional SMT)
7. `smt_xor_only` (separately reported equivalence-only baseline)

## 4. Micro-Timing Breakdown and Acceptance

Record per arm and workload:
- Inclusive median/IQR wall time (5 interleaved repeats)
- Worker spawn + shutdown time, IPC + JSON roundtrip time, Rust internal `parse_ms` / `saturate_ms` / `explain_ms`, Python `sample_gen` / `candidate_gen` / `demand_cert` / `plan_parse` / `replay` / `fallback`
- Acceptance: 100% oracle agreement, 0 false equivalences, 0 infeasible-as-equivalent, 100% identical non-timing counters and final `stores.json` between `*_subprocess` and `*_worker`, and pass on unit tests proving cross-request E-Graph isolation and mode isolation.
