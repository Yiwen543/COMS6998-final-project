# Phase 1.5 protocol

Phase 1 archives are immutable. This new registration uses five authored,
synthesizable architecture families. Widths are 16, 24, and 32. The sole timing
qualification width is 32. All designs are single-clock and require an initial
synchronous active-high reset; otherwise inputs and later resets are free.
Three new families are differential energy detection, a signed complex
multiplier, and a dual-channel gain-error datapath.

| Family | Independent property and motivation |
| --- | --- |
| Signed FIR | Antisymmetric samples cancel under either coefficient; with MIN excluded, negation has the intended signed meaning. Two-stage valid transport is checked separately. The property computes no products, weighted sums or pre-adds. |
| Odd-stride alias | Disjoint accepted indices must cause no collision. Idle, clear, and preservation of a quiet sticky bit across benign transactions are separate protocol obligations. Disjointness identifies input traffic that must be quiet, rather than computing the complete collision or sticky next-state function. |
| Energy detector | Equal readings are quiet, idle is quiet, clear wins, and a flagged fault stays set absent clear/reset. There is no square, factored difference, or energy comparison in the assertions. |
| Complex multiplier | A conjugate pair produces zero imaginary output and nonnegative real output, with an independent valid check. The assertions specify a restricted input/output identity; no complex multiplication expression is replicated. |
| Dual-channel gain | Matched sensor channels or a disabled coefficient produce zero error, plus a one-stage valid contract. No products or factored residual are evaluated in the property. |

Properties do not specify all output traces on general inputs. Covers exercise
every listed antecedent. Mutate controls invert the first active arithmetic or
protocol property at the checker, and must fail on its reachable trigger.
Global EC instead compares all observable outputs against a second DUT under
the same input/reset trace. The independent proof audit compares every named
register transition and output.

## Timed matrix

Run all five arms, both solver settings, and all widths serially. The Yosys
classical recipes are the frozen Phase 1 arithmetic-only share word and ABC
optimizations. Assert/assume/cover counts are checked before and after them,
and those cells are marked keep. Builder and solver share a 12 second cap
per configuration and per mode. The two modes use separate solver processes
and reuse the same freshly exported SMT; build time is charged to each mode.

Default uses the original model export and incremental Z3. The alternate uses
`write_smt2 -stbv` and `--logic QF_BV --noincr`. Both engines run to their own
cap. `-t 8` BMC provides the exact completed five-state prefix: the streamed
step-5 marker is emitted after step 4 has passed. Prefix time is observed wall
time to that marker and includes model generation. If the marker is absent,
the run did not establish the prefix; retain the terminating outcome.
Induction uses `-i -t 8` separately. PASS in induction needs successful bounded
base checks for an unbounded property claim.

A baseline scores its fastest PASS or a 12 s lower bound if both timed out.
ERROR, UNKNOWN and FAIL invalidate a timing candidate. Manual exposes both
configuration timings, the sum of the two attempted configurations, and a
uniform serial policy cost (default first, alternate only on non-pass). The
serial first-pass figure is used for the <1 s gate. Both BMC endpoints must
qualify at W32. Each baseline must be slower than 10 s and at least 10x slower
than that Manual cost. If induction does not pass it is labeled separately.

Repeat all arms on every timing candidate for three interleaved W32 runs
without any other suite, audit, or control process running. Each repeat must
retain the original gate. Report per-trial times and inclusive-quartile IQR.
A family also requires applicable covers, expected mutation failure, lint,
deterministic Icarus comparison, and closed CLI-replayed two-state equivalence.
Three distinct qualified families are required, at which point stop for user
approval. Bitwuzla and Boolector are outside the Z3-only scope.
