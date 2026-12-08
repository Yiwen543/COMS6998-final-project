#!/usr/bin/env python3
"""Probe equivalent reference-state layouts separately from the frozen screen."""
import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from run_probe import CAP, DEPTH, HERE, TOOLS, run, sha


def check(out, case, view, mutate=0):
    out.mkdir()
    files = [HERE / f for f in ("rtl/datapaths.sv", "formal/properties.sv",
                                "diagnostics/aligned_properties.sv")]
    reads = "read_verilog -sv -formal " + " ".join(f'"{f}"' for f in files)
    commands = [
        reads,
        f"hierarchy -check -top {case}_aligned -chparam W 32 -chparam VIEW {view}"
        f" -chparam MUTATE {mutate}",
        "proc", "opt_clean", "chformal -lower", "select -assert-count 1 t:$assert",
        "select -assert-count 1 t:$assume", "select -assert-count 1 t:$cover", "check -assert",
        "write_smt2 model.smt2",
    ]
    (out / "model.ys").write_text(";\n".join(commands)+"\n")
    build = run([TOOLS["yosys"], "-Q", "-T", "-s", "model.ys"], out, "yosys.log", CAP)
    assert build["returncode"] == 0, out
    solve = run([TOOLS["yosys-smtbmc"], "-s", "z3", "-t", str(DEPTH),
                 "--noprogress", "model.smt2"], out, "smtbmc.log", CAP-build["seconds"])
    log = (out / "smtbmc.log").read_text()
    status = "TIMEOUT" if solve["status"] == "TIMEOUT" else (
        "PASS" if solve["returncode"] == 0 and "Status: PASSED" in log else
        "FAIL" if solve["returncode"] == 1 and "Status: FAILED" in log else "ERROR")
    row = {"case": case, "view": view, "mutate": mutate, "width": 32,
           "status": status, "seconds": build["seconds"]+solve["seconds"], "build": build,
           "solve": solve, "sources": {f.name:sha(f) for f in files}}
    (out / "receipt.json").write_text(json.dumps(row, indent=2)+"\n")
    print(case, view, mutate, status, round(row["seconds"],3), flush=True)
    return row


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    out = args.output.resolve()
    out.mkdir(parents=True, exist_ok=False)
    rows = []
    for case in ("poly", "satmac"):
        for view, mutate in ((1, 0), (0, 0), (1, 1)):
            rows.append(check(out/f"{case}-{view}-{mutate}", case, view, mutate))
    (out/"summary.json").write_text(json.dumps(rows, indent=2)+"\n")
    assert all(r["status"] == "FAIL" if r["mutate"] else r["status"] in ("PASS", "TIMEOUT")
               for r in rows), rows


if __name__ == "__main__":
    main()
