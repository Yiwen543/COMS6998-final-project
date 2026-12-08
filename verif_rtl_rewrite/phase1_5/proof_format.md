# Phase 1.5 proof receipts

Each pair is elaborated twice with Yosys and compared by its public port
signature and named state map. Clock pin, edge, register widths, sign
attributes, and synchronous reset transitions are checked at the decoded
RTLIL layer. Same-state and same-input next-state equality then proves
equivalence by induction from reset. The observable output comparisons
close the state-to-port part of the proof.

Each CLI query emits an unsimplified typed QF_BV formula. Plain steps use
`check-sat`. Algebraic steps that use Z3's sum-of-monomials normalizer
spell out the tactic in the SMT-LIB command. A separate SOM-only probe
uses `fail-if-undecided`, making success indicate that normalization alone
decides the original exact-width state-cut formula. A successful tactic
step authenticates the rule instance for this scope and width.

For a congruence step, the checker matches both expression trees up to
certified equality cuts. It checks that substitution of actual cuts
reconstructs both endpoint expressions and dependencies exactly, then
replays the implication over fresh bit vectors. The corresponding SMT-LIB
file also records the unmodified concrete formula in comments when that
proof generalizes cuts. The implication is valid for all assignments to
the fresh vectors and applies to those exact subterms.

Odd-stride cancellation uses the stable predicate output declared in
`witnesses.json` as a proof witness. It constructs the odd stride from the public stride bits and
literal low one, establishes the relation between each implemented
predicate and the modular-product or zero-difference formula, and
discharges each possible least-set-bit case. The least-bit cases and
zero-product conditions are assembled into a checked cancellation lemma.
A further explicit query closes implemented Raw and Manual predicate
equality from those proved premises. Each affected state transition is
checked in its full decoded tree with a certified predicate replacement.

A receipt stores ordered proof dependencies, unsimplified conclusions,
abstraction maps where used, CLI outputs, and SHA-256 digests of
queries and elaboration artifacts. The replay entry point re-elaborates
both implementations, rebuilds the proof graph and queries, checks the
archived fingerprints, and invokes Z3 independently on each rebuilt step.
The word-level audit and generated formal property model have separate
trust dependencies. Both depend on faithful Yosys SystemVerilog
elaboration. The semantic scope is two-state and post-reset.
