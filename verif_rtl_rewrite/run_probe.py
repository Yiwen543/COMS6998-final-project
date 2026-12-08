#!/usr/bin/env python3
"""Run the frozen Phase 1 feasibility screen with fresh solver processes."""

import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import signal
import statistics
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
SOURCES = ("rtl/datapaths.sv", "formal/properties.sv")
CASES = ("fir", "mcm", "poly", "satmac", "alias")
WIDTHS = (16, 24, 32)
ARMS = ("raw", "yosys_word", "yosys_abc", "manual", "global_ec")
CAP = 12.0
DEPTH = 5
BASE = "opt_clean; chformal -lower"
WORD = "flatten; opt -full; wreduce; share -aggressive t:$mul t:$add t:$sub; opt -full"
RECIPES = {
    "yosys_word": WORD + "; dffunmap",
    "yosys_abc": WORD + "; alumacc; maccmap; techmap; opt -fast; abc -g AND; opt_clean; dffunmap",
}
TOOLS = {name: shutil.which(name) for name in ("yosys", "yosys-smtbmc", "z3")}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run(command, directory, log_name, timeout):
    start = time.monotonic()
    with (directory / log_name).open("wb") as log:
        if timeout <= 0:
            return {"status": "TIMEOUT", "seconds": 0.0, "returncode": None,
                    "command": command, "started": False, "log": log_name}
        with subprocess.Popen(command, cwd=directory, stdout=log, stderr=subprocess.STDOUT,
                              start_new_session=True) as process:
            try:
                process.wait(timeout=timeout)
                status = "EXIT"
            except (subprocess.TimeoutExpired, KeyboardInterrupt) as error:
                try:
                    os.killpg(process.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                process.wait()
                if isinstance(error, KeyboardInterrupt):
                    raise
                status = "TIMEOUT"
    return {"status": status, "seconds": time.monotonic()-start, "returncode": process.returncode,
            "command": command, "started": True, "log": log_name}


def check(case, width, arm, directory, *, mode="bmc", mutate=0):
    directory.mkdir(parents=True, exist_ok=False)
    view = {"manual": 1, "global_ec": 2}.get(arm, 0)
    recipe = RECIPES.get(arm, "")
    script = [
        "read_verilog -sv -formal " + " ".join(f'"{HERE / name}"' for name in SOURCES),
        f"hierarchy -check -top {case}_formal -chparam W {width} -chparam VIEW {view}"
        f" -chparam MUTATE {mutate}",
        "proc",
        BASE,
        *([recipe] if recipe else []),
        "select -assert-count 1 t:$assert",
        "select -assert-count 1 t:$assume",
        "select -assert-count 1 t:$cover",
        "check -assert",
        "tee -o cells.json stat -json",
        "write_smt2 model.smt2",
    ]
    (directory / "model.ys").write_text(";\n".join(script) + "\n")
    build = run([TOOLS["yosys"], "-Q", "-T", "-s", "model.ys"], directory, "yosys.log", CAP)
    elapsed = build["seconds"]
    row = {"case": case, "width": width, "arm": arm, "mode": mode, "mutate": mutate,
           "cap_seconds": CAP, "depth": DEPTH, "directory": str(directory),
           "yosys": build, "smtbmc": None, "total_seconds": elapsed}
    if build["status"] == "TIMEOUT":
        row["status"] = "TIMEOUT"
    elif build["returncode"] != 0:
        row["status"] = "ERROR"
    else:
        smt_file = directory / "model.smt2"
        row["smt_bytes"] = smt_file.stat().st_size
        row["smt_sha256"] = sha(smt_file)
        flag = {"bmc": [], "cover": ["-c"], "induction": ["-i"]}[mode]
        solve = run([TOOLS["yosys-smtbmc"], "-s", "z3", "-t", str(DEPTH),
                     "--noprogress", *flag, "--dump-vcd", "witness.vcd", "model.smt2"],
                    directory, "smtbmc.log", CAP-elapsed)
        row["smtbmc"] = solve
        row["total_seconds"] += solve["seconds"]
        log = (directory / "smtbmc.log").read_text(errors="replace")
        if solve["status"] == "TIMEOUT":
            row["status"] = "TIMEOUT"
        elif "Status: PASSED" in log and solve["returncode"] == 0:
            row["status"] = "PASS"
        elif "Status: FAILED" in log and solve["returncode"] == 1:
            row["status"] = "FAIL"
        else:
            row["status"] = "UNKNOWN" if "Status: UNKNOWN" in log else "ERROR"
    (directory / "receipt.json").write_text(json.dumps(row, indent=2) + "\n")
    print(f"{case:6} {width} {arm:10} {mode:9} {row['status']:7} {row['total_seconds']:8.3f}",
          flush=True)
    return row


def gate(rows):
    families = set()
    table = {}
    for row in rows:
        table.setdefault((row["case"], row["width"]), {})[row["arm"]] = row

    def slow(row):
        return row["status"] == "TIMEOUT" or (
            row["status"] == "PASS" and row["total_seconds"] > 10.0)

    candidates = []
    for (case, width), arms in table.items():
        if set(arms) != set(ARMS):
            continue
        manual = arms["manual"]
        if manual["status"] == "PASS" and all(
            slow(arms[arm]) and
            (CAP if arms[arm]["status"] == "TIMEOUT" else arms[arm]["total_seconds"])
                >= 10 * manual["total_seconds"]
            for arm in ARMS if arm != "manual"
        ):
            families.add(case)
            candidates.append({"case": case, "width": width})
    return {"timing_gate_pass": len(families) >= 3, "timing_gate_families": sorted(families),
            "timing_candidates": candidates,
            "requires_independent_equivalence": True}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--mode", choices=("screen", "controls", "confirm"), default="screen")
    args = parser.parse_args()
    missing = [name for name, location in TOOLS.items() if location is None]
    if missing:
        parser.error(f"missing tools: {', '.join(missing)}")
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    metadata = {
        "host": platform.platform(), "python": sys.version, "cap": CAP, "depth": DEPTH,
        "tools": TOOLS, "version": {
            name: subprocess.check_output([TOOLS[name], "--version" if name == "z3" else "-V"],
                                          text=True).strip()
            for name in ("z3", "yosys")
        },
        "base_commit": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=HERE,
                                               text=True).strip(),
        "sha256": {name: sha(HERE / name) for name in (*SOURCES, "run_probe.py")},
        "cases": CASES, "widths": WIDTHS, "arms": ARMS, "recipes": RECIPES, "mode": args.mode,
    }
    (output / "metadata.json").write_text(json.dumps(metadata, indent=2) + "\n")
    rows = []
    with (output / "trials.jsonl").open("w") as stream:
        def trial(case, width, arm, ordinal, **options):
            directory = output / f"{ordinal:03d}-{case}-{width}-{arm}"
            row = check(case, width, arm, directory, **options)
            rows.append(row)
            stream.write(json.dumps(row) + "\n")
            stream.flush()

        if args.mode == "controls":
            for i, case in enumerate(CASES):
                trial(case, 16, "manual", 3*i, mode="cover")
                trial(case, 16, "manual", 3*i+1, mutate=1)
                trial(case, 16, "manual", 3*i+2, mode="induction")
        elif args.mode == "confirm":
            # Four 32-bit families with variable-variable arithmetic. The MCM
            # constant-multiply circuit remains visible in the full screen.
            for rep in range(3):
                for j, case in enumerate(("fir", "poly", "satmac", "alias")):
                    for k in range(len(ARMS)):
                        arm = ARMS[(k+rep+j) % len(ARMS)]
                        trial(case, 32, arm, len(rows))
        else:
            for i, case in enumerate(CASES):
                for j, width in enumerate(WIDTHS):
                    for k in range(len(ARMS)):
                        arm = ARMS[(k+i+j) % len(ARMS)]
                        trial(case, width, arm, len(rows))
    fields = ["case", "width", "arm", "mode", "mutate", "status", "total_seconds",
              "yosys_seconds", "smtbmc_seconds", "smt_bytes", "directory"]
    with (output / "trials.csv").open("w", newline="") as stream:
        csv_out = csv.DictWriter(stream, fields, extrasaction="ignore")
        csv_out.writeheader()
        for row in rows:
            csv_out.writerow({**row, "yosys_seconds": row["yosys"]["seconds"],
                              "smtbmc_seconds": (row["smtbmc"] or {}).get("seconds")})
    if args.mode == "screen":
        result = gate(rows)
    elif args.mode == "controls":
        result = {"controls_pass": all(
            row["status"] == ("FAIL" if row["mutate"] else "PASS") for row in rows
        )}
    else:
        result = {}
        for case in ("fir", "poly", "satmac", "alias"):
            result[case] = {}
            for arm in ARMS:
                trials = [r for r in rows if r["case"] == case and r["arm"] == arm]
                capped = sorted(CAP if r["status"] == "TIMEOUT" else r["total_seconds"]
                                for r in trials)
                result[case][arm] = {"statuses": [r["status"] for r in trials],
                                     "capped_median_seconds": statistics.median(capped),
                                     "capped_iqr_seconds": (capped[-1]-capped[0])/2}
    (output / "summary.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result), flush=True)
    if any(row["status"] in ("ERROR", "UNKNOWN") for row in rows):
        return 1
    if args.mode == "controls" and not result["controls_pass"]:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
