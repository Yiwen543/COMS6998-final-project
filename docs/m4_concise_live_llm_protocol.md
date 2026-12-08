# Frozen Protocol (Draft Pending Live Budget Authorization): M4 Concise Proof-Carrying Live LLM Comparison

> **STATUS:** Offline design + fixture/mock dry-run verified (`0` paid API calls executed). Live API execution is **BLOCKED** pending explicit user authorization of the model, hard USD ceiling, and API key staging.

## 1. Motivation and Lessons from M3 Live Pilot

In M3's 9-response `4→5→4` live pilot (`docs/egg_regression_live_results.md`), all three arms qualified on their first attempt with identical monitor text while Raw / Ordinary / Egg consumed `3,292 / 4,936 / 9,859` tokens. Two design defects caused that uninformative ceiling:
1. **Prompt bloat:** M3 dumped full `bv_` hash tables, 64-char SHA-256 receipt digests, and raw AST rewrite payloads into the Egg prompt (3× Raw tokens).
2. **Task ceiling:** Substituting one literal `(eq data_index data_n)` → `(eq data_index 4)` was trivial for modern models on attempt 1.

M4's Stage 1–2 offline ablations established that `ordinary_lazy` matches or beats `egg_demand` in pure solver speed and query count. Therefore, the **only remaining hypothesis** for live LLM evaluation is:
> On **non-trivial multi-clause scoped monitor revisions**, does **concise, localized proof-carrying feedback** (`egg_demand_concise`: readable failed/used premises + localized subterm rewrite anchor, matched in token budget to `ordinary_lazy_concise`) improve qualification rate, repair rounds, or token efficiency over `raw` and `ordinary_lazy_concise`? If all three tie, report the limit honestly.

## 2. Three Matched Feedback Arms (Strict Token Parity)

Every arm receives the exact same task spec, DSL grammar, current guard, and authoritative fresh typed directional oracle verdict (`relation` + minimal concrete counterexample witness over referenced signals only):

1. **`raw`:** Authoritative directional relation + concrete SAT witness only.
2. **`ordinary_lazy_concise`:** `raw` + concise readable list of **only** the actual active/failed core premises from `ordinary_lazy_mincore` (e.g., `["(ult data_n 8) = true [SAT under (eq data_n 8)]"]`) — **no** raw `bv_` hash tables, **no** SHA-256 digests, **no** full fact forest!
3. **`egg_demand_concise`:** `raw` + concise readable `proof_id`, **only** the actual used/failed premises from `egg_demand_dep_aware`, plus at most 3 human-readable localized subterm rewrite anchors (mapping `bv_` atoms back to readable typed expressions, e.g. `rule=and-true-left at (and true ...)`, `step_count=4`) — capped to keep prompt length within **≤ +15%** of `ordinary_lazy_concise`!

## 3. Non-Trivial Pre-Registered Task Suite (2 Tasks × 3 Stages = 6 Stages/Arm)

All trials are pre-registered in full; **no trial may be dropped if attempt 1 succeeds**:

- **Task A (`frame_multi_clause_scope_refactor`, 3 stages: `N=4 → N=8 → N=4`):**
  Starting from the archived `data_last` reference, maintain a simplified monitor under the active guard `G` subject to **simultaneous** syntactic refactor constraints that eliminate ALL `data_n` comparisons from the monitor body while preserving exact two-state alarm equivalence under `G` (at `N=4`, `data_n <= 4` and `data_index <= 4` collapse one branch; at `N=8`, the `N=4` branch becomes **unsound** because `data_index == 8` is now reachable and `data_n <= 4` is false; returning to `N=4` tests safe reuse vs stale `N=8` carry).
- **Task B (`fifo16x16_stall_capacity_holdout`, 3 stages: `fill_count=8 → fill_count=16 → fill_count=17`):**
  On the P3-reserved **16-entry × 16-bit AXIS FIFO** stall-hold + capacity monitor, maintain a guard-specialized monitor eliminating all `fill_count` comparisons from the body under `G` while preserving exact two-state alarm semantics across `fill_count = 8` (mid-depth), `16` (exact capacity boundary where `wr_ptr == rd_ptr` becomes active and `fill_count < 16` turns false!), and `17` (overflow boundary where `(ugt fill_count 16)` turns true and collapses the entire monitor to `true`!).

## 4. Proposed Hard Live Budget & Stopping Rules (Pending Authorization)

- **Arms:** 3 (`raw`, `ordinary_lazy_concise`, `egg_demand_concise`), rotated per stage
- **Stages:** 6 per arm (`3` Frame + `3` FIFO 16×16), max `3` attempts per stage (early-stop stage on independent oracle + style qualification)
- **Maximum API responses:** `3 arms × 6 stages × 3 max attempts = 54` responses max (expected `18–30`)
- **Per-response output cap:** `max_output_tokens = 2048` (structured JSON `{"monitor": "..."}`)
- **Hard USD ceiling:** proposed **$5.00 USD** total (fail-closed ledger before dispatch; unknown/failed usage retains conservative reservation)
- **Grading:** 100% independent fresh typed directional Z3 `QF_BV` oracle + deterministic syntactic constraint checker; candidate output never grades itself.
- **No RTL edits, no external tools, no key plaintext in chat or git.**
