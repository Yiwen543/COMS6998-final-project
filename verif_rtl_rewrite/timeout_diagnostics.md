# Phase 1 follow-up · Timeout diagnosis

These post-screen diagnostics preserve the Phase 1 files, statuses, and
three-family gate. The follow-up reuses the 32-bit designs and five-state BMC.
Runs are descriptive single samples on the same host. The new reference layout
cases and solver settings are diagnostic probes.

## Where the time went

Of 54 Phase 1 timeouts, five occurred during Yosys ABC gate extraction before
SMTBMC ran. The affected rows were FIR W24/W32 and saturating MAC W16/W24/W32.
The other 49 reached SMTBMC. The last logged assertion checks were step 2 in
25 cases, step 3 in 21 cases, and step 4 in one case. Two timeouts occurred
before a step marker. The log shows the check about to start. It does not
report solver counters or its last tactic.

In the byte-identical W32 SMT replay arm, only `--noincr` changes. The second
arm uses Yosys `write_smt2 -stbv` and SMTBMC `--logic QF_BV --noincr`.
The original state representation uses an uninterpreted sort. The changed
export uses a bit-vector state. The same RTL, monitor, reset and bound apply
to these solver replays.

## Measured results at W32

| Design / view | Original | Same SMT, no incremental | Bit-vector state, QF_BV, no incremental |
| --- | ---: | ---: | ---: |
| poly / manual | TIMEOUT | TIMEOUT | TIMEOUT |
| satmac / manual | TIMEOUT | TIMEOUT | 0.557 s |
| fir / raw | TIMEOUT | TIMEOUT | TIMEOUT |
| alias / raw | TIMEOUT | TIMEOUT | TIMEOUT |
| poly / raw | TIMEOUT | TIMEOUT | TIMEOUT |
| satmac / raw | TIMEOUT | TIMEOUT | 0.556 s |
| poly / global_ec | 0.102 s | TIMEOUT | TIMEOUT |
| satmac / global_ec | TIMEOUT | TIMEOUT | 0.468 s |

The satmac Raw bit-vector-state export also passed with nonincremental solving
and the default logic (0.599 s, solver only). On that byte-identical model,
both incremental configurations timed out, with or without explicit QF_BV.
Thus the observed recovery requires the state-encoding and incremental-policy
combination among the settings tested. The poly global miter instead lost its
0.102 s pass with either nonincremental mode. One uniform override can lose
a useful default answer.

| Reference layout | Raw | Manual |
| --- | ---: | ---: |
| Polynomial, aligned | 0.105 s | 0.160 s |
| Saturating MAC, aligned | TIMEOUT | 0.131 s |

All four corresponding original-reference checks timed out. Moving polynomial
reference arithmetic across its own pipeline stage sufficed for the Raw design.
For satmac with the default solver, alignment recovered Manual, while Raw
remained hard. Under the alternative solver combination even the original
Raw satmac and global miter passed. The narrower relative improvement in the
aligned-reference case therefore measures one solver/property representation.

The saturated MAC comparison includes an unsigned threshold and a mux around a
wide product. The polynomial BMC compares an expanded or Horner arithmetic
cone crossing an input register with a monitor that delays a precomputed word.
Their diagnosis depends on how both sides of the obligation are represented.
The phase-1 cut proofs give a different decomposition, and the measurements here
cannot identify a particular failed bit-blasting or simplification tactic.

FIR Raw and alias Raw remained at the cap in both solver replays. In FIR the
sum of two variable products must be related to a product of a carry-preserving
widened pre-add. In alias, the wide equality reduces to
s × (src − dst) = 0 modulo 2^W; s is odd by construction. The prior cut proof
uses least-set-bit cases to establish injectivity. The fixed BMC still has to
discharge these relationships in the full transition system. The positive
timing claims for these two cases are scoped to the configurations tried.

Receipts: [solver replay](results/diagnostics-solver-v1/summary.json),
[satmac setting isolation](results/diagnostics-satmac-encoding-v1/summary.json),
[reference layout](results/diagnostics-layout-v1/summary.json).

Reproduce the two main diagnostic sweeps from the worktree using new destinations.

```bash
/opt/homebrew/bin/python3 verif_rtl_rewrite/diagnostics/solver_replay.py /tmp/rtl-solver-new
/opt/homebrew/bin/python3 verif_rtl_rewrite/diagnostics/layout_probe.py /tmp/rtl-layout-new
```

For the satmac setting isolation, rerun the `satmac-raw-stbv_noincr/model.smt2`
with the original BMC flags, adding each of no extra flags, `--logic QF_BV`,
and `--noincr`. The archived receipts include the exact command lines.

## Why the two reference layouts are equivalent

- Polynomial. Write H for the same exact W-bit Horner expression. In the
  original monitor, the first stage stores H(inputs) and the second stores
  that word. The aligned monitor stores the inputs in the first stage and
  evaluates H on them in the second. The relation is
  `original_first = H(aligned_first_tuple)`, and the outputs and valid
  pipeline states are equal. A reset establishes the relation because
  H(0,0,0,0,0) is zero. A non-reset clock re-establishes it for the next
  input tuple and both outputs use the identical preceding value.
- Saturating MAC. Let S map a full sum to its saturated data and overflow
  flag. The original monitor outputs S(registered_sum), while the aligned monitor
  registers S(sum). Their state relation holds after reset because S(0) has
  zero data and flag, and after subsequent edges because both use the same
  exact-width sum and unsigned limit. The valid transition is unchanged.

The algebra is a manual state relation for these diagnostic monitor circuits.
Both altered monitors rejected the injected output mismatch. The archived
standalone RTLIL equivalence audit remains an audit of DUT variants.

## Evaluation to run next

1. Lock a same-property comparison before measuring. Use a predeclared
   solver portfolio covering the original incremental mode and the alternate
   bit-vector state mode, with each trial charged for every attempt actually
   made and a shared per-portfolio budget. Apply the same strategy to Raw,
   Yosys classical, handwritten normalization, and any Egg arm.
2. For FIR and alias, preregister independent functional properties and a new
   representative datapath or held-out RTL family. Produce paired
   `D_raw/D_verif × P_original/P_equivalent-layout` results when reference
   alignment is relevant, preserving the same architectural trace contract.
   Validate reference agreement separately from candidate generation.
3. Compare direct Z3 preprocessing and deterministic word-level factoring
   or cancellation with Egg. Use replayable local exact-width obligations
   and preserve the register boundary. Charge extraction, candidate failures,
   compilation, certification, replay, and prove time. Keep BMC, unbounded
   equivalence, and independently proven property claims separate.
4. Repeat the compact suite in interleaved order. The prior three-distinct-
   family threshold still determines whether a general automatic rewriter
   is justified. The two positive cases already establish bounded case-study
   evidence and define the situations worth testing on holdout designs.
