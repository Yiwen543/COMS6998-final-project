# Complete Project Quantitative Results, Provenance & Analysis (M1 → Phase 2)

> **Canonical Reference for the Final Report Writing Agent:** Every number in this file is verified directly against archived JSON/CSV receipts on branch `p4` (`9b40775ca`) and `main` (`e94172a1b`). **Never invent or extrapolate numbers beyond those listed here.**

---

## 1. Chronological Milestone Evolution & Commit Provenance

| Phase / Milestone | Git Branch & Commit | Primary Question Tested | Core Empirical Outcome |
| :--- | :--- | :--- | :--- |
| **M1 & M2 (`P2`)**<br>Stimulus, Passive Monitors (`test2`) & Witness Search (`test3`) | `main@e94172a1b`<br>(ancestry `96822c9b1`) | Does E-graph semantic feedback improve RTL stimulus coverage, SV monitor fault detection, or offline FIFO witness solving? | **No consistent E-graph win on small control logic:** Controller live `gpt-6.1-sol` B/C retest tied at **11/12** fault types while Egg used **+8.2903%** more tokens (`123,663` vs `133,915`, cost upper `$1.5694`). Offline 8×8 FIFO (`test3`) shortened SMT bytes by `29.3–29.4%` but cold Z3 load+check was already **4.478 ms** (`B`) vs **235–238 ms** inclusive (`C`, due to ~200 ms Rust startup). T1 data-trace audit explained all `48` toggle differences (`5,360` bit checks) via ordinary bit-copy analysis. |
| **M3 (`P3`)**<br>Context-Scoped Proof Reuse & Dependency Triage | `p4` ancestry `58bb821b4`<br>(`docs/report/milestone3/`) | Can context-scoped, independently replayable E-graph certificates maintain evolving RTL monitors across guard changes? | **100% classification accuracy (`264/264` requests, `0` false equalities)**; proof paths retained on `59/61` non-identity equivalents (`60/61` ordinary). Frame transaction spec raised mutant detection `3/6 → 6/6`. Exposed **3 bottlenecks**: (1) `399/410` cold-start checks on `portfolio-09`; (2) `7.03–7.91 s` in `33` Rust subprocess calls on `matrix`; (3) `+199.5%` live token bloat (`3,292` Raw vs `9,859` Egg). |
| **M4 Stage 0**<br>Demand-Driven Proof Construction | `p4` ancestry `faa1e0b7e`<br>(`docs/m4_demand_driven_proof_results.md`) | Without prior history, does certifying *only* used typed proof obligations cut cold-start cost while preserving proof coverage? | **Cold-start queries eliminated (−94.5% to −99.5%):** `portfolio-09` typed checks `410 → 13` (cold `g1` `399 → 2`, **−99.5%**); `ladder` `139 → 21` (`C05` blocked-but-equivalent `61 → 6`); `matrix` (224 reqs) `516 → 66` (fact `476 → 26`, **−94.5%**); 16×16 FIFO holdout `735 → 39` (**−94.7%**). Matched `ordinary_lazy_triage` achieved equal query drops (`13 / 21 / 53 / 36`) and faster wall time (`358.9 ms` vs `7321.6 ms` subprocess Egg). |
| **M4 Stage 1**<br>Persistent Rust Worker Ablation | `p4` ancestry `faa1e0b7e`<br>(`docs/m4_persistent_worker_results.md`) | How much of Egg's wall-time gap is transport/process startup vs actual equality saturation? | **8.88× speedup (`7,381.9 → 831.7 ms`) on `matrix` (33 calls)** and **4.63× (`1,838.0 → 397.4 ms`) on `fifo16x16` (8 calls)** with **byte-identical proof stores**. Micro-timing isolated the ~200 ms penalty to one-time `quanta` TSC timer calibration on the first `Runner::run` per OS process (`~200.3 ms`), while OS spawn is `~3.0 ms` and IPC+JSON is `~0.25 ms/call`. |
| **M4 Stage 2**<br>Interval-Specificity Explanation Selection | `p4` ancestry `faa1e0b7e`<br>(`docs/m4_explanation_selection_results.md`) | Does static dependency specificity reduce future proof invalidations across guard migrations? | **Cross-guard reproofs cut `5 → 1` (`−25.0%` typed checks, `108 → 81`)** on multi-proof suite `S1..S4` and `matrix` specificity reduced `5.07 → 3.62` bits (`0` coverage regressions). Matched `ordinary_lazy_mincore` cut reproofs `2 → 0` (`85 → 72` checks) without E-graph probe overhead. |
| **M4 Stage 3**<br>Concise Proof-Carrying Live LLM | `p4` ancestry `11698f2fe`<br>(`docs/m4_concise_live_llm_results.md`) | Does concise 2-step localized proof feedback eliminate M3's prompt bloat on live `gpt-6.1-sol` revisions? | **Prompt bloat eliminated (`+199.5% → +1.72%`):** 18 live calls (`$0.1228` settled upper vs `$5.00` cap, `0` errors); Raw `5,830` / Ordinary `5,906` (`+1.30%`) / Egg `5,930` (`+1.72%`) tokens. All 3 arms qualified **6/6 on attempt 1**, confirming the control-plane LLM ceiling. |
| **Phase 1 & Phase 1.5**<br>Datapath Feasibility & De-Biasing Gates | `p4` ancestry `7d50152f1`<br>(`verif_rtl_rewrite/results.md`, `phase1_5/results.md`) | Where do classical Yosys/Z3 formal flows genuinely fail on 16/24/32-bit synthesizable datapaths? | **Two pre-registered `NO-GO` gates isolated 4 regimes:** Phase 1 (75 trials, `2/5`) showed Yosys `alumacc+abc` solves 32-bit constant MCM in **1.193 s**. Phase 1.5 removed reference-mirror spec bias and added a dual-encoding portfolio (`cfg_default` + `cfg_stbv_noincr`, exposing `satmac` false timeout `TO → 0.556 s`), proving that multiplier-reducing polynomial rewrites (`(a+b)(a-b)`, 3-mul complex, `(a-b)g`) **still time out in BMC-8** while `som=True` closes their state cuts (`0.20–0.49 s`). |
| **Phase 2**<br>Automated Proof-Carrying Egg RTL Rewriter | `p4@9b40775ca`<br>(`verif_rtl_rewrite/phase2_egraph/results.md`) | Can automated cycle-locked word-level E-graph rewriting + local Z3 CLI proof decomposition unlock unbounded datapath verification? | **GO & Closed-Loop Breakthrough (`15/15` vs `0/15` W32 unbounded proofs):** Across 4 Regime-IV families + unseen 6-tap FIR holdout (`fir6`), all 4 dual-encoding classical baselines time out (`>12 s`, `0/15` unbounded). Full end-to-end automated pipeline closes **15/15** W32 unbounded proofs (`alias` **0.602 s** [`≥19.95×`], `fir` **1.151 s** [`≥10.42×`], held-out `fir6` **2.100 s** [`≥5.71×`]), verified by **4,839 local + 135 endpoint replayed Z3 CLI VCs** and **10/10 negative controls**. |

---

## 2. Resource Budgets Summary (For Official Template `Table I`)

Use these exact verified figures for `Table I (Resource Budgets Used for the Reported Results)`:
- **Compute (CPU; zero GPU required):** Apple Silicon arm64 host (`macOS 26.6.2`, CPU-only execution for all M4 and Phase 1/1.5/2 runs; M3 cross-platform check additionally used 1 x86_64 Linux host). Total active compute across all M4 + Phase 1/1.5/2 automated suites: `< 2.5 CPU-hours`.
- **API calls, tokens, and cost:**
  - *M2 Live Controller B/C Retest (`gpt-6.1-sol`/low):* `6` calls (`0` retries), `257,578` total tokens (`123,663` B + `133,915` C), conservative usage upper **`$1.5694`**.
  - *M3 Historical Scoped Pilot (`gpt-6.1-sol`/low):* `9` calls (`4→5→4`), `18,087` total tokens (`3,292` Raw + `4,936` Ordinary + `9,859` Egg).
  - *M4 Stage 3 Concise Live Comparison (`gpt-6.1-sol`/low):* `18` calls (`0` retries, hard ceiling `$5.00`), `17,666` total tokens (`15,335` input + `2,331` output: `5,830` Raw / `5,906` Ordinary / `5,930` Egg), conservative settled cost **`$0.1228`**.
  - *Phase 1, Phase 1.5, and Phase 2 RTL Rewriting:* **`0` paid API calls** (`$0.00`; 100% local deterministic toolchain).
- **Simulation and EDA runs:**
  - *Phase 1:* `75` Yosys/SMTBMC timed trials + `15` formal controls + `30` Verilator lints + `15 × 264 = 3,960` Icarus cycles + `333` Z3 CLI obligations.
  - *Phase 1.5:* `225+` dual-portfolio Yosys/SMTBMC screening & clean confirmation runs + `60` cover/mutation controls + `249` unsimplified Z3 CLI steps + `48` SOM probes.
  - *Phase 2:* `250` portfolio configuration trials (`500` BMC-8 / $k$-induction mode receipts) + `25` out-of-process Yosys/Z3 CLI replays (`4,839` local + `135` endpoint obligations) + `30` Verilator lints + `3,960` Icarus cycles + `10` directed negative controls.
  - *M4 Offline Ablations:* `5` interleaved repeats across `256–264` typed monitor obligations (`> 7,500` Python/Rust/Z3 arm evaluations + standalone audits).
- **Wall-clock time:** Full M4 offline reproduction (`5` repeats + audits): `~2.5 min`; M4 Stage 3 live run: `66.7 s` (`$0.1228`); Phase 1 screen: `~12 min`; Phase 1.5 screen + 3× clean confirmations: `~28 min`; Phase 2 full end-to-end benchmark (`250` config trials + `25` replays + controls): `~55 min`.

---

## 3. Master Quantitative Tables for Section V (Evaluation)

### 3.1 Phase 2 Main W32 End-to-End Formal Verification Results (3× Serial Interleaved Repeats, Median / IQR)

- **Host & Tools:** `macOS 26.6.2 arm64`, Yosys `0.70+post` (`0c11ea098`), Z3 `5.1.0`, Rust `1.99.0` / `egg 0.11.0`, Verilator `5.050`, Icarus Verilog `12.0`.
- **Baseline Fairness:** Every baseline (`Raw`, `Yosys-Word`, `Yosys-ABC`, `Global-EC`) runs *both* `cfg_default` (`write_smt2` + incremental `yosys-smtbmc -s z3`) and `cfg_stbv_noincr` (`write_smt2 -stbv` + `--logic QF_BV --noincr`) with a `12.0 s` wall cap per run, and is credited with its **fastest passing configuration**.
- **Ours Full End-to-End Accounting:** Charges `Yosys Frontend + Worker Startup + Rust egg + Local Z3 CLI Certify + Out-of-Process Re-Elaboration & CLI Replay + Verilog Emit + Yosys Model + yosys-smtbmc` (`default-first` portfolio).

| W32 Family | `$mul` Cells | Raw (BMC-8 / Ind.) | Word / ABC / Global-EC (BMC-8) | Baseline Closed Unbounded | **Ours E2E BMC-8 (s)** | **Ours E2E Ind. Step (s)** | **Ours Closed Unbounded (s)** | Conserv. BMC-8 Speedup | Exact-Cut SOM Only |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **`alias`** *(odd-stride ring)* | `2 → 0` | `TO / TO` | `TO / TO / TO` | `0/3` | **0.602** *(0.106)* | **0.598** *(0.107)* | **0.665** *(0.106)* **[3/3]** | **≥ 19.95×** | Incomplete (`2/4`) |
| **`fir`** *(4-tap signed sym.)* | `4 → 2` | `TO / 1.799` | `TO / TO / TO` | `0/3` | **1.151** *(0.052)* | **0.528** *(0.023)* | **1.326** *(0.052)* **[3/3]** | **≥ 10.42×** | Incomplete (`5/7`) |
| **`fir6`** *(6-tap unseen holdout)* | `6 → 3` | `TO / 3.867` | `TO / TO / TO` | `0/3` | **2.100** *(0.030)* | **0.750** *(0.034)* | **2.461** *(0.027)* **[3/3]** | **≥ 5.71×** | Incomplete (`5/8`) |
| **`scale_cmp`** *(pos. odd gain)* | `2 → 0` | `TO / TO` | `TO / TO / TO` | `0/3` | **18.702** *(0.079)* | **18.655** *(0.054)* | **18.767** *(0.080)* **[3/3]** | `0.64×`* | Incomplete (`2/4`) |
| **`energy_elim`** *(unsigned sq.)* | `2 → 0` | `TO / TO` | `TO / TO / TO` | `0/3` | **32.979** *(0.045)* | **32.919** *(0.033)* | **33.045** *(0.044)* **[3/3]** | `0.36×`* | Incomplete (`2/4`) |

*\*Note:* An induction step (`Ind.`) alone does **not** prove unbounded correctness unless its 8-state BMC base also passes (`Raw` fails BMC-8 on `fir` and `fir6`, yielding `0/3` closed unbounded proofs across all 5 families). Conservative lower bounds below `1.0×` compare uncapped completion against `12.0 s` right-censored baseline timeouts.

### 3.2 Phase 2 W32 Stage-by-Stage Latency Breakdown (BMC-8 Medians / IQR, Seconds)

| W32 Family | Yosys Frontend | Worker Start | Rust `egg` | Local Certify | Out-of-Process Replay | Verilog Emit | Yosys Model | `D_verif` SMTBMC | **E2E Total** |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **`alias`** | `0.057 (0.024)` | `0.004` | `0.001` | `0.106 (0.003)` | `0.347 (0.026)` | `0.001` | `0.040` | **0.074** *(0.005)* | **0.602 s** |
| **`fir`** | `0.017 (0.001)` | `0.004` | `0.001` | `0.021 (0.005)` | `0.251 (0.007)` | `0.001` | `0.061` | **0.798** *(0.030)* | **1.151 s** |
| **`fir6` [Holdout]** | `0.061 (0.010)` | `0.004` | `0.001` | `0.028 (0.001)` | `0.267 (0.003)` | `0.001` | `0.022` | **1.706** *(0.010)* | **2.100 s** |
| **`scale_cmp`** | `0.054 (0.009)` | `0.004` | `0.001` | `8.972 (0.214)` | `9.571 (0.214)` | `0.001` | `0.038` | **0.096** *(0.008)* | **18.702 s** |
| **`energy_elim`** | `0.040 (0.009)` | `0.004` | `0.001` | `16.436 (0.068)` | `16.329 (0.041)` | `0.001` | `0.038` | **0.093** *(0.005)* | **32.979 s** |

*(For $k$-induction step on `D_verif`, `SMTBMC` medians are `0.073 s` [`alias`], `0.178 s` [`fir`], `0.361 s` [`fir6`], `0.075 s` [`scale_cmp`], and `0.075 s` [`energy_elim`].)*

### 3.3 Bit-Width Scaling Across 16 / 24 / 32 Bits (BMC-8 End-to-End Seconds)

| Family | W16 Raw | W16 Ours E2E | W24 Raw | W24 Ours E2E | W32 Raw | W32 Ours E2E |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **`alias`** | `TO` | **0.524** | `TO` | **0.587** | `TO` | **0.602** |
| **`fir`** | `4.826` | **0.492** (`9.81×`) | `TO` | **0.748** | `TO` | **0.151 + 1.000 = 1.151** |
| **`fir6` [Holdout]** | `6.976` | **0.748** (`9.33×`) | `TO` | **1.035** | `TO` | **2.100** |
| **`scale_cmp`** | `TO` | **2.662** | `TO` | **7.463** | `TO` | **18.702** |
| **`energy_elim`** | `TO` | **4.979** | `TO` | **16.504** | `TO` | **32.979** |

*(Note: `Yosys-Word`, `Yosys-ABC`, and `Global-EC` time out across all 15 family×width BMC-8 cells.)*

---

## 4. Scientific Integrity Guardrails ("Do Claim" vs. "Do NOT Overclaim")

To keep the Final Paper bulletproof under grading and review:

1. **DO claim** that demand-driven obligation certification reduced cold-start typed SMT checks by `94.5%–99.5%`, **AND explicitly attribute** cold-query savings to on-demand obligation certification rather than an `egg`-exclusive speedup (since matched `ordinary_lazy_triage` achieved `13 / 21 / 53 / 36` checks at lower wall time on propositional monitor maintenance).
2. **DO claim** that the persistent Rust worker achieved an `8.88×` speedup on the 33-call matrix (`7,381.9 → 831.7 ms`) with byte-identical proof stores by amortizing one-time per-process `quanta` TSC timer calibration (`~200.3 ms`).
3. **DO claim** `15/15` closed W32 unbounded proofs (`BMC-8 + k-induction`) vs `0/15` across all four dual-encoding classical baselines, including unseen holdout `fir6` (`2.461 s`), **AND honestly explain** why `scale_cmp` (`18.70 s`) and `energy_elim` (`32.98 s`) exceed the `12 s` baseline cap (99.4% of wall time runs ~320–640 bit-prefix order VCs *twice* in `Certify` + duplicate standalone `Replay`, while `egg` takes `1 ms` and verifying `D_verif` takes `0.09 s`, amortizing across multi-property verification suites).
4. **DO NOT claim** 4-state Verilog (`X/Z`) equivalence, sequential retiming equivalence, unconstrained associative-commutative (AC) equality saturation, or superiority over untested solvers/tools (Bitwuzla, Boolector, JasperGold, VC Formal). Always state **post-reset two-state cycle equivalence under a locked register map with Yosys `0.70+post` and Z3 `5.1.0`**.
5. **DO disclose** the `default-first` portfolio accounting on `fir`/`fir6` (charging both `cfg_default` and timed-out `cfg_stbv_noincr` yields `13.155 s` / `14.102 s`, as reported in `phase2_egraph/results.md` lines 120–131) and the live `task_b_fifo16x16` cold-start branch omission (verified offline 0-API-call as `3/3` proof-backed).
