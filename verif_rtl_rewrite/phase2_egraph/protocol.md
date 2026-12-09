# Regime 4 registration

The Phase 1 and Phase 1.5 archive ends at `7d50152f1`. Step A binds the
unchanged FIR and address-alias properties and the new threshold controller
property. The latter specifies quiet equal or below-reference transactions,
idle, clear, and sticky hold. It does not compute either widened product or
the complete alarm truth table.

The calibration families are four-tap FIR, odd-stride alias, energy elimination,
and odd-positive scaling comparison. The six-tap FIR is a separate holdout.
Its source is frozen before any timing or engine tuning. It cannot qualify
the Step A gate.

Both established solver configurations run independently under a 12-second
per-configuration and per-mode model-plus-solver cap. Retain 8-state BMC and
k-induction separately. An induction step with a timed-out BMC base is
reported as a step only. Default is incremental Z3, and the alternate uses
`write_smt2 -stbv` and `--logic QF_BV --noincr`. Formal cells are counted
before and after optimization. Retain BMC prefix diagnostics outside the gate.

Step A uses the three archived clean W32 alias repeats on this host, whose
trial and model hashes are revalidated. No other timing is reused. Fresh
trials are W24 and W32 FIR and W32 energy and scale comparators. Steps run
serially. Preserve all outcomes. Use the fastest successful BMC8 in each arm.
A baseline with two timeouts is right-censored at 12 seconds. Errors, unknown
or failures cannot qualify. A candidate needs four baseline floors strictly
above 10 seconds, a subsecond Manual pass, and conservative ratios of at
least 10×. The timing filter is followed by RTL equality, SOM-only negative
control, and a passing Manual induction step with passing BMC base.
Three distinct families are necessary to start Step B.

The archived Phase 1.5 gate required both a 5-state prefix and BMC8. This
registration changes the gate to BMC8 and keeps the historical outcome.
Only measured regimes are asserted. The study uses Z3 5.1.0, post-reset
two-state semantics, and no vendor synthesis flow.
