#!/usr/bin/env python3
"""Post-screen diagnostic: change solver or state encoding with RTL/spec frozen."""
import argparse
import json
from pathlib import Path
import shutil
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from run_probe import CAP, DEPTH, HERE, TOOLS, run, sha

TARGETS = (("poly", "manual"), ("satmac", "manual"), ("fir", "raw"),
           ("alias", "raw"), ("poly", "raw"), ("satmac", "raw"),
           ("poly", "global_ec"), ("satmac", "global_ec"))
ARMS = ("noincr", "stbv_noincr")


def replay(original, arm, out):
    out.mkdir()
    source = Path(original["directory"])
    if not source.exists():
        source = HERE / "results/screen-v2" / source.name
    model = source / "model.smt2"
    assert sha(model) == original["smt_sha256"]
    build = None
    if arm == "stbv_noincr":
        script = (source / "model.ys").read_text()
        assert script.count("write_smt2 model.smt2") == 1
        (out / "model.ys").write_text(script.replace("write_smt2 model.smt2",
                                                      "write_smt2 -stbv model.smt2"))
        build = run([TOOLS["yosys"], "-Q", "-T", "-s", "model.ys"], out, "yosys.log", CAP)
        assert build["returncode"] == 0, (out, build)
    else:
        shutil.copyfile(model, out / "model.smt2")
    setup = build["seconds"] if build is not None else 0
    flags = ["--logic", "QF_BV"] if arm == "stbv_noincr" else []
    solve = run([TOOLS["yosys-smtbmc"], "-s", "z3", "-t", str(DEPTH),
                 "--noprogress", "--noincr", *flags, "model.smt2"],
                out, "smtbmc.log", CAP-setup)
    log = (out / "smtbmc.log").read_text()
    status = "TIMEOUT" if solve["status"] == "TIMEOUT" else (
        "PASS" if solve["returncode"] == 0 and "Status: PASSED" in log else "ERROR")
    row = {
        "case": original["case"], "view": original["arm"], "width": original["width"],
        "encoding": arm, "status": status, "build": build, "solve": solve,
        "seconds": setup + solve["seconds"], "model_sha256": sha(out / "model.smt2"),
        "original_model_sha256": original["smt_sha256"],
        "original_status": original["status"], "original_seconds": original["total_seconds"],
    }
    (out / "receipt.json").write_text(json.dumps(row, indent=2) + "\n")
    print(row["case"], row["view"], arm, status, round(row["seconds"], 3), flush=True)
    return row


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    out = args.output.resolve()
    out.mkdir(parents=True, exist_ok=False)
    trials = HERE / "results/screen-v2/trials.jsonl"
    original = {(r["case"], r["arm"]): r for r in map(json.loads, trials.read_text().splitlines())
                if r["width"] == 32}
    receipts = []
    for i, (case, view) in enumerate(TARGETS):
        for arm in ARMS[i % 2:] + ARMS[:i % 2]:
            directory = out / f"{case}-{view}-{arm}"
            receipts.append(replay(original[case, view], arm, directory))
    (out / "summary.json").write_text(json.dumps(receipts, indent=2) + "\n")
    return int(any(row["status"] == "ERROR" for row in receipts))


if __name__ == "__main__":
    raise SystemExit(main())
