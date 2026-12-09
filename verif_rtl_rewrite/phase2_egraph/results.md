# Phase 2 · Proof-carrying word-level RTL rewriting

## Step A · 32-bit BMC8 gate

**GO**. Admitted 4 families.

Step A reused three hash-checked Phase 1.5 alias repeats. FIR, energy_elim and scale_cmp were measured fresh. The holdout was excluded from the gate.

| Family | Width | Raw | Word | ABC | Global EC | Manual BMC8 | Manual induction step | Gate |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| alias | 32 | TO | TO | TO | TO | 0.137 | 0.084 | admitted |
| fir | 32 | TO | TO | TO | TO | 0.853 | 0.305 | admitted |
| energy_elim | 32 | TO | TO | TO | TO | 0.163 | 0.090 | admitted |
| scale_cmp | 32 | TO | TO | TO | TO | 0.160 | 0.090 | admitted |
| fir | 24 | TO | TO | TO | TO | 0.427 | 0.169 | comparison point |

## Poster boundary summary

| Regime | Comparator | Observation |
| --- | --- | --- |
| 1. Small control IP, M1–M4 | Direct reasoning and ordinary proof selection | Controller retest tied at 11/12 fault types. In M4 Stage 3 the Raw, ordinary and Egg arms all qualified 6/6 on first attempt. |
| 2. Phase 1 constant products | Classical alumacc / techmap / ABC | At 32 bits ABC passed in 1.193 s, compared with Raw in 5.157 s. |
| 3. Phase 1.5 polynomial rewrites | Strong solver portfolio and direct SOM | Energy-difference, complex and dualgain state cuts closed with direct SOM. Their clean Global-EC witnesses were subsecond. |
| 4. Nonlinear predicate removal and zero-factor exposure | Dual solver configurations, global miter and local replay | W32 automated BMC8 medians: alias 0.602 s · fir 1.151 s · energy_elim 32.979 s · scale_cmp 18.702 s · fir6 2.100 s. Local certification and replay dominate the two comparator workloads. |

## End-to-end timing

Seconds. Each cell gives median / IQR when all repeats pass. TO indicates both 12 s portfolio attempts timed out in every repeat. An induction step needs a passing BMC8 base for an unbounded conclusion. Ours charges frontend, worker startup, Egg, checked proof construction, local CLI solving, emission, standalone re-elaboration and replay, Yosys and SMTBMC.

### W32

| Family | Mode | Raw | Word | ABC | Global EC | Ours end to end |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| alias | bmc8 | TO | TO | TO | TO | 0.602 / 0.106 |
| alias | induction | TO | TO | TO | TO | 0.598 / 0.107 |
| fir | bmc8 | TO | TO | TO | TO | 1.151 / 0.052 |
| fir | induction | 1.799 / 0.018 | TO | TO | TO | 0.528 / 0.023 |
| energy_elim | bmc8 | TO | TO | TO | TO | 32.979 / 0.045 |
| energy_elim | induction | TO | TO | TO | TO | 32.919 / 0.033 |
| scale_cmp | bmc8 | TO | TO | TO | TO | 18.702 / 0.079 |
| scale_cmp | induction | TO | TO | TO | TO | 18.655 / 0.054 |
| fir6 | bmc8 | TO | TO | TO | TO | 2.100 / 0.030 |
| fir6 | induction | 3.867 / 0.055 | TO | TO | TO | 0.750 / 0.034 |

### W24

| Family | Mode | Raw | Word | ABC | Global EC | Ours end to end |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| alias | bmc8 | TO | TO | TO | TO | 0.587 |
| alias | induction | TO | TO | TO | TO | 0.527 |
| fir | bmc8 | TO | TO | TO | TO | 0.748 |
| fir | induction | 1.361 | TO | TO | TO | 0.497 |
| energy_elim | bmc8 | TO | TO | TO | TO | 16.504 |
| energy_elim | induction | TO | TO | TO | TO | 16.446 |
| scale_cmp | bmc8 | TO | TO | TO | TO | 7.463 |
| scale_cmp | induction | TO | TO | TO | TO | 7.410 |
| fir6 | bmc8 | TO | TO | TO | TO | 1.035 |
| fir6 | induction | 1.967 | TO | TO | TO | 0.577 |

### W16

| Family | Mode | Raw | Word | ABC | Global EC | Ours end to end |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| alias | bmc8 | TO | TO | TO | TO | 0.524 |
| alias | induction | TO | TO | TO | TO | 0.521 |
| fir | bmc8 | 4.826 | TO | TO | TO | 0.492 |
| fir | induction | 0.980 | TO | TO | TO | 0.386 |
| energy_elim | bmc8 | TO | TO | TO | TO | 4.979 |
| energy_elim | induction | TO | TO | TO | TO | 4.971 |
| scale_cmp | bmc8 | TO | TO | TO | TO | 2.662 |
| scale_cmp | induction | TO | TO | TO | TO | 2.657 |
| fir6 | bmc8 | 6.976 | TO | TO | TO | 0.748 |
| fir6 | induction | 1.558 | TO | TO | TO | 0.514 |

## W32 conservative speedup

For each baseline, a censored repeat contributes the 12 s cap as a lower bound. The comparison uses the smallest baseline median and the full Ours median. A bound below 1× does not rank actual completion time against censored baselines.

| Family | Raw → emitted multipliers | BMC8 lower bound | Induction step lower bound |
| --- | ---: | ---: | ---: |
| alias | 2 → 0 | 19.95× | 20.06× |
| fir | 4 → 2 | 10.42× | 3.41× |
| energy_elim | 2 → 0 | 0.36× | 0.36× |
| scale_cmp | 2 → 0 | 0.64× | 0.64× |
| fir6 | 6 → 3 | 5.71× | 5.16× |

## W32 automated timing by stage

Seconds, median / IQR over the same configuration choices as in the end-to-end table.

| Family | Mode | Frontend | Worker start | Egg | Certify | Replay | Emit | Yosys model | SMTBMC | Total | Unbounded base + step |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| alias | bmc8 | 0.057 / 0.024 | 0.004 / 0.000 | 0.001 / 0.100 | 0.106 / 0.003 | 0.347 / 0.026 | 0.001 / 0.000 | 0.040 / 0.013 | 0.074 / 0.005 | 0.602 / 0.106 | - |
| alias | induction | 0.057 / 0.024 | 0.004 / 0.000 | 0.001 / 0.100 | 0.106 / 0.003 | 0.347 / 0.026 | 0.001 / 0.000 | 0.013 / 0.000 | 0.073 / 0.005 | 0.598 / 0.107 | 3/3 |
| fir | bmc8 | 0.017 / 0.001 | 0.004 / 0.000 | 0.001 / 0.001 | 0.021 / 0.005 | 0.251 / 0.007 | 0.001 / 0.000 | 0.061 / 0.009 | 0.798 / 0.030 | 1.151 / 0.052 | - |
| fir | induction | 0.017 / 0.001 | 0.004 / 0.000 | 0.001 / 0.001 | 0.021 / 0.005 | 0.251 / 0.007 | 0.001 / 0.000 | 0.061 / 0.009 | 0.178 / 0.002 | 0.528 / 0.023 | 3/3 |
| energy_elim | bmc8 | 0.040 / 0.009 | 0.004 / 0.000 | 0.001 / 0.000 | 16.436 / 0.068 | 16.329 / 0.041 | 0.001 / 0.000 | 0.038 / 0.022 | 0.093 / 0.005 | 32.979 / 0.045 | - |
| energy_elim | induction | 0.040 / 0.009 | 0.004 / 0.000 | 0.001 / 0.000 | 16.436 / 0.068 | 16.329 / 0.041 | 0.001 / 0.000 | 0.013 / 0.000 | 0.075 / 0.007 | 32.919 / 0.033 | 3/3 |
| scale_cmp | bmc8 | 0.054 / 0.009 | 0.004 / 0.000 | 0.001 / 0.000 | 8.972 / 0.214 | 9.571 / 0.214 | 0.001 / 0.000 | 0.038 / 0.022 | 0.096 / 0.008 | 18.702 / 0.079 | - |
| scale_cmp | induction | 0.054 / 0.009 | 0.004 / 0.000 | 0.001 / 0.000 | 8.972 / 0.214 | 9.571 / 0.214 | 0.001 / 0.000 | 0.013 / 0.000 | 0.075 / 0.005 | 18.655 / 0.054 | 3/3 |
| fir6 | bmc8 | 0.061 / 0.010 | 0.004 / 0.000 | 0.001 / 0.000 | 0.028 / 0.001 | 0.267 / 0.003 | 0.001 / 0.000 | 0.022 / 0.030 | 1.706 / 0.010 | 2.100 / 0.030 | - |
| fir6 | induction | 0.061 / 0.010 | 0.004 / 0.000 | 0.001 / 0.000 | 0.028 / 0.001 | 0.267 / 0.003 | 0.001 / 0.000 | 0.022 / 0.030 | 0.361 / 0.004 | 0.750 / 0.034 | 3/3 |

## W32 closed unbounded proofs

Seconds, median / IQR. A configuration must pass the eight-state base and its induction step. Yosys model generation is charged once, then both solver runs. Ours additionally charges the full rewriting and replay pipeline once. A dash indicates that at least one repeat lacks a closed proof.

| Family | Raw | Word | ABC | Global EC | Ours |
| --- | ---: | ---: | ---: | ---: | ---: |
| alias | — | — | — | — | 0.665 / 0.106 |
| fir | — | — | — | — | 1.326 / 0.052 |
| energy_elim | — | — | — | — | 33.045 / 0.044 |
| scale_cmp | — | — | — | — | 18.767 / 0.080 |
| fir6 | — | — | — | — | 2.461 / 0.027 |

## W32 automated portfolio costs

Seconds, median / IQR. The recipe starts with default. A failed default charges its elapsed time before the alternate starts. The both-attempts column charges both model-and-solver runs and charges the rewrite and replay once per repeat.

| Family | Mode | Default-first successful portfolio | Both attempts |
| --- | --- | ---: | ---: |
| alias | bmc8 | 0.602 / 0.106 | 0.786 / 0.099 |
| alias | induction | 0.598 / 0.108 | 0.712 / 0.107 |
| fir | bmc8 | 1.151 / 0.052 | 13.155 / 0.052 |
| fir | induction | 0.528 / 0.023 | 9.076 / 0.075 |
| energy_elim | bmc8 | 32.979 / 0.045 | 33.151 / 0.020 |
| energy_elim | induction | 32.950 / 0.040 | 33.043 / 0.018 |
| scale_cmp | bmc8 | 18.702 / 0.079 | 18.869 / 0.052 |
| scale_cmp | induction | 18.670 / 0.072 | 18.758 / 0.050 |
| fir6 | bmc8 | 2.100 / 0.030 | 14.102 / 0.030 |
| fir6 | induction | 0.750 / 0.034 | 8.161 / 0.245 |

## Independent audit and limitations

25 generated designs passed standalone CLI replay with 4,839 local and 135 emitted output/next-state obligations. The replay reconstructs unsimplified queries and records solver tactics in the SMT-LIB. 15 distinct source outputs passed lint, 3,960 total Icarus cycles, cover, and the expected mutation failure.

| Directed negative | Observed outcome |
| --- | --- |
| uncertified explanation | rejected |
| truncated signed preadd | SAT counterexample |
| signed unsigned mixing | SAT counterexample |
| even modular stride | SAT counterexample |
| zero scale | SAT counterexample |
| wrapped scale | SAT counterexample |
| signed square operand | SAT counterexample |
| changed clock edge | rejected |
| lost register | rejected |
| changed reset | rejected |

| W32 family | Exact-boundary SOM only | Unsat endpoints | Wall (s) |
| --- | --- | ---: | ---: |
| alias | incomplete | 2/4 | 0.008 |
| fir | incomplete | 5/7 | 0.008 |
| energy_elim | incomplete | 2/4 | 0.007 |
| scale_cmp | incomplete | 2/4 | 0.007 |
| fir6 | incomplete | 5/8 | 0.009 |

The proof covers post-reset 2-state behavior under the checked register map. The RTLIL frontend supports flat single-positive-edge datapaths with the declared word-level operators. Extraction is a greedy shared-DAG approximation. The evaluation uses Z3 5.1.0 and authored RTL. Vendor synthesis, Bitwuzla, Boolector, four-state behavior and production workloads are outside that scope.

## Run provenance

Archive base `7d50152f1`. Yosys 0.70+post (git sha1 0c11ea098be065e585a90a06e7b7da49936cf231, Release, AppleClang clang++ 21.0.0.21000334). Z3 version 5.1.0 - 64 bit. 250 configuration trials and 500 mode receipts. The benchmark rotates arm and configuration order in a single serial process. Validation jobs start after timing is complete.

The timing journal and SHA-256 source inventory are in the end-to-end run directory. The flattened mode receipts are in [benchmark_receipts.csv](benchmark_receipts.csv).
