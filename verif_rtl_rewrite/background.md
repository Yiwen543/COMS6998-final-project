# Phase 0 · Bounded project handoff

1. M1 proposed a tool-in-the-loop CVDP verification agent using execution feedback for testbench or assertion generation.
2. M1–M2 established Verilator source coverage, Icarus replay, and separate specification checkers.
3. M2's Controller B/C retest tied at 11/12 distinct fault types, with 8.29% more tokens in the Egg arm.
4. The earlier offline FIFO diagnostic measured about 4.48 ms median for ordinary cold loading and checking.
5. M3 shifted to audit and maintenance of scoped proofs for designs and LLM monitor revisions.
6. M3 ordinary and Egg each reduced the Controller finite-trace obligation count from 148 to 87.
7. The M3 Frame transaction specification raised fixed mutant detection from 3/6 to 6/6.
8. Scoped dependency reuse classified all 264 M3 requests consistently with the independent typed oracle.
9. M4 Stage 0 lowered 399 first-proof typed checks to 2 on portfolio-09, for both Egg and ordinary-lazy.
10. M4 Stage 1's persistent worker reduced matrix Egg median from 7.38 s to 0.83 s with exact evidence parity. Ordinary-lazy was about 0.37 s.
11. M4 Stage 2's dependency-aware extraction avoided some reproofs on predeclared guard migrations.
12. M4 Stage 3 qualified 6/6 on first attempt in all arms. Raw, ordinary, and Egg used 5,830, 5,906, and 5,930 tokens.
13. M4's worker protocol and proof-promotion separation are reusable patterns. RTL width, signedness, and state cuts require new front-end semantics.
14. ASPEN evaluates word-level RTL equality saturation with feedback directed at PPA.
15. e-boost studies DAG extraction costs and shared subexpressions. FMCAD 2023 already describes word-level datapath equivalence proof decomposition.
16. This probe asks whether word-level normalization materially reduces downstream formal cost on real arithmetic structures under an identical specification and state boundary.

Scope of reading: main's AGENTS, proposal, handoff, status, and experiment protocol,
the supplied ASPEN and e-boost PDF abstracts, M3 report entry and related-work note,
M4 Stage 0–3 result summaries, and the four named planner/worker/proof/audit source slices.
No prior experiments were rerun as historical evidence.
