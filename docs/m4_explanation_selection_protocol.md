# Frozen Protocol: M4 Dependency-Aware Explanation Selection Ablation

## 1. Research Question and Positioning

This is a separately frozen M4 ablation testing P3 §IV's second research hypothesis:

> When multiple valid proofs exist for the same scoped monitor equivalence under the current guard, does selecting proofs with **fewer dependencies / broader static guard generality** (rather than Egg's default shortest-step rewrite or Z3's default UNSAT core) reduce **future proof invalidations** and **reproof counts** across subsequent guard transitions — **without** using any future-guard knowledge or grading oracle? And does a matched `ordinary_lazy_mincore` comparator achieve the same reduction?

## 2. Static Generality Cost Function (Zero Future-Guard / Zero Oracle Knowledge)

Every ground equality dependency $d = (\text{typed\_left}, \text{typed\_right})$ is scored **purely statically** from its bit-vector operator, declared unsigned width $w$, and literal constant (never inspecting future guards or oracle labels):

- **0 ground dependencies (pure 23-rule algebraic proof):** cost = `0.0` bits (guard-independent; never invalidates under any feasible guard).
- **Exact per-variable joint static specificity (zero future-guard knowledge):**
  - For each single-variable unsigned comparison equated to `true` or `false` on variable $v$ of width $w$ ($D_v = 2^w$), compute its exact allowed subset $S(d) \subseteq [0, D_v - 1]$ (an exact interval or interval complement) and **intersect** all constraints on the same variable $v$: $S_v(D) = \bigcap_{d \text{ on } v} S(d)$.
    - Example (16-bit `data_n`, $D=65536$): `{(ult data_n 12), (ult data_n 16)}` intersects to $[0, 11]$ ($|S_v|=12$, specificity $-\log_2(12/65536) = 12.41$ bits), strictly broader than `{(ult data_n 8)}` ($[0,7]$, $13.00$ bits) and `{(eq data_n 4)}` ($[4,4]$, $16.00$ bits).
    - Example (5-bit `fill_count`, $D=32$): `{(ule fill_count 16), (ult fill_count 20)}` intersects to $[0, 16]$ ($|S_v|=17$, specificity $0.91$ bits), strictly broader than `{(eq fill_count 8)}` ($[8,8]$, $5.00$ bits).
    - Width tautology `(ule m_data 255) = true`: $|S_v|=256$, specificity `0.00` bits.
  - Across distinct variables $v$, sum $-\log_2(|S_v(D)| / D_v)$ (exact joint log-selectivity under uniform independent inputs).
  - For cross-variable relational equalities (`atom1 = atom2` or `atom1 = (not atom2)`): add a deterministic static relational specificity cost (`min(w, 16)` bits for `eq`-vs-`eq`, `12.5` bits for `ult`/`ule` relational equivalence).
  - **Ranking tuple (lexicographic, smaller is better):** `(round(joint_specificity_bits, 6), len(D))`. Thus 0-dependency algebraic proofs `(0.0, 0)` always win; strictly broader joint domains always beat narrower or point-pinned domains; and among equal joint domains, fewer distinct dependencies win.

## 3. Selection Policy and Matched Budget

Both `egg_demand_dep_aware` and `ordinary_lazy_mincore` share the **exact same** candidate source (`INITIAL_SAMPLES=64`, `SAMPLE_SEED=0x69980004`), CEGAR budget (`MAX_DEMAND_ROUNDS=4`), and selection probe budget (`MAX_SELECT_PROBES=4` per proved pair):

1. **Zero-dependency probe (Tier 0):** Check if `L` and `R` can be proved with **0** ground rules (pure 23 pattern rules for Egg; empty assumptions for `ordinary_lazy_mincore`). If so, immediately store the guard-independent 0-dependency certificate (0 typed obligation queries!).
2. **Initial speculative proof + greedy specificity-ordered pruning (within `MAX_SELECT_PROBES=4`):**
   - Run speculative planning over all candidates `C` to obtain an initial candidate proof using set $U \subseteq C$ (and run CEGAR if any used candidate certifies `sat`).
   - While probes remain and $U \neq \emptyset$: select the highest-specificity (most brittle) candidate $d^* = \arg\max_{d \in U} \text{cost}(d)$ not yet probed, and re-plan with $C \setminus \{d^*\}$ (purely speculative — **0 extra SMT queries** if the probe fails to merge!).
   - If an alternative candidate derivation using $U'$ merges with $\text{Cost}(U') < \text{Cost}(U)$, certify $U'$ (on-demand QF_BV XOR) and replace the incumbent proof with $U'$ (re-checking independence via `ProofStore.add` / `CoreStore.add`).
   - Only the final selected proof (verified by exact-width QF_BV UNSAT + independent replay) is committed to the trusted store.
3. **Dependency-aware historical lookup:** When multiple historical paths connect `L` and `R`, rank paths by `(total_static_cost, distinct_dep_count, hop_count, entry_id)` instead of pure `hop_count`.

## 4. Workloads

Evaluated on both (A) all frozen workloads to verify zero regression and (B) a predeclared multi-proof migration suite (`selection_suite`, 24 requests across 4 realistic scenarios built from archived Frame `data_last` and 16×16 FIFO stall monitor formulas):

- **Scenario S1 (`guard_independent_vs_shortcut`, 6 reqs):** `L = (or (and (eq data_n 4) P) (and (not (eq data_n 4)) P))`? Wait — uses only the 23 locked rules: `L = (and (or (eq data_n 4) (or m_valid (not m_valid))) P)` vs `R = P` across `N = 4 → 5 → 6 → 7 → 8 → 9`. At `N=4`, `(eq data_n 4)=true` gives a 3-step shortcut (1 narrow dep), whereas `(or m_valid (not m_valid)) => true` gives a 4-step **0-dependency** algebraic proof that survives ALL 5 subsequent guards with **0 invalidations and 0 reproofs**.
- **Scenario S2 (`point_eq_vs_broad_threshold`, 6 reqs):** `L = (and (or (eq data_n 4) (and (ult data_n 12) (ult data_n 16))) P)` vs `R = P` across `N = 4 → 5 → 6 → 7 → 8 → 12`. Shortest-step picks 1-fact `(eq data_n 4)=true` (breaks at `N=5`); dependency-aware selection prunes `(eq data_n 4)` (cost `16.0`) and selects broader `(ult data_n 12)` & `(ult data_n 16)` (surviving `N=5,6,7,8` and cleanly triaging `weakened` at `N=12`).
- **Scenario S3 (`narrow_vs_wide_threshold_pair`, 6 reqs):** `L = (and (or (ult data_n 8) (and (ult data_n 12) (ult data_n 15))) P)` vs `R = P` across `N = 4 → 5 → 8 → 9 → 11 → 12`. Shortest-step picks narrow `(ult data_n 8)` (breaks at `N=8` and forces reproof); dependency-aware selection picks wider `(ult data_n 12)` & `(ult data_n 15)` (surviving `N=5,8,9,11` with 0 invalidations until true `weakened` at `N=12`).
- **Scenario S4 (`fifo16x16_multi_path_migration`, 6 reqs):** On the 16×16 FIFO stall monitor, `L = (and (or (eq fill_count 8) (and (ule fill_count 16) (ult fill_count 20))) M_stall)` vs `R = M_stall` across `fill_count = 8 → 10 → 12 → 16 → 17 → 20` (tests point-equality vs capacity-16 threshold across disjoint guards + true weakened at 17 and 20).

## 5. Arms, Repeats, and Acceptance Criteria

Compare 5 arms across **5 interleaved repeats** (median/IQR inclusive wall time, persistent Rust worker for Egg arms so transport cost does not obscure selection cost):
1. `egg_demand_shortest` (baseline demand-driven Egg, shortest-step)
2. `egg_demand_dep_aware` (demand-driven Egg + dependency-aware explanation selection)
3. `ordinary_lazy_default` (baseline demand-driven ordinary/core)
4. `ordinary_lazy_mincore` (demand-driven ordinary/core + matched static-specificity core minimization)
5. `smt_subscope` (direct incremental QF_BV SMT reference)

**Acceptance criteria:**
- 100% oracle agreement, 0 false equivalences, 0 infeasible-as-equivalent, 100% independent proof replay.
- Zero proof-coverage regression on frozen workloads (`portfolio-09`, `ladder`, `matrix`).
- Quantify honestly: future invalidations, reproof count, stored dependency count & static generality cost, total typed queries, and inclusive median/IQR wall time — explicitly attributing any shared gain with `ordinary_lazy_mincore` to static dependency-aware minimization rather than Egg exclusivity.
