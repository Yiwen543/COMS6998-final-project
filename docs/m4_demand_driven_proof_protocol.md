# Frozen Protocol: M4 Demand-Driven Proof Construction (Small Auditable Pilot)

## 1. Frozen Baseline and Scope

- **Frozen baseline commit:** `milestone3/proof-carrying-rtl-verification@58bb821b4e8bf2dec5b516ceff60b07d3bde52f7`
- **Working branch:** `milestone4/demand-driven-proof`
- **Frozen source archives:**
  - `results/milestone3/frame-txn-live/transcript.tar.gz` (`941424472809d066f70db393e892af7d8202a1145f8ce4e4ad5b75d5dc5f9351`)
  - `results/milestone3/frame-txn-regression-live/transcript.tar.gz` (`eee3de22f27f64c0d0511adf2b12d92eb1504ba3d7f7a9ffdf068134796972ef`)
- **Archived M3 reference receipts verified without full rerun:**
  - `results/milestone3/frame-txn-dependency-reuse/triage/summary.json` (`69e6029b66a17ff477420dc70e0cb3aaf6b7079349fef6a05ee54d06dea940ea`)
  - `results/milestone3/frame-txn-dependency-reuse/primary/summary.json` (`e772c30044e1ee169746126524197d0ba09f02465b8d88348ba7c436dea3da97`)
  - `results/milestone3/frame-txn-dependency-reuse-mac/transcript.tar.gz` (`e0f8304f67b46d6dd52c9e30b6488e8700b0b6d3a252d069bab625886f080b88`)
  - Verified archived counts for `egg_dependency_triage`:
    - `portfolio-09`: **410** total typed checks (`399` in cold group 1 `P09-01` = 1 guard + 398 full-discovery misses; `2` each in `P09-02/03/04`; `5` in `P09-05` = 1 guard + 1 dep SAT + 3 triage SMT; `0` in `P09-06`), 1 native graph, 5/5 nonidentity equivalent proof-backed routes.
    - `ladder`: **139** total typed checks (`66` in cold group 1 `C01/C02` = 1 guard + 65 full-discovery; `3` in `C03`; `0` in `C04`; `61` in `C05` = 1 guard + 1 dep SAT + 3 triage SMT + 56 full-discovery; `2` in `C06`; `6` in `C07`; `0` in `C08/C09`; `1` in `C10` guard UNSAT), 2 native graphs, 7/7 nonidentity equivalent proof-backed routes.
    - `ordinary_dependency_triage`: identical total typed checks (`410` on `portfolio-09`, `139` on `ladder`), 0 native graphs, 5/5 and 7/7 proof-backed routes.
    - `smt_subscope`: `15` typed checks on `portfolio-09`, `19` typed checks on `ladder`, 0 proof-backed routes (solver-only).
- **Non-goals for this stage:** zero paid API calls, zero changes to original RTL or independent oracle, zero changes to existing entrypoints, frozen archives, or old certificates, no persistent Rust worker, no explanation-ranking ablation, no live LLM run.

## 2. Research Question

When there is no reusable historical proof (cold start or blocked-path reproof), does certifying **only** the typed obligations actually used by a candidate proof reduce first-proof cost while maintaining 100% semantic accuracy and verifiable proof-route coverage? And if so, does an equally informed `ordinary-lazy/core` comparator with the same candidate source and budget achieve the same gain?

## 3. Pilot Workloads (Fixed Order and Grouping)

Generated directly from the unmodified `scripts/egg_dependency_workload.py:plan()` with isolated fresh caches and proof stores per workload and arm:

1. **`portfolio-09`** (6 requests, 6 groups, `round/property/guard` grouping):
   - Aggregate alarm `P` = left-associated OR of the 9 archived T1 monitors (`data_last` first, remaining 8 lexical); `Q = (and (ult data_n 8) P)`.
   - Guards in order: `(eq data_n 4)`, `(eq data_n 5)`, `(eq data_n 6)`, `(eq data_n 7)`, `(eq data_n 8)` (`weakened`), `(eq data_n 4)` (return to certified guard).
2. **`ladder`** (10 requests, 9 groups):
   - `P` = archived T1 `data_last`; `Q = (and (ult data_n 8) P)`; `R = (and (ult data_n 9) P)`.
   - Fixed order `C01..C10`:
     - Group 1 (`N=4`): `C01` (`P↔Q`, equiv), `C02` (`Q↔R`, equiv)
     - Group 2 (`N=5`): `C03` (`P↔R`, equiv, 2-hop cross-scope with intermediate atom outside current vocabulary)
     - Group 3 (`N=5`): `C04` (`R↔Q`, equiv, reverse cache hit)
     - Group 4 (`N=8`): `C05` (`P↔R`, equiv, **old path blocked by SAT leaf `N<8` but target still equivalent**)
     - Group 5 (`N=8`): `C06` (`P↔Q`, weakened)
     - Group 6 (`N=9`): `C07` (`P↔R`, weakened)
     - Group 7 (`N=4`): `C08` (`Q↔P`, equiv, return)
     - Group 8 (`N=5`): `C09` (`P↔Q`, equiv)
     - Group 9 (`(ult data_n 0)`): `C10` (`P↔Q`, **infeasible guard** — must never pass as ordinary equivalence).

## 4. Semantics, Rules, Candidate Source, and Budgets

- **Typed semantics:** `SCOPE = "txn-regression-v1: free two-state transaction snapshots with declared unsigned widths"`, `SCHEMA_SHA256 = 277012fd3f5a309849cbff4e55843c9c0006ec1fbf61c3fce25e5f6db89fd542`. All bit-vector widths (8-bit `s_data`, `m_data`, `data_byte`; 16-bit `h_length`, `h_original_length`, `input_count`, `data_count`, `header_count`, `data_index`, `data_n`, `header_n`), unsigned comparisons (`ult`, `ule`, `ugt`, `uge`), and two-state Boolean operators (`and`, `or`, `not`, `xor`, `eq`, `ne`) are preserved exactly.
- **Generic rewrite rules:** exact frozen 23 pattern rules (`RULE_SHA256 = 55366fab255f228c08cf2f15879fac90cbb7a238d873c24befeb9410f60f2517`), independently truth-table verified.
- **Candidate fact source (strictly untrusted, planning only):**
  - After establishing guard feasibility (`authority.feasibility(guard)` returns `sat`), construct `INITIAL_SAMPLES = 64` deterministic two-state concrete bit-vector states satisfying `guard` (seeded with fixed PRNG seed `0x69980004`, combining domain endpoints, boundary values `c-1, c, c+1` around constants in `guard` and `prepared['atoms']`, paired equality/off-by-one relations across shared-width variables, and uniform unsigned samples in each variable's guard-permitted range; every sample verified by `evaluate_term(guard, state) == True`).
  - Evaluate every `bv_` primitive atom in `prepared['atoms']` on the concrete sample set to produce a signed Boolean signature bitmask.
  - Partition `bv_` atoms into exact-signature / complemented-signature buckets using the **same admissible grammar and direct-goal exclusion rules** as `egg_regression_facts.py:certify()` (`atom = true`, `atom = false`, `atom = rep`, `atom = (not rep)` in deterministic sorted atom order, skipping direct-goal pairs and skipping any candidate already known `sat` in `FactAuthority.cache` or banned in the current group).
  - Mathematical property: because any true equality under `guard` must agree on all concrete states satisfying `guard`, sampling has **zero false negatives** relative to `certify()`. Spurious collisions may exist and are treated strictly as untrusted hypotheses.
- **Strict isolation and certification rules:**
  - Candidate rules are labeled `cand-...` with `proof_status = "speculative"` and NEVER enter `FactAuthority`, `ProofStore`, `CoreStore`, or `egg_regression_forms`.
  - Native Egg candidate planning uses a separate opt-in binary `egg_demand_planner` (identical `egg 0.11.0`, identical 23 rules, identical limits: 20 iterations, 20,000 enodes, 5 s inner limit, 30 s subprocess timeout, `TargetsMerged` hook) that outputs `mode: "candidate_plan"`.
  - For each merged candidate pair (Egg) or speculative propositional UNSAT pair (`ordinary_lazy`), ONLY the candidate premises actually used in the candidate derivation (Egg) or union Boolean UNSAT core (`ordinary_lazy`) are submitted to `FactAuthority` for exact-width QF_BV XOR certification: `G_current ∧ (typed_left XOR typed_right)` (`TIMEOUT_MS = 5000`).
  - **UNSAT:** only when ALL used candidate dependencies certify `unsat` under `G_current` are they bound to `ctx-...` rules with full SMT2 receipts and passed to the independent checker (`ProofStore.add` step-by-step replay for Egg; `_core_check` + `CoreStore.add` for `ordinary_lazy`). Only then is the equivalence stored and accepted as **proof-backed equivalence**.
  - **SAT:** if ANY used candidate dependency certifies `sat`, the speculative proof/core is rejected; the failed premise is recorded and banned, its independently verified concrete Z3 counterexample model is appended to the group's concrete sample set (immediately splitting spurious collisions), and the planner retries unresolved pairs within the demand budget (`MAX_DEMAND_ROUNDS = 4`). SAT on a premise NEVER concludes target non-equivalence.
  - **Unknown or budget exhausted (or `saturated_miss` / propositional SAT):** safe fallback to complete typed directional SMT (`IncrementalSMT.compare` / `check_direction`). Any equivalence established only by typed fallback is recorded as **solver-only equivalence**, never as a proof-backed derivation.

## 5. Arms, Output Contract, and Measurement

All five primary bidirectional arms share the identical 6-way classification contract (`equivalent`, `strengthened`, `weakened`, `incomparable`, `infeasible`, `unknown`) and isolated fresh state per workload:

1. `egg_dependency_triage` (existing baseline, unmodified `egg_regression_forms`)
2. `ordinary_dependency_triage` (existing baseline, full-discovery UNSAT core + triage)
3. `smt_subscope` (direct incremental QF_BV SMT with guard-inclusion reuse)
4. `egg_demand_triage` (new opt-in demand-driven Egg + dependency reuse + triage)
5. `ordinary_lazy_triage` (new opt-in demand-driven ordinary/core with the **exact same** candidate source, CEGAR refinement, and `MAX_DEMAND_ROUNDS = 4` budget + dependency reuse + triage)

Separately measured equivalence-only baseline:
6. `smt_xor_only` (direct incremental QF_BV full-formula XOR `G ∧ (L ⊕ R)` with `ScopedMemory(subscope=True)`; output contract `{equivalent, not_equivalent, infeasible, unknown}`).

**Timing and repeats:** After passing all targeted unit/negative checks and independent audit, run **5 interleaved repeats** (rotating arm order across repeats to mitigate drift), reporting **median and IQR** per arm and workload. Operational wall time includes guard checks, candidate generation, failed searches, CEGAR retries, fallbacks, native startup, JSON serialization/deserialization, exact-width certification, and independent proof replay. Independent oracle grading and post-run audit are timed and reported separately.

## 6. Acceptance and Conditional Expansion Gates

1. **Semantic gate (mandatory):** 100% classification agreement with independent fresh typed directional oracle, 0 false equivalence acceptances, 0 infeasible guards classified as equivalent, and 100% pass on independent post-run audit and targeted negative/control checks (wrong guard, uncertified premise, blocked-but-equivalent, infeasible guard).
2. **Proof-route coverage gate (mandatory):** Item-by-item proof-backed equivalence coverage must match or exceed `egg_dependency_triage` (`portfolio-09`: 5/5, `ladder`: 7/7).
3. **Expansion gate (Step 5):** Expand to the frozen **224-request matrix** and (after locking rules) the P3-reserved **16-entry × 16-bit FIFO stall-monitor holdout** ONLY IF gates 1 and 2 pass AND the pilot shows repeatable cold-start improvement over `egg_dependency_triage`. If `ordinary_lazy_triage` achieves equal or better gains, attribute the benefit honestly to on-demand certification rather than Egg-specific superiority.
