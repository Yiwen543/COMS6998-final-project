# Regime 4 RTL verification prototype

From the branch worktree, run with a fresh output path.

```bash
verif_rtl_rewrite/phase2_egraph/run_phase2.sh /tmp/regime4-new
```

Step A runs the BMC8 portfolio, state-cut certificates and controls. Step B is
authorized only after the three-family gate. Cargo uses the offline lock and
the independent build target. The benchmark runs one configuration at a time.
Each W32 case has three rotated repeats, with one pass each at W16 and W24.

The worker proposes typed rule instances and searches a fresh e-graph for every
request. Its extraction minimizes a greedy cost over shared expression nodes.
Python verifies each used explanation edge in context and writes exact,
unsimplified bit-vector queries. A standalone process reconstructs those
queries from the original RTL, reruns the CLI, independently elaborates the
emitted RTL and closes the concrete output and register-cut obligations.

To recheck an existing certificate from its original RTL source, use the
standalone checker. Supply the archive directory containing proof.json,
egg.json, local.smt2 and D_verif.sv, followed by a fresh replay directory.

```bash
/opt/homebrew/bin/python3 verif_rtl_rewrite/phase2_egraph/replay_checker.py \
  ORIGINAL.sv CERTIFICATE_DIR /tmp/regime4-replay-new
```

Use the Homebrew Python Z3 bindings in PYTHONPATH as set by run_phase2.sh.
The standalone scope is flat post-reset two-state RTL with supported
word-level operations and a single positive-edge clock. The six-tap FIR is a
pre-registered held-out shape. Rule search does not receive the test property
or use module or signal names.
