#!/usr/bin/env python3
"""Recompute the gate and render a durable comparison from Phase 1.5 receipts."""
import argparse
from collections import Counter
import json
from pathlib import Path
import re

from run import ARMS, CAP, CASES, CFG, COVERS, ROOT, SUITE, candidate, save, sha, summarize
from clean_gate import EXCLUSIONS


def read(path):
    return json.loads(path.read_text())


def trials(directory):
    return [json.loads(line) for line in (directory/"trials.jsonl").read_text().splitlines()]


def artifact_map():
    original=read(ROOT/"original_sha256.json")
    root=SUITE.parent
    actual={str(f.relative_to(root)):sha(f) for f in SUITE.rglob("*")
            if f.is_file() and "phase1_5" not in f.parts and "__pycache__" not in f.parts}
    assert actual==original, "frozen Phase 1 artifacts differ"
    return {"files":len(original),"sha256_of_inventory":sha(ROOT/"original_sha256.json")}


def check_trials(screen, *, confirm=False):
    meta=read(screen/"metadata.json")
    assert all(sha(SUITE/f)==digest for f,digest in meta["source_sha256"].items())
    rows=trials(screen)
    assert rows and len(rows)==len({(r["case"],r["width"],r["arm"],r["cfg"],r["repeat"]) for r in rows})
    if not confirm:
        assert len(rows)==len(CASES)*3*len(ARMS)*len(CFG)
    for row in rows:
        p=screen/Path(row["directory"]).name
        saved=read(p/"receipt.json")
        assert {k:v for k,v in row.items() if k!="repeat"}==saved
        if "model_sha256" in row:
            assert sha(p/"model.smt2")==row["model_sha256"]
            assert sha(p/"bmc.log")==row["bmc8"]["step_log_sha256"]
            if row["bmc5"]["status"]=="PASS":
                assert "Checking assertions in step 5" in (p/"bmc.log").read_text()
    scores=summarize(rows)
    assert scores==read(screen/"portfolio.json")
    return rows,scores


def formal_controls(path,case,width):
    selected=[r for r in trials(path) if (r["case"],r["width"])==(case,width)]
    exact={(r["arm"],r["control"]) for r in selected}
    if exact!={(a,c) for a in ("raw","manual") for c in ("cover","mutate")}:
        return False
    for r in selected:
        p=path/Path(r["directory"]).name
        if "control_result" not in r or not (p/"control.log").is_file():
            return False
        log=(p/"control.log").read_text()
        if r["control"]=="mutate":
            if r["control_result"]["status"]!="FAIL" or "Assert failed" not in log:
                return False
        else:
            labels=[line for line in log.splitlines() if "Reached cover statement" in line]
            if r["control_result"]["status"]!="PASS" or len(labels)!=COVERS[case]:
                return False
    return True


def fmt(mode):
    if mode["fastest_pass"] is not None:
        return f'{mode["fastest_pass"]:.3f}'
    return "/".join(mode["statuses"])


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("results",type=Path)
    parser.add_argument("--audit",default="audit-v1")
    parser.add_argument("--checks",default="checks-v1")
    parser.add_argument("--confirm")
    parser.add_argument("--clean-recheck")
    parser.add_argument("--report",type=Path,required=True)
    args=parser.parse_args()
    p=args.results.resolve()
    frozen=artifact_map()
    detected=(p/"legacy-interference/detection.json").exists()
    if detected:
        assert args.clean_recheck and args.confirm and args.confirm!="confirm-v1", (
            "the legacy process overlapped the original timing")
    clean=[]
    if args.clean_recheck:
        recheck=p/args.clean_recheck
        clean=read(recheck/"exclusions.json")
        assert len(clean)==len(EXCLUSIONS)
        for row,(case,arm,cfg,mode) in zip(clean,EXCLUSIONS,strict=True):
            assert (row["case"],row["arm"],row["cfg"],row["mode"])==(case,arm,cfg,mode)
            build=read(recheck/f"{case}-{arm}-{cfg}"/"receipt.json")
            assert build[mode]["status"]==row["status"]=="PASS"
            assert build[mode]["total_seconds"]==row["seconds"]<=10.0 and row["excludes"]
    rows,scores=check_trials(p/"screen-v1")
    audit=read(p/args.audit/"summary.json")
    checks=read(p/args.checks/"summary.json")
    replay_receipt=read(p/"proof-replay-v1.json")
    replayed=replay_receipt["pairs"]
    assert sorted((a["case"],a["width"]) for a in audit)==sorted(
        (case,w) for case in CASES for w in (16,24,32))
    negative=[r for r in checks if "negative" in r]
    assert negative
    passing={}
    for case in CASES:
        related=[r for r in scores if r["case"]==case and r["width"]==32]
        manual=next(r for r in related if r["arm"]=="manual")
        qualifies=all(candidate(scores,case,0,m) and all(
            s in ("PASS","TIMEOUT") for s in manual[m]["statuses"])
            for m in ("bmc5","bmc8"))
        closure=next(r for r in audit if r["case"]==case and r["width"]==32)
        validate=next(r for r in checks if r.get("case")==case and r["width"]==32)
        verified=next((row for row in replayed if row["case"]==case and row["width"]==32),{})
        archive=p/args.audit/f"{case}-32"/"audit.json"
        passing[case]={"timing":qualifies,
                       "cover_and_mutate":formal_controls(p/"formal-controls-v1",case,32),
                       "closed_cli_proof":closure["status"]=="PASS" and bool(verified.get("verified"))
                       and verified.get("audit_sha256")==sha(archive),
                       "lint_and_simulation":validate["pass"],
                       "negative_controls":all(r["pass"] for r in negative),
                       "three_confirmations":False,
                       "direct_som_all_state_endpoints":closure["direct_som_all_state_endpoints"]}
    if args.confirm:
        confirm_rows,confirmation=check_trials(p/args.confirm,confirm=True)
        assert len(confirm_rows)==sum(x["timing"] for x in passing.values())*30
        for case in CASES:
            passing[case]["three_confirmations"]=all(candidate(confirmation,case,i,m)
                for i in (1,2,3) for m in ("bmc5","bmc8"))
    qualified=[case for case,gates in passing.items() if all(v for k,v in gates.items()
                  if k!="direct_som_all_state_endpoints")]
    counts={mode:dict(Counter(r[mode]["status"] for r in rows))
            for mode in ("bmc5","bmc8","induction")}
    result={"go":len(qualified)>=3,"qualified":qualified,"threshold":3,"families":passing,
            "statuses":counts,"preserved":frozen,"clean_exclusions":clean}
    save(p/"go_no_go.json",result)
    report=["# Phase 1.5 results","",
            f'**{"GO pending user approval" if result["go"] else "NO-GO"}**. '
            f'{len(qualified)} W32 families met every gate. Required: three. '
            f'Qualified: {", ".join(qualified) or "none"}.',"",
            f'The original archive inventory verified {frozen["files"]} file hashes.',"",
            "The table shows the fastest passing configuration in seconds for each arm. "
            "Two outcomes are listed where neither passed, in default/STBV order. "
            "Per-configuration timing, solver stages, and Manual serial totals are in "
            "[the raw CSV](results/screen-v1/trials.csv) and "
            "[the portfolio receipts](results/screen-v1/portfolio.json).",""]
    if clean:
        report += ["## Timing provenance","",
                   "A legacy Phase 1 solver was found active after the full matrix and "
                   "the first confirmation. These historical runs remain archived and may "
                   "have experienced contention. The legacy solver was stopped, the prior "
                   "log was restored to its exact frozen hash, and the appended bytes "
                   "were separately preserved. Only the clean negative-gate witnesses and "
                   "the three clean confirmations settle the W32 decision.","",
                   "| Family | Clean baseline witness | Mode | Wall (s) |",
                   "| --- | --- | --- | ---: |"]
        for v in clean:
            report.append(f'| {v["case"]} | {v["arm"]}, {v["cfg"]} | {v["mode"]} | {v["seconds"]:.3f} |')
        report += ["","[Restoration record](results/legacy-interference/restoration.json) · "
                   f"[Clean exclusion receipts](results/{args.clean_recheck}/exclusions.json).","",
                   "## Original screen",""]
    for mode,title in (("bmc5","Five-state BMC prefix"),("bmc8","Eight-state BMC"),
                       ("induction","Induction step at depth eight")):
        report += [f"## {title}","",
                   "| Family | Width | Raw | Word | ABC | Global EC | Manual | Manual serial first pass |",
                   "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
        lookup={(r["case"],r["width"],r["arm"]):r[mode] for r in scores}
        for case in CASES:
            for width in (16,24,32):
                best=[fmt(lookup[case,width,arm]) for arm in ARMS]
                first=lookup[case,width,"manual"]["serial_first_pass"]
                report.append("| "+" | ".join([case,str(width),*best,
                                               f"{first:.3f}" if first is not None else "—"])+" |")
        report+=[""]
    report += ["## W32 gate and audit","",
               "| Family | Timing | Cover/mutate | CLI proof | Lint/sim | Negatives | 3 repeats | Direct SOM |",
               "| --- | --- | --- | --- | --- | --- | --- | --- |"]
    for case,gates in passing.items():
        report.append("| "+" | ".join([case,*("yes" if value else "—" for value in gates.values())])+" |")
    report+=["","The audit establishes post-reset cycle equivalence under two-state "
             "semantics. Four-state X/Z propagation is outside scope. Induction-step "
             "success requires bounded-base success for an unbounded conclusion. Results use "
             "Z3 5.1.0 only. Bitwuzla and Boolector were outside this experiment.",""]
    report += ["## Manual W32 portfolio costs","",
               "Each entry lists observed seconds or timeout for 5-state BMC / 8-state BMC / induction.",
               "The two BMC8 portfolio columns charge the cap for a timed-out configuration.","",
               "| Family | Default | STBV/noincr | BMC8 both attempts | BMC8 serial first pass |",
               "| --- | --- | --- | ---: | ---: |"]
    def triples(r):
        return " / ".join(f'{r[m]["total_seconds"]:.3f}' if r[m]["status"]=="PASS"
                          else r[m]["status"] for m in ("bmc5","bmc8","induction"))
    for case in CASES:
        manual=[r for r in rows if r["case"]==case and r["width"]==32 and r["arm"]=="manual"]
        default,alt=sorted(manual,key=lambda r:CFG.index(r["cfg"]))
        portfolio=next(r["bmc8"] for r in scores if r["case"]==case and
                       r["width"]==32 and r["arm"]=="manual")
        first=portfolio["serial_first_pass"]
        report.append("| "+" | ".join([case,triples(default),triples(alt),
                      f'{portfolio["all_configs_seconds"]:.3f}',
                      "—" if first is None else f"{first:.3f}"])+" |")
    if args.confirm:
        stats=read(p/args.confirm/"summary.json")
        report += ["","## Three serial W32 confirmations","",
                   "| Family | Arm | Mode | Metric | Repeats (s) | Median (s) | IQR (s) |",
                   "| --- | --- | --- | --- | --- | ---: | ---: |"]
        for r in stats:
            if r["metric"]!="fastest_pass" and r["arm"]!="manual":
                continue
            values=" / ".join("TO" if t is None else f"{t:.3f}" for t in r["actual_seconds"])
            censored=any(t is None for t in r["actual_seconds"])
            mark=" (censored)" if censored else ""
            report.append("| "+" | ".join([r["case"],r["arm"],r["mode"],r["metric"],values,
                          f'{r["median_capped"]:.3f}'+mark,f'{r["iqr_capped"]:.3f}'])+" |")
        report += ["", "A censored timing uses 12 s as the observed lower bound. "
                   "Its IQR describes the capped sample only. "
                   f"[Configurations and per-repeat timings](results/{args.confirm}/trials.csv).",""]
    report += ["","## Evidence","",
               f'Re-elaboration and query replay verified {len(replayed)} pairs, '
               f'{replay_receipt["certified_steps"]} certified steps, and '
               f'{replay_receipt["som_only_probes"]} normalization-only probes. '
               "[Replay receipt](results/proof-replay-v1.json).","",
               "[Proof format](proof_format.md) · [Independent property protocol](protocol.md) · "
               "[Formal cover and mutation controls](results/formal-controls-v1/trials.jsonl) · "
               f"[Lint, simulation and negatives](results/{args.checks}/summary.json).",""]
    args.report.write_text("\n".join(report)+"\n")
    print(json.dumps(result,indent=2))


if __name__=="__main__":
    main()
