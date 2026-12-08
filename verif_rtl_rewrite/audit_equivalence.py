#!/usr/bin/env python3
"""Independently audit Phase 1 RTL variants at elaborated register boundaries."""

import argparse
from collections import Counter
from functools import lru_cache
from itertools import groupby
import json
from pathlib import Path
import time

import z3

from run_probe import CASES, HERE, TOOLS, WIDTHS, run, sha


def require(condition, message):
    if not condition:
        raise ValueError(message)


def resize(value, width, signed=False):
    extension = width - value.size()
    if extension > 0:
        return (z3.SignExt if signed else z3.ZeroExt)(extension, value)
    if extension < 0:
        return z3.Extract(width - 1, 0, value)
    return value


def bit(predicate):
    return z3.If(predicate, z3.BitVecVal(1, 1), z3.BitVecVal(0, 1))


def polynomial(expr):
    return z3.simplify(expr, som=True, bv_sort_ac=True)


class Elaboration:
    """Interpret only the flat, two-state RTLIL subset used by this suite."""

    def __init__(self, module):
        self.module = module
        self.ports = module["ports"]
        self.regs = {}
        self.drivers = {}
        self.leaves = {}
        require(not module.get("memories"), "memories not supported")
        for name, port in self.ports.items():
            if port["direction"] == "input":
                self.bind(port["bits"], self.leaves, ("input", name))
            else:
                require(port["direction"] == "output", "unsupported port direction")
        for net in module["netnames"].values():
            require("init" not in net["attributes"], "unsupported register initial value")
        for cell in module["cells"].values():
            pins = cell["connections"]
            if cell["type"] == "$dff":
                name, = [name for name, net in module["netnames"].items()
                         if not net["hide_name"] and net["bits"] == pins["Q"]]
                require(name not in self.regs, f"multiple state drivers: {name}")
                require(pins["CLK"] == self.ports["clk"]["bits"], f"clock changed on {name}")
                require(int(cell["parameters"]["CLK_POLARITY"], 2) == 1,
                        f"clock polarity changed on {name}")
                size = int(cell["parameters"]["WIDTH"], 2)
                require(len(pins["D"]) == len(pins["Q"]) == size, f"state width mismatch: {name}")
                self.regs[name] = cell
                self.bind(pins["Q"], self.leaves, ("state", name))
            else:
                size = int(cell["parameters"].get("Y_WIDTH", cell["parameters"].get("WIDTH")), 2)
                require(len(pins["Y"]) == size, "invalid output width")
                self.bind(pins["Y"], self.drivers, tuple(pins["Y"]))
        require(not (self.leaves.keys() & self.drivers.keys()), "overlapping drivers")
        self.cells = {tuple(c["connections"]["Y"]): c for c in self.module["cells"].values()
                      if c["type"] != "$dff"}

    @staticmethod
    def bind(bits, table, name):
        for i, value in enumerate(bits):
            require(isinstance(value, int) and value not in table, f"bad driver: {value}")
            table[value] = (name, i, len(bits))

    def port_signature(self):
        return {name: (port["direction"], len(port["bits"]), port.get("signed", 0),
                       port.get("offset", 0), port.get("upto", 0))
                for name, port in self.ports.items()}

    def state_signature(self):
        return {name: (cell["parameters"], self.module["netnames"][name].get("signed", 0))
                for name, cell in self.regs.items()}

    def state(self, name):
        return self.word(tuple(self.regs[name]["connections"]["D"]))

    def named(self, name):
        return self.word(tuple(self.module["netnames"][name]["bits"]))

    def owner(self, index):
        if index in ("0", "1"):
            return ("const", index), 0, 1
        require(index in self.leaves or index in self.drivers, f"unknown or undriven bit {index}")
        return self.leaves[index] if index in self.leaves else self.drivers[index]

    @lru_cache(None)
    def word(self, bits):
        chunks = []
        for (owner, width), indices in groupby(map(self.owner, bits), key=lambda row: (row[0], row[2])):
            positions = [index for _, index, _ in indices]
            if owner[0] == "const":
                value = z3.BitVecVal(int(owner[1]) * ((1 << len(positions))-1), len(positions))
                chunks.append(value)
                continue
            if owner[0] in ("input", "state"):
                value = z3.BitVec(".".join(owner), width)
            else:
                value = self.decode(owner)
            low = positions[0]
            if positions == list(range(low, low + len(positions))):
                chunks.append(value if len(positions) == width else
                              z3.Extract(positions[-1], low, value))
            elif positions == list(range(low, width)) + [width-1]*(len(positions)-(width-low)):
                base = value if low == 0 else z3.Extract(width-1, low, value)
                chunks.append(z3.SignExt(len(positions)-base.size(), base))
            else:
                chunks.extend(z3.Extract(i, i, value) for i in positions)
        if len(chunks) == 1:
            return chunks[0]
        if z3.is_bv_value(chunks[-1]) and chunks[-1].as_long() == 0 and len(chunks) == 2:
            return z3.ZeroExt(chunks[-1].size(), chunks[0])
        return z3.Concat(*reversed(chunks))

    @lru_cache(None)
    def decode(self, output):
        cell = self.cells[output]
        kind, params, pins = cell["type"], cell["parameters"], cell["connections"]
        a = self.word(tuple(pins["A"]))
        width = len(output)
        if kind == "$reduce_or":
            require(width == 1, "unexpected reduction width")
            return bit(a != 0)
        b = self.word(tuple(pins["B"]))
        if kind == "$mux":
            s = self.word(tuple(pins["S"]))
            require(s.size() == 1 and a.size() == b.size() == width, "bad mux")
            return z3.If(s == 1, b, a)
        require(all(int(params[key+"_WIDTH"], 2) == word.size()
                    for key, word in (("A", a), ("B", b))), "parameter/pin width mismatch")
        signed = bool(int(params["A_SIGNED"], 2) and int(params["B_SIGNED"], 2))
        if kind in ("$eq", "$logic_and"):
            require(width == 1, "bad predicate result width")
            if kind == "$logic_and":
                return bit(z3.And(a != 0, b != 0))
            target = max(a.size(), b.size())
            return bit(resize(a,target,signed) == resize(b,target,signed))
        require(kind in ("$add", "$sub", "$mul"), f"unsupported cell: {kind}")
        a, b = resize(a, width, signed), resize(b, width, signed)
        return {"$add": lambda: a+b, "$sub": lambda: a-b, "$mul": lambda: a*b}[kind]()


class Audit:
    def __init__(self, output):
        self.output = output
        self.rows = []

    def equal(self, name, left, right, *, condition=None):
        require(left.sort() == right.sort(), f"sort changed: {name}")
        goal = left != right
        if condition is not None:
            goal = z3.And(condition, goal)
        started = time.monotonic()
        query = polynomial(goal)
        solver = z3.SolverFor("QF_BV")
        solver.set(timeout=5000)
        solver.add(query)
        result = solver.check()
        path = f"{len(self.rows):03d}.smt2"
        # Preserve the original, exact query and the query actually checked.
        comment = "\n".join("; " + line for line in goal.sexpr().splitlines())
        (self.output / path).write_text(f"{comment}\n(set-logic QF_BV)\n"
                                       f"(set-option :timeout 5000)\n{solver.sexpr()}\n(check-sat)\n")
        self.rows.append({"name": name, "query": path, "status": str(result),
                          "simplified_to_false": z3.is_false(query),
                          "seconds": time.monotonic()-started})
        require(result == z3.unsat, f"{name}: {result}")

    @lru_cache(None)
    def widen_add(self, term):
        args = [self.widen_add(child) for child in term.children()]
        if not args:
            return term
        rebuilt = term.decl()(*args)
        kind = rebuilt.decl().kind()
        if kind not in (z3.Z3_OP_SIGN_EXT, z3.Z3_OP_ZERO_EXT):
            return rebuilt
        add = args[0]
        if add.decl().kind() != z3.Z3_OP_BADD:
            return rebuilt
        signed = kind == z3.Z3_OP_SIGN_EXT
        sides = add.children()
        if not all(side.decl().kind() == kind for side in sides):
            return rebuilt
        if not all(side.arg(0).size() < add.size() for side in sides):
            return rebuilt
        lifted = sum((resize(side.arg(0), rebuilt.size(), signed) for side in sides),
                     z3.BitVecVal(0, rebuilt.size()))
        self.equal("exact-width extension of carry-preserving addition", rebuilt, lifted)
        return lifted

    def odd_alias(self, left, right, width):
        # For any nonzero delta, consider its least significant set bit k.
        # Multiplying by an odd number preserves bit k when bits below k are 0.
        x, y = (left.named(name) for name in ("src_index", "dst_index"))
        stride = left.named("genblk1.stride")
        delta = x-y
        zero, one = z3.BitVecVal(0, 1), z3.BitVecVal(1, 1)
        odd = z3.Extract(0, 0, stride) == one
        self.equal("odd stride by construction", odd, z3.BoolVal(True))
        original, candidate = left.named("alias_detected"), right.named("alias_detected")
        self.equal("address subtraction modulo ring size", original, bit(stride*delta == 0))
        self.equal("index difference is zero iff indices match", bit(delta == 0), candidate)
        d, s = z3.BitVecs("lemma_delta lemma_stride", width)
        first_cases = []
        for k in range(width):
            pattern = z3.Extract(k, 0, d) == z3.BitVecVal(1 << k, k+1)
            first_cases.append(pattern)
            self.equal(f"odd product preserves lowest one at bit {k}",
                       z3.Extract(k,k,s*d), one,
                       condition=z3.And(z3.Extract(0,0,s) == one, pattern))
        self.equal("least-set-bit split covers all nonzero words",
                   z3.Or(*first_cases), d != 0)
        self.equal("zero index difference yields zero product",
                   s*z3.BitVecVal(0,width), z3.BitVecVal(0,width))
        return original, candidate

    def variant_pair(self, case, width, left, right):
        require(left.port_signature() == right.port_signature(), "port ABI changed")
        require(left.state_signature() == right.state_signature(), "register ABI changed")
        alias = self.odd_alias(left, right, width) if case == "alias" else None
        for name in sorted(left.regs):
            old, new = left.state(name), right.state(name)
            # Synchronous reset contract for the exact locked named state.
            for side, design, d in (("raw", left, old), ("manual", right, new)):
                self.equal(f"{side} reset {name}", d, z3.BitVecVal(0, d.size()),
                           condition=design.named("rst") == 1)
            if alias is not None:
                old = z3.substitute(old, alias)
            self.equal(f"next state {name}", self.widen_add(old), self.widen_add(new))
        require(left.regs, "no register boundary found")
        for name, port in left.ports.items():
            if port["direction"] == "output":
                self.equal(f"observable output {name}", left.named(name), right.named(name))


def elaborate(source, case, width, rewrite, directory, label):
    name = f"{label}.json"
    command = (f'read_verilog -sv "{source}"; hierarchy -check -top {case}_datapath '
               f"-chparam W {width} -chparam REWRITE {int(rewrite)}; "
               f"proc; opt_clean; check -assert; write_json {name}")
    result = run([TOOLS["yosys"], "-Q", "-T", "-p", command],
                 directory, f"{label}.yosys.log", 10)
    require(result["returncode"] == 0, f"elaboration failed: {label}")
    module, = json.loads((directory / name).read_text())["modules"].values()
    return Elaboration(module)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    source = HERE / "rtl/datapaths.sv"
    outcomes = []
    for case in CASES:
        for width in WIDTHS:
            directory = args.output / f"{case}-{width}"
            directory.mkdir()
            audit = Audit(directory)
            start = time.monotonic()
            try:
                left = elaborate(source, case, width, False, directory, "raw")
                right = elaborate(source, case, width, True, directory, "manual")
                audit.variant_pair(case, width, left, right)
                status, error = "PASS", None
            except ValueError as exc:
                status, error = "FAIL", str(exc)
            row = {
                "case": case, "width": width, "status": status, "error": error,
                "seconds": time.monotonic()-start, "queries": audit.rows,
                "source_sha256": sha(source), "checker_sha256": sha(Path(__file__)),
                "z3_version": z3.get_version_string(),
            }
            for name in ("raw.json", "manual.json"):
                if (directory / name).exists():
                    row[name+"_sha256"] = sha(directory / name)
            (directory / "audit.json").write_text(json.dumps(row, indent=2) + "\n")
            outcomes.append({key: value for key, value in row.items() if key != "queries"})
            counts = Counter(q["status"] for q in audit.rows)
            print(case, width, status, round(row["seconds"],3), dict(counts), error, flush=True)
    (args.output / "summary.json").write_text(json.dumps(outcomes, indent=2) + "\n")
    return int(any(row["status"] != "PASS" for row in outcomes))


if __name__ == "__main__":
    raise SystemExit(main())
