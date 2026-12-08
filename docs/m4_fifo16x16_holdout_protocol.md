# Frozen Holdout Protocol: 16-Entry × 16-Bit AXIS FIFO Stall-Monitor Revisions (M4)

## 1. Purpose and Rule Lock

This document freezes the P3-reserved **16-entry × 16-bit AXIS FIFO stall-monitor holdout** (`docs/report/milestone3/main.tex` §II & §IV) **before** executing any holdout arm.

- **Algorithm and rule lock:** Zero tuning or rule changes relative to `docs/m4_demand_driven_proof_protocol.md`:
  - Exact frozen 23 generic Boolean rewrite rules (`RULE_SHA256 = 55366fab255f228c08cf2f15879fac90cbb7a238d873c24befeb9410f60f2517`)
  - Exact same native Rust binaries (`egg_regression_forms` for legacy baseline, `egg_demand_planner` for opt-in demand-driven Egg; 20 iters, 20,000 enodes, 5 s inner limit, 30 s subprocess timeout)
  - Exact same candidate generator (`INITIAL_SAMPLES = 64`, `SAMPLE_SEED = 0x69980004`, zero-SMT concrete sample signatures + CEGAR SAT-model refinement, `MAX_DEMAND_ROUNDS = 4`, `TIMEOUT_MS = 5000`)
  - Strict candidate isolation: speculative `cand-` facts never enter trusted stores; every used dependency requires exact-width QF_BV XOR UNSAT under the current feasible guard and independent step-by-step replay (Egg) or Boolean core verification (`ordinary_lazy`).
- **Disclosure:** This holdout consists of controlled monitor revisions over a newly configured 16-entry × 16-bit FIFO snapshot schema, not live LLM outputs or sequential temporal BMC of a modified RTL module. Original RTL and independent oracle remain untouched.

## 2. Typed 16-Entry × 16-Bit FIFO Snapshot Schema

- **Scope:** `fifo16x16-stall-holdout-v1: free two-state consecutive-cycle AXIS FIFO stall snapshots (DEPTH=16, DATA_WIDTH=16, ADDR_WIDTH=4)`
- **Boolean signals (17):** `have_prev`, `prev_rst`, `rst`, `prev_m_valid`, `prev_m_ready`, `m_valid`, `m_ready`, `m_last`, `prev_m_last`, `m_user`, `prev_m_user`, `s_valid`, `s_ready`, `full`, `empty`, `almost_full`, `almost_empty`
- **Unsigned bit-vector signals (13 across 4 widths):**
  - 16-bit data buses: `m_data`, `prev_m_data`, `s_data`, `prev_s_data`
  - 5-bit occupancy & pointer buses (`ADDR_WIDTH + 1 = 5`, range `0..31`, capacity `16`): `fill_count`, `prev_fill_count`, `wr_ptr`, `rd_ptr`
  - 8-bit stall & watermark counters: `stall_cycles`, `watermark`, `frame_len`
  - 2-bit byte-keep strobes (`DATA_WIDTH / 8 = 2`, range `0..3`): `m_keep`, `prev_m_keep`
- **Operators:** Boolean `and`, `or`, `not`, `xor`, `eq`, `ne`; unsigned bit-vector comparisons `eq`, `ne`, `ult`, `ule`, `ugt`, `uge`.

## 3. Holdout Workload (`fifo16x16-holdout`, 16 Requests, 15 Groups)

Let `M_stall` be the full 16-entry × 16-bit stall-hold + occupancy/watermark violation monitor (combining output stall-hold violation on `m_valid`, 16-bit `m_data`, 2-bit `m_keep`, `m_last`, `m_user`, plus FIFO capacity/pointer/watermark checks yielding ~19 distinct `bv_` comparison atoms).

1. **Group 1 (`(eq fill_count 8)`, cold start):**
   - `F01`: `M_stall` vs `M_g16 = (and (ule fill_count 16) M_stall)` (`equivalent`)
   - `F02`: `M_g16` vs `M_g20 = (and (ult fill_count 20) M_stall)` (`equivalent`)
2. **Group 2 (`(eq fill_count 12)`):** `F03`: `M_stall` vs `M_g20` (`equivalent`, 2-hop cross-scope reuse through intermediate `M_g16` whose `ule fill_count 16` atom is outside current vocabulary)
3. **Group 3 (`(eq fill_count 16)`):** `F04`: `M_stall` vs `M_g16` (`equivalent`, exact 16-entry boundary)
4. **Group 4 (`(eq fill_count 16)`):** `F05`: `M_g20` vs `M_g16` (`equivalent`, reverse reuse)
5. **Group 5 (`(eq fill_count 17)`):** `F06`: `M_stall` vs `M_g20` (`equivalent`, **blocked-but-equivalent**: old path through `M_g16` blocked by SAT `fill_count <= 16`, goal still holds via `fill_count < 20`)
6. **Group 6 (`(eq fill_count 17)`):** `F07`: `M_stall` vs `M_g16` (`weakened`, triage after SAT leaf)
7. **Group 7 (`(eq fill_count 20)`):** `F08`: `M_stall` vs `M_g20` (`weakened`, triage after SAT leaf)
8. **Group 8 (`(eq fill_count 8)`):** `F09`: `M_g16` vs `M_stall` (`equivalent`, return to certified guard)
9. **Group 9 (`(eq stall_cycles 4)`, cold guard):** `F10`: `M_stall` vs De Morgan + double-negation + guard-dependent `(ugt stall_cycles 0)` / `(ult stall_cycles 2)` rewrite (`equivalent`, cold multi-rule + multi-fact proof)
10. **Group 10 (`true`, unsigned width boundary tautologies):** `F11`: `M_stall` vs `(and (and (ule m_data 65535) (ule m_keep 3)) M_stall)` (`equivalent`, exact 16-bit & 2-bit unsigned bounds)
11. **Group 11 (`(eq fill_count 8)`):** `F12`: `M_stall` vs dropped 16-bit data-change clause (`weakened`, cold semantic bug)
12. **Group 12 (`(eq fill_count 8)`):** `F13`: `M_stall` vs extra `(eq m_keep 0)` alarm clause (`strengthened`, cold semantic tightening)
13. **Group 13 (`(eq fill_count 8)`):** `F14`: `M_stall` vs swapped ready-polarity bug (`incomparable`, cold semantic divergence)
14. **Group 14 (`(eq fill_count 8)`, distributive-rule stress test):** `F15`: bundled stall clause vs 4-way split stall clause (`equivalent`, requires Boolean distribution absent from the locked 23 rules — tests safe solver-only fallback vs ordinary core without modifying locked rules)
15. **Group 15 (`(ult fill_count 0)`, infeasible unsigned guard):** `F16`: `M_stall` vs `M_g16` (`infeasible`, must never be accepted as ordinary equivalence)

## 4. Arms, Repeats, and Acceptance

Same 5 bidirectional arms (`egg_dependency_triage`, `ordinary_dependency_triage`, `smt_subscope`, `egg_demand_triage`, `ordinary_lazy_triage`) + separate `smt_xor_only`, **5 interleaved repeats**, median/IQR inclusive wall time, plus standalone independent oracle and post-run audit.
