#!/usr/bin/env python3
"""Lint, simulate, and challenge the Phase 1.5 checker."""
import argparse
import json
from pathlib import Path
import shutil

from proof_chain import Replay, elaborate, source_for
from run import CASES, save
from check_probe import INTERFACES, NEGATIVES, tools_control

INTERFACES.update({
    "energy":({"valid":1,"clear":1,"sample_a":"W","sample_b":"W"},{"alarm":1,"fault":1}),
    "complex":({"valid":1,**dict.fromkeys(("ar","ai","br","bi"),"W")},
               {"valid_o":1,"re":"2*W+2","im":"2*W+2"}),
    "dualgain":({"valid":1,**dict.fromkeys(("x","y","gain"),"W")},
                {"valid_o":1,"error":"2*W+1"}),
})
TESTS = (
    *[r for r in NEGATIVES if r[1]=="fir"],
    ("wrong_gauss_sign", "complex", "(a+b)*(c+d)-ac-bd", "(a+b)*(c+d)-ac+bd", "sat"),
    ("even_stride", "alias", "{stride_hi,1'b1}", "{stride_hi,1'b0}", "sat"),
)


def negative(root,name,case,old,new,reason):
    out=root/name
    out.mkdir()
    changed=out/"bad.sv"
    source=source_for(case)
    data=source.read_text()
    assert old in data
    changed.write_text(data.replace(old,new,1))
    width=16
    engine=Replay(out)
    message=None
    try:
        # Stride change targets the original arithmetic cone.
        raw=elaborate(case,width,0,out,source=changed if name=="even_stride" else source)
        man=elaborate(case,width,1,out,source=source if name=="even_stride" else changed)
        engine.audit(case,width,raw,man)
    except ValueError as error:
        message=str(error)
    # A timeout is a safe nonacceptance but never credit it as the expected negative.
    solver_rejection=any(r["status"]=="sat" and not r["baseline"] for r in engine.rows)
    expected=(
        solver_rejection if name in ("truncated_preadd","mixed_signedness","wrong_gauss_sign",
                                    "reset_value","changed_valid_timing","even_stride")
        else (message is not None and reason in message))
    row={"negative":name,"pass":expected,"cause":message,"steps":engine.rows}
    save(out/"receipt.json",row)
    print(name,expected,message,flush=True)
    return row


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output",type=Path)
    args=parser.parse_args()
    out=args.output.resolve()
    out.mkdir(parents=True,exist_ok=False)
    tools={n:shutil.which(n) for n in ("verilator","iverilog","vvp")}
    assert all(tools.values())
    rows=[]
    for case in CASES:
        for width in (16,24,32):
            path=out/f"{case}-{width}"
            path.mkdir()
            row=tools_control(source_for(case),case,width,path,tools)
            rows.append(row)
            print(case,width,row["pass"],flush=True)
    rows.extend(negative(out,*spec) for spec in TESTS)
    save(out/"summary.json",rows)
    return int(not all(r["pass"] for r in rows))


if __name__=="__main__":
    raise SystemExit(main())
