# Phase 1.5 results

**NO-GO**. 1 W32 families met every gate. Required: three. Qualified: alias.

The original archive inventory verified 1933 file hashes.

The table shows the fastest passing configuration in seconds for each arm. Two outcomes are listed where neither passed, in default/STBV order. Per-configuration timing, solver stages, and Manual serial totals are in [the raw CSV](results/screen-v1/trials.csv) and [the portfolio receipts](results/screen-v1/portfolio.json).

## Timing provenance

A legacy Phase 1 solver was found active after the full matrix and the first confirmation. These historical runs remain archived and may have experienced contention. The legacy solver was stopped, the prior log was restored to its exact frozen hash, and the appended bytes were separately preserved. Only the clean negative-gate witnesses and the three clean confirmations settle the W32 decision.

| Family | Clean baseline witness | Mode | Wall (s) |
| --- | --- | --- | ---: |
| fir | raw, cfg_stbv_noincr | bmc5 | 9.669 |
| energy | global_ec, cfg_default | bmc8 | 0.201 |
| complex | global_ec, cfg_default | bmc8 | 0.337 |
| dualgain | global_ec, cfg_default | bmc8 | 0.486 |

[Restoration record](results/legacy-interference/restoration.json) · [Clean exclusion receipts](results/clean-recheck-v1/exclusions.json).

## Original screen

## Five-state BMC prefix

| Family | Width | Raw | Word | ABC | Global EC | Manual | Manual serial first pass |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| fir | 16 | 0.446 | TIMEOUT/TIMEOUT | TIMEOUT/TIMEOUT | TIMEOUT/TIMEOUT | 0.145 | 0.145 |
| fir | 24 | 2.461 | TIMEOUT/TIMEOUT | TIMEOUT/TIMEOUT | TIMEOUT/TIMEOUT | 0.231 | 0.231 |
| fir | 32 | 9.791 | TIMEOUT/TIMEOUT | TIMEOUT/TIMEOUT | TIMEOUT/TIMEOUT | 0.425 | 0.425 |
| alias | 16 | TIMEOUT/TIMEOUT | TIMEOUT/TIMEOUT | TIMEOUT/TIMEOUT | TIMEOUT/TIMEOUT | 0.108 | 0.112 |
| alias | 24 | TIMEOUT/TIMEOUT | TIMEOUT/TIMEOUT | TIMEOUT/TIMEOUT | TIMEOUT/TIMEOUT | 0.116 | 0.143 |
| alias | 32 | TIMEOUT/TIMEOUT | TIMEOUT/TIMEOUT | TIMEOUT/TIMEOUT | TIMEOUT/TIMEOUT | 0.110 | 0.130 |
| energy | 16 | TIMEOUT/TIMEOUT | TIMEOUT/TIMEOUT | TIMEOUT/TIMEOUT | 0.139 | TIMEOUT/TIMEOUT | — |
| energy | 24 | TIMEOUT/TIMEOUT | TIMEOUT/TIMEOUT | TIMEOUT/TIMEOUT | 0.153 | TIMEOUT/TIMEOUT | — |
| energy | 32 | TIMEOUT/TIMEOUT | TIMEOUT/TIMEOUT | TIMEOUT/TIMEOUT | 0.179 | TIMEOUT/TIMEOUT | — |
| complex | 16 | TIMEOUT/TIMEOUT | TIMEOUT/TIMEOUT | TIMEOUT/TIMEOUT | 0.141 | TIMEOUT/TIMEOUT | — |
| complex | 24 | TIMEOUT/TIMEOUT | TIMEOUT/TIMEOUT | TIMEOUT/TIMEOUT | 0.171 | TIMEOUT/TIMEOUT | — |
| complex | 32 | TIMEOUT/TIMEOUT | TIMEOUT/TIMEOUT | TIMEOUT/TIMEOUT | 0.179 | TIMEOUT/TIMEOUT | — |
| dualgain | 16 | 0.199 | TIMEOUT/TIMEOUT | TIMEOUT/TIMEOUT | 0.162 | 0.198 | 12.198 |
| dualgain | 24 | 3.716 | TIMEOUT/TIMEOUT | TIMEOUT/TIMEOUT | 0.182 | 3.419 | 15.419 |
| dualgain | 32 | 3.259 | TIMEOUT/TIMEOUT | TIMEOUT/TIMEOUT | 0.199 | 3.326 | 15.326 |

## Eight-state BMC

| Family | Width | Raw | Word | ABC | Global EC | Manual | Manual serial first pass |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| fir | 16 | 4.869 | TIMEOUT/TIMEOUT | TIMEOUT/TIMEOUT | TIMEOUT/TIMEOUT | 0.256 | 0.256 |
| fir | 24 | TIMEOUT/TIMEOUT | TIMEOUT/TIMEOUT | TIMEOUT/TIMEOUT | TIMEOUT/TIMEOUT | 0.465 | 0.465 |
| fir | 32 | TIMEOUT/TIMEOUT | TIMEOUT/TIMEOUT | TIMEOUT/TIMEOUT | TIMEOUT/TIMEOUT | 0.904 | 0.904 |
| alias | 16 | TIMEOUT/TIMEOUT | TIMEOUT/TIMEOUT | TIMEOUT/TIMEOUT | TIMEOUT/TIMEOUT | 0.118 | 0.118 |
| alias | 24 | TIMEOUT/TIMEOUT | TIMEOUT/TIMEOUT | TIMEOUT/TIMEOUT | TIMEOUT/TIMEOUT | 0.150 | 0.150 |
| alias | 32 | TIMEOUT/TIMEOUT | TIMEOUT/TIMEOUT | TIMEOUT/TIMEOUT | TIMEOUT/TIMEOUT | 0.136 | 0.136 |
| energy | 16 | TIMEOUT/TIMEOUT | TIMEOUT/TIMEOUT | TIMEOUT/TIMEOUT | 0.152 | TIMEOUT/TIMEOUT | — |
| energy | 24 | TIMEOUT/TIMEOUT | TIMEOUT/TIMEOUT | TIMEOUT/TIMEOUT | 0.203 | TIMEOUT/TIMEOUT | — |
| energy | 32 | TIMEOUT/TIMEOUT | TIMEOUT/TIMEOUT | TIMEOUT/TIMEOUT | 0.209 | TIMEOUT/TIMEOUT | — |
| complex | 16 | TIMEOUT/TIMEOUT | TIMEOUT/TIMEOUT | TIMEOUT/TIMEOUT | 0.197 | TIMEOUT/TIMEOUT | — |
| complex | 24 | TIMEOUT/TIMEOUT | TIMEOUT/TIMEOUT | TIMEOUT/TIMEOUT | 0.255 | TIMEOUT/TIMEOUT | — |
| complex | 32 | TIMEOUT/TIMEOUT | TIMEOUT/TIMEOUT | TIMEOUT/TIMEOUT | 0.351 | TIMEOUT/TIMEOUT | — |
| dualgain | 16 | 0.442 | TIMEOUT/TIMEOUT | TIMEOUT/TIMEOUT | 0.210 | 0.461 | 12.461 |
| dualgain | 24 | 4.396 | TIMEOUT/TIMEOUT | TIMEOUT/TIMEOUT | 0.335 | 4.266 | 16.266 |
| dualgain | 32 | 8.090 | TIMEOUT/TIMEOUT | TIMEOUT/TIMEOUT | 0.514 | 8.741 | 20.741 |

## Induction step at depth eight

| Family | Width | Raw | Word | ABC | Global EC | Manual | Manual serial first pass |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| fir | 16 | 0.972 | TIMEOUT/TIMEOUT | TIMEOUT/TIMEOUT | TIMEOUT/TIMEOUT | 0.127 | 0.127 |
| fir | 24 | 1.428 | TIMEOUT/TIMEOUT | TIMEOUT/TIMEOUT | TIMEOUT/TIMEOUT | 0.183 | 0.183 |
| fir | 32 | 2.014 | TIMEOUT/TIMEOUT | TIMEOUT/TIMEOUT | TIMEOUT/TIMEOUT | 0.317 | 0.317 |
| alias | 16 | TIMEOUT/TIMEOUT | TIMEOUT/TIMEOUT | TIMEOUT/TIMEOUT | TIMEOUT/TIMEOUT | 0.087 | 0.106 |
| alias | 24 | TIMEOUT/TIMEOUT | TIMEOUT/TIMEOUT | TIMEOUT/TIMEOUT | TIMEOUT/TIMEOUT | 0.093 | 0.128 |
| alias | 32 | TIMEOUT/TIMEOUT | TIMEOUT/TIMEOUT | TIMEOUT/TIMEOUT | TIMEOUT/TIMEOUT | 0.090 | 0.124 |
| energy | 16 | 11.112 | 10.572 | TIMEOUT/TIMEOUT | 0.125 | 11.011 | 23.011 |
| energy | 24 | TIMEOUT/TIMEOUT | TIMEOUT/TIMEOUT | TIMEOUT/TIMEOUT | 0.129 | TIMEOUT/TIMEOUT | — |
| energy | 32 | TIMEOUT/TIMEOUT | TIMEOUT/TIMEOUT | TIMEOUT/TIMEOUT | 0.136 | TIMEOUT/TIMEOUT | — |
| complex | 16 | TIMEOUT/TIMEOUT | TIMEOUT/TIMEOUT | TIMEOUT/TIMEOUT | 0.107 | TIMEOUT/TIMEOUT | — |
| complex | 24 | TIMEOUT/TIMEOUT | TIMEOUT/TIMEOUT | TIMEOUT/TIMEOUT | 0.111 | TIMEOUT/TIMEOUT | — |
| complex | 32 | TIMEOUT/TIMEOUT | TIMEOUT/TIMEOUT | TIMEOUT/TIMEOUT | 0.132 | TIMEOUT/TIMEOUT | — |
| dualgain | 16 | 0.105 | TIMEOUT/TIMEOUT | TIMEOUT/TIMEOUT | 0.105 | 0.228 | 12.228 |
| dualgain | 24 | 0.159 | TIMEOUT/TIMEOUT | TIMEOUT/TIMEOUT | 0.123 | 0.136 | 12.136 |
| dualgain | 32 | 1.295 | TIMEOUT/TIMEOUT | TIMEOUT/TIMEOUT | 0.104 | 1.345 | 13.345 |

## W32 gate and audit

| Family | Timing | Cover/mutate | CLI proof | Lint/sim | Negatives | 3 repeats | Direct SOM |
| --- | --- | --- | --- | --- | --- | --- | --- |
| fir | — | yes | yes | yes | yes | — | — |
| alias | yes | yes | yes | yes | yes | yes | — |
| energy | — | yes | yes | yes | yes | — | yes |
| complex | — | yes | yes | yes | yes | — | yes |
| dualgain | — | yes | yes | yes | yes | — | yes |

The audit establishes post-reset cycle equivalence under two-state semantics. Four-state X/Z propagation is outside scope. Induction-step success requires bounded-base success for an unbounded conclusion. Results use Z3 5.1.0 only. Bitwuzla and Boolector were outside this experiment.

## Manual W32 portfolio costs

Each entry lists observed seconds or timeout for 5-state BMC / 8-state BMC / induction.
The two BMC8 portfolio columns charge the cap for a timed-out configuration.

| Family | Default | STBV/noincr | BMC8 both attempts | BMC8 serial first pass |
| --- | --- | --- | ---: | ---: |
| fir | 0.425 / 0.904 / 0.317 | 3.936 / TIMEOUT / 9.429 | 12.904 | 0.904 |
| alias | 0.130 / 0.136 / 0.124 | 0.110 / 0.152 / 0.090 | 0.287 | 0.136 |
| energy | TIMEOUT / TIMEOUT / TIMEOUT | TIMEOUT / TIMEOUT / TIMEOUT | 24.000 | — |
| complex | TIMEOUT / TIMEOUT / TIMEOUT | TIMEOUT / TIMEOUT / TIMEOUT | 24.000 | — |
| dualgain | TIMEOUT / TIMEOUT / TIMEOUT | 3.326 / 8.741 / 1.345 | 20.741 | 20.741 |

## Three serial W32 confirmations

| Family | Arm | Mode | Metric | Repeats (s) | Median (s) | IQR (s) |
| --- | --- | --- | --- | --- | ---: | ---: |
| alias | raw | bmc5 | fastest_pass | TO / TO / TO | 12.000 (censored) | 0.000 |
| alias | raw | bmc8 | fastest_pass | TO / TO / TO | 12.000 (censored) | 0.000 |
| alias | raw | induction | fastest_pass | TO / TO / TO | 12.000 (censored) | 0.000 |
| alias | yosys_word | bmc5 | fastest_pass | TO / TO / TO | 12.000 (censored) | 0.000 |
| alias | yosys_word | bmc8 | fastest_pass | TO / TO / TO | 12.000 (censored) | 0.000 |
| alias | yosys_word | induction | fastest_pass | TO / TO / TO | 12.000 (censored) | 0.000 |
| alias | yosys_abc | bmc5 | fastest_pass | TO / TO / TO | 12.000 (censored) | 0.000 |
| alias | yosys_abc | bmc8 | fastest_pass | TO / TO / TO | 12.000 (censored) | 0.000 |
| alias | yosys_abc | induction | fastest_pass | TO / TO / TO | 12.000 (censored) | 0.000 |
| alias | global_ec | bmc5 | fastest_pass | TO / TO / TO | 12.000 (censored) | 0.000 |
| alias | global_ec | bmc8 | fastest_pass | TO / TO / TO | 12.000 (censored) | 0.000 |
| alias | global_ec | induction | fastest_pass | TO / TO / TO | 12.000 (censored) | 0.000 |
| alias | manual | bmc5 | fastest_pass | 0.114 / 0.115 / 0.118 | 0.115 | 0.002 |
| alias | manual | bmc5 | serial_first_pass | 0.131 / 0.123 / 0.138 | 0.131 | 0.007 |
| alias | manual | bmc5 | all_configs_seconds | 0.245 / 0.238 / 0.256 | 0.245 | 0.009 |
| alias | manual | bmc8 | fastest_pass | 0.137 / 0.129 / 0.144 | 0.137 | 0.008 |
| alias | manual | bmc8 | serial_first_pass | 0.137 / 0.129 / 0.144 | 0.137 | 0.008 |
| alias | manual | bmc8 | all_configs_seconds | 0.290 / 0.281 / 0.300 | 0.290 | 0.010 |
| alias | manual | induction | fastest_pass | 0.088 / 0.083 / 0.084 | 0.084 | 0.002 |
| alias | manual | induction | serial_first_pass | 0.128 / 0.118 / 0.121 | 0.121 | 0.005 |
| alias | manual | induction | all_configs_seconds | 0.217 / 0.201 / 0.205 | 0.205 | 0.008 |

A censored timing uses 12 s as the observed lower bound. Its IQR describes the capped sample only. [Configurations and per-repeat timings](results/confirm-v2/trials.csv).


## Evidence

Re-elaboration and query replay verified 15 pairs, 249 certified steps, and 48 normalization-only probes. [Replay receipt](results/proof-replay-v1.json).

[Proof format](proof_format.md) · [Independent property protocol](protocol.md) · [Formal cover and mutation controls](results/formal-controls-v1/trials.jsonl) · [Lint, simulation and negatives](results/checks-v1/summary.json).


## Interpretation

- The four clean baseline witnesses suffice to exclude FIR, energy,
  complex multiplication, and dual-channel gain. The FIR result is
  a completed five-state prefix within the eight-state run. The full
  eight-state run timed out in that same configuration.
- The surviving 32-bit alias case timed out in all four baseline arms
  across both configurations and all three clean repeats. The Manual
  run passed the five- and eight-state checks and the separate induction
  step in each configuration. The eight-state fastest passing median
  was 0.137 s. Charging both Manual attempts gives a median of 0.290 s.
- The proof corpus has 234 plain CLI steps and 15 explicit tactic-assisted
  steps. Replay re-elaborated 15 pairs, reconstructed the typed formulas,
  and rechecked each step. The 48 SOM-only probes include 18 undecided
  steps. Direct SOM closes every cut at W32 for energy, complex
  multiplication, and dual-channel gain. FIR needs carry-preserving
  extension. Alias needs the odd-stride cancellation lemma and closure
  at the implemented predicate. These are checked handwritten rewrites,
  so the experiment leaves the benefit of Egg search unevaluated.
- The 30 cover runs and 30 mutation runs reached their expected outcomes.
  All 30 DUT lint jobs passed, all 15 pairs matched in the Icarus
  comparisons, and all eight targeted counterexamples were rejected.

## Reproduction

Use new result directories with `run.py` for screening, formal controls
and confirmation. The independent reconstruction command is
`replay_audit.py RESULTS/audit-v1 --receipt NEW_RECEIPT.json`.
The recorded Yosys and SMTBMC commands appear in each per-run receipt.
The clean exclusion receipts record the four individual rechecks after
the legacy process exited.
