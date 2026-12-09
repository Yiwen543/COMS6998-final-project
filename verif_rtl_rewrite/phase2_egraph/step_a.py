#!/usr/bin/env python3
"""Fresh Regime 4 screen using the archived serial benchmark mechanics."""
import argparse
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ARCHIVE = HERE.parent / "phase1_5"
sys.path.insert(0, str(ARCHIVE))
import decision
import run as phase15

CASES = (("fir", 32), ("energy_elim", 32), ("scale_cmp", 32), ("fir", 24))
CALIBRATION = ("alias", "fir", "energy_elim", "scale_cmp")
FROZEN = "7d50152f181198b2660f5f96d94d5e89e34db409"


def classify(scores, case, width):
    by = {item["arm"]: item for item in scores}
    manual = by["manual"]["bmc8"]
    fastest = manual["fastest_pass"]
    floors = {arm: (by[arm]["bmc8"]["fastest_pass"] or phase15.CAP)
              for arm in phase15.ARMS if arm != "manual"}
    valid = all(
        status in ("PASS", "TIMEOUT")
        for item in scores
        for status in item["bmc8"]["statuses"]
    )
    return {
        "case": case, "width": width, "bmc8_baseline_floors": floors,
        "manual_fastest": fastest,
        "manual_serial": manual["serial_first_pass"],
        "manual_all_configs": manual["all_configs_seconds"],
        "manual_induction": by["manual"]["induction"]["fastest_pass"],
        "timing_eligible": valid and fastest is not None and fastest < 1 and
        all(bound > 10 and bound / fastest >= 10 for bound in floors.values()),
        "original_scores": scores,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    out = args.output.resolve()
    out.mkdir(parents=True, exist_ok=False)
    source = ARCHIVE / "results/confirm-v2"
    archived_rows, archived_scores = decision.check_trials(source, confirm=True)
    if len(archived_rows) != 30 or any(row["case"] != "alias" for row in archived_rows):
        raise ValueError("unexpected archived alias measurement matrix")
    alias = [classify([row for row in archived_scores if row["repeat"] == n], "alias", 32)
             for n in range(1, 4)]
    extra_sources = tuple(HERE / name for name in ("datapaths.sv", "properties.sv"))
    phase15.save(out/"metadata.json", {
        "base_commit": FROZEN, "alias_archive": str(source),
        "archive_trials_sha256": phase15.sha(source/"trials.jsonl"),
        "widths": sorted({width for _, width in CASES}), "cap": phase15.CAP,
        "sources": {str(path): phase15.sha(path) for path in
                    (*phase15.SOURCES, *extra_sources, HERE/"holdout.sv", HERE/"protocol.md",
                     Path(__file__).resolve())},
    })
    rows = []
    with (out/"trials.jsonl").open("x") as journal:
        for i, (case, width) in enumerate(CASES):
            frozen_sources = phase15.SOURCES
            if case != "fir":
                phase15.SOURCES += extra_sources
                phase15.COVERS[case] = 5
            try:
                for j, arm in enumerate(phase15.ARMS[i:]+phase15.ARMS[:i]):
                    order = (i+j) % 2
                    for cfg in phase15.CFG[order:] + phase15.CFG[:order]:
                        name = f"{case}-{width}-{arm}-{cfg}"
                        row = phase15.trial(out/name, case, width, arm, cfg)
                        row["repeat"] = 0
                        rows.append(row)
                        journal.write(json.dumps(row)+"\n")
                        journal.flush()
            finally:
                phase15.SOURCES = frozen_sources
    overall = phase15.summarize(rows)
    status = [classify([row for row in overall if (row["case"], row["width"]) == (case,width)],
                       case, width) for case, width in CASES]
    phase15.save(out/"timing_gate.json", {"alias_repeats": alias, "fresh": status})


if __name__ == "__main__":
    main()
