#!/usr/bin/env python3
"""Independent offline auditor for M4 Stage 3 concise proof-carrying live LLM run.

Re-verifies every archived candidate against fresh Z3 QF_BV directional oracle
and deterministic forbidden-signal style check, reconciles every response ID,
token sum, and budget-ledger entry, and verifies zero key leakage in saved JSON.
Zero API calls, zero native re-search.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import time

from egg_m4_concise_feedback import CONCISE_ARMS, _no_signal_in_term, build_fixture_tasks
from egg_regression_smt import fresh_compare
from egg_txn_terms import parse_term
from run_fifo16x16_holdout import fresh_compare_fifo, parse_term as fifo_parse_term


def _digest(path):
    return sha256(Path(path).read_bytes()).hexdigest()


def _require(ok, msg):
    if not ok:
        raise ValueError(msg)


def audit_live(run_dir, output=None):
    t0 = time.perf_counter()
    run_dir = Path(run_dir)
    config = json.loads((run_dir / "config.json").read_text(encoding="utf8"))
    summary = json.loads((run_dir / "summary.json").read_text(encoding="utf8"))
    ledger_lines = [
        json.loads(line)
        for line in (run_dir / "budget-ledger.jsonl").read_text(encoding="utf8").splitlines()
        if line.strip()
    ]
    tasks = build_fixture_tasks()

    # 1. Verify zero API key material leaked anywhere in saved files.
    for path in run_dir.rglob("*"):
        if path.is_file():
            text = path.read_text(encoding="utf8", errors="ignore")
            _require("sk-" not in text and "OPENAI_API_KEY" not in text, f"possible secret reference in {path}")

    # 2. Re-verify every response, independent Z3 oracle verdict, style check, and token sum.
    seen_response_ids = set()
    rechecked_oracle_calls = 0
    rechecked_tokens = {"input_tokens": 0, "output_tokens": 0, "total_tokens": 0}
    arm_totals = {
        a: {"qualified_stages": 0, "total_stages": 0, "attempts": 0, "errors": 0,
            "input_tokens": 0, "output_tokens": 0, "total_tokens": 0, "prompt_bytes": 0}
        for a in CONCISE_ARMS
    }

    for task_name, spec in tasks.items():
        oracle_fn = fresh_compare if spec["schema"] == "txn" else fresh_compare_fifo
        parse_fn = parse_term if spec["schema"] == "txn" else fifo_parse_term
        for arm in CONCISE_ARMS:
            arm_sum = summary["tasks"][task_name][arm]
            arm_totals[arm]["total_stages"] += len(spec["stages"])
            arm_totals[arm]["prompt_bytes"] += arm_sum["prompt_bytes"]
            for st_row in arm_sum["stages"]:
                s_idx = st_row["stage"]
                guard = spec["stages"][s_idx - 1]["guard"]
                _require(st_row["guard"] == guard, f"guard mismatch {task_name}/{arm}/s{s_idx}")
                sdir = run_dir / task_name / arm / f"stage-{s_idx:02d}"
                stage_qual = False
                for att_row in st_row["attempts"]:
                    att = att_row["attempt"]
                    arm_totals[arm]["attempts"] += 1
                    if att_row["status"] == "provider_error":
                        _require((sdir / f"attempt-{att:02d}-error.json").exists(), "missing error receipt")
                        arm_totals[arm]["errors"] += 1
                        continue
                    resp = json.loads((sdir / f"attempt-{att:02d}-response.json").read_text(encoding="utf8"))
                    assess = json.loads((sdir / f"attempt-{att:02d}-assessment.json").read_text(encoding="utf8"))
                    if config["mode"] == "live":
                        rid = resp["id"]
                        _require(isinstance(rid, str) and rid and rid not in seen_response_ids, f"duplicate/missing response_id {rid}")
                        seen_response_ids.add(rid)
                        u = resp["usage"]
                        _require(u["total_tokens"] == u["input_tokens"] + u["output_tokens"], "token sum mismatch")
                        for k in rechecked_tokens:
                            rechecked_tokens[k] += u[k]
                            arm_totals[arm][k] += u[k]
                    cand = resp["output"]["monitor"]
                    try:
                        parse_fn(cand)
                        valid_syntax = True
                    except Exception:
                        valid_syntax = False
                    if valid_syntax:
                        fresh = oracle_fn(spec["reference"], cand, guard)
                        rechecked_oracle_calls += 1
                        style_ok = _no_signal_in_term(cand, spec["forbidden_signal"], parse_fn)
                        qual = (fresh["relation"] == "equivalent" and style_ok)
                        _require(assess["relation"] == fresh["relation"], f"oracle mismatch {task_name}/{arm}/s{s_idx}/a{att}")
                        _require(assess["style_ok"] == style_ok and assess["qualified"] == qual, f"qual mismatch {task_name}/{arm}/s{s_idx}/a{att}")
                        if qual:
                            stage_qual = True
                    else:
                        _require(assess["relation"] == "invalid" and not assess["qualified"], "invalid syntax misgraded")
                _require(st_row["qualified"] == stage_qual, f"stage qualified flag mismatch {task_name}/{arm}/s{s_idx}")
                if stage_qual:
                    arm_totals[arm]["qualified_stages"] += 1

    # 3. Reconcile ledger & summary totals.
    if config["mode"] == "live":
        _require(summary["total_usage"] == rechecked_tokens, "summary total_usage differs from raw response receipts")
        reserves = [e for e in ledger_lines if e["event"] == "RESERVE"]
        settles = [e for e in ledger_lines if e["event"] == "SETTLE"]
        retains = [e for e in ledger_lines if e["event"] == "RETAIN_ON_ERROR"]
        _require(len(reserves) == summary["paid_api_calls"], "ledger reserve count != paid_api_calls")
        _require(len(settles) + len(retains) == len(reserves), "unreconciled ledger reserve")
        _require(summary["budget"]["total_committed_upper_usd"] <= summary["budget"]["ceiling_usd"] + 1e-9, "budget ceiling exceeded")

    report = {
        "complete": True,
        "mode": config["mode"],
        "unique_response_ids": len(seen_response_ids),
        "rechecked_oracle_calls": rechecked_oracle_calls,
        "rechecked_total_usage": rechecked_tokens if config["mode"] == "live" else None,
        "arm_totals": arm_totals,
        "budget_reconciled": True,
        "secret_leaks": 0,
        "audit_seconds": round(time.perf_counter() - t0, 4),
        "evidence_sha256": {
            "config.json": _digest(run_dir / "config.json"),
            "summary.json": _digest(run_dir / "summary.json"),
            "budget-ledger.jsonl": _digest(run_dir / "budget-ledger.jsonl"),
        },
    }
    if output is not None:
        out = Path(output)
        with out.open("x", encoding="utf8") as f:
            json.dump(report, f, indent=2, sort_keys=True)
            f.write("\n")
    return report


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--run-dir", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    args = p.parse_args()
    rep = audit_live(args.run_dir, args.output)
    print(
        f"Independently audited {rep['unique_response_ids']} live responses, "
        f"{rep['rechecked_oracle_calls']} Z3 oracle checks in {rep['audit_seconds']}s; "
        f"0 secret leaks, budget reconciled."
    )
