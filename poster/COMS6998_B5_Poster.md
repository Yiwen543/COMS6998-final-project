# Proof-Carrying Word-Level E-Graph Rewriting for Formal RTL Verification
### From Control-Plane Ceilings to Unbounded Datapath Proofs via Certified Nonlinear Elimination

**Chiyu Chen** (`cc5583`) · **Mingyuan Zheng** (`mz3143`) · **Yiwen Chen** (`yc4653`)  
Department of Computer Science, Columbia University · **COMS 6998: AI-Native Computing (Fall 2026) — Group B5**  
*Official Poster Specification: 36" (W) × 48" (H) Portrait · IEEE Conference Typography (Times New Roman / Booktabs) · Fri, Dec 11, Mudd 825*

---

## 1. Motivation & Empirical Diagnosis

Across four project milestones evaluating E-graph-augmented RTL verification (264 archived monitor-revision obligations, 18,160 simulation snapshots, and 18 live `gpt-6.1-sol` trials), we observed a sharp structural divide between **control-plane logic** and **word-level arithmetic datapaths**:

- **The Control-Plane Ceiling (M1–M4):** On small control-plane IPs (Arbiter, Controller, SPI, I²C, 16×16 AXI FIFO, and Frame Length Adjuster), bit-vector SMT (`QF_BV`) discharges property equivalence in **60–350 ms**, ordinary UNSAT-core reasoning matches E-graph query reductions, and unaided `gpt-6.1-sol` qualifies **6/6** monitor revisions on the first attempt. Little wall-clock or Pass@1 headroom remains over raw baselines.
- **The Arithmetic Bit-Blasting Wall:** Conversely, when synthesizable RTL incorporates 16- to 32-bit multipliers (`$mul`), symmetric filter taps, modular ring addressing, or quadratically gated control predicates, `yosys-smtbmc` bit-blasts word-level operators into intractable clause networks—timing out (**> 12 s**) on both bounded model checking (BMC) and unbounded $k$-induction.

**Research Question:** *Can we automatically rewrite synthesizable RTL $D_{\text{raw}}$ via word-level E-graph analysis into a strictly cycle-accurate, independently certified implementation $D_{\text{verif}}$ that unlocks fast bounded and unbounded formal verification where classical RTL synthesis and global equivalence checking time out?*

---

## 2. Academic Background & The Formal Trust Gap

| Line of Prior Work | Primary Target | Limitation for Formal RTL Property Verification |
| :--- | :--- | :--- |
| **PPA-Oriented RTL E-Graphs**<br>*ROVER* [TCAD'24], *ASPEN* [arXiv'25], *e-boost* [ICCAD'25] | Silicon area, delay, and power under commercial ASIC synthesis | Cost models target physical gates rather than SMT clause complexity; transformations emit no standalone machine-checkable equivalence proof. |
| **Word-Level Datapath Equivalence**<br>*Coward et al.* [FMCAD'23], *BoolE* [DAC'25], *Colored E-Graphs* ['23] | Combinational / pipeline miter equivalence ($D_1 \equiv D_2$) | Designed to discharge a specific two-circuit miter, not to synthesize timing-locked verification surrogates $D_{\text{verif}}$ for arbitrary temporal safety specs $P$. |
| **Classical Open-Source Synthesis**<br>Yosys `opt -full`, `wreduce`, `share`, `alumacc` + ABC | Local cell folding and gate-level AIG optimization | Lowers constant multiplications effectively, but cannot factor variable products, lift carry-preserving signed pre-adders, or cancel modular ring units. |

**The Formal Trust Gap:** Substituting $D_{\text{verif}}$ for $D_{\text{raw}}$ when verifying $D_{\text{raw}} \models P$ is sound only if cycle-accurate equivalence $D_{\text{raw}} \equiv_{\text{cycle}} D_{\text{verif}}$ holds. However, on wide arithmetic datapaths, **a monolithic global miter ($D_{\text{raw}} \equiv D_{\text{verif}}$) suffers the exact same bit-blasting timeout as verifying $D_{\text{raw}} \models P$ directly**. Bridging this gap requires decomposing equivalence into small, exact-width local SMT obligations strictly isolated from untrusted E-graph search.

---

## 3. Methodology: Verification-Aware Proof-Carrying Rewriting

### 3.1 Cycle-Locked State-Cut Invariant
We preserve the exact module port ABI, positive clock edge, synchronous reset $\mathcal{R}$, and named state register vector $S = (r_1, \dots, r_m)$ without sequential retiming. Only combinational next-state cones $\delta_i(S, I)$ and combinational outputs $\lambda_j(S, I)$ are lifted into an explicitly width- and sign-tagged bit-vector IR ($\mathbb{BV}_w$). Certifying:
$$\forall i \in [1,m]:\; \mathcal{R} \Rightarrow \big(\delta_i^{\text{raw}} = \mathbf{0} \;\land\; \delta_i^{\text{verif}} = \mathbf{0}\big), \qquad \delta_i^{\text{raw}}(S, I) = \delta_i^{\text{verif}}(S, I), \qquad \forall j:\; \lambda_j^{\text{raw}}(S, I) = \lambda_j^{\text{verif}}(S, I)$$
inductively establishes post-reset two-state trace equivalence $D_{\text{raw}} \equiv_{\text{cycle}} D_{\text{verif}}$, soundly transferring any temporal safety or invariant proof $D_{\text{verif}} \models P \implies D_{\text{raw}} \models P$.

### 3.2 Verification-Complexity Cost Model & Greedy Shared-DAG Extraction
Rather than estimating silicon area, our E-graph extractor penalizes nonlinear bit-blasting complexity while deduplicating shared subterms across bundled state/output roots:
$$c(\texttt{mul}_w) = 16 + w^2, \qquad c(\texttt{op}_w) = 1 + w \quad (\texttt{op} \neq \texttt{mul}), \qquad C_{\text{DAG}}(\mathcal{B}) = \sum_{u \in \text{unique}(\mathcal{B})} c(u)$$

### 3.3 Exact-Width Guarded Rewrites & Local Proof Decomposition
Every candidate rule carries explicit width/sign side conditions so infinite-precision algebra never leaks across modular wraparound boundaries:
1. **Carry-Preserving Signed Pre-Add (`fir`, `fir6`):** `se_{2W+1}(x_i)*se_{2W+1}(c) + se_{2W+1}(x_j)*se_{2W+1}(c)  ↦  se_{2W+1}(se_{W+1}(x_i) + se_{W+1}(x_j)) * se_{2W+1}(c)` ($W+1 < 2W+1$), exposing zero-factor annihilation under antisymmetric inputs ($x_i = -x_j$).
2. **Modular Odd-Stride Ring Unit Cancellation (`alias`):** `(base + src * s == base + dst * s)  ↦  (src == dst)` in $\mathbb{Z}_{2^W}$ when $\text{lsb}(s) = 1$, certified via $W$ local least-set-bit preservation lemmas ($s \cdot \Delta \equiv 0 \pmod{2^W} \iff \Delta = 0$).
3. **Non-Wrapping Monotonic Predicate Elimination (`energy_elim`, `scale_cmp`):** `(ze_K(a)^2 - ze_K(b)^2 >_s 0)  ↦  (a >_u b)` for $K \ge 2W+1$, and `(g * a >_u g * b)  ↦  (a >_u b)` for $g > 0$ at width $\ge W_g + W_a$, certified via $W$-step bit-prefix multiplication order induction without bit-blasting monolithic wide multipliers.

| Rule Family | Exact Side Condition | Local Z3 CLI Proof Decomposition (Why Direct SOM Fails) |
| :--- | :--- | :--- |
| **Carry-Preserving Lift** | `W + 1 < 2W + 1` (signed) | Proves `se(se(x)+se(y)) == se(x)+se(y)` before ring factoring; SOM fails on nested `SignExt`. |
| **Odd Ring Unit Cancel** | `lsb(s) == 1` in $\mathbb{Z}_{2^W}$ | $W$ least-set-bit lemmas prove $s\cdot(x-y) \equiv 0 \iff x = y$ without global $W\times W$ miter bit-blasting. |
| **Bit-Prefix Order** | `K >= W_g + W_x` (no wrap) | $W$-step shift-add prefix induction abstracts intermediate products, avoiding nonlinear `mul` blasting. |

---

## 4. End-to-End Implementation & M4 Soundness Engine

![End-to-End Architecture](figures/fig1_architecture.png)

Our implementation integrates two tightly audited subsystems across `milestone4/demand-driven-proof` (`11698f2fe`) and `milestone4/verif-rtl-rewrite` (`9b40775ca`):

1. **Automated RTL Rewriting & Independent Replay Toolchain:**
   - **Frontend (`rtl_ir.py`):** Invokes Yosys (`read_verilog -sv; hierarchy -check; proc; opt_clean; write_json`) to lock `$dff` state boundaries and encode combinational cones without module-name hardcoding.
   - **Untrusted Planner (`engine/src/main.rs`):** Persistent JSON-lines Rust `egg` worker (fresh E-graph per request; 12-iteration / 20k-node budget) returning candidate DAGs and flat congruence explanations.
   - **Trusted Certifier & Emitter (`rewriter.py`, `order_proof.py`):** Validates every congruence step, emits unsimplified `QF_BV` SMT-LIB VCs (explicitly rejecting literal `(assert false)`), verifies all steps via Z3 CLI, and synthesizes `D_verif.sv` with shared `wire` declarations.
   - **Out-of-Process Auditor (`replay_checker.py`):** Re-elaborates both `D_raw.sv` and `D_verif.sv` from scratch in Yosys, verifies exact SHA-256 reconstruction of `local.smt2`, replays all obligations via standalone Z3 CLI, and checks `verilator --lint-only` plus 264-cycle Icarus simulation per width.
2. **M4 Proof-Carrying Engine Foundations:**
   - **Demand-Driven Proof Construction:** Certifies only obligations along the extracted proof path, reducing cold-start typed SMT checks from **399 → 2 (−99.5%)** on `portfolio-09` and fact checks from **476 → 26 (−94.5%)** on the 224-request matrix with **0** speculative leaks.
   - **Persistent Rust Worker:** Eliminates per-process `quanta` TSC calibration (~200 ms/invocation), accelerating 33-call matrix execution from **7,381.9 ms → 831.7 ms (8.88×)** with byte-identical proof stores.
   - **Interval-Specificity Selection & Concise Live Feedback:** Dependency-aware selection cuts cross-guard reproofs **5 → 1 (−25% checks)**; concise localized feedback eliminates M3 prompt bloat (**+199.5% → +1.72%** tokens vs. Raw on live `gpt-6.1-sol` trials).

---

## 5. Experimental Results & Four-Regime Analysis

### 5.1 Four-Regime Empirical Boundary (Gated Negative-Result Retention)
Strict pre-registered gates in Phase 1 (2/5 passed, **NO-GO**) and Phase 1.5 (removing isomorphic reference-model bias and enforcing a dual-configuration solver portfolio: `cfg_default` incremental uninterpreted-state + `cfg_stbv_noincr` bit-vector-state `QF_BV`; 1/5 passed 5-state prefix gate, **NO-GO**) isolated where word-level E-graph rewriting yields genuine verification speedups:

| Empirical Regime | Representative Workloads | Strongest Classical / Solver Baseline | Rewriting Outcome & Mechanism Diagnosis |
| :--- | :--- | :--- | :--- |
| **I. Small Control-Plane RTL**<br>*(M1–M4: 264 offline + 18 live)* | Arbiter, Controller, SPI, I²C, 16×16 FIFO, Frame | Direct `QF_BV` (`60–350 ms`); `ordinary_lazy` matches query counts | **Raw Ceiling:** Live `gpt-6.1-sol` passes `6/6` on attempt 1 across Raw, Ordinary, and Egg. |
| **II. Constant-Product Datapaths**<br>*(Phase 1: 16/24/32-bit)* | Pipelined MCM (`×3, ×7, ×21`) | Yosys `alumacc + techmap + abc` solves W32 in **1.193 s** (Raw `5.157 s`) | **Classical Synthesis Suffices:** Gate-level constant folding already eliminates `$mul` bottlenecks. |
| **III. Still-Nonlinear Polynomials**<br>*(Phase 1.5: de-biased specs)* | `a²−b² ↦ (a+b)(a−b)`, Gauss 3-mul complex, `(a−b)·g`, Horner cubic | Global-EC closes in **0.10–0.49 s**; Z3 `som=True` closes all state cuts | **Negative Finding:** Reducing `$mul` count while leaving wide nonlinear products in the active cone still times out in BMC-8. |
| **IV. Nonlinear Predicate Removal & Zero-Factor Exposure** *(Phase 2)* | `alias`, `fir`, **held-out `fir6`**, `scale_cmp`, `energy_elim` | All 4 classical arms **TIMEOUT (> 12 s)**; SOM-only incomplete (**5/5**) | **Breakthrough:** Automated E-graph rewriting closes **15/15** W32 unbounded proofs (`0.60–2.10 s` on `alias`/`fir`/`fir6`). |

**Methodological Takeaway & Core Design Principle:** Phase 1.5 diagnostics exposed two evaluation pitfalls: (i) reference monitors structurally isomorphic to the target rewrite manufacture artificial speedups, and (ii) Yosys's default uninterpreted-state SMT export caused false timeouts on saturating MAC (`TIMEOUT → 0.556 s` under `-stbv --noincr`). Eliminating both artifacts shows that **reducing arithmetic area alone ($4 \to 3$ complex multiplies or $a^2-b^2 \mapsto (a+b)(a-b)$) does not accelerate formal verification**; exponential SMT gains emerge specifically when word-level algebra **eliminates nonlinear operators from control predicates** or **exposes exact zero-factor annihilation** under invariant guards.

### 5.2 32-Bit End-to-End Verification & Unbounded Proof Results
All trials run serially on a quiet Apple Silicon macOS host (Yosys `0.70+post`, Z3 `5.1.0`, Verilator `5.050`, Icarus `12.0`), 3 interleaved repeats per cell (median / IQR). Every baseline (`Raw`, `Yosys-Word`, `Yosys-ABC`, `Global-EC`) is credited with the **fastest passing run across both solver configurations** (`12 s` cap each). **Ours** charges the **complete end-to-end wall time**: Yosys frontend + worker startup + Rust `egg` + local Z3 certification + out-of-process CLI replay + Verilog emission + Yosys modeling + `yosys-smtbmc` on implementation-independent properties.

| W32 Workload | `$mul` Cells | Raw / Word / ABC / Global-EC (BMC-8) | Baseline Unbounded | **Ours End-to-End (BMC-8, s)** | **Ours Closed Unbounded (BMC-8 + Ind., s)** | Pure `D_verif` SMTBMC (BMC-8 / Ind., s) | Conserv. BMC-8 Speedup | Exact-Cut SOM Only |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **`alias`** *(odd-stride ring)* | `2 → 0` | TO / TO / TO / TO | `0/3` | **0.602** *(0.106)* | **0.665** *(0.106)* **[3/3]** | `0.074 / 0.073` | **≥ 19.95×** | Incomplete (`2/4`) |
| **`fir`** *(4-tap signed sym.)* | `4 → 2` | TO / TO / TO / TO | `0/3` | **1.151** *(0.052)* | **1.326** *(0.052)* **[3/3]** | `0.798 / 0.178` | **≥ 10.42×** | Incomplete (`5/7`) |
| **`fir6`** *(6-tap unseen holdout)* | `6 → 3` | TO / TO / TO / TO | `0/3` | **2.100** *(0.030)* | **2.461** *(0.027)* **[3/3]** | `1.706 / 0.361` | **≥ 5.71×** | Incomplete (`5/8`) |
| **`scale_cmp`** *(pos. odd gain)* | `2 → 0` | TO / TO / TO / TO | `0/3` | **18.702** *(0.079)* | **18.767** *(0.080)* **[3/3]** | `0.096 / 0.075` | `0.64×`* | Incomplete (`2/4`) |
| **`energy_elim`** *(unsigned sq.)* | `2 → 0` | TO / TO / TO / TO | `0/3` | **32.979** *(0.045)* | **33.045** *(0.044)* **[3/3]** | `0.093 / 0.075` | `0.36×`* | Incomplete (`2/4`) |

*\*Note on censored lower bounds:* Baselines are censored at `12.0 s` (`TO`) without completing BMC-8 or closing unbounded proofs (`0/15`). On `scale_cmp` and `energy_elim`, `Egg` takes **0.001 s** and `SMTBMC` on `D_verif` takes **0.075–0.096 s**; **99.4%** of end-to-end latency is spent running 32-bit bit-prefix order VCs twice (`Certify`: `8.97 s` / `16.44 s`; duplicate standalone `Replay`: `9.57 s` / `16.33 s`), a one-time upfront cost that amortizes across multiple downstream properties.

![Verification Latency, Width Scaling, and M4 Engine Ablations](figures/fig2_results.png)

### 5.3 Stage-by-Stage W32 Latency Decomposition & Soundness Audit

| W32 Workload (BMC-8 Medians, s) | Frontend | Worker + `egg` | Local Certify | Standalone Replay | Verilog Emit | Yosys + SMTBMC | End-to-End Total |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **`alias`** | `0.057` | `0.005` | `0.106` | `0.347` | `0.001` | `0.114` | **0.602 s** |
| **`fir`** | `0.017` | `0.005` | `0.021` | `0.251` | `0.001` | `0.859` | **1.151 s** |
| **`fir6` (Unseen Holdout)** | `0.061` | `0.005` | `0.028` | `0.267` | `0.001` | `1.728` | **2.100 s** |
| **`scale_cmp`** | `0.054` | `0.005` | `8.972` | `9.571` | `0.001` | `0.134` | **18.702 s** |
| **`energy_elim`** | `0.040` | `0.005` | `16.436` | `16.329` | `0.001` | `0.131` | **32.979 s** |

- **Independent Audit & Differential Verification:** Across all 25 generated designs (16/24/32-bit + repeats), standalone CLI replay verified **4,839 local VCs + 135 emitted output/next-state VCs (100% `UNSAT`, 0 `(assert false)` shortcuts)**. All 15 distinct generated modules passed `verilator --lint-only`, **3,960** multi-reset Icarus cycles, **30/30** cover checks, and **30/30** injected output-mutation failures.
- **10/10 Directed Negative Controls Rejected:** Uncertified explanation edge, truncated signed pre-add (`SAT`), signed/unsigned mixing (`SAT`), even modular stride (`SAT`), zero scale (`SAT`), wrapped scale (`SAT`), signed square operand (`SAT`), altered clock edge, lost register, and altered reset value.
- **Scope & Limitations:** Proofs establish **post-reset 2-state cycle equivalence** under a locked register map (4-state `X/Z` propagation and sequential retiming are excluded). E-graph rules use domain-scoped structural instantiation with greedy shared-DAG extraction (`default-first` solver portfolio; Z3 `5.1.0` only, excluding Bitwuzla/Boolector and commercial synthesis).

---

## 6. References

1. S. Coward, E. Morini, B. Tan, T. Drane, and G. A. Constantinides, "Datapath Verification via Word-Level E-Graph Rewriting," * Proc. FMCAD*, 2023.
2. M. Willsey, C. Nandi, Y. R. Wang, O. Flatt, Z. Tatlock, and P. Panchekha, "`egg`: Fast and Extensible Equality Saturation," *PACMPL (POPL)*, 2021.
3. S. Coward, G. A. Constantinides, and T. Drane, "ROVER: RTL Optimization via Verified E-Graph Rewriting," *IEEE TCAD*, 2024.
4. ASPEN Authors, "ASPEN: LLM-Guided E-Graph Rewriting for RTL Datapath Optimization," *arXiv preprint*, 2025.
5. e-boost Authors, "e-boost: Boosted E-Graph Extraction with Adaptive Heuristics and Exact Solving," *Proc. ICCAD*, 2025.
6. E. Singher and S. Itzhaky, "Colored E-Graph: Equality Reasoning with Conditions," *arXiv:2305.19203*, 2023.
