# COMS 6998 Final Report — Master Handoff & Agent Blueprint (Team B5)

> **Purpose of this document:** Single-entrypoint technical handoff, complete empirical evidence map (M1 → M2 → M3 → M4 → Phase 1/1.5/2 Verification-Aware Proof-Carrying RTL Rewriting), script & reproduction guide, and section-by-section blueprint mapped directly onto the official **COMS 6998 Final Paper `IEEEtran` template**.

---

## 0. Critical Onboarding for the Writing Agent (Read First)

### 0.1 Submission Specifications & Exact File Naming (CourseWorks)
- **Team ID & Authors:** Group **B5** — **Chiyu Chen** (`cc5583`), **Mingyuan Zheng** (`mz3143`), **Yiwen Chen** (`yc4653`)
- **Course:** COMS 6998: AI-Native Computing (Fall 2026), Department of Computer Science, Columbia University
- **Deadline:** **Friday, December 18, 2026, 11:59 PM ET**
- **Required Deliverables (exact `[Team ID]_[item]` naming):**
  1. `B5_poster.pdf` *(Completed — `poster/COMS6998_B5_Poster.pdf` on branch `p4`, 36"×48" Portrait IEEE format)*
  2. **`B5_report.pdf`** — **8 to 10 pages** in `IEEEtran` (`[conference,10pt,letterpaper]`), **excluding** `References` and the `Artifact Appendix` (Artifact Appendix is at most 2 additional pages). Figures and tables in the main body count toward the 8–10 page limit. Must also include `Individual Contributions` and `AI Use Statement`.
  3. **`B5_code.zip`** — Separate code archive with a top-level `README.md` covering environment setup, a single-command smoke test, and commands to reproduce the central results.
  4. **`B5_website.zip`** — Project website folder with `index.html` at the top level (academic project page style).

### 0.2 Git Branch Topology (IMPORTANT: Checkout `p4` for Complete Code & Receipts!)
Because experimental phases were isolated in branches to protect frozen baselines:
- **`origin/p4` (Primary Cumulative Branch — CHECK OUT THIS BRANCH FIRST: `git fetch origin && git checkout p4`)**:
  Contains the **entire end-to-end codebase, raw JSON/CSV receipts, audits, figures, and poster**:
  - **Phase 2 Automated Proof-Carrying Egg RTL Rewriter (`9b40775ca`)**: `verif_rtl_rewrite/phase2_egraph/`
  - **Phase 1 & Phase 1.5 Feasibility Probes & De-Biased Gates (`7d50152f1`)**: `verif_rtl_rewrite/` and `verif_rtl_rewrite/phase1_5/`
  - **M4 Stages 0–3 Proof-Carrying Soundness Engine (`faa1e0b7e`, `11698f2fe`)**: `docs/m4_*.md`, `scripts/*m4*`, `scripts/egg_demand_proof.py`, `egraph/src/bin/egg_demand_planner.rs`, `egraph/src/bin/egg_persistent_worker.rs`, `results/milestone4/`
  - **M3 Scoped Proof Reuse & P3 Report (`58bb821b4`)**: `docs/report/milestone3/`, `docs/egg_dependency_*.md`, `scripts/egg_dependency_reuse.py`, `results/milestone3/`
  - **Final Academic Poster & Vector Figures**: `poster/` (`COMS6998_B5_Poster.pdf`, `COMS6998_B5_Poster.md`, `figures/fig1_architecture.pdf`, `figures/fig2_results.pdf`)
  - **Final Report Handoff Package**: `FINAL_REPORT_HANDOFF.md` and `final_report_package/`
- **`origin/main`**: Contains this root handoff package plus M1–M2 (`P2`) historical `test2` (Controller monitor B/C retest) and `test3` (offline FIFO witness diagnostic) documentation (`docs/PROJECT_STATUS.md`, `docs/HANDOFF.md`).

### 0.3 Companion Files in `final_report_package/`
1. `final_report_package/ALL_RESULTS_AND_ANALYSIS.md` — Master quantitative tables, exact commit/SHA-256 provenance, M1→Phase 2 narrative synthesis, negative findings, and "Do Claim vs. Do Not Overclaim" rules.
2. `final_report_package/SCRIPTS_AND_REPRODUCIBILITY.md` — Complete inventory of scripts, smoke tests, central-result reproduction commands, standalone proof-replay commands, and `B5_code.zip` README template.
3. `final_report_package/B5_report_template.tex` & `final_report_package/IEEEtran.cls` — Ready-to-compile LaTeX skeleton matching the official COMS 6998 Final Paper PDF template, **pre-populated with Team B5 metadata, pre-filled `Table I (Resource Budgets)`, verified `booktabs` result tables, bibliography, and pre-filled `Artifact Appendix (A–F)`**.

---

## 1. Overarching Paper Narrative (Unifying M1–M4 + Verification-Aware RTL Rewriting)

A top-scoring systems/EDA paper turns negative findings into the exact empirical motivation for its breakthrough mechanism. Our semester-long investigation tells one cohesive, falsifiable story:

1. **Empirical Diagnosis on Control-Plane RTL (M1–M4):** We initially studied whether E-graph semantic feedback improves LLM-in-the-loop RTL verification (stimulus generation, assertion/monitor synthesis, and scoped monitor maintenance across Arbiter, Controller, SPI, I²C, AXI FIFO, and Frame Length Adjuster). Across **264 offline revision requests**, **18,160 simulation snapshots**, and **24 live `gpt-6.1-sol` calls** (6 in M2 + 18 in M4), we found a **dual raw ceiling**: bit-vector SMT (`QF_BV`) already solves control-plane obligations in **60–350 ms**, ordinary UNSAT-core minimization matches E-graph query reductions, and unaided `gpt-6.1-sol` qualifies **6/6** monitor revisions on attempt 1 (and tied `11/12` fault types in M2).
2. **Engineering the Low-Overhead Proof-Carrying Engine (M3–M4):** While diagnosing why E-graph pipelines lagged raw/ordinary baselines in wall time and tokens, we solved three core systems bottlenecks:
   - *Demand-driven obligation certification* (certifying only proof edges actually used rather than eager saturation facts) cut cold-start typed SMT queries from **399 → 2 (−99.5%)** on `portfolio-09` and fact queries from **476 → 26 (−94.5%)** on the 224-request matrix;
   - *A persistent JSON-lines Rust `egg` worker* eliminated a recurring ~200 ms per-process `quanta` TSC timer calibration penalty, accelerating 33-call matrix execution from **7,381.9 ms → 831.7 ms (8.88×)** with byte-identical proof stores;
   - *Static interval-specificity selection* cut cross-guard reproofs **5 → 1 (−25% checks)**, and *concise localized proof feedback* eliminated M3's live prompt token bloat from **+199.5% down to +1.72%**.
3. **Pivoting to Where Formal Verification Actually Breaks — Word-Level Datapath RTL (Phases 1, 1.5, and 2):** Guided by instructor feedback and our control-plane ceiling evidence, we targeted **16- to 32-bit arithmetic datapaths and arithmetic-gated FSMs**, where `yosys-smtbmc` bit-blasts word-level multipliers (`$mul`) into intractable CNF clause networks (`> 12 s` timeouts). Crucially, rewriting $D_{\text{raw}} \mapsto D_{\text{verif}}$ creates a **Formal Trust Gap**: proving global equivalence ($D_{\text{raw}} \equiv D_{\text{verif}}$) via a monolithic miter times out on the *exact same multipliers*.
4. **Gated Four-Regime Discovery & End-to-End Breakthrough:** Through pre-registered `NO-GO` gates in Phase 1 (75 runs) and Phase 1.5 (removing isomorphic reference-spec bias and enforcing a dual-encoding solver portfolio `cfg_default` + `cfg_stbv_noincr`), we proved that classical gate synthesis (Yosys `alumacc`+ABC) already handles constant multipliers (`1.193 s`), and **merely reducing multiplier count while leaving wide nonlinear products in the active cone (e.g., $a^2-b^2 \mapsto (a+b)(a-b)$ or 4→3 complex multiply) still times out in BMC**. Breakthrough speedups occur specifically in **Regime IV (nonlinear predicate elimination and zero-factor annihilation exposure)**: our automated proof-carrying RTL rewriter closes **15/15** W32 unbounded proofs (`BMC-8 + k-induction`) vs. **0/15** across all four classical baselines—achieving **0.602 s (≥19.95×)** on `alias`, **1.151 s (≥10.42×)** on 4-tap `fir`, and **2.100 s (≥5.71×)** (`2.461 s` unbounded) on a **hash-frozen unseen 6-tap FIR holdout (`fir6`)**, backed by **4,839 local + 135 endpoint standalone-replayed Z3 CLI obligations** and **10/10 rejected negative controls**.

---

## 2. Section-by-Section Blueprint Mapped to the Official Final Paper Template

Target total main-paper length: **9.0–9.5 pages** (strictly within **8–10 pages**, excluding References and the ≤2-page Artifact Appendix).

### Title & Abstract (~0.35 page, strictly 150–200 words)
- **Recommended Title:** *Proof-Carrying Word-Level E-Graph Rewriting for Formal RTL Verification: From Control-Plane Ceilings to Unbounded Datapath Proofs*
- **Ready-to-Use Draft Abstract (184 words — meets every template prompt):**
  > Formal verification of synthesizable Register-Transfer Level (RTL) designs frequently stalls on wide arithmetic datapaths because bit-blasting word-level multipliers destroys algebraic structure. Conversely, our systematic evaluation across 264 monitor-revision tasks and 24 live LLM trials shows that on small control-plane RTL, direct bit-vector SMT (`60–350 ms`) and unaided LLMs (`6/6` first-attempt qualification) already reach a practical ceiling. We ask: *when and how can word-level E-graph rewriting accelerate formal RTL property verification without trusting speculative search or relying on global equivalence checks that time out on the same arithmetic?* We present a cycle-locked, proof-carrying word-level RTL rewriting framework that pairs an untrusted persistent Rust `egg` planner (`8.88×` faster via amortized timer calibration; `−94.5%` to `−99.5%` fewer cold SMT checks via demand-driven certification) with exact-width local Z3 proof decomposition and out-of-process Yosys/Z3 CLI replay. Across five 32-bit datapath families under a dual-encoding Yosys/Z3 baseline portfolio (`12 s` cap), all four classical baselines close `0/15` unbounded proofs, whereas our automated pipeline closes `15/15` unbounded proofs—reducing `alias`, `fir`, and a held-out 6-tap `fir6` to `0.60–2.46 s` (`≥5.71×–19.95×`). Speedups require eliminating active-cone nonlinearity rather than merely reducing multiplier count, and guarantees are scoped to post-reset two-state semantics.

### Section I. Introduction (~1.1 pages)
- **Context and problem:** Modern digital IC verification combines simulation monitors with formal bounded model checking (BMC) and $k$-induction (`yosys-smtbmc`). While control-plane FSMs verify quickly, arithmetic datapaths and datapath-gated controllers suffer exponential bit-blasting blowup.
- **Gap (with concrete measurements):** (1) Prior AI-in-the-loop E-graph attempts on control-plane IPs hit a raw ceiling (M2 Controller tied at `11/12` fault types with `+8.29%` more tokens; M3 naive proof prompts caused `+199.5%` token bloat); (2) PPA-oriented RTL E-graph optimizers (*ROVER*, *ASPEN*) optimize silicon gates without standalone formal proof certificates; (3) **The Formal Trust Gap**: rewriting $D_{\text{raw}} \mapsto D_{\text{verif}}$ requires proving $D_{\text{raw}} \equiv_{\text{cycle}} D_{\text{verif}}$, yet a global miter times out (`> 12 s`) on the very multipliers being simplified.
- **Research question and falsifiable claim:** *Can demand-driven, cycle-locked word-level E-graph rewriting automatically synthesize certified RTL surrogates $D_{\text{verif}}$ that reduce end-to-end bounded and unbounded formal verification time by $\ge 5\times$–$10\times$ over a dual-encoding classical Yosys/Z3 portfolio on wide arithmetic RTL?*
- **Approach and headline results:** Summarize the partitioned planner/certifier pipeline, M4 engine numbers, and Phase 2 W32 results (`15/15` closed unbounded proofs vs `0/15` baselines, `4,974` replayed Z3 CLI VCs, `10/10` negative controls).
- **Contributions (3 crisp bullets matching template):**
  1. *Empirical Four-Regime Characterization:* Across 264 control-plane obligations, 24 live LLM calls, and 400+ datapath formal runs with pre-registered `NO-GO` gates, we isolate where E-graphs hit ceilings (control logic, constant products, area-only polynomial rewrites) versus where they unlock unbounded proofs (nonlinear predicate removal and zero-factor exposure).
  2. *Low-Overhead Proof-Carrying Engine & RTL Rewriter:* We design an untrusted persistent Rust `egg` planner (`8.88×` worker speedup) coupled with demand-driven exact-width Z3 VC certification (`−94.5%` to `−99.5%` cold checks), bit-prefix order / odd-unit local proof schemas, cycle-locked Verilog synthesis, and out-of-process CLI replay.
  3. *De-Biased End-to-End Evaluation with Held-Out Generalization:* Against four dual-encoding Yosys/Z3 baselines on non-isomorphic properties, we demonstrate `15/15` W32 unbounded proofs (including an unseen 6-tap FIR holdout and a 16×16 FIFO monitor holdout) and transparently analyze upfront bit-prefix proof amortization.

### Section II. Background and Motivation (~1.2 pages)
- **Word-Level E-Graphs vs. Bit-Blasting SMT:** Explain why $W \times W$ multipliers generate $O(W^2)$ coupled carry-chain clauses in `QF_BV` bit-blasting, blinding CDCL SAT solvers to word-level ring units, monotonicity, and carry-preserving factoring.
- **Motivating Evidence 1 (Control-Plane Raw Ceiling & Cold-Proof Bottlenecks in M2–M3):** Cite M2 Controller B/C tie (`11/12` fault types, `123,663` vs `133,915` tokens), M2 `test3` FIFO cold check (`4.478 ms` Z3 vs `~235 ms` inclusive `egg` subprocess penalty), and M3 `portfolio-09` (`399/410` eager typed SMT checks spent before the first proof; `+199.5%` live token bloat).
- **Motivating Evidence 2 (Two Formal Benchmarking Pitfalls Discovered in Phases 1 & 1.5):**
  1. *Isomorphic Reference Bias:* Comparing a rewritten DUT against a structurally identical factored reference monitor measures trivial syntactic cancellation rather than property verification.
  2. *Solver-Encoding False Timeouts:* Yosys's default uninterpreted-state SMT export (`write_smt2`) timed out (`> 12 s`) on 32-bit saturating MAC, whereas bit-vector state export (`write_smt2 -stbv` + `--logic QF_BV --noincr`) solved Raw in **`0.556 s`**. Explain why a simple fix (toggling solver flags or running `z3.simplify(som=True)`) still fails on symmetric FIR and odd-stride ring aliasing (`TIMEOUT > 12 s` across *both* encodings; `SOM-only` incomplete on `5/5` W32 families).

### Section III. Approach (~2.2 pages)
- **III-A. Overview:** Embed **`poster/figures/fig1_architecture.pdf`**. Walk through one concrete example (`alias` at 32 bits: `base + src*{stride_hi,1'b1} == base + dst*{stride_hi,1'b1}` $\mapsto$ `src == dst`) from Yosys RTLIL JSON extraction through untrusted `egg` planning, local LSB-lemma VC generation, `D_verif.sv` emission, standalone replay, and `yosys-smtbmc` unbounded proof.
- **III-B. Key Mechanisms (4 concise sub-mechanisms):**
  1. *Cycle-Locked State-Cut Invariant (Zero Retiming):* State the exact reset, next-state $\delta_i(S,I)$, and output $\lambda_j(S,I)$ equivalence equations over $\mathbb{BV}_w$ and the post-reset 2-state trace transfer guarantee $D_{\text{verif}} \models P \implies D_{\text{raw}} \models P$.
  2. *Verification-Complexity Shared-DAG Extraction:* Contrast PPA gate-area cost against $c(\texttt{mul}_w) = 16 + w^2$ vs. $c(\texttt{op}_w) = 1 + w$ deduplicated across bundled state/output roots (`Bag` cost function in `engine/src/main.rs`).
  3. *Demand-Driven Local Exact-Width Proof Schemas:* Detail planner/authority isolation (`cand-` vs certified store), CEGAR pruning of SAT candidates, and the three non-polynomial proof schemas: (i) carry-preserving signed extension lift ($W+1 < 2W+1$), (ii) modular odd-unit cancellation via $W$ least-set-bit preservation lemmas in $\mathbb{Z}_{2^W}$, and (iii) $W$-step bit-prefix multiplication order induction with algebraically verified inverse abstraction (`order_proof.py`).
  4. *Interval-Specificity Proof Selection & Concise LLM Localization:* Per-variable unsigned interval intersection (`egg_explanation_selection.py`) to avoid brittle point-equality dependencies, and 2-step / 48-char localized feedback (`egg_m4_concise_feedback.py`).
- **III-C. Implementation:** Document Yosys `0.70+post` RTLIL JSON frontend (`rtl_ir.py`, ~270 LoC), persistent JSON-lines Rust `egg 0.11.0` workers (`egg_persistent_worker.rs` & `phase2_egraph/engine/src/main.rs`, ~336 LoC), Z3 `5.1.0` batch certifier & shared-wire Verilog emitter (`rewriter.py`, ~326 LoC, explicitly rejecting literal `(assert false)`), and out-of-process `replay_checker.py`.

### Section IV. Experimental Methodology (~1.2 pages)
- Cover **Workloads** (M3/M4 264-request corpus + 16×16 FIFO holdout + 18 live `gpt-6.1-sol` calls; Phase 1/1.5/2 16/24/32-bit synthesizable datapaths + hash-frozen 6-tap `fir6` holdout), **Baselines** (4 dual-encoding RTL baselines `Raw`, `Yosys-Word`, `Yosys-ABC`, `Global-EC` + M4 `ordinary_lazy_triage`, `ordinary_lazy_mincore`, `smt_subscope`, `smt_xor_only`, and exact-cut `SOM-only`), **Metrics**, **Platform** (macOS `26.6.2` arm64, Apple Silicon, Yosys `0.70+post`, Z3 `5.1.0`, Rust `1.99.0`/`egg 0.11.0`, Verilator `5.050`, Icarus `12.0`), **Runs & Statistics** (3× serial rotated W32 repeats & 5× interleaved M4 repeats, median/IQR, 12 s censored cap), and include **`Table I (Resource Budgets)`** (pre-filled in `B5_report_template.tex`!).

### Section V. Evaluation (~2.4 pages)
Organize around explicit evaluation questions with complete self-contained captions:
- **V-A. Main Results (Four-Regime Taxonomy & W32 End-to-End Proofs):** Include the Four-Regime Table (Phases 1 → 1.5 → 2) and the W32 End-to-End Table (`15/15` closed unbounded proofs vs `0/15` baselines; `alias` `0.602 s` [`≥19.95×`], `fir` `1.151 s` [`≥10.42×`]) + **`poster/figures/fig2_results.pdf`**.
- **V-B. Ablation Study:**
  1. *Demand-Driven vs. Eager Certification & Matched Ordinary-Lazy (M4 Stage 0):* `399 → 2` cold checks (`portfolio-09`), `476 → 26` fact checks (`matrix`); honestly attribute cold-query savings to on-demand certification since `ordinary_lazy_triage` matches query counts (`13 / 21 / 53 / 36`) at lower wall time (`358.9 ms` vs `831.7 ms`).
  2. *Persistent Worker vs. Per-Request Subprocess (M4 Stage 1):* `7,381.9 → 831.7 ms` (`8.88×`) on `matrix`, micro-timing isolation of `~200.3 ms` first-call `quanta` TSC calibration vs `~3.0 ms` OS spawn.
  3. *Dependency-Aware Selection & Concise Live LLM Feedback (M4 Stages 2–3):* `S1..S4` reproofs `5 → 1` (`−25%` checks); live `gpt-6.1-sol` token bloat `+199.5% → +1.72%` (`5,830 / 5,906 / 5,930` tokens, `6/6` Pass@1).
  4. *Solver-Encoding Portfolio & Exact-Cut SOM-Only Ablations:* Phase 1.5 `satmac` `TO → 0.556 s` diagnostic; Phase 2 exact-cut `SOM-only` incomplete on `5/5` W32 families (`2/4, 5/7, 5/8, 2/4, 2/4`).
- **V-C. Held-Out Evaluation:** Report both pre-registered holdouts: (1) **`fir6` (6-tap signed symmetric FIR, frozen `holdout.sha256` before Step A)**: `6 → 3` multipliers, `2.100 s` BMC-8 (`≥5.71×`), `2.461 s` closed unbounded proof (`3/3` vs `0/3` baselines); (2) **`fifo16x16_holdout` (16-entry × 16-bit FIFO stall monitors)**: `735 → 39` typed checks (`−94.7%`), `16/16` oracle match, disclosing `F15` distributive solver-only fallback (`9/10` proof-backed).
- **V-D. Sensitivity, Stage-by-Stage Overhead, and Soundness Audit:** 16/24/32-bit scaling analysis + W32 Stage Breakdown Table (`egg` `1 ms`, pure `D_verif` `SMTBMC` `0.074–1.706 s`, vs `8.97–16.44 s` `Certify` + duplicate `9.57–16.33 s` `Replay` on `scale_cmp`/`energy_elim` and multi-property amortization) + Soundness Audit (`4,839` local + `135` endpoint CLI VCs, `3,960` Icarus cycles, `10/10` directed negative controls).

### Section VI. Related Work (~0.75 page)
- Group by 4 themes: (1) *E-Graph RTL Datapath Optimization for PPA* (*ROVER* [TCAD'24], *ASPEN* ['25], *e-boost* [ICCAD'25], *SmoothE* [ASPLOS'25]); (2) *Word-Level Hardware Equivalence & Conditional E-Graphs* (*Coward et al.* [FMCAD'23], *BoolE* [DAC'25], *Colored E-Graphs* ['23], `egg` [POPL'21]); (3) *Open-Source Formal RTL Verification & Bit-Vector SMT* (Yosys/SMTBMC, Z3 `QF_BV`); (4) *LLMs for Hardware Verification* (*CVDP* ['25], *ChipNeMo* ['23]).

### Section VII. Discussion and Conclusion + Required Back-Matter (~0.75 page + References + ≤2-page Artifact Appendix)
- **Limitations:** Post-reset 2-state cycle equivalence (excludes 4-state `X/Z` propagation and sequential retiming), flat single-posedge-clock RTLIL subset, domain-scoped structural rule templates + greedy shared-DAG approximation, `default-first` portfolio accounting (`both-attempts` on FIR adds 12 s), Apple Silicon Z3 `5.1.0` scope (no Bitwuzla/Boolector or commercial formal tools), and live `fifo16x16` cold-start branch disclosure.
- **Takeaways & Conclusion:** State the general design principle (eliminate active-cone nonlinearity or expose zero-factor annihilation; pair untrusted algebraic search with local exact-width CLI proof certificates) and 3 concrete future directions (cached parameterized $W$-bit lemma libraries, Z3-gated *ASPEN*-style LLM rule synthesis, sequential retiming & Bitwuzla integration).
- **Individual Contributions & AI Use Statement:** Required by template (draft provided in `B5_report_template.tex`).
- **Artifact Appendix (A–F, ≤2 pages):** Fully drafted in `B5_report_template.tex` and `SCRIPTS_AND_REPRODUCIBILITY.md`.
