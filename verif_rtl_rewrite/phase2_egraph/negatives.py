#!/usr/bin/env python3
"""Rejection tests for guarded rewrites, explanation replay and emitted ABI."""
import argparse
import copy
from pathlib import Path
import re

import z3

from benchmark import source
from rewriter import Batch, check_emitted, validate_plan
from rtl_ir import IR, elaborate, parse, parts
from run import TOOLS, run, save


def expect_sat(out,name,conclusion,assignments):
    path=out/f"{name}.smt2"
    query=z3.SolverFor("QF_BV")
    query.add(*[symbol==value for symbol,value in assignments],z3.Not(conclusion))
    path.write_text("(set-logic QF_BV)\n"+query.sexpr()+"\n(check-sat)\n")
    result=run([TOOLS["z3"],"-smt2",path.name],out,f"{name}.log",10)
    if result["returncode"]!=0 or (out/f"{name}.log").read_text().strip()!="sat":
        raise ValueError(f"{name} did not produce the expected counterexample")
    return {"negative":name,"outcome":"SAT counterexample"}


def reject(action,name):
    try:
        action()
    except ValueError as exc:
        return {"negative":name,"outcome":"rejected","reason":str(exc)}
    raise ValueError(f"negative passed: {name}")


def run_all(preflight,out):
    out.mkdir()
    cases=[]
    imported=preflight/"fir-32/rewrite"
    folder=out/"fir"
    folder.mkdir()
    rtl,_=elaborate(source("fir"),"fir_datapath",folder,"raw",32)
    ir=IR(rtl.roots())
    import json
    plan=json.loads((imported/"egg.json").read_text())
    fake=copy.deepcopy(plan)
    fake["explanation"]=re.sub(r"(Rewrite=> )\S+",r"\1injected-unproved-99",
                               fake["explanation"],count=1)
    cases.append(reject(lambda:validate_plan(Batch(folder),ir,fake),"uncertified_explanation"))
    target,_=validate_plan(Batch(folder),ir,plan)

    carry=next(r for r in plan["proposals"] if r["kind"]=="factor_signed_carry")
    lhs,rhs=parse(carry["lhs"]),parse(carry["rhs"])
    se=rhs[1]
    sum_node=se[1]
    a,b=(ir.decode(t[1]) for t in sum_node[1:])
    coeff=ir.decode(rhs[2][1])
    width=a.size()
    narrow=(rhs[0],(se[0],(f"add:{width}",sum_node[1][1],sum_node[2][1])),rhs[2])
    unsigned=(rhs[0],rhs[1],(rhs[2][0].replace("se:","ze:"),rhs[2][1]))
    cases.append(expect_sat(out,"truncated_signed_preadd",ir.decode(lhs)==ir.decode(narrow),
                            [(a,(1<<(width-1))-1),(b,(1<<(width-1))-1),(coeff,1)]))
    cases.append(expect_sat(out,"signed_unsigned_mixing",ir.decode(lhs)==ir.decode(unsigned),
                            [(a,1),(b,0),(coeff,(1<<width)-1)]))

    x,y,g,base=z3.BitVecs("x y g base",8)
    cases.append(expect_sat(out,"even_modular_stride",(base+g*x==base+g*y)==(x==y),
                            [(g,2),(x,0),(y,128),(base,11)]))
    a16,b16,g16=(z3.ZeroExt(8,v) for v in (x,y,g))
    cases.append(expect_sat(out,"zero_scale",(z3.UGT(a16*g16,b16*g16))==z3.UGT(x,y),
                            [(g,0),(x,3),(y,1)]))
    cases.append(expect_sat(out,"wrapped_scale",(z3.UGT(x*g,y*g))==z3.UGT(x,y),
                            [(g,3),(x,90),(y,80)]))
    sa,sb=(z3.SignExt(10,v) for v in (x,y))
    cases.append(expect_sat(out,"signed_square_operand",((sa*sa-sb*sb)>0)==z3.UGT(x,y),
                            [(x,254),(y,15)]))

    original=(imported/"D_verif.sv").read_text()
    falling=folder/"falling.sv"
    falling.write_text(original.replace("posedge clk","negedge clk"))
    cases.append(reject(lambda:elaborate(falling,"fir_datapath_verif",folder,"falling"),
                        "changed_clock_edge"))
    gone=folder/"gone.sv"
    gone.write_text(re.sub(r"(?m)^    s0 <= .*;\n","",original))
    cases.append(reject(lambda:elaborate(gone,"fir_datapath_verif",folder,"gone"),
                        "lost_register"))

    broken=folder/"bad_reset.sv"
    broken.write_text(re.sub(r"valid_o <= ([^;]+);",r"valid_o <= rst ? 1'b1 : \1;",original))
    reset,_=elaborate(broken,"fir_datapath_verif",folder,"bad_reset")
    def verify_reset():
        batch=Batch(folder)
        keys=rtl.roots()
        check_emitted(batch,rtl,reset,ir,target)
        path=folder/"bad_reset.smt2"
        batch.emit(path)
        batch.verify(path,"bad_reset.z3")
    cases.append(reject(verify_reset,"changed_reset"))
    save(out/"summary.json",cases)
    print(f"{len(cases)} tampering and arithmetic-negative tests rejected",flush=True)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("preflight",type=Path)
    p.add_argument("output",type=Path)
    args=p.parse_args()
    run_all(args.preflight.resolve(),args.output.resolve())


if __name__=="__main__":
    main()
