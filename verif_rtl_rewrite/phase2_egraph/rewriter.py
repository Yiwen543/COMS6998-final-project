#!/usr/bin/env python3
"""Certify an untrusted Egg explanation and emit a cycle-locked RTL variant."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import time

import z3
from rtl_ir import IR, elaborate, emit, parse, parts, text
from order_proof import positive_scale, square_order
from proof_chain import PLAIN, RING, Replay, bit, require
from run import TOOLS, run, save, sha

RULES={"factor_signed_carry","factor_ring","cancel_common_add","cancel_odd_affine",
       "cancel_odd_product","cancel_square_order","cancel_positive_scale"}


class Worker:
    def __init__(self,binary):
        start=time.monotonic()
        self.process=subprocess.Popen([str(binary)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,
                                      text=True,bufsize=1)
        require(self.send({"cmd":"ping"})=={"ok":True},"Egg startup handshake failed")
        self.startup=time.monotonic()-start

    def send(self,data):
        self.process.stdin.write(json.dumps(data)+"\n")
        self.process.stdin.flush()
        response=json.loads(self.process.stdout.readline())
        require("error" not in response,response.get("error","Egg failed"))
        return response

    def close(self):
        self.process.stdin.close()
        try:
            self.process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            self.process.kill()
            self.process.wait()
            raise
        require(self.process.returncode==0,"Egg worker exited abnormally")


class Batch(Replay):
    """Plan exact local VCs. Promote the batch only after every CLI verdict."""
    def __init__(self,out):
        super().__init__(out)
        self.scripts=[]

    def check(self,name,goal,*,deps=(),tactic=PLAIN,budget=4000,baseline=False,abstract=()):
        require(not baseline,"speculative baselines do not belong to a proof")
        i=len(self.rows)
        expressions=[*[self.facts[d] for d in deps],goal]
        solver=z3.SolverFor("QF_BV")
        solver.add(*expressions[:-1],z3.Not(goal))
        original=solver.sexpr()
        if abstract:
            reversed_map=[(v,k) for k,v in abstract]
            projected=[z3.substitute(expr,*abstract) for expr in expressions]
            require(all(z3.substitute(new,*reversed_map).eq(old)
                        for new,old in zip(projected,expressions,strict=True)),
                    "checked abstraction did not reconstruct the claim")
            solver=z3.SolverFor("QF_BV")
            solver.add(*projected[:-1],z3.Not(projected[-1]))
        assertion=solver.sexpr()
        require("(assert false)" not in assertion and "(assert false)" not in original,
                "literal false is not an equivalence receipt")
        comment="".join("; "+line+"\n" for line in original.splitlines()) if abstract else ""
        self.scripts.append(f'(echo "step-{i}")\n(reset)\n(set-logic QF_BV)\n'
                            f'(set-option :timeout {budget})\n{comment}{assertion}\n{tactic}\n')
        self.rows.append({"id":i,"name":name,"deps":list(deps),"conclusion":goal.sexpr(),
                          "tactic":tactic, "projection":[[a.sexpr(),b.sexpr()] for a,b in abstract]})
        self.facts[i]=goal
        return i

    def emit(self,path):
        path.write_text("".join(self.scripts))

    def verify(self,path,log):
        result=run([TOOLS["z3"],"-smt2",str(path.resolve())],self.out,log,120)
        expected=[line for n in range(len(self.rows)) for line in (f"step-{n}","unsat")]
        outputs=(self.out/log).read_text().splitlines()
        if result["returncode"]!=0 or expected!=outputs:
            for i,(a,b) in enumerate(zip(expected,outputs)):
                if a!=b:
                    raise ValueError(f"CLI rejected step {i//2} ({self.rows[i//2]['name']}): {b}")
            raise ValueError(f"incomplete CLI replay {len(outputs)}/{len(expected)}")
        return result


def annotation(term,path=()):
    if term[0] in ("Rewrite=>","Rewrite<="):
        require(len(term)==3 and len(term[1])==1,"malformed rewrite annotation")
        plain,nested=annotation(term[2],path)
        return plain,[(path,term[0],term[1][0]),*nested]
    clean=[term[0]]
    found=[]
    for k,child in enumerate(term[1:],1):
        value,arrows=annotation(child,(*path,k))
        clean.append(value)
        found.extend(arrows)
    return tuple(clean),found


def update(tree,path,old,new):
    if not path:
        require(tree==old,"explanation starts from the wrong subterm")
        return new
    i,*rest=path
    require(1<=i<len(tree),"invalid congruence path")
    return (*tree[:i],update(tree[i],rest,old,new),*tree[i+1:])


def common(left,right):
    a,b=left
    c,d=right
    for x,y in ((a,b),(b,a)):
        for z,w in ((c,d),(d,c)):
            if x==z:
                return x,y,w
    raise ValueError("malformed shared arithmetic")


def odd_proof(batch,lhs,rhs,ir,left,right,kind):
    if kind=="cancel_odd_affine":
        _,p,q=common(lhs[1][1:],lhs[2][1:])
    else:
        p,q=lhs[1:]
    g,_,_=common(p[1:],q[1:])
    gain=ir.decode(g)
    a,b=(ir.decode(v) for v in rhs[1:])
    delta=a-b
    product=gain*delta
    odd=z3.Extract(0,0,gain)==1
    origin=batch.check("odd rule actual raw endpoint",left==(product==0),tactic=RING)
    target=batch.check("odd rule actual replacement endpoint",right==(delta==0),tactic=RING)
    premise=batch.check("constant odd bit at exact width",odd)
    members=[]
    flags=[]
    bits=[]
    for k in range(a.size()):
        flag=z3.Extract(k,0,delta)==(1<<k)
        value=z3.Extract(k,k,product)==1
        members.append(batch.check(f"odd product least bit {k}",z3.Implies(z3.And(odd,flag),value),
                                   abstract=batch.isolate((delta,))))
        flags.append(flag)
        bits.append(value)
    split=batch.check("nonzero word has first one bit", (delta!=0)==z3.Or(*flags),
                      abstract=batch.isolate((delta,)))
    from_zero=batch.check("zero difference gives zero product",z3.Implies(delta==0,product==0),
                          abstract=batch.isolate((delta,)))
    to_zero=batch.check("zero product has all zero bits",z3.Implies(product==0,z3.Not(z3.Or(*bits))),
                        abstract=batch.isolate((product,)))
    theorem=batch.check("odd stride rule closure",(product==0)==(delta==0),
                        deps=(premise,split,from_zero,to_zero,*members),
                        abstract=batch.isolate((delta,product)))
    batch.check("odd affine actual endpoints closed",left==right,
                deps=(origin,target,theorem),tactic=RING)


def prove_rule(batch,kind,lhs,rhs,ir):
    a,b=(ir.decode(t) for t in (lhs,rhs))
    require(a.sort()==b.sort(),"rule changes type")
    if kind in ("factor_ring","cancel_common_add"):
        return batch.check(kind,a==b,tactic=RING)
    if kind=="factor_signed_carry":
        lift=batch.lift_chain(b)
        algebra=batch.check("typed carry lift reduces to ring identity",a==lift,tactic=RING)
        ab=batch.eq_id(b,lift)
        require(ab is not None,"missing carry-preserving proof")
        return batch.check(kind,a==b,deps=(algebra,ab),abstract=batch.isolate((a,b,lift)))
    if kind in ("cancel_odd_affine","cancel_odd_product"):
        return odd_proof(batch,lhs,rhs,ir,a,b,kind)
    x,y=(ir.decode(t) for t in rhs[1:])
    if kind=="cancel_square_order":
        width=ir.decode(lhs[1 if parts(lhs)[0]=="sgt" else 2]).size()
        left,right,rule,products=square_order(batch,x,y,width)
    else:
        common_factor,_,_=common(lhs[1][1:],lhs[2][1:])
        g=common_factor[1] if parts(common_factor)[0]=="ze" else common_factor
        left,right,rule,products=positive_scale(batch,ir.decode(g),x,y,ir.decode(lhs[1]).size())
    input_boundary=batch.check("actual arithmetic predicate equals proof input",a==(left==1),tactic=RING)
    output_boundary=batch.check("actual replacement equals proof output",b==(right==1))
    return batch.check(kind,a==b,deps=(input_boundary,output_boundary,rule),
                       tactic=RING,abstract=batch.isolate(products))


def validate_plan(batch,ir,plan):
    require("error" not in plan,"cannot trust failed engine plan")
    registry={}
    for item in plan["proposals"]:
        name,kind=item["id"],item["kind"]
        require(name not in registry and kind in RULES and name.startswith(kind+"-"),
                "unknown rewrite name or duplicate")
        registry[name]=(kind,parse(item["lhs"]),parse(item["rhs"]))
    lines=plan["explanation"].splitlines()
    require(lines and parse(lines[0])==ir.roots,"explanation not rooted in the original DAG")
    state=ir.roots
    used=[]
    for line in lines[1:]:
        target,changes=annotation(parse(line))
        require(len(changes)==1,"expected one elementary Egg edge")
        path,arrow,name=changes[0]
        require(name in registry,"uncertified Egg edge")
        kind,left,right=registry[name]
        expected=update(state,path,*((left,right) if arrow=="Rewrite=>" else (right,left)))
        require(expected==target,"invalid Egg congruence context")
        if name not in used:
            prove_rule(batch,kind,left,right,ir)
            used.append(name)
        state=target
    require(state==parse(plan["result"]) and state!=ir.roots,"missing proof of changed output DAG")
    return state,used


def check_emitted(batch,raw,emitted,ir,root):
    require(raw.port_signature()==emitted.port_signature(),"ports or signedness changed")
    require(raw.state_signature()==emitted.state_signature() and raw.clock==emitted.clock,
            "clock or register map changed")
    names=raw.roots()
    actual=emitted.roots()
    require(list(names)==list(actual),"observable root map changed")
    for key,term in zip(names,root[1:],strict=True):
        expected=ir.decode(term)
        # The rule proof already preserves these endpoints. This check guards
        # the real Verilog lowering, independently of the Egg expression.
        batch.check("real emitted endpoint "+key,actual[key]==expected,tactic=RING)


def generate(source,top,width,out,worker):
    start=time.monotonic()
    raw,frontend=elaborate(source,top,out,"raw",width)
    ir=IR(raw.roots())
    front=time.monotonic()-start
    now=time.monotonic()
    plan=worker.send({"expr":text(ir.roots)})
    graph=time.monotonic()-now
    save(out/"egg.json",plan)
    start=time.monotonic()
    batch=Batch(out)
    target,used=validate_plan(batch,ir,plan)
    local=out/"local.smt2"
    batch.emit(local)
    batch.verify(local,"local.z3")
    certify=time.monotonic()-start
    now=time.monotonic()
    sv=out/"D_verif.sv"
    newtop=top+"_verif"
    sv.write_text(emit(raw,ir,dict(zip(raw.roots(),target[1:],strict=True)),newtop))
    emitting=time.monotonic()-now
    save(out/"proof.json",{"source_sha256":sha(source),"width":width,"top":top,
                            "target_sha256":sha(sv),"egg_plan_sha256":sha(out/"egg.json"),
                            "query_sha256":sha(local),"used":used,"steps":batch.rows})
    now=time.monotonic()
    # Any re-elaboration or proof mismatch fails the end-to-end run.
    rebuilder=Path(__file__).resolve().with_name("replay_checker.py")
    replay_proc=run([sys.executable,str(rebuilder),str(source),str(out),str(out/"independent")],
                    out,"independent_replay.log",180)
    require(replay_proc["returncode"]==0,"standalone re-elaboration/replay rejected the output")
    independent=time.monotonic()-now
    receipt={"frontend":front,"egg":graph,"egg_engine":plan["engine_seconds"],
             "certify":certify,"emit":emitting,"replay":independent,
             "used":used,"local_obligations":len(batch.rows),"dag_nodes":plan["dag_nodes"]}
    save(out/"rewrite_timing.json",receipt)
    return receipt


def replay(source,archive,out):
    out.mkdir(parents=True,exist_ok=False)
    proof=json.loads((archive/"proof.json").read_text())
    path=archive/"D_verif.sv"
    require(sha(source)==proof["source_sha256"] and sha(path)==proof["target_sha256"],
            "RTL hashes changed")
    require(sha(archive/"egg.json")==proof["egg_plan_sha256"],"Egg plan hash changed")
    raw,_=elaborate(source,proof["top"],out,"raw",proof["width"])
    actual,_=elaborate(path,proof["top"]+"_verif",out,"emitted")
    ir=IR(raw.roots())
    plan=json.loads((archive/"egg.json").read_text())
    check=Batch(out)
    target,used=validate_plan(check,ir,plan)
    require(check.rows==proof["steps"] and used==proof["used"],"independent proof plan differs")
    rebuilt=out/"local.smt2"
    check.emit(rebuilt)
    require(sha(rebuilt)==sha(archive/"local.smt2")==proof["query_sha256"],
            "independent SMT-LIB reconstruction differs")
    check.verify(rebuilt,"local.z3")
    lowering=Batch(out)
    check_emitted(lowering,raw,actual,ir,target)
    endpoint=out/"emitted.smt2"
    lowering.emit(endpoint)
    lowering.verify(endpoint,"emitted.z3")
    save(out/"receipt.json",{"status":"PASS","local":len(check.rows),"emitted":len(lowering.rows),
                             "logic":"post-reset 2-state","raw":sha(out/"raw.json"),
                             "emitted_rtlil":sha(out/"emitted.json")})


def main():
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="command",required=True)
    g=sub.add_parser("rewrite")
    g.add_argument("source",type=Path)
    g.add_argument("top")
    g.add_argument("width",type=int)
    g.add_argument("worker",type=Path)
    g.add_argument("output",type=Path)
    r=sub.add_parser("replay")
    r.add_argument("source",type=Path)
    r.add_argument("archive",type=Path)
    r.add_argument("output",type=Path)
    args=p.parse_args()
    if args.command=="replay":
        replay(args.source.resolve(),args.archive.resolve(),args.output.resolve())
    else:
        directory=args.output.resolve()
        directory.mkdir(parents=True,exist_ok=False)
        worker=Worker(args.worker.resolve())
        try:
            print(json.dumps(generate(args.source.resolve(),args.top,args.width,directory,worker)))
        finally:
            worker.close()


if __name__=="__main__":
    main()
