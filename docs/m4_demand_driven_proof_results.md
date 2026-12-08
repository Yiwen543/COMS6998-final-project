# Milestone 4 · Demand-Driven Proof Construction Results

## 1. Provenance, Environment, and Execution Scope

- **Frozen baseline:** `milestone3/proof-carrying-rtl-verification@58bb821b4e8bf2dec5b516ceff60b07d3bde52f7` (unchanged)
- **Working branch:** `milestone4/demand-driven-proof`
- **Tool versions (same host for all arms):**
  - Python `3.15.2` (`/opt/homebrew/bin/python3`)
  - Z3 `5.1.0` (`/opt/homebrew/opt/z3/lib/python3.14/site-packages`, `QF_BV`, `TIMEOUT_MS=5000`)
  - Rust `rustc 1.99.0 (b940084d7 2026-09-28)`, Cargo `1.99.0`, locked `egg 0.11.0` (`egraph/Cargo.lock` SHA-256 `858202a0990e705f3e15675a23afc46a2a2e3f7b18e6965505aee957defeade7`)
  - Platform: `macOS-26.6.2-arm64`
- **Frozen inputs & protocols (SHA-256):**
  - `results/milestone3/frame-txn-live/transcript.tar.gz`: `941424472809d066f70db393e892af7d8202a1145f8ce4e4ad5b75d5dc5f9351`
  - `results/milestone3/frame-txn-regression-live/transcript.tar.gz`: `eee3de22f27f64c0d0511adf2b12d92eb1504ba3d7f7a9ffdf068134796972ef`
  - `docs/m4_demand_driven_proof_protocol.md`: `eee16f1b830dae7ec6a4e6acd0289176a7a80efb49aa2a936f89dd07eaeaa4f2`
  - `docs/m4_fifo16x16_holdout_protocol.md`: `a85779778f930919a296c40f8c52978d83ff43f7f06a62e10cce3734c59d419a`
  - `egraph/target/release/egg_regression_forms` (unmodified source): `fb0c45b3744c06e1310b5d9862000bd3b4c78ab510d7928d6aa3e67336a97eb5`
  - `egraph/target/release/egg_demand_planner` (opt-in planner): `3fd8c354e77902e8875b2b55606d95748eda4ca5f8c1d37bff591e9212a6fbdf`
  - `results/milestone4/demand-driven-proof-pilot/audit.json`: `cd513cf300a6b458a8e3c984537d493d2332c44ac275e0ec4f58e8702615d019`
  - `results/milestone4/demand-driven-proof-matrix/audit.json`: `3b056f0f08a7efbb8d273519992ccfc02e8ca681b68f549a8cfedc7cedc12542`
  - `results/milestone4/demand-driven-proof-fifo16x16-holdout/audit.json`: `f9756cd98321d3722befd23e2803e108ff1561167916ca4d5bd379bb1c50ccf7`
  - `results/milestone4/demand-driven-summary.json`: `992970bdd53bf46934bb4497495b2558f0351786f611264892d0f5466abca624`
- **Actual execution scope:**
  1. Small auditable pilot (`portfolio-09` 6 requests + `ladder` 10 requests), 5 interleaved repeats + full independent post-run audit.
  2. Passed all semantic, proof-coverage, and repeatable cold-start gates → expanded under locked rules to frozen 224-request `matrix` (66 groups, 5 interleaved repeats + audit) and P3-reserved 16-entry × 16-bit FIFO stall-monitor holdout (`fifo16x16_holdout`, 16 requests, 15 groups, 5 interleaved repeats + audit).
  3. Zero paid API calls, zero changes to original RTL, independent oracle, existing entrypoints, or frozen certificates. Persistent Rust worker, explanation ranking, and live LLM loops are intentionally deferred to separate experiments.

## 2. Targeted Verification & Semantic Gate

- Rust unit test (`cargo test --locked --offline --bin egg_demand_planner`): **1/1 PASS** (speculative `cand-` isolation; rejects `proof_status="unsat"` and `ctx-` prefix).
- Python unit & negative/control tests (`tests/test_egg_demand_proof.py` + `tests/test_egg_dependency_reuse.py`): **11/11 PASS**:
  - Wrong-guard negative control (N=4 premise rejected under N=8 and N=5 for both Egg and ordinary-lazy).
  - Uncertified-premise & planner isolation negative control (missing receipt rejected; `candidate_plan` output rejected by `check_graph`; planner rejects `proof_status="unsat"`).
  - Speculative CEGAR blocked-but-equivalent control (spurious shorter SAT candidate refuted by Z3 counterexample in Round 1; alternative valid proof certified and replayed in Round 2).
  - Historical blocked-but-equivalent control (`C05` pattern) and solver-only fallback separation (BV arithmetic equivalence stays `proof_backed=False, solver_only_equivalent=True`).
  - Infeasible guard control (`(ult data_n 0)` → `infeasible`, `certify_candidate` refuses infeasible guard) and 8-bit unsigned width boundary check.
- Independent post-run audits (zero native re-search): **100% oracle agreement** across all 256 executed requests (`16` pilot + `224` matrix + `16` FIFO holdout), **0 false equivalences**, **0 infeasible guards accepted as equivalent**, **0 speculative leaks**, every stored Egg derivation replayed step-by-step and every stored ordinary core re-checked with fresh Z3 QF_BV re-certification of all dependencies.

## 3. Summary Tables (5 Interleaved Repeats, Median / IQR Wall Time)

All five bidirectional arms share the exact 6-way classification contract (`equivalent`, `strengthened`, `weakened`, `incomparable`, `infeasible`, `unknown`). `smt_xor_only` is reported separately as an equivalence-only baseline (`{equivalent, not_equivalent, infeasible, unknown}`). Operational wall time includes native startup, JSON, candidate generation, failed searches, fallbacks, certification, and proof replay; independent oracle and audit timings are listed separately.

### A. Small Auditable Pilot — `portfolio-09` (6 reqs, 5 non-id eq) & `ladder` (10 reqs, 7 non-id eq)

| Workload | Arm | Correct | Proof-backed | Solver-only eq | Cold g1 typed | Subsq typed | Total typed | Native calls | Median wall (ms) | IQR (ms) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `portfolio-09` | `egg_dependency_triage` | 6/6 | 5/5 | 0 | 399 | 11 | 410 | 1 | 769.42 | 2.02 |
| `portfolio-09` | `ordinary_dependency_triage` | 6/6 | 5/5 | 0 | 399 | 11 | 410 | 0 | 583.19 | 3.21 |
| `portfolio-09` | `smt_subscope` | 6/6 | 0/5 | 5 | 3 | 12 | 15 | 0 | 876.86 | 2.65 |
| `portfolio-09` | **`egg_demand_triage`** | **6/6** | **5/5** | **0** | **2** | **11** | **13** | **1** | **403.36** | **2.32** |
| `portfolio-09` | **`ordinary_lazy_triage`** | **6/6** | **5/5** | **0** | **2** | **11** | **13** | **0** | **217.62** | **1.49** |
| `portfolio-09` | `smt_xor_only` *(eq-only)* | 6/6 | 0/5 | 5 | 2 | 8 | 10 | 0 | 442.80 | 2.48 |
| `ladder` | `egg_dependency_triage` | 10/10 | 7/7 | 0 | 66 | 73 | 139 | 2 | 599.00 | 5.57 |
| `ladder` | `ordinary_dependency_triage` | 10/10 | 7/7 | 0 | 66 | 73 | 139 | 0 | 206.86 | 3.18 |
| `ladder` | `smt_subscope` | 10/10 | 0/7 | 7 | 5 | 14 | 19 | 0 | 137.03 | 7.45 |
| `ladder` | **`egg_demand_triage`** | **10/10** | **7/7** | **0** | **3** | **18** | **21** | **2** | **488.52** | **2.08** |
| `ladder` | **`ordinary_lazy_triage`** | **10/10** | **7/7** | **0** | **3** | **18** | **21** | **0** | **91.53** | **0.86** |
| `ladder` | `smt_xor_only` *(eq-only)* | 10/10 | 0/7 | 7 | 3 | 9 | 12 | 0 | 71.58 | 0.62 |

*Pilot separate timings:* offline fresh oracle `2.438 s`; independent post-run audit `10.424 s` (`185` fact queries re-solved, `8` Egg proofs + `8` ordinary cores replayed). On `ladder` `C05` (N=8 blocked-but-equivalent), typed checks drop from `61` to `6` (`−90.2%`) for both demand-driven arms.

### B. Frozen 224-Request Matrix (`matrix`, 66 groups, 31 non-id eq) & Locked 16×16 FIFO Holdout (`fifo16x16_holdout`, 16 reqs, 10 non-id eq)

| Workload | Arm | Correct | Proof-backed | Solver-only eq | Fact typed | SMT typed | Total typed | Native calls | Median wall (ms) | IQR (ms) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `matrix` (224) | `egg_dependency_triage` | 224/224 | 29/31 | 2 | 476 | 40 | 516 | 33 | 7797.76 | 40.51 |
| `matrix` (224) | `ordinary_dependency_triage` | 224/224 | 29/31 | 2 | 476 | 29 | 505 | 0 | 798.58 | 7.39 |
| `matrix` (224) | `smt_subscope` | 224/224 | 0/31 | 31 | 0 | 57 | 57 | 0 | 321.62 | 3.46 |
| `matrix` (224) | **`egg_demand_triage`** | **224/224** | **29/31** | **2** | **26** | **40** | **66** | **33** | **7321.55** | **86.57** |
| `matrix` (224) | **`ordinary_lazy_triage`** | **224/224** | **29/31** | **2** | **24** | **29** | **53** | **0** | **358.91** | **10.17** |
| `matrix` (224) | `smt_xor_only` *(eq-only)* | 224/224 | 0/31 | 31 | 0 | 31 | 31 | 0 | 164.94 | 0.69 |
| `fifo16x16` (16) | `egg_dependency_triage` | 16/16 | 9/10 | 1 | 718 | 17 | 735 | 8 | 2629.92 | 29.24 |
| `fifo16x16` (16) | `ordinary_dependency_triage` | 16/16 | 10/10 | 0 | 718 | 13 | 731 | 0 | 909.96 | 11.49 |
| `fifo16x16` (16) | `smt_subscope` | 16/16 | 0/10 | 10 | 0 | 36 | 36 | 0 | 60.22 | 0.41 |
| `fifo16x16` (16) | **`egg_demand_triage`** | **16/16** | **9/10** | **1** | **22** | **17** | **39** | **8** | **1813.50** | **2.35** |
| `fifo16x16` (16) | **`ordinary_lazy_triage`** | **16/16** | **10/10** | **0** | **23** | **13** | **36** | **0** | **111.93** | **0.77** |
| `fifo16x16` (16) | `smt_xor_only` *(eq-only)* | 16/16 | 0/10 | 10 | 0 | 22 | 22 | 0 | 38.14 | 0.29 |

*Separate timings:* `matrix` offline oracle `4.440 s`, audit `13.686 s` (`561` fact events re-solved, `30` Egg proofs + `42` ordinary cores replayed); `fifo16x16_holdout` offline oracle `1.579 s`, audit `0.057 s` (`10` Egg proofs + `12` ordinary cores + `34` store deps re-verified). Note on `fifo16x16_holdout` `F15` (distributive 5-way stall split): because the 23 locked rules omit Boolean distribution, both Egg arms safely fall back to solver-only equivalence (`9/10` proof-backed + `1` solver-only), whereas both ordinary arms certify a propositional core (`10/10` proof-backed).

## 4. Single Reproducible Command

```bash
PY=/opt/homebrew/bin/python3 \
Z3_PYTHONPATH=/opt/homebrew/opt/z3/lib/python3.14/site-packages \
bash scripts/run_m4_demand_driven_all.sh results/milestone4/repro-run 5
```

## 5. Ready-to-Use M4 Conclusion Paragraph

在冻结基线 `milestone3/proof-carrying-rtl-verification@58bb821b4` 上，我们实现了候选规划与可信证书库严格隔离的 opt-in **demand-driven proof construction**，并在同机（macOS arm64，Python 3.15.2，Z3 5.1.0，Rust 1.99.0 / `egg 0.11.0`）上以 5 次交错重复（报告 median/IQR）完成了小型实验（`portfolio-09` 与 `ladder`）、冻结 224-request `matrix` 以及规则锁定后的 16-entry × 16-bit FIFO stall-monitor holdout 评估。全部 256 个请求在 6 个臂上与独立 fresh typed directional oracle 100% 一致，零错误等价接受、零不可行 guard 误判、零未认证候选泄露，并全部通过独立离线审计与四类定向负例/控制测试。按需认证将冷启动全事实发现几乎完全消除：`portfolio-09` 总 typed 查询由 `410` 降至 `13`（冷启动首组 `399→2`，−99.5%），`ladder` 由 `139` 降至 `21`（`C05` blocked-but-equivalent 重证明 `61→6`），`matrix` 由 `516` 降至 `66`（fact 查询 `476→26`，−94.5%），16×16 FIFO holdout 由 `735` 降至 `39`（−94.7%），同时逐项保住了现有 Egg 的全部可核验路径覆盖（`5/5`、`7/7`、`29/31`、`9/10`）。然而，**同候选信息、同预算的 `ordinary_lazy_triage` 获得了同等甚至更优的收益**：总 typed 查询为 `13 / 21 / 53 / 36`（在 `portfolio-09` 和 `matrix` 上少于 `smt_subscope` 的 `15 / 57`，在 FIFO holdout 上持平 `36`），可核验 core 覆盖达到 `5/5、7/7、29/31、10/10`，且因无单次约 210 ms 的 Rust 子进程启动开销，中位 wall time 显著快于 `egg_demand_triage`（`portfolio-09`: 217.6 vs 403.4 ms；`ladder`: 91.5 vs 488.5 ms；`matrix`: 358.9 vs 7321.6 ms；FIFO holdout: 111.9 vs 1813.5 ms）。在 `portfolio-09` 与 `ladder` 上，`ordinary_lazy_triage` 快于双向 `smt_subscope`（217.6 vs 876.9 ms；91.5 vs 137.0 ms）；在 `matrix` 上与 `smt_subscope` 接近（358.9 vs 321.6 ms）并附带 29/31 可重放 core；在仅判等任务上，`smt_xor_only` 仍保持最低查询数和除 `portfolio-09` 外最低耗时（442.8 / 71.6 / 164.9 / 38.1 ms，但零可重放证明）。据此，冷启动查询与时间改善应归因于**按需认证机制本身**而非 Egg 独占加速；Egg 的剩余差异在于提供逐步可重放的具名改写推导，而其在多组任务上的端到端耗时当前仍受制于每组一次子进程调用（`matrix` 中占 95.6%），这为后续独立的常驻 Rust worker 工程消融提供了直接定量依据。
