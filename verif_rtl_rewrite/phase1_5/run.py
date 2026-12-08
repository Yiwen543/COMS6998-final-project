#!/usr/bin/env python3
"""Run Phase 1.5 with one engine process at a time and immutable receipts."""
import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import selectors
import signal
import statistics
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parent
SUITE = ROOT.parent
sys.path.insert(0, str(SUITE))
from run_probe import RECIPES, TOOLS, run, sha

SOURCES = (SUITE/"rtl/datapaths.sv", ROOT/"new_datapaths.sv", ROOT/"properties.sv")
CASES = ("fir", "alias", "energy", "complex", "dualgain")
ARMS = ("raw","yosys_word","yosys_abc","global_ec","manual")
CFG = ("cfg_default","cfg_stbv_noincr")
COVERS = dict(zip(CASES, (2,4,4,3,3), strict=True))
CAP = 12.0
DEPTH = 8


def save(path, value):
    path.write_text(json.dumps(value, indent=2) + "\n")


def bmc_stream(cmd, out, cap):
    """Read solver progress without rounding the reached-prefix times."""
    start = time.monotonic()
    lines, marks = [], {}
    with (out/"bmc.log").open("wb") as log:
        if cap <= 0:
            return {"status":"TIMEOUT","seconds":0.0,"command":cmd,"steps":marks,
                    "step_log_sha256":sha(out/"bmc.log"),"returncode":None}
        with subprocess.Popen(cmd,cwd=out,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,
                              env={**os.environ,"PYTHONUNBUFFERED":"1"},start_new_session=True) as proc:
            block = b""
            timeout = False
            with selectors.DefaultSelector() as selector:
                selector.register(proc.stdout,selectors.EVENT_READ)
                try:
                    while True:
                        remaining = cap-(time.monotonic()-start)
                        if remaining <= 0 or not selector.select(remaining):
                            timeout = True
                            os.killpg(proc.pid,signal.SIGKILL)
                            break
                        data = os.read(proc.stdout.fileno(),65536)
                        if not data:
                            break
                        log.write(data)
                        block+=data
                        split=block.split(b"\n")
                        block=split.pop()
                        for line in split:
                            lines.append(line)
                            match=re.search(rb"Checking assertions in step (\d+)",line)
                            if match:
                                marks[int(match[1])]=time.monotonic()-start
                except KeyboardInterrupt:
                    os.killpg(proc.pid,signal.SIGKILL)
                    raise
            proc.wait()
    data = b"\n".join(lines)+b"\n"+block
    if timeout:
        status = "TIMEOUT"
    elif proc.returncode == 0 and b"Status: PASSED" in data:
        status = "PASS"
    elif proc.returncode == 1 and b"Status: FAILED" in data:
        status = "FAIL"
    else:
        status = "UNKNOWN" if b"Status: UNKNOWN" in data else "ERROR"
    return {"status":status,"seconds":time.monotonic()-start,"command":cmd,
            "steps":marks,"step_log_sha256":sha(out/"bmc.log"),"returncode":proc.returncode}


def classify(probe, out):
    if probe["status"] == "TIMEOUT":
        return "TIMEOUT"
    log = (out/probe["log"]).read_text(errors="replace")
    if probe["returncode"] == 0 and "Status: PASSED" in log:
        return "PASS"
    if probe["returncode"] == 1 and "Status: FAILED" in log:
        return "FAIL"
    return "UNKNOWN" if "Status: UNKNOWN" in log else "ERROR"


def trial(out, case, width, arm, cfg, *, control=None):
    out.mkdir(parents=True,exist_ok=False)
    view = {"manual":1,"global_ec":2}.get(arm,0)
    count = COVERS[case] if view!=2 else 0
    flags = ["--logic","QF_BV","--noincr"] if cfg==CFG[1] else []
    stbv = "-stbv " if flags else ""
    recipe=RECIPES.get(arm)
    checks=["select -assert-count 1 t:$assert","select -assert-count 1 t:$assume",
            f"select -assert-count {count} t:$cover"]
    commands=[
        "read_verilog -sv -formal "+" ".join(f'"{f}"' for f in SOURCES),
        f"hierarchy -check -top {case}_phase15 -chparam W {width} -chparam VIEW {view}"
        f" -chparam MUTATE {int(control=='mutate')}",
        "proc","opt_clean","chformal -lower",*checks,
        "setattr -set keep 1 t:$assert t:$assume t:$cover",
        *([recipe] if recipe else []),*checks,"check -assert",
        "tee -o cells.json stat -json",f"write_smt2 {stbv}model.smt2"]
    (out/"model.ys").write_text(";\n".join(commands)+"\n")
    build=run([TOOLS["yosys"],"-Q","-T","-s","model.ys"],out,"yosys.log",CAP)
    row={"case":case,"width":width,"arm":arm,"cfg":cfg,"control":control,
         "directory":str(out),"yosys":build}
    limit=CAP-build["seconds"]
    if build["returncode"] != 0:
        status="TIMEOUT" if build["status"]=="TIMEOUT" else "ERROR"
        row.update({mode:{"status":status,"total_seconds":build["seconds"],"stage":"yosys"}
                    for mode in (("control",) if control else ("bmc5","bmc8","induction"))})
    else:
        row["model_sha256"]=sha(out/"model.smt2")
        cmd=[TOOLS["yosys-smtbmc"],"-s","z3","-t",str(DEPTH),"--noprogress",*flags]
        if control:
            tag=["-c"] if control=="cover" else []
            result=run([*cmd,*tag,"--dump-vcd","witness%.vcd","model.smt2"],
                       out,"control.log",limit)
            status=classify(result,out)
            row["control_result"]=dict(result,status=status,total_seconds=build["seconds"]+result["seconds"])
        else:
            bmc=bmc_stream([*cmd,"--dump-vcd","counterexample.vcd","model.smt2"],out,limit)
            row["bmc8"]=dict(bmc,total_seconds=build["seconds"]+bmc["seconds"])
            # The step-5 marker is emitted after all assertions through step 4 passed.
            prefix=bmc["steps"].get(5)
            row["bmc5"]={"status":"PASS" if prefix is not None else bmc["status"],
                         "total_seconds":build["seconds"]+(prefix if prefix is not None else bmc["seconds"]),
                         "prefix_of_bmc8":True}
            ind=run([*cmd,"-i","--dump-vcd","induction.vcd","model.smt2"],
                    out,"induction.log",limit)
            row["induction"]=dict(ind,status=classify(ind,out),
                                  total_seconds=build["seconds"]+ind["seconds"])
    save(out/"receipt.json",row)
    keys=("control_result","control") if control else ("bmc5","bmc8","induction")
    states=[row[k]["status"] for k in keys if isinstance(row.get(k),dict)]
    print(case,width,arm,cfg,control or "",*states,flush=True)
    return row


def aggregate(rows,start,limit):
    assert [r["cfg"] for r in rows] == list(CFG)
    passed=[r[start]["total_seconds"] for r in rows if r[start]["status"]=="PASS"]
    statuses=[r[start]["status"] for r in rows]
    charged=[min(limit,r[start]["total_seconds"]) if r[start]["status"]=="TIMEOUT"
             else r[start]["total_seconds"] for r in rows]
    first=sum(charged[:statuses.index("PASS")+1]) if passed else None
    return {"statuses":statuses,"fastest_pass":min(passed) if passed else None,
            "all_configs_seconds":sum(charged),"serial_first_pass":first}


def summarize(rows):
    by={}
    for r in rows:
        if not r["control"]:
            by.setdefault((r["case"],r["width"],r["arm"],r["repeat"]),[]).append(r)
    output=[]
    for (case,width,arm,rep), group in by.items():
        ordered=sorted(group,key=lambda r:CFG.index(r["cfg"]))
        output.append({"case":case,"width":width,"arm":arm,"repeat":rep,
                       **{m:aggregate(ordered,m,CAP) for m in ("bmc5","bmc8","induction")}})
    return output


def candidate(aggregate_rows,case,rep,mode):
    table={r["arm"]:r[mode] for r in aggregate_rows
           if (r["case"],r["width"],r["repeat"])==(case,32,rep)}
    if set(table)!=set(ARMS):
        return False
    manual=table["manual"]
    t=manual["serial_first_pass"]
    if t is None or t>=1.0 or "FAIL" in manual["statuses"]:
        return False
    for a in ARMS[:-1]:
        r=table[a]
        if any(s not in ("PASS","TIMEOUT") for s in r["statuses"]):
            return False
        time_floor=r["fastest_pass"] if r["fastest_pass"] is not None else CAP
        if time_floor<=10 or time_floor/t<10:
            return False
    return True


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output",type=Path)
    parser.add_argument("--suite",choices=("screen","controls","confirm","smoke"),default="screen")
    parser.add_argument("--families",nargs="+",choices=CASES)
    args=parser.parse_args()
    out=args.output.resolve()
    out.mkdir(parents=True,exist_ok=False)
    save(out/"metadata.json",
         {"suite":args.suite,"widths":[16,24,32],"depth":DEPTH,"cap":CAP,"platform":platform.platform(),
          "version":{name:subprocess.check_output([TOOLS[name],flag],text=True).strip()
                     for name,flag in (("yosys","-V"),("z3","--version"))},
          "base_commit":subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip(),
          "source_sha256":{str(f.relative_to(SUITE)):sha(f)
                           for f in (*SOURCES,ROOT/"run.py",ROOT/"protocol.md",SUITE/"run_probe.py")}})
    results=[]
    with (out/"trials.jsonl").open("w") as journal:
        def collect(case,width,arm,cfg,rep,control=None):
            row=trial(out/f"{len(results):04d}-{case}-{width}-{arm}-{cfg}-{control or 'timed'}",
                      case,width,arm,cfg,control=control)
            row["repeat"]=rep
            results.append(row)
            journal.write(json.dumps(row)+"\n")
            journal.flush()

        if args.suite=="controls":
            for case in CASES:
                for width in (16,24,32):
                    for arm in ("raw","manual"):
                        for control in ("cover","mutate"):
                            collect(case,width,arm,CFG[0],0,control)
        elif args.suite=="smoke":
            for arm in ARMS:
                for cfg in CFG:
                    collect("energy",16,arm,cfg,0)
        else:
            if args.suite=="confirm" and not args.families:
                parser.error("confirm requires timing-qualified families")
            for rep in range(1,4) if args.suite=="confirm" else (0,):
                for wi,width in enumerate((32,) if rep else (32,16,24)):
                    for fi,case in enumerate(args.families or CASES):
                        shift=(wi+fi+rep)%len(ARMS)
                        for ai,arm in enumerate(ARMS[shift:]+ARMS[:shift]):
                            flip=(rep+wi+fi+ai)%2
                            for cfg in CFG[flip:]+CFG[:flip]:
                                collect(case,width,arm,cfg,rep)
    scores=summarize(results)
    save(out/"portfolio.json",scores)
    cases=args.families or CASES
    qualified=[case for case in cases if all(
        candidate(scores,case,rep,mode) for rep in (
            range(1,4) if args.suite=="confirm" else (0,))
        for mode in ("bmc5","bmc8"))] if scores else []
    save(out/"decision.json",{"timing_candidates":qualified,"requires_proof_and_controls":True})
    modes=("bmc5","bmc8","induction")
    with (out/"trials.csv").open("w",newline="") as stream:
        writer=csv.writer(stream)
        writer.writerow(["case","width","arm","cfg","repeat","control","yosys_seconds",
                         *[f"{m}_{i}" for m in modes for i in ("status","seconds")]])
        for row in results:
            writer.writerow([*(row[k] for k in ("case","width","arm","cfg","repeat","control")),
                             row["yosys"]["seconds"],
                             *[row.get(m,{}).get(k) for m in modes for k in ("status","total_seconds")]])
    if args.suite=="confirm":
        report=[]
        for case in cases:
            for arm in ARMS:
                for mode in modes:
                    for name in ("fastest_pass","serial_first_pass","all_configs_seconds"):
                        samples=[r[mode][name] for r in scores if r["case"]==case and r["arm"]==arm]
                        capped=[CAP if t is None else t for t in samples]
                        quant=statistics.quantiles(capped,n=4,method="inclusive")
                        report.append({"case":case,"arm":arm,"mode":mode,"metric":name,
                                       "actual_seconds":samples,"median_capped":statistics.median(capped),
                                       "iqr_capped":quant[2]-quant[0]})
        save(out/"summary.json",report)
    print("timing candidates:",qualified,flush=True)


if __name__=="__main__":
    main()
