"""Typed word-level IR and a flat single-clock RTLIL frontend."""
from collections import OrderedDict
import json
import re
from pathlib import Path
import sys

import z3

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"phase1_5"))
from proof_chain import RTL, bit, require, resize
from run import TOOLS, run

IDENT=re.compile(r"[A-Za-z_][A-Za-z0-9_$]*\Z")
KINDS={
    z3.Z3_OP_BADD:"add", z3.Z3_OP_BSUB:"sub", z3.Z3_OP_BMUL:"mul",
    z3.Z3_OP_BAND:"band", z3.Z3_OP_BOR:"bor", z3.Z3_OP_BXOR:"xor",
    z3.Z3_OP_BNOT:"bnot", z3.Z3_OP_BNEG:"neg", z3.Z3_OP_BSHL:"shl",
    z3.Z3_OP_BLSHR:"lshr", z3.Z3_OP_BASHR:"ashr",
    z3.Z3_OP_SGT:"sgt",z3.Z3_OP_UGT:"ugt",z3.Z3_OP_SLT:"slt",z3.Z3_OP_ULT:"ult",
    z3.Z3_OP_EQ:"eq",z3.Z3_OP_DISTINCT:"ne",z3.Z3_OP_ITE:"ite",
    z3.Z3_OP_SIGN_EXT:"se",z3.Z3_OP_ZERO_EXT:"ze",z3.Z3_OP_CONCAT:"cat",
    z3.Z3_OP_EXTRACT:"slice",z3.Z3_OP_AND:"and",z3.Z3_OP_OR:"or",z3.Z3_OP_NOT:"not",
}


class Netlist(RTL):
    def __init__(self,module):
        self.module=module
        self.ports=module["ports"]
        self.regs={}
        self.drivers={}
        self.leaves={}
        self.cells={}
        require(not module.get("memories"),"memories are outside the supported subset")
        for name,p in self.ports.items():
            require(IDENT.fullmatch(name) and not p.get("offset") and not p.get("upto"),
                    f"unsupported port name or indexing: {name}")
            if p["direction"]=="input":
                self.bind(p["bits"],self.leaves,("input",name))
            else:
                require(p["direction"]=="output","inout is unsupported")
        for net in module["netnames"].values():
            require("init" not in net["attributes"],"explicit initial register values are unsupported")
        clocks=[]
        for cell in module["cells"].values():
            pins=cell["connections"]
            if cell["type"]=="$dff":
                name,=[n for n,v in module["netnames"].items()
                       if not v["hide_name"] and v["bits"]==pins["Q"]]
                require(IDENT.fullmatch(name) and name not in self.regs,"unsupported register alias")
                clock,=[n for n,v in self.ports.items() if v["direction"]=="input"
                        and v["bits"]==pins["CLK"] and len(v["bits"])==1]
                require(int(cell["parameters"]["CLK_POLARITY"],2)==1,"only positive edges are supported")
                require(len(pins["Q"])==len(pins["D"])==int(cell["parameters"]["WIDTH"],2),
                        "register width disagreement")
                clocks.append(clock)
                self.regs[name]=cell
                self.bind(pins["Q"],self.leaves,("state",name))
            else:
                require("Y" in pins,f"unsupported cell {cell['type']}")
                y=tuple(pins["Y"])
                self.bind(y,self.drivers,y)
                self.cells[y]=cell
        require(clocks and len(set(clocks))==1,"expected one direct positive-edge clock")
        require(not self.leaves.keys() & self.drivers.keys(),"multiple bit drivers")
        self.clock=clocks[0]

    def decode(self,output):
        cell=self.cells[output]
        kind=cell["type"]
        pins=cell["connections"]
        if kind=="$logic_not":
            return bit(self.word(tuple(pins["A"]))==0)
        if kind=="$logic_or":
            return bit(z3.Or(*[self.word(tuple(pins[i]))!=0 for i in ("A","B")]))
        if kind in ("$and","$or","$xor","$not","$ne","$lt","$neg"):
            params=cell["parameters"]
            words=[self.word(tuple(pins[p])) for p in ("A","B") if p in pins]
            signed=all(int(params[p+"_SIGNED"],2) for p in ("A","B") if p in pins)
            target=max(w.size() for w in words) if kind in ("$lt","$ne") else len(output)
            words=[resize(w,target,signed) for w in words]
            if kind=="$ne":
                return bit(words[0]!=words[1])
            if kind=="$lt":
                return bit(words[0]<words[1] if signed else z3.ULT(*words))
            return {"$and":lambda a,b:a&b,"$or":lambda a,b:a|b,"$xor":lambda a,b:a^b,
                    "$not":lambda a:~a,"$neg":lambda a:-a}[kind](*words)
        return super().decode(output)

    def roots(self):
        return OrderedDict([(f"next:{name}",self.state(name)) for name in sorted(self.regs)]+[
            (f"out:{name}",self.word(tuple(p["bits"]))) for name,p in self.ports.items()
            if p["direction"]=="output"])


def quoted(path):
    return '"'+str(Path(path).resolve()).replace("\\","\\\\").replace('"','\\"')+'"'


def elaborate(source,top,directory,label,width=None):
    require(IDENT.fullmatch(top),"invalid module identifier")
    param=f" -chparam W {width}" if width is not None else ""
    script=(f"read_verilog -sv {quoted(source)}; hierarchy -check -top {top}{param}; "
            f"proc; opt_clean; check -assert; write_json {label}.json")
    result=run([TOOLS["yosys"],"-Q","-T","-p",script],directory,f"{label}.yosys.log",10)
    require(result["returncode"]==0,f"elaboration failed for {label}")
    mod,=json.loads((directory/f"{label}.json").read_text())["modules"].values()
    return Netlist(mod),result


def parts(term):
    return term[0].split(":")


def text(term):
    if len(term)==1:
        return term[0]
    return "("+" ".join([term[0],*(text(x) for x in term[1:])])+")"


def parse(string):
    tokens=re.findall(r"\(|\)|[^\s()]+",string)
    def read(i):
        if tokens[i]!="(":
            require(tokens[i]!=")","unexpected end of expression")
            return (tokens[i],),i+1
        op=tokens[i+1]
        terms=[op]
        j=i+2
        while tokens[j]!=")":
            t,j=read(j)
            terms.append(t)
        return tuple(terms),j+1
    term,end=read(0)
    require(end==len(tokens),"trailing expression")
    return term


class IR:
    def __init__(self,roots):
        self.leaves={}
        self.ids={}
        self.roots=("bundle:0",*(self.encode(e) for e in roots.values()))

    def encode(self,expr):
        width=expr.size() if z3.is_bv(expr) else 0
        if z3.is_bv_value(expr):
            return (f"c:{width}:{expr.as_long()}",)
        if z3.is_true(expr) or z3.is_false(expr):
            return (f"c:0:{int(z3.is_true(expr))}",)
        if expr.decl().kind()==z3.Z3_OP_UNINTERPRETED and not expr.num_args():
            name=expr.decl().name()
            if name not in self.ids:
                token=f"v:{width}:{len(self.ids)}"
                self.ids[name]=token
                self.leaves[token]=expr
            return (self.ids[name],)
        method=KINDS.get(expr.decl().kind())
        require(method is not None,f"unsupported RTL operation {expr.decl()}")
        suffix=""
        if method=="slice":
            hi,lo=expr.decl().params()
            suffix=f":{hi}:{lo}"
        return (f"{method}:{width}{suffix}",*(self.encode(c) for c in expr.children()))

    def decode(self,term):
        op,encoded,*parameters=parts(term)
        width=int(encoded)
        if op=="v":
            require(len(term)==1 and term[0] in self.leaves,"unknown operand")
            return self.leaves[term[0]]
        if op=="c":
            value=int(parameters[0])
            require(len(term)==1 and 0<=value<(1<<max(1,width)),"bad literal")
            return z3.BitVecVal(value,width) if width else z3.BoolVal(value==1)
        args=[self.decode(t) for t in term[1:]]
        if op in ("se","ze"):
            a,=args
            require(z3.is_bv(a) and a.size()<width,"bad extension")
            return resize(a,width,op=="se")
        operations={
            "add":lambda a,b:a+b,"sub":lambda a,b:a-b,"mul":lambda a,b:a*b,
            "band":lambda a,b:a&b,"bor":lambda a,b:a|b,"xor":lambda a,b:a^b,
            "bnot":lambda a:~a,"neg":lambda a:-a,"shl":lambda a,b:a<<b,
            "lshr":z3.LShR,"ashr":lambda a,b:a>>b,"sgt":lambda a,b:a>b,
            "slt":lambda a,b:a<b,"ugt":z3.UGT,"ult":z3.ULT,
            "eq":lambda a,b:a==b,"ne":lambda a,b:a!=b,"ite":z3.If,"cat":z3.Concat,
            "and":z3.And,"or":z3.Or,"not":z3.Not,
            "slice":lambda a:z3.Extract(*map(int,parameters),a),
        }
        require(op in operations,"unsupported expression")
        result=operations[op](*args)
        require(width==(result.size() if z3.is_bv(result) else 0),"IR result type changed")
        return result


def emit(net,ir,roots,top):
    # Validate every cone type before lowering and share each emitted expression.
    decls=[]
    wires={}
    def ref(term):
        op,w,*params=parts(term)
        width=int(w)
        if op=="v":
            return str(ir.leaves[term[0]].decl().name()).split(".",1)[1]
        if op=="c":
            return f"{max(1,width)}'d{params[0]}"
        if term in wires:
            return wires[term]
        children=term[1:]
        names=[ref(t) for t in children]
        b={"add":"+","sub":"-","mul":"*","band":"&","bor":"|","xor":"^",
           "sgt":">","ugt":">","slt":"<","ult":"<","eq":"==","ne":"!=",
           "shl":"<<","lshr":">>","ashr":">>>","and":"&&","or":"||"}
        if op in b:
            if op in ("sgt","slt","ashr"):
                names=[f"$signed({n})" for n in names]
            if op=="mul" and all(parts(t)[0]=="se" for t in children):
                names=[f"$signed({ref(t[1])})" for t in children]
            expression=f" {b[op]} ".join(names)
        elif op in ("se","ze"):
            original=int(parts(children[0])[1])
            n=names[0]
            if op=="se":
                sign=n if original==1 else f"{n}[{original-1}]"
            else:
                sign="1'b0"
            expression="{"+f"{{{width-original}{{{sign}}}}}, {n}"+"}"
        elif op in ("cat","slice"):
            expression="{"+", ".join(names)+"}" if op=="cat" else f"{names[0]}[{params[0]}:{params[1]}]"
        elif op=="ite":
            expression=(names[0] if width==1 and children[1]==("c:1:1",) and
                        children[2]==("c:1:0",) else f"{names[0]} ? {names[1]} : {names[2]}")
        else:
            symbol={"not":"!","neg":"-","bnot":"~"}[op]
            expression=f"{symbol}{names[0]}"
        name=f"phase2_w_{len(wires)}"
        require(name not in net.module["netnames"],"generated name collides with RTL")
        wires[term]=name
        decls.append(f"  wire {dims(max(1,width))}{name} = {expression};")
        return name

    def dims(width):
        return f"[{width-1}:0] " if width>1 else ""

    port_lines=[]
    for name,p in net.ports.items():
        sign="signed " if p.get("signed") else ""
        reg="reg " if name in net.regs else ""
        port_lines.append(f"  {p['direction']} {reg}{sign}{dims(len(p['bits']))}{name}")
    state_lines=[]
    for name,cell in sorted(net.regs.items()):
        if name not in net.ports:
            sign="signed " if net.module["netnames"][name].get("signed") else ""
            state_lines.append(f"  reg {sign}{dims(len(cell['connections']['Q']))}{name};")
    updates=[]
    outputs=[]
    for key,term in roots.items():
        ir.decode(term)
        direction,name=key.split(":",1)
        value=ref(term)
        if direction=="next":
            updates.append(f"    {name} <= {value};")
        elif value!=name:
            outputs.append(f"  assign {name} = {value};")
    return "\n".join([f"module {top} (",",\n".join(port_lines),");",
                      *state_lines,*decls,*outputs,f"  always @(posedge {net.clock}) begin",
                      *updates,"  end","endmodule",""])
