# Phase 1 feasibility protocol

Frozen parent: `11698f2fe9fbf766a186a5306a3a09890f3e6710`.
The suite contains five authored, synthesizable datapath designs representing common IP
architectures. It contains no upstream IP measurement and no generated E-graph proposals.
The same test always uses the same free inputs, clock, reset protocol, width and
observable properties. Data outputs are checked even on cycles without valid.
Initial sampled reset is mandatory; later resets and inputs are unconstrained.
Checks use two-state SMT semantics and five states of BMC. Separate controls test
activation, an injected comparison mismatch, and rewritten-property induction.

| Design | Interface / timing | Property | Fixed manual candidate |
| --- | --- | --- | --- |
| Signed symmetric FIR | One 4-tap window per cycle, two stages | Full-precision signed convolution and valid | Exact-width pre-adds then two multipliers |
| MCM | One input per cycle, one stage, full output widths | Gains 3, 7 and 21 and valid | Shift/add/sub with shared gain-7 output |
| Modular cubic polynomial | Input register and output register | Modulo-2^W cubic and valid | Horner in the original combinational stage |
| Saturating MAC | One registered pixel output | Sum of two scaled unsigned samples plus bias, saturating result, saturation flag, valid | Full-width shared-gain factoring followed by the same saturation |
| Odd-stride address alias controller | One-cycle collision pulse and sticky fault with clear priority | Addresses alias exactly when ring indices match | Compare indices, relying on odd stride being a unit modulo 2^W |

The FIR and polynomial reference use factored mathematics. MCM uses a shift-add
reference and the MAC reference uses the factorized mathematical sum plus a
numeric saturation comparison. This is a controlled test of formula alignment,
with structural overlap disclosed. The alias contract is at the index level.
The same property is used for raw, both classical arms and manual implementations.
Global EC substitutes the other implementation as reference, exposing the entire
registered output interface. Global EC answers a separate equivalence question.

Arms: raw RTLIL word-level preserving hierarchy, Yosys word-level
flatten/opt/wreduce/arithmetic-only aggressive share/opt, that recipe additionally
processed by alumacc/maccmap, techmapped and ABC-mapped to AND/inverter logic, manually rewritten RTL with the
raw recipe, and raw/manual all-output miter with the raw recipe. The classical
recipes can optimize the whole assertion model. Sharing is restricted to add/sub/mul. An abandoned initial smoke recipe ran
unrestricted aggressive sharing across the formal harness. Yosys removed the
assertion and cover and failed explicit cell-count checks. Those receipts remain
in screen-v1 and are excluded from the corrected complete screen. No retiming. One fresh compiler
and solver per trial. The same 12 s wall cap is shared between them, without
deducting warm-up or failed work. The clock starts before Yosys and the receipts
separate Yosys and SMTBMC. The width grid is 16/24/32. All statuses are retained.
The screen is serial with rotated arm order. TIMEOUT implies a 12 s censored
measurement, not a proof or an exact uncapped speedup.

Gate per family: at one width raw, both classical arms and global miter each
exceed 10 s or time out; the manual property passes and is at least 10x faster
than each measured/censored comparator. Any FAIL, ERROR, or UNKNOWN in those
arms disqualifies that row. At least three distinct families must satisfy the
timing gate, plus independently established cycle-equivalent candidates.
Global BMC timing on its own neither proves equivalence nor rules out different
global solvers. Phase 2 requires the gate and cannot use manual time as rewriter
time. Manual preparation is out of the Phase 1 timing and no end-to-end
rewriter speedup is measured here.

The 32-bit confirmation schedule, if run, is the four variable-variable families
(FIR, polynomial, saturating MAC, alias) with three fresh, interleaved repeats.
The full initial screen retains the MCM fast control and every other width.

## Manual candidate equivalence and controls

`audit_equivalence.py` elaborates the two fixed variants separately. It checks
named ABI signatures, verifies each state bit has a unique driver and checks
the same named register inventory, widths, positive clock edge, and direct
clock pin. For each current-state/input valuation it interprets supported
RTLIL connections and proves equality of every next-state expression and
observable output. It also checks that the asserted reset forces every
register to the declared zero next state. Induction on state equality after
the first reset gives cycle-accurate equivalence over two-state histories.
The trusted base is the Yosys frontend, restricted RTLIL interpreter and Z3.

The checked source queries use exact bit-vector widths. Z3's polynomial
normalization is part of the trusted solver preprocessing. Carry-preserving
sign/zero extension lifting is checked separately when used. The alias
certificate uses a local exact-width case split on the least significant set
bit of the index difference and the structural fact that the stride is odd.
The files preserve the original query as comments and the asserted simplified
query as SMT-LIB. The audit re-elaborates from source and does not trust saved
labels. This is a Phase 1 manual-candidate equivalence audit, independent of
the property harness and global miter; it does not consume Egg plans.

`check_probe.py` lints each variant/width with Verilator and runs deterministic
Icarus comparisons using both edge and random inputs, including multiple resets.
Its rejection controls cover truncation, mixed signedness, wrong algebra,
clock-edge changes, lost registers, an altered valid transition with identical
registers, and a reset value mismatch. The separate formal controls expect
each cover to be reachable and each injected output mismatch to fail; all
induction statuses are retained.
