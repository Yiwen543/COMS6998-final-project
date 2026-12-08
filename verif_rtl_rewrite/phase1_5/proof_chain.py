#!/usr/bin/env python3
"""Build and independently check a closed word-level proof from Yosys state cuts."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys
import time

import z3

from run import CASES, ROOT, SUITE, TOOLS, run, save, sha
from audit_equivalence import Elaboration, bit, require, resize

PLAIN = "(check-sat)"
RING = "(check-sat-using (then (using-params simplify :som true :bv-sort-ac true) qfbv))"
WITNESS_FILE = ROOT/"witnesses.json"
WITNESSES = json.loads(WITNESS_FILE.read_text())
SOM_ONLY = "(check-sat-using (then (using-params simplify :som true :bv-sort-ac true) fail-if-undecided))"


class RTL(Elaboration):
    def decode(self, output):
        cell = self.cells[output]
        if cell["type"] != "$gt":
            return super().decode(output)
        pins, p = cell["connections"], cell["parameters"]
        a, b = (self.word(tuple(pins[k])) for k in ("A","B"))
        require(len(output)==1 and all(
            int(p[k+"_WIDTH"],2)==v.size() for k,v in (("A",a),("B",b))),
            "invalid $gt widths")
        width=max(a.size(),b.size())
        signed=all(int(p[k+"_SIGNED"],2) for k in ("A","B"))
        a,b=resize(a,width,signed),resize(b,width,signed)
        return bit(a>b if signed else z3.UGT(a,b))


def source_for(case):
    return SUITE/"rtl/datapaths.sv" if case in ("fir","alias") else ROOT/"new_datapaths.sv"


def elaborate(case,width,variant,out,*,source=None,label=None):
    source=(source or source_for(case)).resolve()
    label=label or ("manual" if variant else "raw")
    args=(f'read_verilog -sv "{source}"; hierarchy -check -top {case}_datapath '
          f"-chparam W {width} -chparam REWRITE {variant}; proc; opt_clean; "
          f"check -assert; write_json {label}.json")
    probe=run([TOOLS["yosys"],"-Q","-T","-p",args],out,f"{label}.yosys.log",10)
    require(probe["returncode"]==0,f"elaboration failed: {label}")
    model,=json.loads((out/f"{label}.json").read_text())["modules"].values()
    return RTL(model)


class Replay:
    """The only way to promote a claim is a fresh CLI UNSAT or checked instantiation."""

    def __init__(self,out):
        self.out=out
        self.rows=[]
        self.facts={}
        self.cur=0

    def check(self,name,goal,*,deps=(),tactic=PLAIN,budget=4000,baseline=False,abstract=()):
        index=len(self.rows)
        raw_premises=[self.facts[i] for i in deps]
        expressions=[*raw_premises,goal]
        if abstract:
            reverse=[(v,e) for e,v in abstract]
            expressions=[z3.substitute(e,*abstract) for e in expressions]
            require(all(z3.substitute(e,*reverse).eq(raw)
                        for e,raw in zip(expressions,[*raw_premises,goal],strict=True)),
                    f"abstraction did not reconstruct {name}")
        query=z3.SolverFor("QF_BV")
        query.add(*expressions[:-1],z3.Not(expressions[-1]))
        syntax=query.sexpr()
        require("(assert false)" not in syntax,"literal false is not a receipt")
        file=f"{index:03d}.smt2"
        path=self.out/file
        origin = ""
        if abstract:
            concrete = z3.SolverFor("QF_BV")
            concrete.add(*raw_premises,z3.Not(goal))
            origin = "; Original instantiated premises and negated claim\n"
            origin += "\n".join("; "+line for line in concrete.sexpr().splitlines())+"\n"
        path.write_text(f"{origin}(set-logic QF_BV)\n(set-option :timeout {budget})\n{syntax}\n{tactic}\n")
        result=run([TOOLS["z3"],"-smt2",file],self.out,f"{index:03d}.z3",budget/1000+2)
        content=(self.out/f"{index:03d}.z3").read_text().strip()
        status=content.splitlines()[0] if result["returncode"]==0 and content else "error"
        if result["status"]=="TIMEOUT":
            status="outer_timeout"
        self.rows.append({"id":index,"name":name,"kind":"cli","deps":list(deps),
                          "claim":goal.sexpr(),"query":file,"query_sha256":sha(path),
                          "sentence":tactic,"status":status,"seconds":result["seconds"],
                          "baseline":baseline,
                          "abstraction":[[e.sexpr(),v.sexpr()] for e,v in abstract]})
        if status=="unsat":
            self.facts[index]=goal
        elif not baseline:
            raise ValueError(f"{name}: {status}")
        return index

    def fresh(self,width):
        name=f"phase15_cut_{self.cur}"
        self.cur+=1
        return z3.BitVec(name,width)

    def lift_chain(self,term):
        """Make widening changes explicit, then check their structural context."""
        def visit(node):
            if not node.num_args():
                return node
            children=tuple(visit(c) for c in node.children())
            rebuilt=node.decl()(*children)
            if not node.eq(rebuilt):
                self.congruence("lift: checked surrounding operator",node,rebuilt)
            extend=node.decl().kind()
            if extend not in (z3.Z3_OP_SIGN_EXT,z3.Z3_OP_ZERO_EXT):
                return rebuilt
            total=children[0]
            if total.decl().kind()!=z3.Z3_OP_BADD:
                return rebuilt
            summands=total.children()
            if not all(c.decl().kind()==extend and c.arg(0).size()<total.size()
                       for c in summands):
                return rebuilt
            signed=extend==z3.Z3_OP_SIGN_EXT
            u,v=(resize(c.arg(0),node.size(),signed) for c in summands)
            lifted=u+v
            self.check("lift: exact carry-preserving extension",rebuilt==lifted)
            if not node.eq(rebuilt):
                deps=(self.eq_id(node,rebuilt),self.eq_id(rebuilt,lifted))
                self.check("lift: transitive closure",node==lifted,deps=deps,
                           abstract=self.isolate((node,rebuilt,lifted)))
            return lifted

        return visit(term)

    def eq_id(self,left,right):
        goal=left==right
        for i,fact in reversed(self.facts.items()):
            if fact.eq(goal):
                return i
        return None

    def isolate(self,expressions):
        """Abstract full-width subterms while checking exact reconstruction."""
        unique={expr.sexpr():expr for expr in expressions}
        return tuple((expr,self.fresh(expr.size())) for expr in unique.values())

    def congruence(self,name,left,right):
        """Mechanically match the unchanged tree and check equality at each cut."""
        used=[]

        def compare(l,r):
            if l.eq(r):
                return
            known=self.eq_id(l,r)
            if known is not None:
                used.append((l,r,known))
                return
            require(l.num_args()>0 and l.decl()==r.decl() and l.num_args()==r.num_args(),
                    f"unproved structural difference in {name}")
            for x,y in zip(l.children(),r.children(),strict=True):
                compare(x,y)

        compare(left,right)
        deps=tuple(dict.fromkeys(i for _,_,i in used))
        terms=[t for l,r,_ in used for t in (l,r) if z3.is_bv(t) and t.num_args()]
        return self.check(name,left==right,deps=deps,abstract=self.isolate(terms))

    def arithmetic(self,name,left,right):
        self.check(f"{name}: direct SOM normalization baseline",left==right,
                   tactic=SOM_ONLY,budget=1000,baseline=True)
        if self.eq_id(left,right) is not None:
            return
        if left.decl()==right.decl() and left.num_args():
            for l,r in zip(left.children(),right.children(),strict=True):
                if not l.eq(r):
                    self.arithmetic(name+": matched child",l,r)
            self.congruence(name+": context",left,right)
            return
        if z3.is_bv(left) and z3.is_bv(right):
            a,b=self.lift_chain(left),self.lift_chain(right)
            self.check(name+": local arithmetic identity",a==b,tactic=RING)
            ids=tuple(i for l,r in ((left,a),(a,b),(right,b)) if not l.eq(r)
                      for i in (self.eq_id(l,r),))
            require(all(i is not None for i in ids),f"missing link {name}")
            if not left.eq(a) or not right.eq(b):
                self.check(name+": checked endpoints",left==right,deps=ids,
                           abstract=self.isolate((left,a,b,right)))
        else:
            self.check(name+": local typed identity",left==right,tactic=RING)

    def odd_cancel(self,width,raw,manual,witness):
        # Stable witness output of the arithmetic cone. The odd operand is
        # constructed from the public interface, never a generated wire name.
        require(witness["rule"]=="odd_stride_cancellation","unknown witness rule")
        keys=("source_index_port","destination_index_port","odd_stride_high_port")
        names=[witness[k] for k in keys]
        require(all(name in raw.ports and raw.ports[name]["direction"]=="input"
                    for name in names),"cancellation must use public input operands")
        src,dst,high=(raw.named(name) for name in names)
        require(src.size()==dst.size()==width and high.size()==width-1,"invalid witness widths")
        stride=z3.Concat(high,z3.BitVecVal(1,1))
        left,right=(variant.named(witness["predicate_wire"]) for variant in (raw,manual))
        require(left.size()==right.size()==1, "invalid predicate witness width")
        d,s=src-dst,stride
        product=s*d
        odd=z3.Extract(0,0,s)==1
        left_eq=self.check("raw witness to modular zero product",left==bit(product==0),
                           tactic=RING)
        right_eq=self.check("manual witness to zero delta",bit(d==0)==right,tactic=RING)
        odd_proof=self.check("odd stride from port construction",odd)
        patterns=[]
        bits=[]
        steps=[]
        for k in range(width):
            g=z3.Extract(k,0,d)==z3.BitVecVal(1<<k,k+1)
            b=z3.Extract(k,k,product)==1
            patterns.append(g)
            bits.append(b)
            steps.append(self.check(f"odd product preserves first one at bit {k}",
                                    z3.Implies(z3.And(odd,g),b),
                                    abstract=self.isolate((d,))))
        # Prove the bridge in the reverse direction without ever asking a
        # solver to discover an inverse multiplier.
        split=self.check("nonzero delta has a least one bit",(d!=0)==z3.Or(*patterns),
                         abstract=self.isolate((d,)))
        from_zero=self.check("zero delta produces zero product",z3.Implies(d==0,product==0),
                             abstract=self.isolate((d,)))
        zero_bits=self.check("zero product has no set bit",z3.Implies(product==0,
                              z3.And(*[z3.Not(b) for b in bits])),
                             abstract=self.isolate((product,)))
        theorem=self.check("closed odd-stride cancellation",(product==0)==(d==0),
                           deps=(odd_proof,split,from_zero,zero_bits,*steps),
                           abstract=self.isolate((product,d)))
        # Explicit CLI bridge, plus exact context congruence for every affected D.
        self.check("actual predicate endpoints close",left==right,
                   deps=(left_eq,right_eq,theorem),tactic=RING)
        return left,right

    def audit(self,case,width,left,right):
        require(left.port_signature()==right.port_signature(),"port ABI changed")
        require(left.state_signature()==right.state_signature(),"register ABI changed")
        witness=WITNESSES.get(case)
        if witness is not None:
            self.odd_cancel(width,left,right,witness)
        for reg in sorted(left.regs):
            a,b=left.state(reg),right.state(reg)
            for side,design,d in (("raw",left,a),("manual",right,b)):
                self.check(f"{side} reset {reg}",z3.Implies(design.named("rst")==1,
                           d==z3.BitVecVal(0,d.size())))
            if witness is not None:
                self.check(f"next state {reg}: direct SOM normalization baseline",a==b,
                           tactic=SOM_ONLY,budget=1000,baseline=True)
                self.congruence(f"next state {reg}: alias context",a,b)
            else:
                self.arithmetic(f"next state {reg}",a,b)
        for port,info in left.ports.items():
            if info["direction"]=="output":
                self.check(f"observable output {port}",left.named(port)==right.named(port))


def audit_one(root,case,width):
    out=root/f"{case}-{width}"
    out.mkdir()
    engine=Replay(out)
    start=time.monotonic()
    try:
        engine.audit(case,width,elaborate(case,width,0,out),elaborate(case,width,1,out))
        status,message="PASS",None
    except ValueError as error:
        status,message="FAIL",str(error)
    counts=Counter(r["status"] for r in engine.rows if not r["baseline"])
    baseline=[r for r in engine.rows if r["baseline"] and ": matched child" not in r["name"]]
    receipt={"case":case,"width":width,"status":status,"error":message,
             "seconds":time.monotonic()-start,"proof_counts":counts,
             "direct_som_all_state_endpoints":bool(baseline) and all(
                  r["status"]=="unsat" for r in baseline),
             "direct_som_state_seconds":sum(r["seconds"] for r in baseline),
             "source_sha256":sha(source_for(case)),"checker_sha256":sha(Path(__file__)),
             "witness_sha256":sha(WITNESS_FILE),
             "elaboration_sha256":{f.name:sha(f) for f in sorted(out.glob("*.json"))},
             "steps":engine.rows}
    save(out/"audit.json",receipt)
    print(case,width,status,dict(counts),message,flush=True)
    return {k:v for k,v in receipt.items() if k!="steps"}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output",type=Path)
    parser.add_argument("--families",nargs="+",choices=CASES)
    parser.add_argument("--widths",nargs="+",type=int,choices=(16,24,32),default=(16,24,32))
    args=parser.parse_args()
    args.output.mkdir(parents=True,exist_ok=False)
    rows=[audit_one(args.output,case,width)
          for case in args.families or CASES for width in args.widths]
    save(args.output/"summary.json",rows)
    return int(any(r["status"]!="PASS" for r in rows))


if __name__=="__main__":
    sys.exit(main())
