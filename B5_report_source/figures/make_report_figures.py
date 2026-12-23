#!/usr/bin/env python3
"""Regenerate the final-paper figures from the archived machine-readable receipts.

Usage:  python3 make_report_figures.py REPO_ROOT [OUT_DIR]

Inputs (all on branch p4):
  verif_rtl_rewrite/phase2_egraph/benchmark_receipts.csv
  verif_rtl_rewrite/phase2_egraph/results/end-to-end-v1/*/rewrite/rewrite_timing.json
  results/milestone4/persistent-worker-ablation/summary.json
Outputs: fig_phase2.pdf (Fig. 2) and fig_m4.pdf (Fig. 3), plus figure_data.json.
"""
import csv
import glob
import json
import os
import statistics as st
import sys
from collections import defaultdict

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager

REPO = sys.argv[1]
OUT = sys.argv[2] if len(sys.argv) > 2 else os.path.dirname(os.path.abspath(__file__))
os.makedirs(OUT, exist_ok=True)
CAP = 12.0
FAMS = ["alias", "fir", "fir6", "scale_cmp", "energy_elim"]
LABEL = {"alias": "alias", "fir": "fir", "fir6": "fir6 (held out)",
         "scale_cmp": "scale_cmp", "energy_elim": "energy_elim"}

for f in glob.glob("/usr/share/texmf/fonts/opentype/public/tex-gyre/texgyretermes-*.otf"):
    font_manager.fontManager.addfont(f)
plt.rcParams.update({
    "font.family": "serif", "font.serif": ["TeX Gyre Termes", "Times New Roman", "DejaVu Serif"],
    "mathtext.fontset": "stix", "pdf.fonttype": 42, "ps.fonttype": 42,
    "font.size": 7.5, "axes.labelsize": 7.5,
    "axes.titlesize": 8, "xtick.labelsize": 7, "ytick.labelsize": 7, "legend.fontsize": 6.6,
    "axes.linewidth": 0.6, "hatch.linewidth": 0.5,
})
C = {"base": "#c9ced6", "ours": "#1f4e8c", "pure": "#2a9d8f", "ord": "#e09f3e",
     "eager": "#9aa3b2", "smt": "#7b5ea7"}


def iqr(v):
    q = st.quantiles(v, n=4, method="inclusive") if len(v) > 1 else [v[0]] * 3
    return q[2] - q[0]


def phase2():
    rows = list(csv.DictReader(open(os.path.join(
        REPO, "verif_rtl_rewrite/phase2_egraph/benchmark_receipts.csv"))))
    cell = defaultdict(list)
    for r in rows:
        cell[(r["case"], int(r["width"]), r["arm"], r["cfg"], r["mode"])].append(r)

    def best_baseline(case, width, mode="bmc8"):
        """Fastest arm median; an arm with any failed repeat is censored at the cap."""
        best = CAP
        for arm in ("raw", "yosys_word", "yosys_abc", "global_ec"):
            for cfg in ("cfg_default", "cfg_stbv_noincr"):
                rs = cell[(case, width, arm, cfg, mode)]
                if rs and all(r["status"] == "PASS" for r in rs):
                    best = min(best, st.median(float(r["model_seconds"]) + float(r["solver_seconds"])
                                               for r in rs))
        return best

    def ours(case, width, mode="bmc8"):
        rs = cell[(case, width, "ours", "cfg_default", mode)]
        assert rs and all(r["status"] == "PASS" for r in rs), (case, width, mode)
        e2e = [float(r["end_to_end_seconds"]) for r in rs]
        pure = [float(r["model_seconds"]) + float(r["solver_seconds"]) for r in rs]
        return e2e, pure, rs

    data = {"w32": {}, "scaling": {}, "stages": {}, "obligations": {}}
    for case in FAMS:
        e2e, pure, rs = ours(case, 32)
        data["w32"][case] = {"baseline_floor": best_baseline(case, 32), "ours_median": st.median(e2e),
                             "ours_iqr": iqr(e2e), "pure_median": st.median(pure)}
        data["scaling"][case] = {w: {"ours": st.median(ours(case, w)[0]),
                                     "baseline": best_baseline(case, w)} for w in (16, 24, 32)}
        stage = defaultdict(list)
        for r in rs:
            stage["Frontend + egg + emit"].append(
                float(r["frontend"]) + float(r["rust_startup"]) + float(r["egg"]) + float(r["emit"]))
            stage["Local certify"].append(float(r["certify"]))
            stage["Replay"].append(float(r["replay"]))
            stage["Model + SMTBMC"].append(float(r["model_seconds"]) + float(r["solver_seconds"]))
        data["stages"][case] = {k: st.median(v) for k, v in stage.items()}
        for w in (16, 24, 32):
            t = json.load(open(os.path.join(
                REPO, f"verif_rtl_rewrite/phase2_egraph/results/end-to-end-v1/{case}-{w}-r0/"
                      "rewrite/rewrite_timing.json")))
            data["obligations"].setdefault(case, {})[w] = t["local_obligations"]

    fig, ax = plt.subplots(1, 3, figsize=(7.15, 2.45), gridspec_kw={"width_ratios": [1.2, 1, 1.05]})
    # (a) W32 BMC-8
    a = ax[0]
    h = 0.26
    for i, case in enumerate(FAMS):
        d = data["w32"][case]
        y = len(FAMS) - 1 - i
        a.barh(y + h, d["baseline_floor"], h, color=C["base"], edgecolor="#6b7280",
               lw=0.4, label="Best of 4 baselines (censored at cap)" if i == 0 else None)
        a.barh(y, d["ours_median"], h, color=C["ours"], xerr=d["ours_iqr"] / 2,
               error_kw={"lw": 0.6, "capsize": 1.2},
               label="Ours, end to end" if i == 0 else None)
        a.barh(y - h, d["pure_median"], h, color=C["pure"],
               label=r"$D_{\mathrm{verif}}$ model + solve only" if i == 0 else None)
        a.text(0.036, y + h, r"all time out ($>$12 s)", va="center", fontsize=5.8, color="#111827")
        a.text((d["ours_median"] + d["ours_iqr"] / 2) * 1.22, y, f"{d['ours_median']:.2f}",
               va="center", fontsize=6)
        a.text(d["pure_median"] * 1.18, y - h, f"{d['pure_median']:.2f}", va="center", fontsize=6)
    a.axvline(CAP, color="#b91c1c", lw=0.7, ls="--")
    a.set_xscale("log")
    a.set_xlim(0.03, 110)
    a.set_yticks(range(len(FAMS)))
    a.set_yticklabels([LABEL[c] for c in FAMS][::-1])
    a.set_xlabel("32-bit BMC-8 wall-clock time (s, log)")
    a.set_title("(a) 32-bit bounded check", loc="left")
    a.legend(loc="upper center", bbox_to_anchor=(0.36, -0.27), ncol=1, frameon=False,
             handlelength=1.4, borderpad=0, labelspacing=0.25)
    # (b) scaling
    b = ax[1]
    marks = ["o", "s", "^", "D", "v"]
    cols = ["#1f4e8c", "#2a9d8f", "#264653", "#e09f3e", "#b5403a"]
    for case, m, col in zip(FAMS, marks, cols):
        ws = (16, 24, 32)
        b.plot(ws, [data["scaling"][case][w]["ours"] for w in ws], marker=m, ms=3.2, lw=1,
               color=col, label=LABEL[case])
    for case, col in (("fir", cols[1]), ("fir6", cols[2])):
        v = data["scaling"][case][16]["baseline"]
        b.plot([16], [v], marker="x", ms=4.5, mew=1, color=col, ls="none")
        b.annotate("Raw " + case, (16, v), textcoords="offset points", xytext=(-4, -2), ha="right",
                   fontsize=6, color=col)
    b.axhline(CAP, color="#b91c1c", lw=0.7, ls="--")
    b.text(33.3, CAP * 0.66, "12 s cap", ha="right", fontsize=6, color="#b91c1c")
    b.set_yscale("log")
    b.set_xticks([16, 24, 32])
    b.set_xlim(9.6, 33.5)
    b.set_xlabel("Datapath width $W$ (bits)")
    b.set_ylabel("Ours, end-to-end BMC-8 (s, log)")
    b.set_title("(b) Width scaling", loc="left")
    b.legend(loc="upper center", bbox_to_anchor=(0.45, -0.27), ncol=2, frameon=False,
             handlelength=1.6, columnspacing=0.8, borderpad=0, labelspacing=0.25)
    # (c) stage shares
    c = ax[2]
    shades = ["#9aa3b2", "#e09f3e", "#b5403a", "#2a9d8f"]
    names = list(next(iter(data["stages"].values())).keys())
    for i, case in enumerate(FAMS):
        y = len(FAMS) - 1 - i
        total = sum(data["stages"][case].values())
        left = 0
        for n, col in zip(names, shades):
            frac = 100 * data["stages"][case][n] / total
            c.barh(y, frac, 0.62, left=left, color=col, edgecolor="white", lw=0.3,
                   label=n if i == 0 else None)
            if frac > 13:
                c.text(left + frac / 2, y, f"{frac:.0f}%", ha="center", va="center", fontsize=6,
                       color="white")
            left += frac
    c.set_xlim(0, 100)
    c.set_yticks(range(len(FAMS)))
    c.set_yticklabels([LABEL[x].replace(" (held out)", "") for x in FAMS][::-1])
    c.set_xlabel("Share of 32-bit end-to-end time (%)")
    c.set_title("(c) Where the time goes", loc="left")
    c.legend(loc="upper right", bbox_to_anchor=(1.02, -0.27), ncol=2, frameon=False,
             handlelength=1.2, columnspacing=0.8, borderpad=0, labelspacing=0.25)
    for x in ax:
        x.spines[["top", "right"]].set_visible(False)
        x.tick_params(width=0.5, length=2.5)
    fig.subplots_adjust(left=0.1, right=0.982, top=0.92, bottom=0.36, wspace=0.42)
    fig.savefig(os.path.join(OUT, "fig_phase2.pdf"))
    return data


def m4():
    s = json.load(open(os.path.join(
        REPO, "results/milestone4/persistent-worker-ablation/summary.json")))
    works = ["portfolio-09", "ladder", "matrix", "fifo16x16_holdout"]
    names = ["portfolio-09\n(6 req.)", "ladder\n(10)", "matrix\n(224)", "fifo16x16\n(16, held out)"]
    check_arms = [("egg_dependency_subprocess", "Eager egg", C["eager"]),
                  ("egg_demand_worker", "Demand-driven egg", C["ours"]),
                  ("ordinary_lazy_triage", "Ordinary lazy core", C["ord"]),
                  ("smt_subscope", "Direct SMT", C["smt"])]
    time_arms = [("egg_demand_subprocess", "Demand egg, subprocess", C["eager"]),
                 ("egg_demand_worker", "Demand egg, persistent worker", C["ours"]),
                 ("ordinary_lazy_triage", "Ordinary lazy core", C["ord"]),
                 ("smt_subscope", "Direct SMT", C["smt"])]
    data = {"checks": {}, "wall_ms": {}}
    fig, ax = plt.subplots(2, 1, figsize=(3.45, 3.55))
    for a, arms, key, ylabel, title in (
            (ax[0], check_arms, "checks", "Typed SMT checks (log)", "(a) Solver queries"),
            (ax[1], time_arms, "wall_ms", "Median wall time (ms, log)", "(b) Wall time, 5 repeats")):
        w = 0.2
        for j, (arm, lab, col) in enumerate(arms):
            vals, errs = [], []
            for wk in works:
                if key == "checks":
                    vals.append(s["workloads"][wk][arm]["all_typed_checks"])
                    errs.append(0)
                else:
                    t = s["interleaved_wall_seconds"][wk][arm]
                    vals.append(1000 * t["median"])
                    errs.append(1000 * t["iqr"] / 2)
                data[key].setdefault(wk, {})[arm] = vals[-1]
            xs = [i + (j - 1.5) * w for i in range(len(works))]
            a.bar(xs, vals, w, color=col, label=lab, yerr=errs if key != "checks" else None,
                  error_kw={"lw": 0.5, "capsize": 1})
            for x, v in zip(xs, vals):
                a.text(x, v * 1.08, f"{v:.0f}", ha="center", va="bottom", fontsize=5.2, rotation=90)
        a.set_yscale("log")
        a.set_xticks(range(len(works)))
        a.set_xticklabels(names if a is ax[1] else [""] * 4)
        a.set_ylabel(ylabel)
        a.set_title(title, loc="left")
        a.spines[["top", "right"]].set_visible(False)
        a.tick_params(width=0.5, length=2.5)
        a.legend(ncol=2, frameon=False, loc="upper left", bbox_to_anchor=(0.0, 1.0),
                 handlelength=1.1, columnspacing=0.8, labelspacing=0.2, borderpad=0)
    ax[0].set_ylim(5, 30000)
    ax[1].set_ylim(30, 300000)
    fig.subplots_adjust(left=0.15, right=0.995, top=0.94, bottom=0.115, hspace=0.24)
    fig.savefig(os.path.join(OUT, "fig_m4.pdf"))
    return data


if __name__ == "__main__":
    out = {"phase2": phase2(), "m4": m4()}
    json.dump(out, open(os.path.join(OUT, "figure_data.json"), "w"), indent=1, sort_keys=True)
    print(json.dumps(out["phase2"]["w32"], indent=1))
    print(json.dumps(out["phase2"]["obligations"]))
    print(json.dumps(out["phase2"]["scaling"]))
