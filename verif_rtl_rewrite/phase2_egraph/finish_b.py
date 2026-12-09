#!/usr/bin/env python3
"""Post-timing controls and report from the frozen benchmark receipts."""
import argparse
from collections import Counter
import csv
import json
from pathlib import Path
import statistics

import z3

from benchmark import MODES, CFG, simulate, test_phase
from negatives import run_all as negative_controls
from proof_chain import SOM_ONLY
from rtl_ir import Netlist
from run import TOOLS, run, save, sha


def read(path):
    return json.loads(path.read_text())


def load_rtl(path):
    module,=read(path)["modules"].values()
    return Netlist(module)


def direct_som(design,out):
    out.mkdir()
    raw=load_rtl(design/"raw.json")
    new=load_rtl(design/"independent/emitted.json").roots()
    script=[]
    for name,original in raw.roots().items():
        solver=z3.SolverFor("QF_BV")
        solver.add(z3.Not(original==new[name]))
        script.append(f'(echo "{name}")\n(reset)\n(set-logic QF_BV)\n'
                      f'(set-option :timeout 1000)\n{solver.sexpr()}\n{SOM_ONLY}\n')
    (out/"direct.smt2").write_text("".join(script))
    proc=run([TOOLS["z3"],"-smt2","direct.smt2"],out,"direct.log",20)
    lines=(out/"direct.log").read_text().splitlines()
    names=list(raw.roots())
    if (proc["returncode"]!=0 or len(lines)!=2*len(names) or lines[::2]!=names
            or any(v not in ("unsat","unknown","sat") for v in lines[1::2])):
        raise ValueError("invalid SOM-only receipt")
    result={"seconds":proc["seconds"],"endpoints":dict(zip(names,lines[1::2],strict=True)),
            "all_unsat":all(x=="unsat" for x in lines[1::2]),"query_sha256":sha(out/"direct.smt2")}
    save(out/"receipt.json",result)
    return result


def run_controls(perf,output,preflight):
    result=[]
    known={}
    metadata=read(perf/"metadata.json")
    if any(sha(Path(path))!=digest for path,digest in metadata["source_sha256"].items()):
        raise ValueError("timed sources were edited")
    for width,rep,case in metadata["case_schedule"]:
        design=perf/f"{case}-{width}-r{rep}"/"rewrite"
        proof=read(design/"proof.json")
        independent=read(design/"independent/receipt.json")
        fingerprint=sha(design/"D_verif.sv")
        assert independent["status"]=="PASS" and fingerprint==proof["target_sha256"]
        key=(case,width,fingerprint)
        if key not in known:
            node=output/f"{case}-{width}-r{rep}"
            node.mkdir()
            control=simulate(node/"simulate",case,width,design)
            statuses={}
            for kind in ("cover","mutate"):
                record=test_phase(node/"formal",case,width,"ours",CFG[0],design/"D_verif.sv",control=kind)
                statuses[kind]=record.get("control_result",{}).get("status")
            if statuses!={"cover":"PASS","mutate":"FAIL"}:
                raise ValueError(f"bad controls for {case}/{width}: {statuses}")
            known[key]={"case":case,"width":width,"rtl_sha256":fingerprint,"formal":statuses,
                        "sim":control,"som":direct_som(design,node/"som")}
            save(node/"checks.json",known[key])
        counts=[sum(c["type"]=="$mul" for c in load_rtl(path).cells.values())
                for path in (design/"raw.json",design/"independent/emitted.json")]
        result.append({"case":case,"width":width,"rep":rep,"rtl_sha256":fingerprint,
                       "rules":proof["used"],"local_obligations":independent["local"],
                       "emitted_obligations":independent["emitted"],"mul_cells":counts})
    negative_controls(preflight,output/"negatives")
    save(output/"validation.json",{"files":list(known.values()),"designs":result})


def median_iqr(values):
    median=statistics.median(values)
    if len(values)<2:
        return f"{median:.3f}"
    q=statistics.quantiles(values,n=4,method="inclusive")
    return f"{median:.3f} / {q[2]-q[0]:.3f}"


def percentile_text(r):
    if r["median_seconds"] is not None:
        return median_iqr(r["samples_seconds"])
    if r["all_censored"]:
        return "TO"
    counts=Counter(v for row in r["status_by_cfg"] for v in row.values())
    return "/".join(f"{n} {label}" for label,n in sorted(counts.items()))


def write_csv(path,trials):
    with path.open("w",newline="") as f:
        writer=csv.writer(f)
        writer.writerow(("case","width","repeat","arm","cfg","mode","status","model_seconds",
                         "solver_seconds","frontend","rust_startup","egg","certify","replay",
                         "emit","end_to_end_seconds"))
        for r in trials:
            for mode in MODES:
                timed=r[mode]
                stage=r["rewrite"] or {}
                y=r["yosys"]["seconds"]
                writer.writerow([r["case"],r["width"],r["repeat"],r["arm"],r["cfg"],mode,timed["status"],
                                 y,timed["total_seconds"]-y,stage.get("frontend"),r["worker_startup"],
                                 *(stage.get(k) for k in ("egg","certify","replay","emit")),
                                 timed.get("end_to_end_seconds")])


def table(gate,perf,checks,output):
    evidence=read(gate)
    stat=read(perf/"summary.json")
    validated=read(checks/"validation.json")
    md=["# Phase 2 · Proof-carrying word-level RTL rewriting","",
        "## Step A · 32-bit BMC8 gate","",
        f'**{"GO" if evidence["go"] else "NO-GO"}**. Admitted {len(evidence["admitted"])} families.',"",
        "Step A reused three hash-checked Phase 1.5 alias repeats. FIR, energy_elim and scale_cmp "
        "were measured fresh. The holdout was excluded from the gate.", "",
        "| Family | Width | Raw | Word | ABC | Global EC | Manual BMC8 | Manual induction step | Gate |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |"]
    arms=("raw","yosys_word","yosys_abc","global_ec")
    for item in evidence["records"]:
        trials=item["timing"]
        def shown(arm):
            val=[next(x for x in t["original_scores"] if x["arm"]==arm)["bmc8"]["fastest_pass"]
                 for t in trials]
            passes=[x for x in val if x is not None]
            return "TO" if not passes else f"{statistics.median(passes):.3f}"
        manual=[t["manual_induction"] for t in trials if t["manual_induction"] is not None]
        cols=[item["case"],str(item["width"]),*(shown(k) for k in (*arms,"manual")),
              f'{statistics.median(manual):.3f}' if manual else "TO",
              "admitted" if item["admitted"] else "comparison point"]
        md.append("| "+" | ".join(cols)+" |")

    w32_bmc={r["case"]:r["median_seconds"] for r in stat
             if (r["width"],r["arm"],r["mode"])==(32,"ours","bmc8")}
    measured=" · ".join(f'{case} {seconds:.3f} s' for case,seconds in w32_bmc.items()
                        if seconds is not None)
    md += ["","## Poster boundary summary","",
           "| Regime | Comparator | Observation |","| --- | --- | --- |",
           "| 1. Small control IP, M1–M4 | Direct reasoning and ordinary proof selection | Controller retest tied at 11/12 fault types. In M4 Stage 3 the Raw, ordinary and Egg arms all qualified 6/6 on first attempt. |",
           "| 2. Phase 1 constant products | Classical alumacc / techmap / ABC | At 32 bits ABC passed in 1.193 s, compared with Raw in 5.157 s. |",
           "| 3. Phase 1.5 polynomial rewrites | Strong solver portfolio and direct SOM | Energy-difference, complex and dualgain state cuts closed with direct SOM. Their clean Global-EC witnesses were subsecond. |",
           "| 4. Nonlinear predicate removal and zero-factor exposure | Dual solver configurations, "
           f"global miter and local replay | W32 automated BMC8 medians: {measured}. "
           "Local certification and replay dominate the two comparator workloads. |",
           "","## End-to-end timing","",
           "Seconds. Each cell gives median / IQR when all repeats pass. "
           "TO indicates both 12 s portfolio attempts timed out in every repeat. "
           "An induction step needs a passing BMC8 base for an unbounded conclusion. "
           "Ours charges frontend, worker startup, Egg, checked proof construction, local CLI "
           "solving, emission, standalone re-elaboration and replay, Yosys and SMTBMC.",""]
    cases=list(dict.fromkeys(r["case"] for r in stat))
    for w in (32,24,16):
        md.extend([f"### W{w}","","| Family | Mode | Raw | Word | ABC | Global EC | Ours end to end |",
                   "| --- | --- | ---: | ---: | ---: | ---: | ---: |"])
        for case in cases:
            for mode in MODES:
                by={r["arm"]:r for r in stat if r["case"]==case and r["width"]==w and r["mode"]==mode}
                md.append("| "+" | ".join([case,mode,*[percentile_text(by[a]) for a in (*arms,"ours")]])+" |")
        md.append("")
    trials=[json.loads(line) for line in (perf/"trials.jsonl").read_text().splitlines()]
    schedule=read(perf/"metadata.json")["case_schedule"]
    assert len(trials)==10*len(schedule)
    write_csv(output.parent/"benchmark_receipts.csv",trials)
    md += ["## W32 conservative speedup","",
           "For each baseline, a censored repeat contributes the 12 s cap as a lower bound. "
           "The comparison uses the smallest baseline median and the full Ours median. "
           "A bound below 1× does not rank actual completion time against censored baselines.",
           "", "| Family | Raw → emitted multipliers | BMC8 lower bound | Induction step lower bound |",
           "| --- | ---: | ---: | ---: |"]
    for case in cases:
        gains=[]
        for mode in MODES:
            group={r["arm"]:r for r in stat if r["case"]==case and r["width"]==32 and r["mode"]==mode}
            base=[]
            for arm in arms:
                row=group[arm]
                samples=[t if t is not None else
                         (12.0 if all(v=="TIMEOUT" for v in states.values()) else None)
                         for t,states in zip(row["samples_seconds"],row["status_by_cfg"],strict=True)]
                if all(t is not None for t in samples):
                    base.append(statistics.median(samples))
            ours=group["ours"]["median_seconds"]
            gains.append(f'{min(base)/ours:.2f}×' if len(base)==4 and ours is not None else "—")
        counts=next(r["mul_cells"] for r in validated["designs"] if r["case"]==case and r["width"]==32)
        md.append("| "+" | ".join([case,f"{counts[0]} → {counts[1]}",*gains])+" |")
    md += ["","## W32 automated timing by stage","",
           "Seconds, median / IQR over the same configuration choices as in the end-to-end table.",
           "",
           "| Family | Mode | Frontend | Worker start | Egg | Certify | Replay | Emit | Yosys model | SMTBMC | Total | Unbounded base + step |",
           "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for case in cases:
        for mode in MODES:
            choices=[]
            for rep in range(3):
                matches=[r for r in trials if (r["case"],r["width"],r["repeat"],r["arm"])==(case,32,rep,"ours")
                         and r[mode]["status"]=="PASS"]
                if matches:
                    choices.append(min(matches,key=lambda r:r[mode]["end_to_end_seconds"]))
            phases=[[] for _ in range(9)]
            for r in choices:
                t=r["rewrite"]
                y=r["yosys"]["seconds"]
                for group,v in zip(phases,[t["frontend"],r["worker_startup"],t["egg"],t["certify"],t["replay"],
                                           t["emit"],y,r[mode]["total_seconds"]-y,
                                           r[mode]["end_to_end_seconds"]],strict=True):
                    group.append(v)
            closed=sum(any(r["case"]==case and r["width"]==32 and r["arm"]=="ours"
                           and r["repeat"]==rep and r["bmc8"]["status"]==r["induction"]["status"]=="PASS"
                           for r in trials) for rep in range(3))
            closure="-" if mode=="bmc8" else f"{closed}/3"
            md.append("| "+" | ".join([case,mode,*(median_iqr(v) if len(v)==3 else "—" for v in phases),closure])+" |")
    md += ["","## W32 closed unbounded proofs","",
           "Seconds, median / IQR. A configuration must pass the eight-state base and "
           "its induction step. Yosys model generation is charged once, then both solver "
           "runs. Ours additionally charges the full rewriting and replay pipeline once. "
           "A dash indicates that at least one repeat lacks a closed proof.","",
           "| Family | Raw | Word | ABC | Global EC | Ours |",
           "| --- | ---: | ---: | ---: | ---: | ---: |"]
    for case in cases:
        cells=[]
        for arm in (*arms,"ours"):
            samples=[]
            for rep in range(3):
                passes=[]
                for r in trials:
                    if (r["case"],r["width"],r["arm"],r["repeat"]) != (case,32,arm,rep):
                        continue
                    base,step=(r[m] for m in MODES)
                    if base["status"]==step["status"]=="PASS":
                        metric="end_to_end_seconds" if arm=="ours" else "total_seconds"
                        passes.append(base[metric]+step["total_seconds"]-r["yosys"]["seconds"])
                if passes:
                    samples.append(min(passes))
            cells.append(median_iqr(samples) if len(samples)==3 else "—")
        md.append("| "+" | ".join([case,*cells])+" |")
    md += ["","## W32 automated portfolio costs","",
           "Seconds, median / IQR. The recipe starts with default. A failed default "
           "charges its elapsed time before the alternate starts. The both-attempts "
           "column charges both model-and-solver runs and charges the rewrite and "
           "replay once per repeat.","",
           "| Family | Mode | Default-first successful portfolio | Both attempts |",
           "| --- | --- | ---: | ---: |"]
    for case in cases:
        for mode in MODES:
            first=[]
            all_cost=[]
            for rep in range(3):
                selected={r["cfg"]:r for r in trials if
                          (r["case"],r["width"],r["repeat"],r["arm"])==(case,32,rep,"ours")}
                default,alt=(selected[cfg][mode] for cfg in CFG)
                fixed=default["end_to_end_seconds"]-default["total_seconds"]
                both=fixed+default["total_seconds"]+alt["total_seconds"]
                all_cost.append(both)
                if default["status"]=="PASS":
                    first.append(default["end_to_end_seconds"])
                elif alt["status"]=="PASS":
                    first.append(both)
            md.append("| "+" | ".join([case,mode,median_iqr(first) if len(first)==3 else "—",
                                       median_iqr(all_cost)])+" |")
    designs=validated["designs"]
    unique_outputs=validated["files"]
    negatives=read(checks/"negatives/summary.json")
    md += ["","## Independent audit and limitations","",
           f'{len(designs)} generated designs passed standalone CLI replay with '
           f'{sum(r["local_obligations"] for r in designs):,} local and '
           f'{sum(r["emitted_obligations"] for r in designs):,} emitted output/next-state obligations. '
           'The replay reconstructs unsimplified queries and records solver tactics in the SMT-LIB. '
           f'{len(unique_outputs)} distinct source outputs passed lint, '
           f'{sum(r["sim"]["cycles"] for r in unique_outputs):,} total Icarus cycles, '
           'cover, and the expected mutation failure.', "",
           "| Directed negative | Observed outcome |", "| --- | --- |"]
    for r in negatives:
        md.append(f'| {r["negative"].replace("_"," ")} | {r["outcome"]} |')
    md += ["", "| W32 family | Exact-boundary SOM only | Unsat endpoints | Wall (s) |",
           "| --- | --- | ---: | ---: |"]
    for r in validated["files"]:
        if r["width"]==32:
            a=r["som"]
            valid=sum(v=="unsat" for v in a["endpoints"].values())
            md.append(f'| {r["case"]} | {"closed" if a["all_unsat"] else "incomplete"} | '
                      f'{valid}/{len(a["endpoints"])} | {a["seconds"]:.3f} |')
    md += ["","The proof covers post-reset 2-state behavior under the checked register map. "
           "The RTLIL frontend supports flat single-positive-edge datapaths with the declared "
           "word-level operators. Extraction is a greedy shared-DAG approximation. "
           "The evaluation uses Z3 5.1.0 and authored RTL. Vendor synthesis, Bitwuzla, "
           "Boolector, four-state behavior and production workloads are outside that scope.", ""]
    tool=read(perf/"metadata.json")["tool"]
    md += ["## Run provenance", "",
           f'Archive base `7d50152f1`. {tool["yosys"]}. {tool["z3"]}. '
           f'{len(trials)} configuration trials and {len(trials)*len(MODES)} mode receipts. '
           'The benchmark rotates arm and configuration order in a single serial process. '
           'Validation jobs start after timing is complete.', "",
           "The timing journal and SHA-256 source inventory are in the end-to-end run directory. "
           "The flattened mode receipts are in [benchmark_receipts.csv](benchmark_receipts.csv).", ""]
    output.write_text("\n".join(md).rstrip()+"\n")


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("gate",type=Path)
    p.add_argument("perf",type=Path)
    p.add_argument("preflight",type=Path)
    p.add_argument("validation",type=Path)
    p.add_argument("report",type=Path)
    args=p.parse_args()
    args.validation.mkdir(parents=True,exist_ok=False)
    run_controls(args.perf.resolve(),args.validation.resolve(),args.preflight.resolve())
    table(args.gate,args.perf,args.validation,args.report)


if __name__=="__main__":
    main()
