#!/usr/bin/env python3
"""Single-job, serial BMC and induction evaluation of emitted RTL."""
import argparse
from collections import Counter
import json
from pathlib import Path
import random
import re
import shutil
import statistics
import subprocess

from rewriter import Worker, generate
from run import sha
from rtl_ir import Netlist
from step_a import ARCHIVE, phase15

HERE=Path(__file__).resolve().parent
FORMAL=ARCHIVE/"properties.sv"
NEW_FORMAL=HERE/"properties.sv"
ARMS=("raw","yosys_word","yosys_abc","global_ec","ours")
CFG=phase15.CFG
MODES=("bmc8","induction")


def source(case):
    if case in ("alias","fir"):
        return HERE.parent/"rtl/datapaths.sv"
    return HERE/("holdout.sv" if case=="fir6" else "datapaths.sv")


def formal_sources(case, arm, output, generated):
    """Change only the instantiated DUT. Keep independent monitors verbatim."""
    if case=="fir6":
        stem="fir6_datapath"
        dut=stem+"_verif" if arm=="ours" else f"{stem} #(W)"
        peer=stem+"_verif"
        hold=output/"holdout_harness.sv"
        hold.write_text(f"""module fir6_phase15 #(parameter W=32, VIEW=0, MUTATE=0) (
    input clk,rst,valid,
    input signed [W-1:0] x0,x1,x2,x3,x4,x5,c0,c1,c2
);
    wire v;
    wire signed [2*W+2:0] y;
    {dut} dut(clk,rst,valid,x0,x1,x2,x3,x4,x5,c0,c1,c2,v,y);
    generate if (VIEW==2) begin
        wire pv;
        wire signed [2*W+2:0] py;
        {peer} peer(clk,rst,valid,x0,x1,x2,x3,x4,x5,c0,c1,c2,pv,py);
        phase15_miter #(2*W+4) miter(rst,{{v,y}},{{pv,py}});
    end else begin
        fir6_spec #(W,MUTATE) spec_p(clk,rst,valid,v,x0,x1,x2,x3,x4,x5,y);
    end endgenerate
endmodule
""")
        return (source(case),FORMAL,HERE/"holdout_properties.sv",hold,generated)
    original=FORMAL if case in ("alias","fir") else NEW_FORMAL
    monitor=original.read_text()
    if arm in ("ours","global_ec"):
        dutname="dut" if arm=="ours" else "peer"
        args=r"VIEW\s*==\s*1" if arm=="ours" else "1"
        pattern=rf"\b{case}_datapath\s*#\(W,\s*{args}\)\s+{dutname}\b"
        monitor,n=re.subn(pattern,f"{case}_datapath_verif {dutname}",monitor)
        if n!=1:
            raise ValueError("frozen monitor instantiation did not bind exactly once")
    copy=output/"bound_properties.sv"
    copy.write_text(monitor)
    if case in ("alias","fir"):
        return (source(case),copy,generated)
    return (source(case),FORMAL,copy,generated)


def test_phase(parent,case,width,arm,cfg,generated,control=None):
    out=parent/(cfg if control is None else control)
    parent.mkdir(parents=True,exist_ok=True)
    before=phase15.SOURCES
    phase15.COVERS[case]=2 if case=="fir6" else 4 if case=="alias" else 2 if case=="fir" else 5
    phase15.SOURCES=formal_sources(case,arm,parent,generated)
    try:
        score=phase15.trial(out,case,width,"manual" if arm=="ours" else arm,cfg,control=control)
    finally:
        phase15.SOURCES=before
    score["arm"]=arm
    return score


def simulate(out,case,width,design):
    out.mkdir()
    raw=source(case)
    auto=design/"D_verif.sv"
    top=f"{case}_datapath"
    module,=json.loads((design/"raw.json").read_text())["modules"].values()
    net=Netlist(module)
    ports=net.port_signature()
    ins={name:entry[1] for name,entry in ports.items() if entry[0]=="input" and name!="clk"}
    outs={name:entry[1] for name,entry in ports.items() if entry[0]=="output"}
    bench=["module testbench;","reg clk=0;"]
    bench.extend(f"reg [{w-1}:0] {name};" for name,w in ins.items())
    for inst in ("old","new"):
        bench.extend(f"wire [{w-1}:0] {inst}_{name};" for name,w in outs.items())
        args=[f".{n}({n})" for n in ("clk",*ins)]+[f".{n}({inst}_{n})" for n in outs]
        dut=f"{top} #(.W({width}))" if inst=="old" else f"{top}_verif"
        bench.append(f"{dut} {inst}_dut ({','.join(args)});")
    bench.append("initial begin")
    rng=random.Random(6998)
    for tick in range(264):
        for j,(name,w) in enumerate(ins.items()):
            value=rng.getrandbits(w)
            if name=="rst":
                value=int(tick in (0,1,23,24,90,151,263))
            elif tick<12:
                corners=[0,1,(1<<(w-1))-1,1<<(w-1),(1<<w)-1]
                value=corners[(tick+j)%len(corners)]
            bench.append(f"{name}={w}'d{value};")
        if "src_index" in ins and tick%7==0:
            bench.append("dst_index=src_index;")
        if "sample_a" in ins and tick%7==0:
            bench.append("sample_b=sample_a;")
        bench.append("#5 clk=1; #1;")
        for n in outs:
            bench.append(f'if ($isunknown(old_{n}) || old_{n} !== new_{n}) $fatal(1, "tick {tick} {n}");')
        bench.append("#4 clk=0;")
    bench.extend(['$display("PASS 264 cycles"); $finish;','end','endmodule'])
    (out/"testbench.sv").write_text("\n".join(bench)+"\n")
    lint=phase15.run([shutil.which("verilator"),"--lint-only","--top-module",top+"_verif",str(auto)],
                     out,"lint.log",12)
    compilation=phase15.run([shutil.which("iverilog"),"-g2012","-s","testbench","-o","replay.vvp",
                             str(raw),str(auto),"testbench.sv"],out,"iverilog.log",12)
    if compilation["returncode"]!=0 or lint["returncode"]!=0:
        raise ValueError(f"lint/compile failed in {out}")
    replay=phase15.run([shutil.which("vvp"),"replay.vvp"],out,"simulation.log",12)
    if replay["returncode"]!=0 or "PASS 264 cycles" not in (out/"simulation.log").read_text():
        raise ValueError(f"cycle comparison failed in {out}")
    return {"lint":lint,"compile":compilation,"simulation":replay,"cycles":264}


def preflight(args,worker):
    for i,case in enumerate(args.cases):
        out=args.output/f"{case}-{args.width}"
        out.mkdir()
        residence=out/"rewrite"
        residence.mkdir()
        generate(source(case),case+"_datapath",args.width,residence,worker)
        sim=simulate(out/"controls",case,args.width,residence)
        checks={}
        for kind in ("cover","mutate"):
            row=test_phase(out/"formal-controls",case,args.width,"ours",CFG[0],
                           residence/"D_verif.sv",control=kind)
            checks[kind]=row.get("control_result",{}).get("status")
        if checks!={"cover":"PASS","mutate":"FAIL"}:
            raise ValueError(f"formal controls did not validate {out}: {checks}")
        phase15.save(out/"controls.json",dict(sim,formal=checks))


def benchmark(args,worker):
    repeats=range(3)
    widths=(16,24,32)
    jobs=[(w,rep,case) for w in widths for rep in (repeats if w==32 else (0,))
          for case in args.cases]
    # Get W32 evidence first, then the two single-pass scale points.
    jobs.sort(key=lambda row:(row[0]!=32,row[0],row[1],args.cases.index(row[2])))
    paths=[source(case) for case in args.cases]+[FORMAL,NEW_FORMAL,HERE/"holdout_properties.sv",
                                              HERE/"engine/src/main.rs",Path(__file__),
                                              HERE/"rewriter.py",HERE/"rtl_ir.py",HERE/"order_proof.py"]
    phase15.save(args.output/"metadata.json",{
        "scope":"post-reset two-state","case_schedule":jobs,"serial":True,"bmc_states":8,
        "configs":list(CFG),"cap_seconds_per_mode":phase15.CAP,
        "tool":{name:subprocess.check_output([name,flag],text=True).strip()
                for name,flag in (("yosys","-V"),("z3","--version"))},
        "source_sha256":{str(path):sha(path) for path in dict.fromkeys(paths)},
        "engine_sha256":sha(args.binary.resolve()),
    })
    with (args.output/"trials.jsonl").open("x") as receipt:
        for index,(w,rep,case) in enumerate(jobs):
            out=args.output/f"{case}-{w}-r{rep}"
            out.mkdir()
            design=out/"rewrite"
            design.mkdir()
            extra=generate(source(case),case+"_datapath",w,design,worker)
            generated=design/"D_verif.sv"
            pos=index%len(ARMS)
            for i,arm in enumerate(ARMS[pos:]+ARMS[:pos]):
                rot=(i+index)%2
                for cfg in CFG[rot:]+CFG[:rot]:
                    r=test_phase(out/arm,case,w,arm,cfg,generated)
                    r.update(repeat=rep,rewrite=extra if arm=="ours" else None,
                             worker_startup=worker.startup if arm=="ours" else 0.0)
                    if arm=="ours":
                        fixed=sum(extra[k] for k in ("frontend","egg","certify","replay","emit"))+worker.startup
                        for mode in MODES:
                            r[mode]["end_to_end_seconds"]=fixed+r[mode]["total_seconds"]
                    receipt.write(json.dumps(r)+"\n")
                    receipt.flush()
    summarize(args.output)


def summarize(out):
    trials=[json.loads(x) for x in (out/"trials.jsonl").read_text().splitlines()]
    groups={}
    for row in trials:
        for mode in MODES:
            groups.setdefault((row["case"],row["width"],row["arm"],mode),[]).append(row)
    result=[]
    for (case,w,arm,mode),group in groups.items():
        repeats=sorted({row["repeat"] for row in group})
        values=[]
        outcomes=[]
        for rep in repeats:
            sample=[r for r in group if r["repeat"]==rep]
            if {r["cfg"] for r in sample}!=set(CFG) or len(sample)!=2:
                raise ValueError("incomplete or duplicated portfolio")
            metric="end_to_end_seconds" if arm=="ours" else "total_seconds"
            passed=[r[mode][metric] for r in sample if r[mode]["status"]=="PASS"]
            values.append(min(passed) if passed else None)
            outcomes.append({r["cfg"]:r[mode]["status"] for r in sample})
        passed=[value for value in values if value is not None]
        all_complete=len(passed)==len(repeats)
        quartiles=statistics.quantiles(passed,n=4,method="inclusive") if len(passed)>1 else None
        result.append({"case":case,"width":w,"arm":arm,"mode":mode,
                       "samples_seconds":values,"status_by_cfg":outcomes,
                       "median_seconds":statistics.median(passed) if all_complete else None,
                       "iqr_seconds":quartiles[2]-quartiles[0] if all_complete and quartiles else None,
                       "all_censored":all(all(x=="TIMEOUT" for x in r.values()) for r in outcomes)})
    phase15.save(out/"summary.json",result)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("output",type=Path)
    p.add_argument("binary",type=Path)
    p.add_argument("--preflight",action="store_true")
    p.add_argument("--width",type=int,default=32)
    p.add_argument("--cases",nargs="+",default=["alias","fir","energy_elim","scale_cmp","fir6"])
    args=p.parse_args()
    args.output=args.output.resolve()
    args.output.mkdir(parents=True,exist_ok=False)
    worker=Worker(args.binary.resolve())
    try:
        (preflight if args.preflight else benchmark)(args,worker)
    finally:
        worker.close()


if __name__=="__main__":
    main()
