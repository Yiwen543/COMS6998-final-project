#!/usr/bin/env python3
"""Generate IEEE-styled vector SVG/PDF/PNG figures for the 36x48in Portrait Poster."""

from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
import numpy as np

OUT = Path(__file__).resolve().parent / "figures"
OUT.mkdir(parents=True, exist_ok=True)

NAVY = "#0C1F3F"
BLUE = "#1F4E8C"
TEAL = "#006D72"
RUST = "#A8382B"
AMBER = "#B86E11"
BG_UNT = "#FFF8F2"
BD_UNT = "#B44C1E"
BG_TRU = "#F2F7FD"
BD_TRU = "#1A457E"

plt.rcParams.update({
    "font.family": "serif",
    "font.serif": ["Times New Roman", "Times", "DejaVu Serif"],
    "mathtext.fontset": "stix",
    "pdf.fonttype": 42,
    "svg.fonttype": "none",
    "axes.edgecolor": "#243447",
    "axes.linewidth": 1.0,
})


def draw_box(ax, x, y, w, h, title, lines, fc="white", ec=NAVY, lw=1.45,
             title_fc=None, fontsize=9.8, title_size=10.8):
    box = FancyBboxPatch(
        (x, y), w, h,
        boxstyle="round,pad=0.006,rounding_size=0.012",
        fc=fc, ec=ec, lw=lw, zorder=3
    )
    ax.add_patch(box)
    hdr_h = min(0.088, h * 0.28)
    hdr = FancyBboxPatch(
        (x, y + h - hdr_h), w, hdr_h,
        boxstyle="round,pad=0.003,rounding_size=0.010",
        fc=title_fc or ec, ec=ec, lw=lw, zorder=4
    )
    ax.add_patch(hdr)
    ax.text(x + w / 2, y + h - hdr_h / 2, title,
            ha="center", va="center", fontsize=title_size,
            fontweight="bold", color="white", zorder=5)
    body_top = y + h - hdr_h - 0.014
    ax.text(x + w / 2, (body_top + y + 0.012) / 2, "\n".join(lines),
            ha="center", va="center", fontsize=fontsize,
            color="#121C26", linespacing=1.24, zorder=5)


def arrow(ax, x0, y0, x1, y1, label="", color=NAVY, lw=1.7, ly_off=0.022):
    ax.annotate(
        "", xy=(x1, y1), xytext=(x0, y0),
        arrowprops=dict(arrowstyle="-|>", color=color, lw=lw, mutation_scale=13.5),
        zorder=6
    )
    if label:
        ax.text((x0 + x1) / 2, (y0 + y1) / 2 + ly_off, label,
                ha="center", va="center", fontsize=9.0,
                fontweight="bold", color=color, zorder=7,
                bbox=dict(boxstyle="round,pad=0.12", fc="white", ec="none", alpha=0.93))


def build_fig1_architecture():
    """Compact high-legibility architecture diagram sized for a 17-inch portrait column."""
    fig = plt.figure(figsize=(11.2, 5.15), facecolor="white")
    ax = fig.add_axes([0.004, 0.006, 0.992, 0.988])
    ax.set_xlim(0, 1.0)
    ax.set_ylim(0, 1.0)
    ax.axis("off")

    # Top Untrusted Zone (middle-right of top row)
    unt_zone = FancyBboxPatch(
        (0.338, 0.535), 0.318, 0.450,
        boxstyle="round,pad=0.006,rounding_size=0.012",
        fc=BG_UNT, ec=BD_UNT, lw=1.4, ls="--", zorder=1
    )
    ax.add_patch(unt_zone)
    ax.text(0.497, 0.960, "UNTRUSTED E-GRAPH SEARCH",
            ha="center", va="center", fontsize=9.4, fontweight="bold", color=BD_UNT, zorder=2)

    # Trusted Zone wrapping Certifier (top-right)
    tru_zone = FancyBboxPatch(
        (0.684, 0.535), 0.306, 0.450,
        boxstyle="round,pad=0.006,rounding_size=0.012",
        fc=BG_TRU, ec=BD_TRU, lw=1.4, zorder=1
    )
    ax.add_patch(tru_zone)
    ax.text(0.837, 0.960, "TRUSTED LOCAL SMT CERTIFIER",
            ha="center", va="center", fontsize=9.4, fontweight="bold", color=BD_TRU, zorder=2)

    tru_bot = FancyBboxPatch(
        (0.010, 0.015), 0.980, 0.445,
        boxstyle="round,pad=0.006,rounding_size=0.012",
        fc=BG_TRU, ec=BD_TRU, lw=1.4, zorder=1
    )
    ax.add_patch(tru_bot)
    ax.text(0.415, 0.436, "TRUSTED SYNTHESIS, OUT-OF-PROCESS REPLAY & FORMAL VERIFICATION",
            ha="center", va="center", fontsize=9.3, fontweight="bold", color=BD_TRU, zorder=2)

    # Row 1 Boxes (Left -> Right: 1 -> 2 -> 3)
    draw_box(
        ax, 0.012, 0.552, 0.296, 0.388,
        "1. Yosys RTLIL Frontend",
        [
            "Input: Synthesizable D_raw.sv",
            "• Lock port ABI & signedness",
            "• Lock all $dff state cuts,",
            "  posedge clk & sync reset",
            "• Encode cones in typed BV_w IR"
        ],
        fc="#F8FAFC", ec=NAVY, fontsize=9.5, title_size=10.5
    )

    draw_box(
        ax, 0.352, 0.552, 0.290, 0.378,
        "2. Persistent Rust egg Worker",
        [
            "• 7 width/sign-guarded rules",
            "  (carry lift, odd ring unit,",
            "  square & scale monotonicity)",
            "• Cost: c(mul_w) = 16 + w²",
            "• Shared-DAG extract + plan"
        ],
        fc="white", ec=BD_UNT, fontsize=9.4, title_size=10.4
    )

    draw_box(
        ax, 0.698, 0.552, 0.278, 0.378,
        "3. Demand-Driven Z3 VCs",
        [
            "• Certify ONLY used edges",
            "• W-step prefix order & LSB",
            "  lemmas + carry-lift VCs",
            "• Reject literal (assert false)",
            "• Emit local.smt2 + proof.json"
        ],
        fc="white", ec=BLUE, fontsize=9.4, title_size=10.4
    )

    # Row 2 Boxes (Snake Right -> Left: 4 -> 5 -> 6, zero crossing lines!)
    draw_box(
        ax, 0.684, 0.032, 0.292, 0.372,
        "4. Cycle-Locked Emitter",
        [
            "• Synthesize D_verif.sv with",
            "  explicit shared DAG wires",
            "• Identical registers S & latency",
            "• Verilator lint (0 warnings)",
            "  + 3,960 Icarus sim cycles"
        ],
        fc="white", ec=TEAL, fontsize=9.4, title_size=10.4
    )

    draw_box(
        ax, 0.354, 0.032, 0.292, 0.372,
        "5. Out-of-Process Replay",
        [
            "Standalone replay_checker.py:",
            "• Fresh Yosys re-elaboration",
            "  of D_raw.sv & D_verif.sv",
            "• SHA-256 parity + Z3 CLI:",
            "  4,839 local + 135 endpoint VCs"
        ],
        fc="white", ec=NAVY, fontsize=9.4, title_size=10.4
    )

    draw_box(
        ax, 0.024, 0.032, 0.292, 0.372,
        "6. Downstream Verification",
        [
            "yosys-smtbmc -s z3 on D_verif",
            "with non-isomorphic spec P:",
            "• 8-state BMC + k-induction",
            "• Dual-encoding portfolio",
            "• 15/15 W32 unbounded proofs"
        ],
        fc="white", ec="#1B4332", fontsize=9.4, title_size=10.4
    )

    # Orthogonal non-crossing arrows (1 -> 2 -> 3 -> 4 -> 5 -> 6)
    arrow(ax, 0.308, 0.74, 0.352, 0.74, "BV IR", color=BLUE, ly_off=0.038)
    arrow(ax, 0.642, 0.74, 0.698, 0.74, "Plan", color=BD_UNT, ly_off=0.038)
    arrow(ax, 0.837, 0.552, 0.837, 0.404, "Certified DAG", color=TEAL, ly_off=0.002)
    arrow(ax, 0.684, 0.218, 0.646, 0.218, "D_verif", color=TEAL, ly_off=0.038)
    arrow(ax, 0.354, 0.218, 0.316, 0.218, "Replayed", color=NAVY, ly_off=0.038)

    fig.savefig(OUT / "fig1_architecture.svg", bbox_inches="tight", pad_inches=0.03)
    fig.savefig(OUT / "fig1_architecture.pdf", bbox_inches="tight", pad_inches=0.03)
    fig.savefig(OUT / "fig1_architecture.png", dpi=240, bbox_inches="tight", pad_inches=0.03)
    plt.close(fig)


def build_fig2_results():
    """Full-width 3-panel IEEE evaluation chart sized for 35-inch portrait width."""
    fig = plt.figure(figsize=(17.2, 4.45), facecolor="white")

    # Panel (a): W32 Verification Latency
    ax1 = fig.add_axes([0.072, 0.235, 0.252, 0.655])
    families = ["alias (2->0 mul)", "fir (4->2 mul)", "fir6 [Hold] (6->3)",
                "scale_cmp (2->0)", "energy_elim (2->0)"]
    y = np.arange(len(families))
    baseline_cap = [12.0] * 5
    ours_e2e = [0.602, 1.151, 2.100, 18.702, 32.979]
    ours_smt = [0.074, 0.798, 1.706, 0.096, 0.093]

    h = 0.255
    ax1.barh(y - h, baseline_cap, height=h, color="#CBD5E1", edgecolor="#475569",
             hatch="///", label="Best of 4 Baselines (All TO @ 12 s)", zorder=3)
    ax1.barh(y, ours_e2e, height=h, color=BLUE,
             label="Ours End-to-End (incl. Certify + Replay)", zorder=4)
    ax1.barh(y + h, ours_smt, height=h, color=TEAL,
             label="Ours Pure D_verif SMTBMC (Amortized)", zorder=4)

    ax1.axvline(12.0, color=RUST, ls="--", lw=1.5, zorder=5)
    ax1.set_ylim(-0.65, 4.55)
    ax1.text(13.5, -0.50, "12 s Cap\n(0/15 base.)", color=RUST,
             fontsize=8.8, fontweight="bold", ha="left", va="top")

    ax1.set_xscale("log")
    ax1.set_xlim(0.03, 145.0)
    ax1.set_yticks(y, labels=families, fontsize=9.6)
    ax1.invert_yaxis()
    ax1.tick_params(axis="x", labelsize=9.2)
    ax1.set_xlabel("Wall-Clock Time (s, log scale)", fontsize=10.2, fontweight="bold", labelpad=3)
    ax1.set_title("(a) W32 BMC-8 Verification Latency (3x Median)",
                  fontsize=11.2, fontweight="bold", color=NAVY, pad=8)
    ax1.grid(axis="x", which="major", color="#E2E8F0", lw=0.8, zorder=0)
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)

    for i, (e2e, smt) in enumerate(zip(ours_e2e, ours_smt)):
        ax1.text(e2e * 1.13, i, f"{e2e:.2f}s", va="center", ha="left",
                 fontsize=8.9, fontweight="bold", color=BLUE)
        ax1.text(smt * 1.13, i + h, f"{smt:.3f}s", va="center", ha="left",
                 fontsize=8.6, color=TEAL, fontweight="bold")

    ax1.legend(loc="upper center", bbox_to_anchor=(0.48, -0.155),
               ncol=1, frameon=False, fontsize=9.0, handlelength=1.8)

    # Panel (b): Width Scaling 16 / 24 / 32-bit
    ax2 = fig.add_axes([0.388, 0.235, 0.232, 0.655])
    widths = np.array([16, 24, 32])
    series = [
        ("alias (Ours E2E)", [0.524, 0.587, 0.602], BLUE, "o", "-"),
        ("fir (Ours E2E)", [0.492, 0.748, 1.151], TEAL, "s", "-"),
        ("fir6 Holdout (Ours E2E)", [0.748, 1.035, 2.100], "#1B4332", "^", "-"),
        ("scale_cmp (Cert+Replay)", [2.662, 7.463, 18.702], AMBER, "D", "--"),
        ("energy_elim (Cert+Replay)", [4.979, 16.504, 32.979], RUST, "v", "--"),
    ]
    for label, vals, col, mk, ls in series:
        ax2.plot(widths, vals, marker=mk, ls=ls, lw=2.1, ms=6.0, color=col, label=label, zorder=4)

    ax2.axhline(12.0, color="#475569", ls=":", lw=1.35, zorder=2)
    ax2.text(15.6, 13.0, "12 s Baseline Timeout Cap", fontsize=8.8, color="#334155")
    ax2.set_yscale("log")
    ax2.set_xlim(14.8, 33.2)
    ax2.set_ylim(0.32, 48.0)
    ax2.set_xticks([16, 24, 32], labels=["16-bit", "24-bit", "32-bit"], fontsize=9.6)
    ax2.tick_params(axis="y", labelsize=9.2)
    ax2.set_xlabel("Datapath Bit-Width W", fontsize=10.2, fontweight="bold", labelpad=3)
    ax2.set_ylabel("End-to-End Time (s, log)", fontsize=10.2, fontweight="bold")
    ax2.set_title("(b) Bit-Width Scaling (BMC-8 End-to-End)",
                  fontsize=11.2, fontweight="bold", color=NAVY, pad=8)
    ax2.grid(True, which="major", color="#E2E8F0", lw=0.8, zorder=0)
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)
    ax2.legend(loc="upper center", bbox_to_anchor=(0.50, -0.155),
               ncol=2, frameon=False, fontsize=8.5, columnspacing=0.9, handlelength=1.7)

    # Panel (c): M4 Engine Ablations
    ax3 = fig.add_axes([0.735, 0.235, 0.250, 0.655])
    metrics = [
        "Cold SMT Checks\n(Portfolio-09)",
        "Matrix Fact Checks\n(224 Requests)",
        "Worker Wall Time\n(33 Rust Calls)",
        "Live Prompt Bloat\n(gpt-6.1-sol vs Raw)"
    ]
    before_txt = ["399", "476", "7.38 s", "+199.5%"]
    after_txt = ["2 (-99.5%)", "26 (-94.5%)", "0.83 s (8.88x)", "+1.72%"]
    rel_after = [2 / 399 * 100, 26 / 476 * 100, 0.8317 / 7.3819 * 100, 1.72 / 199.5 * 100]

    ym = np.arange(len(metrics))
    ax3.barh(ym - 0.17, [100, 100, 100, 100], height=0.31, color="#CBD5E1",
             edgecolor="#475569", label="M3 Eager / Subprocess Baseline (100%)", zorder=3)
    ax3.barh(ym + 0.17, rel_after, height=0.31, color=NAVY,
             label="M4 Demand-Driven + Persistent Worker", zorder=4)

    for i, (bt, at, ra) in enumerate(zip(before_txt, after_txt, rel_after)):
        ax3.text(97, i - 0.17, f"M3: {bt}", va="center", ha="right",
                 fontsize=8.8, color="#0F172A", fontweight="bold", zorder=5)
        ax3.text(ra + 2.5, i + 0.17, f"M4: {at}", va="center", ha="left",
                 fontsize=9.0, color=NAVY, fontweight="bold", zorder=5)

    ax3.set_xlim(0, 118)
    ax3.set_yticks(ym, labels=metrics, fontsize=9.4)
    ax3.invert_yaxis()
    ax3.tick_params(axis="x", labelsize=9.2)
    ax3.set_xlabel("Relative Cost (% of M3 Baseline)", fontsize=10.2, fontweight="bold", labelpad=3)
    ax3.set_title("(c) M4 Soundness Engine Efficiency Gains",
                  fontsize=11.2, fontweight="bold", color=NAVY, pad=8)
    ax3.grid(axis="x", color="#E2E8F0", lw=0.8, zorder=0)
    ax3.spines["top"].set_visible(False)
    ax3.spines["right"].set_visible(False)
    ax3.legend(loc="upper center", bbox_to_anchor=(0.48, -0.155),
               ncol=1, frameon=False, fontsize=9.0, handlelength=1.8)

    fig.savefig(OUT / "fig2_results.svg", bbox_inches="tight", pad_inches=0.03)
    fig.savefig(OUT / "fig2_results.pdf", bbox_inches="tight", pad_inches=0.03)
    fig.savefig(OUT / "fig2_results.png", dpi=240, bbox_inches="tight", pad_inches=0.03)
    plt.close(fig)


if __name__ == "__main__":
    build_fig1_architecture()
    build_fig2_results()
    print("Generated IEEE-font portrait figures in", OUT)
