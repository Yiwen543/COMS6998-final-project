#!/usr/bin/env python3
"""Independent post-run auditor for M4 demand-driven proof construction.

Re-solves every certified guard/dependency/demand obligation from raw typed
source strings in fresh Z3 QF_BV, replays every stored Egg derivation and
ordinary UNSAT core without invoking any native Rust search binary, checks
strict isolation of speculative candidates from trusted certificates, and
independently re-grades every request with the fresh directional oracle.
"""
import argparse
import gzip
from hashlib import sha256
import json
from pathlib import Path
import time

import z3

from egg_dependency_reuse import CoreStore, _core_check, require
from egg_dependency_workload import ARCHIVE, LIVE_ARCHIVE, digest, plan
from egg_regression_facts import SCOPE, _guard_node, context_id
from egg_regression_reuse import _check_receipt, _record
from egg_regression_smt import fresh_compare, verify_direction, verify_result
from egg_txn_context import _check, _verify_query
from egg_txn_terms import evaluate_term, parse_term, z3_env, z3_term
from run_egg_demand_proof import _is_proof_backed


def _verify_fact_event(event):
    kind = event["kind"]
    env = z3_env()
    if kind == "guard":
        guard = event["guard"]
        fresh, _ = _check(z3_term(_guard_node(guard), env))
        _verify_query(event["query"], fresh)
        return 1
    if kind in ("dependency", "demand_obligation"):
        if event["status"] == "missing":
            return 0
        guard = event["new_guard"] if kind == "dependency" else event["guard"]
        expr = z3.And(
            z3_term(_guard_node(guard), env),
            z3.Xor(
                z3_term(parse_term(event["typed_left"]), env),
                z3_term(parse_term(event["typed_right"]), env),
            ),
        )
        fresh, _ = _check(expr)
        _verify_query(event["query"], fresh)
        require(event["status"] == fresh["status"], f"{kind} status mismatch")
        if event["status"] == "unsat":
            require(
                isinstance(event["current_rule"], str) and event["current_rule"].startswith("ctx-"),
                f"unsat {kind} missing ctx- rule binding",
            )
        else:
            require(event["current_rule"] is None, f"non-unsat {kind} bound a current_rule")
        return 1
    if kind == "full_discovery":
        ev = event["evidence"]
        guard = ev["guard"]
        g_expr = z3_term(_guard_node(guard), env)
        fresh_g, _ = _check(g_expr)
        _verify_query(ev["feasibility"], fresh_g)
        checks = 1
        for name, rec in ev["receipts"].items():
            require(name.startswith("ctx-") and rec["guard"] == guard, "invalid full_discovery receipt")
            _check_receipt(guard, rec)
            checks += 1
        return checks
    raise ValueError(f"unknown fact event kind {kind!r}")


def _assert_no_speculative_leak(obj, path="root"):
    """Verify no speculative candidate rule name or status leaked into trusted store."""
    if isinstance(obj, dict):
        if obj.get("proof_status") == "speculative":
            raise ValueError(f"speculative proof_status leaked into trusted artifact at {path}")
        for k, v in obj.items():
            if k in ("rule", "name") and isinstance(v, str) and v.startswith("cand-"):
                raise ValueError(f"speculative candidate rule {v!r} leaked into trusted artifact at {path}.{k}")
            _assert_no_speculative_leak(v, f"{path}.{k}")
    elif isinstance(obj, list):
        for i, item in enumerate(obj):
            _assert_no_speculative_leak(item, f"{path}[{i}]")


def audit_run(run_dir, output=None, *, archive=ARCHIVE, live_archive=LIVE_ARCHIVE, skip_archive_check=False):
    t0 = time.perf_counter()
    run_dir = Path(run_dir)
    proto = json.loads((run_dir / "protocol.json").read_text(encoding="utf8"))
    stores = json.loads((run_dir / "stores.json").read_text(encoding="utf8"))
    summary = json.loads((run_dir / "summary.json").read_text(encoding="utf8"))
    per_req = json.loads((run_dir / "per_request.json").read_text(encoding="utf8"))

    if not skip_archive_check:
        require(proto["archive_sha256"] == digest(archive), "archive hash mismatch")
        require(proto["live_archive_sha256"] == digest(live_archive), "live archive hash mismatch")
        all_suites = plan(archive, live_archive)
        for wl, cases in proto["workloads"].items():
            require(wl in all_suites and all_suites[wl] == cases, f"workload {wl!r} differs from frozen plan")

    # 1. Verify no speculative candidate leaked into any final trusted store, and replay EVERY stored certificate.
    replayed_egg_edges = 0
    replayed_ordinary_cores = 0
    rechecked_store_deps = 0
    for wl, arm_stores in stores.items():
        for arm_name, entries in arm_stores.items():
            _assert_no_speculative_leak(entries, f"stores.{wl}.{arm_name}")
            if arm_name in ("egg_dependency_triage", "egg_demand_triage"):
                for entry_id, rec in entries.items():
                    _record(entry_id, rec, SCOPE)
                    for dep in rec["dependencies"]:
                        _check_receipt(rec["guard"], dep["receipt"])
                        rechecked_store_deps += 1
                    replayed_egg_edges += 1
            elif arm_name in ("ordinary_dependency_triage", "ordinary_lazy_triage"):
                for entry_id, rec in entries.items():
                    CoreStore.validate_record(entry_id, rec)
                    if rec["kind"] == "core":
                        rows = [dep["rule"] for dep in rec["dependencies"]]
                        require(_core_check(rec["abstracts"], rows) == "unsat", "stored ordinary core failed replay")
                        for dep in rec["dependencies"]:
                            _check_receipt(rec["guard"], dep["receipt"])
                            rechecked_store_deps += 1
                        replayed_ordinary_cores += 1

    # 2. Stream groups.jsonl.gz: re-verify fresh oracle, every arm classification, every fact event, and every fallback/triage receipt.
    fact_events_verified = 0
    oracle_checked = 0
    groups_checked = 0
    smt_receipts_verified = 0
    arm_names = proto["arms"]
    with gzip.open(run_dir / "groups.jsonl.gz", "rt", encoding="utf8") as stream:
        for line in stream:
            rec = json.loads(line)
            groups_checked += 1
            wl = rec["workload"]
            cases = rec["cases"]
            # Re-grade every case with fresh independent typed directional oracle.
            for i, c in enumerate(cases):
                fresh = fresh_compare(c["left"], c["right"], c["guard"])
                oracle_checked += 1
                require(verify_result(c["left"], c["right"], c["guard"], rec["oracles"][i]), "archived oracle mismatch")
                require(fresh["relation"] == c["expected_relation"], f"oracle/label mismatch {wl}/{c['id']}")
                for arm_name in arm_names:
                    row = rec["arms"][arm_name]["rows"][i]
                    if arm_name == "smt_xor_only":
                        exp = fresh["relation"] if fresh["relation"] in ("equivalent", "infeasible", "unknown") else "not_equivalent"
                        require(row["relation"] == exp, f"{arm_name} eq-only mismatch {wl}/{c['id']}")
                    else:
                        require(row["relation"] == fresh["relation"], f"{arm_name} classification mismatch {wl}/{c['id']}")
                    if fresh["relation"] != "equivalent":
                        require(row["relation"] != "equivalent", f"{arm_name} FALSE EQUIVALENCE {wl}/{c['id']}")
                    if fresh["relation"] == "infeasible":
                        require(row["relation"] == "infeasible", f"{arm_name} infeasible guard misclassified {wl}/{c['id']}")
                    # Verify proof_backed flag accuracy and no speculative leaks in accepted proofs.
                    if row["relation"] == "equivalent" and row["via"] in ("demand_proof", "native_proof", "ordinary_lazy_core", "ordinary_core"):
                        _assert_no_speculative_leak(row, f"group.{wl}.{rec['group']}.{arm_name}.{c['id']}")
                        require(row["proof_backed"] is True and row["solver_only_equivalent"] is False, "proof_backed flag wrong")
                        require(row.get("proof_id") in stores[wl][arm_name], "accepted proof_id absent from final store")
                    if row.get("triage") is not None:
                        require(verify_result(c["left"], c["right"], c["guard"], row["triage"]), "triage receipt invalid")
                        smt_receipts_verified += 1
                    if row.get("smt") is not None:
                        require(verify_result(c["left"], c["right"], c["guard"], row["smt"]), "fallback smt receipt invalid")
                        smt_receipts_verified += 1
                    for drec in row.get("typed_directions", {}).values():
                        require(verify_direction(drec["left"], drec["right"], drec["guard"], drec), "typed direction invalid")
                        smt_receipts_verified += 1
                    if row.get("xor") is not None and row["xor"].get("xor_query") is not None:
                        xq = row["xor"]["xor_query"]
                        env = z3_env()
                        expr = z3.And(
                            z3_term(_guard_node(c["guard"]), env),
                            z3.Xor(z3_term(parse_term(c["left"]), env), z3_term(parse_term(c["right"]), env)),
                        )
                        fresh_x, _ = _check(expr)
                        require(xq["status"] == fresh_x["status"], "smt_xor_only status mismatch")
                        if xq["status"] == "sat":
                            w = xq["witness"]
                            require(
                                evaluate_term(c["guard"], w) is True and evaluate_term(c["left"], w) != evaluate_term(c["right"], w),
                                "smt_xor_only witness failed replay",
                            )
                        smt_receipts_verified += 1

            # Verify every fact event for fact-based arms.
            for arm_name in arm_names:
                arm_data = rec["arms"][arm_name]
                if "fact_events" in arm_data:
                    for ev in arm_data["fact_events"]:
                        fact_events_verified += _verify_fact_event(ev)

    # 3. Cross-check per_request totals match summary.
    for wl, cases in proto["workloads"].items():
        for arm_name in arm_names:
            require(len(per_req[wl][arm_name]) == len(cases), f"per_request count mismatch {wl}/{arm_name}")
            s = summary["workloads"][wl][arm_name]
            require(s["false_equivalent"] == 0 and s["infeasible_as_equivalent"] == 0, "summary gate failed")
            require(s["correct"] == len(cases), "summary accuracy < 100%")

    audit_seconds = time.perf_counter() - t0
    report = {
        "complete": True,
        "native_search_invoked": False,
        "groups_checked": groups_checked,
        "oracle_requests_checked": oracle_checked,
        "replayed_egg_edges": replayed_egg_edges,
        "replayed_ordinary_cores": replayed_ordinary_cores,
        "rechecked_store_dependencies": rechecked_store_deps,
        "fact_events_rechecked": fact_events_verified,
        "smt_receipts_verified": smt_receipts_verified,
        "speculative_leaks": 0,
        "false_equivalences": 0,
        "infeasible_as_equivalent": 0,
        "audit_seconds": audit_seconds,
        "evidence_sha256": {
            fname: digest(run_dir / fname)
            for fname in ("protocol.json", "groups.jsonl.gz", "stores.json", "per_request.json", "summary.json")
        },
    }
    if output is not None:
        out_path = Path(output)
        with out_path.open("x", encoding="utf8") as f:
            json.dump(report, f, indent=2, sort_keys=True)
            f.write("\n")
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-dir", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--archive", type=Path, default=ARCHIVE)
    parser.add_argument("--live-archive", type=Path, default=LIVE_ARCHIVE)
    parser.add_argument("--skip-archive-check", action="store_true")
    args = parser.parse_args()
    rep = audit_run(
        args.run_dir,
        args.output,
        archive=args.archive,
        live_archive=args.live_archive,
        skip_archive_check=args.skip_archive_check,
    )
    print(
        f"Independently audited {rep['oracle_requests_checked']} requests, {rep['groups_checked']} groups, "
        f"{rep['replayed_egg_edges']} Egg proofs, {rep['replayed_ordinary_cores']} ordinary cores, "
        f"{rep['fact_events_rechecked']} fact queries in {rep['audit_seconds']:.3f}s; zero native re-search."
    )
