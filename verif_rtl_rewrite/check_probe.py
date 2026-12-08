#!/usr/bin/env python3
"""Run Phase 1 lint, deterministic cycle comparison, and audit rejection controls."""

import argparse
import json
from pathlib import Path
import random
import shutil

from audit_equivalence import Audit, elaborate
from run_probe import CASES, HERE, WIDTHS, run

INTERFACES = {
    "fir": ({"valid": 1, **dict.fromkeys(("x0","x1","x2","x3","c0","c1"), "W")},
            {"valid_o": 1, "y": "2*W+2"}),
    "mcm": ({"valid": 1, "sample_i": "W"},
            {"valid_o": 1, **dict.fromkeys(("y3","y7","y21"), "W+5")}),
    "poly": ({"valid": 1, **dict.fromkeys(("x","a","b","c","d"), "W")},
             {"valid_o": 1, "y": "W"}),
    "satmac": ({"valid": 1, **dict.fromkeys(("a","b","gain","bias"), "W")},
               {"valid_o": 1, "overflow": 1, "y": "W"}),
    "alias": ({"valid": 1, "clear": 1, "base": "W", "src_index": "W",
               "dst_index": "W", "stride_hi": "W-1"}, {"collision": 1, "fault": 1}),
}
NEGATIVES = (
    ("truncated_preadd", "fir", "wire signed [W:0] a =", "wire signed [W-1:0] a =", "next state s0"),
    ("mixed_signedness", "fir", "assign pair0 = a * c0;", "assign pair0 = a * $unsigned(c0);",
     "next state s0"),
    ("wrong_algebra", "poly", "* xs + ds;\n    end else", "* xs - ds;\n    end else", "next state y"),
    ("clock_edge", "fir", "always @(posedge clk)", "always @(negedge clk)", "clock polarity"),
    ("lost_register", "fir", "valid_o <= valid_s;", "valid_o <= valid;", "register ABI changed"),
    ("changed_valid_timing", "fir", "valid_o <= valid_s;", "valid_o <= valid_s && valid;",
     "next state valid_o"),
    ("reset_value", "fir", "s0 <= 0; s1 <= 0;", "s0 <= 1; s1 <= 0;", "manual reset s0"),
)


def vectors(width, inputs):
    sizes = {"W": width, "W-1": width-1, 1: 1}
    rng = random.Random(6998)
    edge = (0, 1, (1 << (width-1))-1, 1 << (width-1), (1 << width)-1)
    for i in range(264):
        result = {name: rng.getrandbits(sizes[size]) for name, size in inputs.items()}
        result["rst"] = int(i in (0, 1, 38, 39, 154, 263))
        if i < 8:
            for j, (name, size) in enumerate(inputs.items()):
                result[name] = edge[(i+j) % len(edge)] % (1 << sizes[size])
        if "src_index" in result and i % 5 == 0:
            result["dst_index"] = result["src_index"]
            result["valid"] = 1
        yield result


def testbench(case, width):
    inputs, outputs = INTERFACES[case]
    base = list(inputs)
    lines = ["module testbench;", f"localparam W={width};", "reg clk=0, rst;"]
    lines += [f"reg [{size}-1:0] {name};" for name, size in inputs.items()]
    for form in ("raw", "manual"):
        lines += [f"wire [{size}-1:0] {form}_{name};" for name, size in outputs.items()]
        args = [*(f".{i}({i})" for i in ("clk", "rst", *base)),
                *(f".{i}({form}_{i})" for i in outputs)]
        lines.append(f"{case}_datapath #(.W(W),.REWRITE({int(form=='manual')})) "
                     f"{form} ({','.join(args)});")
    lines.append("initial begin")
    for i, row in enumerate(vectors(width, inputs)):
        lines += [f"{name} = {value};" for name, value in row.items()]
        lines.append("#5 clk=1; #1;")
        for name in outputs:
            lines.append(f'if ($isunknown(raw_{name}) || raw_{name} !== manual_{name}) '
                         f'$fatal(1,"cycle {i} port {name}");')
        lines.append("#4 clk=0;")
    lines += ['$display("PASS 264 cycles");', "$finish;", "end", "endmodule"]
    return "\n".join(lines) + "\n"


def tools_control(source, case, width, directory, tools):
    (directory / "testbench.sv").write_text(testbench(case, width))
    lint = []
    for rewrite in (0, 1):
        lint.append(run([tools["verilator"], "--lint-only", "--top-module", f"{case}_datapath",
                         f"-GW={width}", f"-GREWRITE={rewrite}", str(source)],
                        directory, f"lint-{rewrite}.log", 10))
    compile_result = run([tools["iverilog"], "-g2012", "-s", "testbench", "-o", "replay.vvp",
                          str(source), "testbench.sv"], directory, "iverilog.log", 10)
    replay = None
    if compile_result["returncode"] == 0:
        replay = run([tools["vvp"], "replay.vvp"], directory, "replay.log", 10)
    result = {
        "case": case, "width": width, "lint": lint, "compile": compile_result, "replay": replay,
        "pass": all(r["returncode"] == 0 for r in lint)
        and replay is not None and replay["returncode"] == 0
        and "PASS 264 cycles" in (directory/"replay.log").read_text(),
    }
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    tools = {n: shutil.which(n) for n in ("verilator", "iverilog", "vvp")}
    if None in tools.values():
        parser.error("verilator, iverilog and vvp must be on PATH")
    source = HERE/"rtl/datapaths.sv"
    controls = []
    for case in CASES:
        for width in WIDTHS:
            directory = args.output/f"{case}-{width}"
            directory.mkdir()
            row = tools_control(source, case, width, directory, tools)
            controls.append(row)
            print(case, width, "PASS" if row["pass"] else "FAIL", flush=True)
    for name, case, old, new, expected in NEGATIVES:
        directory = args.output/name
        directory.mkdir()
        changed = directory/"mutated.sv"
        candidate = source.read_text()
        assert old in candidate
        changed.write_text(candidate.replace(old, new, 1))
        audit = Audit(directory)
        error = None
        try:
            left = elaborate(source, case, 16, False, directory, "raw")
            right = elaborate(changed.resolve(), case, 16, True, directory, "bad")
            audit.variant_pair(case, 16, left, right)
        except ValueError as exc:
            error = str(exc)
        ok = error is not None and expected in error
        # A solver UNKNOWN is not evidence of an actual semantic rejection.
        ok = ok and ("unknown" not in error if error else False)
        controls.append({"negative": name, "pass": ok, "message": error, "queries": audit.rows})
        print(name, "REJECTED" if ok else "UNEXPECTED", error, flush=True)
    (args.output/"summary.json").write_text(json.dumps(controls, indent=2)+"\n")
    return int(not all(row["pass"] for row in controls))


if __name__ == "__main__":
    raise SystemExit(main())
