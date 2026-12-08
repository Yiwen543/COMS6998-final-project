# Phase 1 · Verification-aware RTL rewriting feasibility

**Decision: NO-GO for Phase 2.** The timing and equivalence gate requires three
distinct families. Two families qualify in the completed 16/24/32-bit screen:
signed symmetric FIR and odd-stride address alias detection. Constant
multiplication has a fast classical recipe, while the selected polynomial and
saturating MAC rewrites leave the fixed spec expensive. These are representative
authored datapaths, with no holdout production IP or live LLM calls.

- Branch: `milestone4/verif-rtl-rewrite`, based on `11698f2fe9fbf766a186a5306a3a09890f3e6710`.
- Host: macOS 26.6.2 arm64. Yosys 0.70+post (`0c11ea098`), Z3 5.1.0,
  Homebrew Python 3.15.2, Verilator 5.050, Icarus 12.0.
- Protocol: [registration and trust boundary](protocol.md) ·
  [bounded M1–M4 background](background.md).
- Core evidence: [metadata](results/screen-v2/metadata.json),
  [per-trial CSV](results/screen-v2/trials.csv),
  [JSONL receipts](results/screen-v2/trials.jsonl),
  [machine-readable timing gate](results/screen-v2/summary.json).
- 5 BMC states per trial, one fresh Yosys and Z3 process per arm, single serial
  rotated pass. Times include model generation and verification. TO means that
  the combined 12 s wall budget expired. The miter arm compares both registered
  DUT implementations. It measures a different proof obligation from the
  fixed design spec.

## Complete timing table

Seconds, **TO** = SMTBMC exhausted the shared wall budget, **TO-Y** = Yosys exhausted it before SMTBMC started.

| Design | Width | Raw | Yosys word | Yosys ABC | Manual + spec | Global EC |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| fir | 16 | TO | TO | TO | 0.133 | TO |
| fir | 24 | TO | TO | TO-Y | 0.186 | TO |
| fir | 32 | TO | TO | TO-Y | 0.235 | TO |
| mcm | 16 | 0.631 | TO | 0.343 | 0.104 | 0.636 |
| mcm | 24 | 2.817 | TO | 0.467 | 0.124 | 2.548 |
| mcm | 32 | 5.157 | TO | 1.193 | 0.152 | 5.108 |
| poly | 16 | TO | TO | TO | TO | 0.098 |
| poly | 24 | TO | TO | TO | TO | 0.097 |
| poly | 32 | TO | TO | TO | TO | 0.102 |
| satmac | 16 | TO | TO | TO-Y | TO | TO |
| satmac | 24 | TO | TO | TO-Y | TO | TO |
| satmac | 32 | TO | TO | TO-Y | TO | TO |
| alias | 16 | TO | TO | TO | 0.112 | TO |
| alias | 24 | TO | TO | TO | 0.114 | TO |
| alias | 32 | TO | TO | TO | 0.112 | TO |

21 passes and 54 timeouts across 75 trials. 5 timeouts were in Yosys and 49 in SMTBMC.


## Interpretation and checks

- **FIR.** Pre-addition of symmetric signed taps removed two of four variable
  multiplications. At W32 the fixed convolution spec took 0.235 s with the
  manual datapath. Raw, both classical recipes, and the global miter exhausted
  the 12 s budget. The property uses a factored mathematical reference, which
  favors the algebraic representation being tested.
- **Address alias detection.** Removing wide arithmetic from the control
  predicate reduced W32 verification to 0.112 s. Raw, both classical recipes,
  and the miter timed out. The change is valid because the address ring has
  modulus 2^W and its stride is odd by construction; the proof is scoped to
  that ABI. Both collision and sticky fault are compared.
- **MCM.** Yosys word optimization retained three `$mul` cells and timed out.
  The alumacc/techmap/ABC arm lowered the constant products to gates and
  finished in 0.343/0.467/1.193 s. Raw W16 also passed in 0.631 s. The
  final speed difference cannot be assigned to an individual ABC sub-pass.
- **Polynomial.** The fixed Horner candidate passed the global miter at all
  widths in about 0.1 s, while the property runs timed out. The independent
  reference evaluates before its delay line; the DUT evaluates after its input
  register. Both have the same observable contract, but the generated solver
  representations differ. No evidence of downstream acceleration here.
- **Saturating MAC.** Factoring the multiply is locally equivalent, but the
  fixed spec still times out after rewriting. The spec delays its full sum
  before saturation, while the DUT registers the already saturated result and
  flag. No causal claim about a particular solver tactic follows from these data.
- **Correctness.** The independent [RTLIL audit](results/audit-v2/summary.json)
  proved all 15 candidate pairs using 333 UNSAT obligations, all rechecked
  from the saved SMT-LIB scripts with separate Z3 CLI invocations. Each check starts
  with a separate elaboration of Raw and Manual. All 30 Verilator lint jobs
  and 15 × 264 Icarus cycles passed. Seven truncation/sign/algebra/state/reset
  controls were rejected for the intended reason.
  [Lint, simulation, and negative controls](results/checks-v3/summary.json).
- **Formal harness controls.** At W16 all five cover points were reachable,
  all five injected output mismatches failed, and induction passed for FIR,
  MCM and alias. Polynomial and MAC induction timed out. At W32 a corrupt
  comparison of each global miter was rejected, including polynomial.
  [Formal controls](results/formal-controls-v1/trials.csv) ·
  [global miter controls](results/miter-controls-v1/summary.json).
- **Failed attempts.** An earlier unrestricted aggressive share recipe
  removed the assertion and cover; explicit cell-count checks rejected the
  builds. The abandoned `screen-v1` retains those logs. Restricting `share`
  to arithmetic cells and using a separate ABC recipe resolved the setup issue.
  The first auditor and negative-control attempts also remain in their own
  directories. The all-width audited run is `audit-v2`; the final lint and
  negative-control run is `checks-v3`.
- **Boundaries.** The independent audit establishes two-state observational
  cycle equivalence from reset using the same state map. The performance data
  are five-state BMC and a single rotated pass, not unbounded speed measurements.
  Manual authoring is outside timing. ABC and reference configurations are
  frozen; no universal claim about other global solvers, properties, ASIC
  timing, or automatically extracted rewrites is made.

## Reproduce

Run from this new worktree and use a fresh destination.

```bash
bash verif_rtl_rewrite/run_phase1.sh verif_rtl_rewrite/results/reproduce-v1
```

The runner first elaborates and audits the manual variants, lints and simulates
them, executes formal controls, and then runs the full timed screen. It writes
one receipt per trial, each Yosys script and log, and solver output. The
archived supplemental miter controls ran `check(case, 32, "global_ec", output,
mutate=1)` for the five cases. The actual runs used fresh paths; short audit
and control jobs overlapped parts of the single screening pass. No timed arm
was run concurrently with another timed arm in the screen.

## Final report / poster text

On five synthesizable datapath families (16, 24 and 32 bits), a one-pass
Yosys/Z3 feasibility screen found two families where a locked, cycle-equivalent
manual rewrite reduced five-state verification from a 12 s timeout to below
0.24 s while both classical optimization recipes and the global miter timed
out. Independent state-cut checking established exact two-state equivalence for
all 15 candidate pairs. MCM admitted a fast classical implementation, and
polynomial and saturating MAC rewrites did not accelerate their fixed property
checks. The predeclared three-family gate was not met. The screen left the
automatic Egg rewriter and the end-to-end speedup hypothesis unevaluated.
