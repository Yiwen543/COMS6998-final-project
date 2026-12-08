# Milestone 4 · Stage 3: Concise Proof-Carrying Live LLM Comparison Results

## 1. Provenance, Budget, and Independent Audit

- **Model & provider:** OpenAI Responses API, `gpt-6.1-sol`, `reasoning_effort = "low"`, `max_output_tokens = 2048`
- **Protocol:** `docs/m4_concise_live_llm_protocol.md`
- **Raw receipts:** `results/milestone4/concise-live-gpt61sol-low/`
  - `config.json` SHA-256: `779ed7e6bcb47582e6cd195526ba5cf117087014750bbc012178c6088e7e14ed`
  - `summary.json` SHA-256: `8ef9ee1d2999ed7cdfc9cd81be493dc2f1871335dfdfd19e6fe091816efd4da5`
  - `budget-ledger.jsonl` SHA-256: `52680914557a33411cd058457e98028dcd67f3b1026a4aa352ec2951ffcb8149`
  - `audit.json` SHA-256: `cd039f9a987ed70cdcc1fd24b06057801aafbde21170c7b19e2c3dd0e3173cfd`
- **Actual API calls & budget accounting:**
  - `18` live responses (`18` unique response IDs, `0` errors, `0` retries; `max_responses = 54`)
  - Total tokens: `17,666` (`15,335` input + `2,331` output, including reasoning tokens)
  - Hard ceiling: `USD 5.00`; peak committed reserve: `USD 0.195850`; conservative settled upper: **`USD 0.122804`** (`$5.50/1M` input, `$16.50/1M` output); unresolved reserve: `USD 0.0`; actual provider invoice: `UNKNOWN / null`.
- **Independent offline audit (`audit_m4_concise_live.py`):** **PASS** in `1.017 s` — all `18` live replies independently re-checked against fresh Z3 `QF_BV` directional oracle and forbidden-signal syntax check, all token sums and ledger lines reconciled, `0` secret leaks.

## 2. Per-Task and Combined Live Results

| Task | Arm | Qualified Stages | API Calls | Errors | Prompt Bytes | Input Tokens | Output Tokens | Total Tokens | Total Latency (s) | Preflight Relations (s1, s2, s3) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| `task_a_frame` | `raw` | 3/3 | 3 | 0 | 7,241 | 1,925 | 408 | 2,333 | 15.53 | equiv, incomp, incomp |
| `task_a_frame` | `ordinary_lazy_concise` | 3/3 | 3 | 0 | 7,545 | 2,004 | 348 | 2,352 | 11.28 | equiv, incomp, incomp |
| `task_a_frame` | `egg_demand_concise` | 3/3 | 3 | 0 | 7,607 | 2,015 | 331 | 2,346 | 10.14 | equiv, incomp, incomp |
| `task_b_fifo16x16` | `raw` | 3/3 | 3 | 0 | 10,822 | 3,080 | 417 | 3,497 | 9.70 | equiv, incomp, weakened |
| `task_b_fifo16x16` | `ordinary_lazy_concise` | 3/3 | 3 | 0 | 11,074 | 3,140 | 414 | 3,554 | 10.03 | equiv, incomp, weakened |
| `task_b_fifo16x16` | `egg_demand_concise` | 3/3 | 3 | 0 | 11,194 | 3,171 | 413 | 3,584 | 10.00 | equiv, incomp, weakened |
| **Combined (6 stages)** | `raw` | **6/6** | **6** | **0** | 18,063 | 5,005 | 825 | **5,830** | 25.23 | — |
| **Combined (6 stages)** | `ordinary_lazy_concise` | **6/6** | **6** | **0** | 18,619 | 5,144 | 762 | **5,906** | 21.31 | — |
| **Combined (6 stages)** | `egg_demand_concise` | **6/6** | **6** | **0** | 18,801 | 5,186 | 744 | **5,930** | 20.14 | — |

## 3. Honest Scientific Findings and Disclosures

1. **Prompt bloat eliminated (relative to M3):** Replacing M3's raw `bv_` hash tables, SHA-256 receipt digests, and full step dumps cut total token overhead of `egg_demand_concise` from **+199.5% vs Raw (M3: 9,859 vs 3,292)** down to **+1.72% vs Raw (`5,930` vs `5,830`)** and **+0.41% vs `ordinary_lazy_concise` (`5,930` vs `5,906`)**.
2. **No LLM qualification or round-count gain observed (ceiling persists):** Even on the multi-clause `data_n`-elimination (Frame) and `fill_count`-elimination (16×16 FIFO) tasks where carried monitors genuinely failed preflight (`incomparable`/`weakened`), `gpt-6.1-sol` (`low`) qualified **6/6 on attempt 1 in all three arms**. Descriptive output-token differences (`825 / 762 / 744`) from a single 6-stage run are **not** evidence of a statistically significant LLM quality or token win.
3. **Real-LLM algebraic gap discovered on `task_a_frame`:** On Frame stages 1 and 3 (`N=4`), `gpt-6.1-sol` went beyond literal substitution and exploited **inter-atom bit-vector implications** (`data_index <= 4 ⇒ data_index <= 8 ∧ data_index != 8`) to prune redundant clauses. Neither primitive-equality Egg nor primitive-equality ordinary cores can prove inter-atom BV implications without arithmetic rules, so both safely fell back to the fresh Z3 oracle (`proof_id = null`). On Frame stage 2 (`N=8`), `ordinary_lazy_concise` certified a 3-premise core (`ordinary-499a7a0`), whereas `egg_demand_concise` missed because the locked 23 rules omit Boolean absorption `(and ?a (or ?a ?b)) => ?a`.
4. **Explicit implementation disclosure on `task_b_fifo16x16`:** During the live run, `ConciseFeedbackEngine.assess` only invoked cold-start proof construction for `schema == "txn"` and omitted the cold-start branch for `schema == "fifo16x16"`, so live `task_b_fifo16x16` feedback packets contained empty `active_premises`/`failed_premises` (historical lookup only). An offline 0-API-call post-check using `DepAwareFifoArm` on the exact archived live `gpt-6.1-sol` FIFO replies confirmed that **3/3 real live FIFO replies are proof-backed** under the locked 23 rules by both `egg_demand_dep_aware` (`3/3 demand_proof`) and `ordinary_lazy_mincore` (`3/3 ordinary_lazy_core`).
