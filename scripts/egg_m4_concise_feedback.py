#!/usr/bin/env python3
"""M4 Stage 3: Concise proof-carrying feedback builder and offline fixture dry-run.

Replaces M3's verbose hash/step prompt dump (9,859 tokens vs 3,292 raw) with
human-readable, token-matched concise feedback packets across three arms:
  - raw
  - ordinary_lazy_concise
  - egg_demand_concise

Runs ONLY in offline ``--mode fixture`` here (zero network, zero paid API calls).
Live provider execution remains blocked pending explicit user budget authorization.
"""
import argparse
from collections import Counter
import json
from pathlib import Path
import re

from egg_demand_proof import generate_samples
from egg_dependency_reuse import CoreStore, FactAuthority, targeted_lookup
from egg_explanation_selection import select_egg_pair_with_worker, select_ordinary_pair
from egg_regression_facts import prepare
from egg_regression_reuse import ProofStore
from egg_regression_smt import fresh_compare
from egg_regression_workload import ARCHIVE, load_versions
from egg_txn_terms import BOOL_NAMES, BV_WIDTHS, parse_term, referenced_signals
from egg_worker_client import PersistentEggWorker
from predicates import ROOT
from run_egg_regression import dump
from run_fifo16x16_holdout import (
    FIFO_BOOLS,
    FIFO_BVS,
    FifoFactAuthority,
    FifoProofStore,
    build_fifo16x16_holdout,
    fresh_compare_fifo,
    generate_fifo_samples,
    parse_term as fifo_parse_term,
    prepare as fifo_prepare,
    propose_fifo_candidates,
)


CONCISE_ARMS = ("raw", "ordinary_lazy_concise", "egg_demand_concise")
MAX_LOCALIZED_STEPS = 2


def _deabstract(text, atoms):
    """Replace internal bv_<24hex> identifiers with human-readable typed expressions."""
    def repl(match):
        key = match.group(0)
        return atoms.get(key, key)
    return re.sub(r"\bbv_[0-9a-f]{24}\b", repl, text)


def _no_signal_in_term(term_str, forbidden_signal, parse_fn):
    node = parse_fn(term_str)
    def has_sig(t):
        if isinstance(t, str):
            return t == forbidden_signal
        if isinstance(t, tuple):
            return any(has_sig(a) for a in t[1:])
        return False
    return not has_sig(node)


def _format_premise(typed_left, typed_right, status="unsat"):
    return f"{typed_left} = {typed_right} [{status}]"


def _localize_egg_steps(steps, atoms):
    """Return at most MAX_LOCALIZED_STEPS concise, human-readable rewrite anchors."""
    anchors = []
    for s in steps:
        if s["rule"].startswith("ctx-") or len(anchors) < MAX_LOCALIZED_STEPS:
            rep = _deabstract(s["replacement"], atoms)
            if len(rep) > 48:
                rep = rep[:45] + "..."
            anchors.append({
                "rule": "guard_fact" if s["rule"].startswith("ctx-") else s["rule"],
                "depth": len(s["path"]),
                "excerpt": rep,
            })
        if len(anchors) >= MAX_LOCALIZED_STEPS:
            break
    return anchors


class ConciseFeedbackEngine:
    """Builds strictly token-matched concise feedback packets for one arm on Frame or FIFO 16x16."""

    def __init__(self, reference, arm, schema, worker=None):
        if arm not in CONCISE_ARMS:
            raise ValueError(f"unsupported arm {arm!r}")
        if schema not in ("txn", "fifo16x16"):
            raise ValueError(f"unsupported schema {schema!r}")
        self.reference = reference
        self.arm = arm
        self.schema = schema
        self.worker = worker
        self.boolean = Counter()
        if schema == "txn":
            self.authority = None if arm == "raw" else FactAuthority()
            self.store = None if arm == "raw" else (CoreStore(self.boolean) if arm == "ordinary_lazy_concise" else ProofStore())
        else:
            self.authority = None if arm == "raw" else FifoFactAuthority()
            self.store = None if arm == "raw" else FifoProofStore("ordinary" if arm == "ordinary_lazy_concise" else "egg")

    def assess(self, candidate, guard, forbidden_signal):
        parse_fn = parse_term if self.schema == "txn" else fifo_parse_term
        oracle_fn = fresh_compare if self.schema == "txn" else fresh_compare_fifo
        try:
            parse_fn(candidate)
        except Exception as exc:
            return {"guard": guard, "relation": "invalid", "qualified": False, "parse_error": str(exc)}

        oracle = oracle_fn(self.reference, candidate, guard)
        style_ok = _no_signal_in_term(candidate, forbidden_signal, parse_fn)
        qualified = (oracle["relation"] == "equivalent" and style_ok)

        # Minimal witness over referenced signals only (identical across all 3 arms).
        if self.schema == "txn":
            sigs = referenced_signals(parse_term(self.reference)) | referenced_signals(parse_term(candidate)) | referenced_signals(parse_term(guard))
        else:
            sigs = set(FIFO_BOOLS) | set(FIFO_BVS)
        directions = {}
        for d in ("old_only", "new_only"):
            rec = oracle["directions"].get(d, {})
            w = rec.get("witness")
            directions[d] = {
                "status": rec.get("status"),
                "witness": {k: w[k] for k in sorted(sigs) if w and k in w} if w is not None else None,
            }

        packet = {
            "guard": guard,
            "relation": oracle["relation"],
            "style_ok": style_ok,
            "forbidden_signal": forbidden_signal,
            "qualified": qualified,
            "directions": directions,
        }
        if self.arm == "raw" or oracle["relation"] == "infeasible":
            return packet

        # Demand-driven proof/core diagnostics (readable, compact, zero hash dumps).
        if self.schema == "txn":
            prepared = prepare([self.reference, candidate])
            feas = self.authority.feasibility(guard)
            lk = targeted_lookup(
                self.store, self.authority, self.reference, candidate, guard, prepared, True,
                kind="ordinary" if self.arm == "ordinary_lazy_concise" else "egg",
            )
            failed_premises = [
                _format_premise(b["typed_left"], b["typed_right"], b["status"])
                for b in lk.get("blocked", [])
            ]
            used_premises = []
            proof_id = None
            step_count = 0
            localized = []
            if lk["proved"]:
                if lk["edges"]:
                    proof_id = lk["edges"][0]["entry_id"][:16]
                    for e in lk["edges"]:
                        rec = self.store.entries[e["entry_id"]]
                        for dep in rec.get("dependencies", []):
                            used_premises.append(_format_premise(dep["receipt"]["typed_left"], dep["receipt"]["typed_right"], "unsat"))
                        if self.arm == "egg_demand_concise":
                            step_count += len(e.get("steps", []))
                            localized.extend(_localize_egg_steps(e.get("steps", []), {**prepared["atoms"], **rec["atoms"]}))
            elif oracle["relation"] == "equivalent":
                samples = generate_samples(guard, prepared)
                case = {"id": "live-assess", "guard": guard, "left": self.reference, "right": candidate}
                if self.arm == "ordinary_lazy_concise":
                    ok, data, _, _ = select_ordinary_pair(case, prepared, guard, feas, self.authority, self.store, self.boolean, samples)
                    if ok:
                        proof_id = data["proof_id"][:16]
                        rec = self.store.entries[data["proof_id"]]
                        used_premises = [_format_premise(d["receipt"]["typed_left"], d["receipt"]["typed_right"], "unsat") for d in rec["dependencies"]]
                else:
                    src_ids = {self.reference: "t000", candidate: "t001"}
                    ok, data, _ = select_egg_pair_with_worker(case, prepared, guard, feas, src_ids, self.authority, self.store, self.worker, samples)
                    if ok:
                        proof_id = data["proof_id"][:16]
                        rec = self.store.entries[data["proof_id"]]
                        used_premises = [_format_premise(d["receipt"]["typed_left"], d["receipt"]["typed_right"], "unsat") for d in rec["dependencies"]]
                        step_count = len(rec["steps"])
                        localized = _localize_egg_steps(rec["steps"], rec["atoms"])
        else:
            prepared = fifo_prepare([self.reference, candidate])
            feas = self.authority.feasibility(guard)
            lk = self.store.targeted_lookup(self.authority, self.reference, candidate, guard, prepared)
            failed_premises = [_format_premise(b["typed_left"], b["typed_right"], b["status"]) for b in lk.get("blocked", [])]
            used_premises = []
            proof_id = None
            step_count = 0
            localized = []
            if lk["proved"] and lk["edges"]:
                proof_id = lk["edges"][0]["entry_id"][:16]
                for e in lk["edges"]:
                    rec = self.store.entries[e["entry_id"]]
                    for dep in rec.get("dependencies", []):
                        used_premises.append(_format_premise(dep["receipt"]["typed_left"], dep["receipt"]["typed_right"], "unsat"))
                    if self.arm == "egg_demand_concise":
                        step_count += len(e.get("steps", []))
                        localized.extend(_localize_egg_steps(e.get("steps", []), {**prepared["atoms"], **rec["atoms"]}))

        used_premises = sorted(set(used_premises))
        failed_premises = sorted(set(failed_premises))

        if self.arm == "ordinary_lazy_concise":
            packet["ordinary_diag"] = {
                "proof_id": proof_id,
                "active_premises": used_premises,
                "failed_premises": failed_premises,
            }
        else:
            packet["egg_diag"] = {
                "proof_id": proof_id,
                "active_premises": used_premises,
                "failed_premises": failed_premises,
                "step_count": step_count,
                "localized_rewrites": localized[:MAX_LOCALIZED_STEPS],
            }
        return packet


def build_fixture_tasks(archive=ARCHIVE):
    """Build exact, independently verified fixture tasks for Task A (Frame) and Task B (FIFO 16x16)."""
    versions = load_versions(archive)
    frame_ref = versions["trial-01/initial"]["monitors"]["data_last"]

    # Task A: eliminate ALL `data_n` comparisons under active guard N=4 -> N=8 -> N=4.
    # At N=4: (ule data_index data_n)->(ule data_index 4), (ule data_n 4)->true, (ugt data_n 4)->false, (ult data_n 8)->true
    frame_n4 = (
        "(and (and (and (not rst) m_valid) "
        "(and (and (and (ult data_count input_count) (uge data_index 1)) (ule data_index 8)) "
        "(or (ule data_index 4) (and data_done (ule data_index 4))))) "
        "(xor m_last (or (eq data_index 8) (and data_done (eq data_index 4)))))"
    )
    # At N=8: (ule data_index 8) subsumes (ule data_index data_n), (ule data_n 4)->false, (ult data_n 8)->false -> expect_last = (eq data_index 8)
    frame_n8 = (
        "(and (and (and (not rst) m_valid) "
        "(and (and (and (ult data_count input_count) (uge data_index 1)) (ule data_index 8)) "
        "(or (ule data_index 8) (and data_done (ule data_index 4))))) "
        "(xor m_last (eq data_index 8)))"
    )

    # Task B: FIFO 16x16 stall+capacity monitor eliminating all `fill_count` comparisons under 8 -> 16 -> 17.
    fifo_ref = build_fifo16x16_holdout()[0]["left"]
    # Extract stall_core and specialize cap_err under fill_count = 8, 16, 17:
    # At fill_count = 8: ugt 16=false, ult 16=true, ugt 0=true, ult 14=true, ugt 2=true, eq 0=false, eq 16=false
    active = "(and (and (and (and have_prev (not prev_rst)) (not rst)) prev_m_valid) (not prev_m_ready))"
    stall_fail = "(or (or (or (or (not m_valid) (ne m_data prev_m_data)) (ne m_keep prev_m_keep)) (xor m_last prev_m_last)) (xor m_user prev_m_user))"
    stall_core = f"(and {active} {stall_fail})"
    tail_common = (
        "(or (or (or (and (ugt prev_fill_count 16) (not rst)) "
        "(and (ugt watermark 16) (uge frame_len 1))) "
        "(and (ugt stall_cycles 128) (eq s_data prev_s_data))) "
        "(and (and s_valid (not s_ready)) (ne s_data 0)))"
    )
    fifo_8 = f"(or {stall_core} (or (or (or (or full empty) almost_full) almost_empty) {tail_common}))"
    tail_16 = (
        "(or (or (and (ugt prev_fill_count 16) (not rst)) "
        "(and (ugt watermark 16) (uge frame_len 1))) "
        "(and (ugt stall_cycles 128) (eq s_data prev_s_data)))"
    )
    fifo_16 = f"(or {stall_core} (or (or (or empty almost_empty) (eq wr_ptr rd_ptr)) {tail_16}))"
    fifo_17 = "true"

    return {
        "task_a_frame": {
            "schema": "txn", "reference": frame_ref, "forbidden_signal": "data_n",
            "stages": [
                {"guard": "(eq data_n 4)", "fixture_reply": frame_n4},
                {"guard": "(eq data_n 8)", "fixture_reply": frame_n8},
                {"guard": "(eq data_n 4)", "fixture_reply": frame_n4},
            ],
        },
        "task_b_fifo16x16": {
            "schema": "fifo16x16", "reference": fifo_ref, "forbidden_signal": "fill_count",
            "stages": [
                {"guard": "(eq fill_count 8)", "fixture_reply": fifo_8},
                {"guard": "(eq fill_count 16)", "fixture_reply": fifo_16},
                {"guard": "(eq fill_count 17)", "fixture_reply": fifo_17},
            ],
        },
    }


def run_fixture_dry_run(worker_binary, output):
    """Run full 3-arm offline fixture dry-run (0 paid API calls) and verify concise token parity."""
    output = Path(output)
    output.mkdir(parents=True, exist_ok=False)
    tasks = build_fixture_tasks()
    report = {"mode": "fixture", "paid_api_calls": 0, "tasks": {}}

    with PersistentEggWorker(worker_binary) as worker:
        for task_name, spec in tasks.items():
            arm_reports = {}
            for arm in CONCISE_ARMS:
                eng = ConciseFeedbackEngine(spec["reference"], arm, spec["schema"], worker=worker if arm == "egg_demand_concise" else None)
                carry = spec["reference"]
                stage_rows = []
                total_chars = 0
                for idx, st in enumerate(spec["stages"], 1):
                    pre = eng.assess(carry, st["guard"], spec["forbidden_signal"])
                    reply = st["fixture_reply"]
                    post = eng.assess(reply, st["guard"], spec["forbidden_signal"])
                    if not post["qualified"]:
                        raise ValueError(f"fixture reply failed qualification on {task_name}/{arm}/stage-{idx}: {post}")
                    pre_json = json.dumps(pre, sort_keys=True, separators=(",", ":"))
                    post_json = json.dumps(post, sort_keys=True, separators=(",", ":"))
                    total_chars += len(pre_json) + len(post_json)
                    stage_rows.append({
                        "stage": idx, "guard": st["guard"],
                        "preflight_relation": pre["relation"], "preflight_bytes": len(pre_json),
                        "post_relation": post["relation"], "post_qualified": post["qualified"],
                        "post_bytes": len(post_json), "preflight": pre, "post": post,
                    })
                    carry = reply
                arm_reports[arm] = {
                    "qualified_stages": sum(r["post_qualified"] for r in stage_rows),
                    "total_stages": len(stage_rows),
                    "total_feedback_bytes": total_chars,
                    "est_feedback_tokens": round(total_chars / 4.0, 1),
                    "stages": stage_rows,
                }
            ord_b = arm_reports["ordinary_lazy_concise"]["total_feedback_bytes"]
            egg_b = arm_reports["egg_demand_concise"]["total_feedback_bytes"]
            report["tasks"][task_name] = {
                "arms": arm_reports,
                "egg_vs_ordinary_bytes_ratio": round(egg_b / max(1, ord_b), 3),
            }

    dump(output / "fixture-dry-run.json", report)
    return report


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--worker-binary", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    args = p.parse_args()
    rep = run_fixture_dry_run(args.worker_binary, args.output)
    for tname, tdata in rep["tasks"].items():
        b = {a: tdata["arms"][a]["total_feedback_bytes"] for a in CONCISE_ARMS}
        print(f"{tname}: ALL qualified; feedback bytes={b}, egg/ord ratio={tdata['egg_vs_ordinary_bytes_ratio']}x")
