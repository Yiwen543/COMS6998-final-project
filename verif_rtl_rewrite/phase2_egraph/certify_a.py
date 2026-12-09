#!/usr/bin/env python3
"""Independent RTLIL state-cut audit for the Step A manual candidates."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"phase1_5"))

import z3
import proof_chain as legacy
from proof_chain import PLAIN, RING, SOM_ONLY, Replay, require
from run import TOOLS, run, save, sha
from order_proof import positive_scale, square_order


def compare_states(proof, left, right):
    require(left.port_signature()==right.port_signature(),"port ABI changed")
    require(left.state_signature()==right.state_signature(),"register ABI changed")
    som = []
    for reg in sorted(left.regs):
        x,y=left.state(reg),right.state(reg)
        for side,rtl,v in (("raw",left,x),("manual",right,y)):
            proof.check(f"{side} reset {reg}",z3.Implies(rtl.named("rst")==1,v==0))
        probe=proof.check(f"direct SOM-only {reg}",x==y,tactic=SOM_ONLY,
                          budget=1000,baseline=True)
        som.append(proof.rows[probe]["status"])
        proof.congruence(f"closed next-state congruence {reg}",x,y)
    for port,metadata in left.ports.items():
        if metadata["direction"]=="output":
            proof.check(f"output {port}",left.named(port)==right.named(port))
    return all(status=="unsat" for status in som)


def audit_proof(out,case,width):
    proof=Replay(out)
    new_case=case in ("energy_elim","scale_cmp")
    source=HERE/"datapaths.sv" if new_case else legacy.source_for(case)
    left=legacy.elaborate(case,width,0,out,source=source)
    right=legacy.elaborate(case,width,1,out,source=source)
    if not new_case:
        proof.audit(case,width,left,right)
        som = [r for r in proof.rows if r["baseline"] and ": matched child" not in r["name"]]
        return proof, all(r["status"]=="unsat" for r in som),source
    a,b = (left.named(name) for name in ("sample_a","sample_b"))
    if case=="energy_elim":
        cut_l,cut_r,rule,products=square_order(proof,a,b,2*width+2)
        name="high_energy"
    else:
        g=z3.Concat(left.named("gain_hi"),z3.BitVecVal(1,1))
        cut_l,cut_r,rule,products=positive_scale(proof,g,a,b,2*width)
        name="above"
    r_l,r_r = left.named(name),right.named(name)
    left_step=proof.check("decode exact raw predicate witness",r_l==cut_l,tactic=RING)
    right_step=proof.check("decode exact manual predicate witness",cut_r==r_r)
    proof.check("implemented predicate endpoints close",r_l==r_r,
                deps=(left_step,right_step,rule),tactic=RING,
                abstract=proof.isolate(products))
    return proof,compare_states(proof,left,right),source


def run_pair(directory,case,width):
    out=directory/f"{case}-{width}"
    out.mkdir()
    proof, direct,source=audit_proof(out,case,width)
    evidence={"case":case,"width":width,"proof":"PASS","scope":"post-reset 2-state",
              "direct_som_all_state_endpoints":direct, "source_sha256":sha(source),
              "steps":proof.rows}
    save(out/"receipt.json",evidence)
    print(case,width,Counter((r["sentence"]==PLAIN,r["status"])
                             for r in proof.rows),f"SOM only {direct}",flush=True)
    return {k:v for k,v in evidence.items() if k!="steps"}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output",type=Path)
    parser.add_argument("--cases",nargs="+",default=["fir:32","energy_elim:32","scale_cmp:32"])
    args=parser.parse_args()
    out=args.output.resolve()
    out.mkdir(parents=True,exist_ok=False)
    rows=[]
    for entry in args.cases:
        case,width=entry.split(":")
        rows.append(run_pair(out,case,int(width)))
    save(out/"summary.json",rows)


if __name__=="__main__":
    main()
