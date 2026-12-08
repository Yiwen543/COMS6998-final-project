#!/usr/bin/env python3
"""Aggregate audited pilot, frozen 224-request matrix, and 16x16 FIFO holdout receipts."""
import argparse
import json
from pathlib import Path

from egg_dependency_workload import digest
from run_egg_demand_proof import ALL_ARMS


def _load(path):
    return json.loads(Path(path).read_text(encoding="utf8"))


def _extract_workload(summary, audit, wl):
    rows = {}
    for arm in ALL_ARMS:
        r = summary["workloads"][wl][arm]
        cw = summary["cold_warm_typed_split"][wl][arm]
        tm = summary["interleaved_wall_seconds"][wl][arm]
        rows[arm] = {
            "task_contract": r["task_contract"],
            "requests": r["requests"],
            "correct": r["correct"],
            "false_equivalent": r["false_equivalent"],
            "infeasible_as_equivalent": r["infeasible_as_equivalent"],
            "nonidentity_equivalent": r["nonidentity_equivalent"],
            "proof_backed_equivalent": r["nonidentity_equivalent_proof_backed"],
            "solver_only_equivalent": r["nonidentity_equivalent_solver_only"],
            "cold_group1_typed_checks": cw["cold_group1_typed_checks"],
            "subsequent_groups_typed_checks": cw["subsequent_groups_typed_checks"],
            "fact_typed_checks": r["fact_typed_checks"],
            "solver_typed_checks": r["typed_solver_counts"].get("solver_checks", 0),
            "all_typed_checks": r["all_typed_checks"],
            "native_graphs": r.get("native_graph_counts", {}).get("graphs", 0),
            "median_wall_ms": round(tm["median"] * 1000.0, 3),
            "iqr_wall_ms": round(tm["iqr"] * 1000.0, 3),
            "min_wall_ms": round(tm["min"] * 1000.0, 3),
            "max_wall_ms": round(tm["max"] * 1000.0, 3),
        }
    return {
        "arms": rows,
        "offline_oracle_seconds": round(summary["offline_oracle_seconds"], 4),
        "audit_seconds": round(audit["audit_seconds"], 4),
        "audit_complete": audit["complete"],
        "speculative_leaks": audit["speculative_leaks"],
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--pilot", type=Path, required=True)
    p.add_argument("--matrix", type=Path, required=True)
    p.add_argument("--holdout", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    args = p.parse_args()

    pilot_s, pilot_a = _load(args.pilot / "summary.json"), _load(args.pilot / "audit.json")
    matrix_s, matrix_a = _load(args.matrix / "summary.json"), _load(args.matrix / "audit.json")
    hold_s, hold_a = _load(args.holdout / "summary.json"), _load(args.holdout / "audit.json")

    out = {
        "complete": all(a["complete"] for a in (pilot_a, matrix_a, hold_a)),
        "new_api_calls": 0,
        "workloads": {
            "portfolio-09": _extract_workload(pilot_s, pilot_a, "portfolio-09"),
            "ladder": _extract_workload(pilot_s, pilot_a, "ladder"),
            "matrix": _extract_workload(matrix_s, matrix_a, "matrix"),
            "fifo16x16_holdout": _extract_workload(hold_s, hold_a, "fifo16x16_holdout"),
        },
        "audit_receipt_sha256": {
            "pilot": digest(args.pilot / "audit.json"),
            "matrix": digest(args.matrix / "audit.json"),
            "fifo16x16_holdout": digest(args.holdout / "audit.json"),
        },
    }
    args.output.write_text(json.dumps(out, indent=2, sort_keys=True) + "\n", encoding="utf8")
    print(f"Wrote consolidated summary to {args.output}")


if __name__ == "__main__":
    main()
