#!/usr/bin/env python3
"""Render a crisp 1-page US Letter PDF of the 3-minute poster walkthrough script."""

from pathlib import Path
import textwrap
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

HERE = Path(__file__).resolve().parent
OUT_PDF = HERE / "COMS6998_B5_Walkthrough_Script.pdf"

NAVY = "#0C1F3F"
BLUE = "#1D4ED8"
TEAL = "#005F63"
TEAL_BG = "#F0FDFA"
SLATE = "#475569"

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "pdf.fonttype": 42,
})

fig = plt.figure(figsize=(8.5, 11.0), facecolor="white")
ax = fig.add_axes([0, 0, 1, 1])
ax.set_xlim(0, 8.5)
ax.set_ylim(0, 11.0)
ax.axis("off")

LEFT = 0.45
WIDTH = 7.60
y = 10.60

# Header
ax.text(LEFT, y, "COMS 6998 Group B5 — 3-Minute Poster Walkthrough Script",
        fontsize=13.6, fontweight="bold", color=NAVY, va="top", ha="left")
y -= 0.25
ax.text(LEFT, y, "Chiyu Chen · Mingyuan Zheng · Yiwen Chen  |  Fri, Dec 11 · Mudd 825  |  ~370 words (2:45–3:00)",
        fontsize=8.2, color=SLATE, va="top", ha="left")
y -= 0.21
ax.plot([LEFT, LEFT + WIDTH], [y, y], color=NAVY, lw=2.0)
y -= 0.13


def add_speaker(title, right_tag):
    global y
    h = 0.24
    ax.add_patch(Rectangle((LEFT, y - h), WIDTH, h, fc=NAVY, ec="none"))
    ax.text(LEFT + 0.09, y - h / 2, title, fontsize=8.9, fontweight="bold",
            color="white", va="center", ha="left")
    ax.text(LEFT + WIDTH - 0.09, y - h / 2, right_tag, fontsize=8.0, fontweight="bold",
            color="#93C5FD", va="center", ha="right")
    y -= (h + 0.08)


def add_cue(text):
    global y
    ax.text(LEFT, y, text, fontsize=8.2, fontweight="bold", color=BLUE, va="top", ha="left")
    y -= 0.155


def add_para(text, wrap_chars=106, fs=8.85, lh=0.152):
    global y
    lines = textwrap.wrap(text, width=wrap_chars)
    for line in lines:
        ax.text(LEFT, y, line, fontsize=fs, color="#111827", va="top", ha="left")
        y -= lh
    y -= 0.065


# Speaker 1
add_speaker("Speaker 1 — Hook, Motivation & Formal Trust Gap", "0:00 – 0:45  |  Banner → Sections I & II")
add_cue("[Point to Title Banner → Top-Left Section I]")
add_para(
    "Hi! Our project is proof-carrying word-level E-graph rewriting for formal RTL verification. "
    "Earlier in Milestones 1 to 4, we found a raw ceiling on small control-plane IPs — Z3 already "
    "finishes in 60 to 350 milliseconds, and an unaided LLM passed 6 out of 6 revisions on attempt one. "
    "Where formal verification actually breaks is wide arithmetic datapaths — 16- to 32-bit multipliers "
    "and arithmetic-gated FSMs — where yosys-smtbmc bit-blasts multipliers and times out past 12 seconds."
)
add_cue("[Point to Top-Right Section II — Red Box 'The Formal Trust Gap']")
add_para(
    "Prior RTL E-graph tools like ROVER and ASPEN optimize area, not verification, and emit no standalone "
    "proofs. And if we rewrite D_raw into a simpler D_verif, we hit the Formal Trust Gap: running a global "
    "equivalence checker between them times out on the exact same multipliers."
)

# Speaker 2
add_speaker("Speaker 2 — Methodology, Trust Boundary & M4 Engine", "0:45 – 1:30  |  Sections III & IV + Fig. 1")
add_cue("[Point to Mid-Left Section III — State-Cut Equation & Verilog Boxes]")
add_para(
    "So our methodology locks all register boundaries, clock edges, and synchronous resets — zero retiming. "
    "Proving reset, next-state, and output equality at every register cut guarantees cycle-accurate equivalence, "
    "transferring any safety proof from D_verif directly to D_raw. Instead of silicon area, our E-graph "
    "extractor penalizes multipliers quadratically (16 + w²), eliminating wide multipliers from control "
    "predicates — like cancelling an odd-stride ring multiplier in alias down to zero, or factoring symmetric "
    "FIR taps with exact (W+1)-bit carry-preserving pre-adders."
)
add_cue("[Point to Mid-Right Section IV — Fig. 1 (Orange Untrusted → Blue Trusted Arrows)]")
add_para(
    "In Figure 1, the Rust egg worker sits strictly in the untrusted zone. We reuse two M4 breakthroughs: "
    "demand-driven certification — certifying only used rewrite edges, cutting cold SMT checks from 399 to 2 "
    "(−99.5%) — and a persistent Rust worker that removes 200 ms quanta clock calibration for an 8.88× speedup, "
    "so egg runs in 1 millisecond. Every step is verified via small, exact-width local Z3 lemmas and re-checked "
    "from scratch by an out-of-process replay auditor."
)

# Speaker 3
add_speaker("Speaker 3 — Four-Regime Map, 32-Bit Results & Audit", "1:30 – 2:50  |  Sections V, VI & VII + Fig. 2")
add_cue("[Point to Section V Left Table — Four-Regime Map]")
add_para(
    "We didn't cherry-pick benchmarks. Strict pre-registered gates in Phases 1 and 1.5 gave us this four-regime "
    "map: control-plane IPs hit a raw ceiling; constant multipliers like MCM are already solved by Yosys plus "
    "ABC in 1.19 seconds; and — a key negative finding — reducing multiplier count from 4 to 3 or rewriting "
    "a² − b² into (a+b)(a−b) still times out if nonlinear multipliers remain in the cone. Only Regime 4 — "
    "eliminating nonlinear predicates or exposing zero-factor cancellation — breaks the bit-blasting wall."
)
add_cue("[Point to Section V Right Table — Highlighted fir6 Holdout & Fig. 2a]")
add_para(
    "On the right are our 32-bit results, using implementation-independent properties and a dual-encoding "
    "portfolio for every baseline. All four classical baselines time out at 12 seconds with 0 out of 15 "
    "unbounded proofs. Our automated pipeline — charging full end-to-end time including rewrite, certification, "
    "and replay — closes 15 out of 15 unbounded proofs: alias in 0.60 s (≥20×), 4-tap fir in 1.15 s (≥10×), "
    "and an unseen, hash-frozen 6-tap FIR holdout (fir6) in 2.46 s with zero rule tuning. On scale_cmp and "
    "energy_elim (18.7 s and 33 s), egg takes 1 ms and verifying D_verif takes 0.09 s; 99.4% is a one-time "
    "32-bit prefix proof run twice in certification and replay, amortizing to under 0.1 s for every additional property."
)
add_cue("[Point to Bottom-Left Section VI Negative Controls Table → Wrap Up]")
add_para(
    "Finally, our standalone auditor replayed 4,974 unsimplified Z3 CLI VCs with 100% UNSAT, passed 3,960 "
    "simulation cycles, and rejected 10 out of 10 directed negative controls, scoped honestly to post-reset "
    "2-state semantics under Z3 5.1.0. Happy to take any questions!"
)

# 30-second Elevator Pitch box
pitch_lines = textwrap.wrap(
    "\"Formal verification of RTL often times out on 32-bit multipliers because SMT solvers bit-blast them. "
    "We built a proof-carrying word-level E-graph rewriter that automatically transforms raw RTL into a "
    "cycle-accurate, independently Z3-certified version. Across five 32-bit datapath benchmarks — including "
    "an unseen 6-tap FIR holdout — all four classical Yosys/Z3 baselines time out with 0/15 unbounded proofs, "
    "while our end-to-end pipeline closes 15/15 unbounded proofs, down to 0.6–2.5 seconds on alias and FIR, "
    "backed by 4,974 standalone replayed Z3 proofs.\"",
    width=105,
)
box_h = 0.24 + len(pitch_lines) * 0.148 + 0.08
ax.add_patch(Rectangle((LEFT, y - box_h), WIDTH, box_h, fc=TEAL_BG, ec="#99F6E4", lw=0.8))
ax.add_patch(Rectangle((LEFT, y - box_h), 0.06, box_h, fc=TEAL, ec="none"))
ax.text(LEFT + 0.15, y - 0.08, "30-Second Quick Elevator Pitch (for walk-by visitors)",
        fontsize=8.4, fontweight="bold", color=TEAL, va="top", ha="left")
py = y - 0.26
for line in pitch_lines:
    ax.text(LEFT + 0.15, py, line, fontsize=8.4, color="#111827", va="top", ha="left")
    py -= 0.148

# Footer
fy = 0.42
ax.plot([LEFT, LEFT + WIDTH], [fy + 0.14, fy + 0.14], color="#CBD5E1", lw=0.8)
ax.text(LEFT, fy, "COMS 6998: AI-Native Computing · Columbia University", fontsize=7.8, color=SLATE, va="center")
ax.text(LEFT + WIDTH, fy, "Poster Artifact: milestone4/verif-rtl-rewrite @ 9b40775ca",
        fontsize=7.8, color=SLATE, va="center", ha="right")

fig.savefig(OUT_PDF, format="pdf")
plt.close(fig)
print("Wrote", OUT_PDF, "bytes:", OUT_PDF.stat().st_size, "final y:", round(y - box_h, 2))
