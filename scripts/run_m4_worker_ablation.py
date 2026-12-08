#!/usr/bin/env python3
"""M4 Persistent Rust Worker Engineering Ablation (fresh E-Graph per request).

Compares 1-process-per-group subprocesses vs a single per-workload persistent
Rust worker (spawn + ping + IPC + fresh E-Graph + shutdown ALL included in wall
time) across all four M4 workloads (portfolio-09, ladder, matrix 224,
fifo16x16_holdout) with 5 interleaved repeats and strict proof-store parity.
"""
import argparse
from collections import Counter
import json
from pathlib import Path
import platform
import time

import z3

from egg_demand_proof import (
    INITIAL_SAMPLES,
    MAX_DEMAND_ROUNDS,
    SAMPLE_SEED,
    parse_candidate_plan,
)
from egg_dependency_reuse import CoreStore, require
from egg_dependency_workload import ARCHIVE, LIVE_ARCHIVE, digest, plan
from egg_regression_check import check_graph
from egg_regression_facts import SCOPE
from egg_regression_reuse import _record
from egg_regression_smt import fresh_compare
from egg_worker_client import PersistentEggWorker
from predicates import ROOT
from run_egg_demand_proof import (
    DemandArm,
    InstrumentedLegacyArm,
    XorOnlyArm,
    _quartiles,
    _strip_timings,
)
from run_egg_regression import dump, graph_count, groups, payload as legacy_payload
from run_fifo16x16_holdout import (
    FifoArm,
    audit_fifo_stores,
    build_fifo16x16_holdout,
    fresh_compare_fifo,
)


WORKER_ARMS = (
    "egg_dependency_subprocess",
    "egg_dependency_worker",
    "egg_demand_subprocess",
    "egg_demand_worker",
    "ordinary_lazy_triage",
    "smt_subscope",
    "smt_xor_only",
)
WORKER_PROTOCOL = ROOT / "docs/m4_persistent_worker_protocol.md"


class WorkerLegacyArm(InstrumentedLegacyArm):
    """egg_dependency_triage backed by a fresh-E-Graph-per-request persistent worker."""

    def __init__(self, worker_binary):
        super().__init__("egg_dependency_triage", worker_binary)
        self.name = "egg_dependency_worker"
        self.worker = PersistentEggWorker(worker_binary)
        # Patch ONLY this instance's _native method to route through self.worker.
        self.inner._native = self._worker_native

    def _worker_native(self, prepared, evidence, source_ids, pending, replay):
        pairs = {}
        for c in pending:
            pair = (source_ids[c["left"]], source_ids[c["right"]])
            require(pair[0] != pair[1], "identity must not require native graph")
            pairs.setdefault(frozenset(pair), pair)
        request = legacy_payload(prepared, evidence, source_ids, list(pairs.values()))
        t0 = time.perf_counter()
        graph, _ = self.worker.request("prove", request)
        self.inner.timing["worker_prove_total"] += time.perf_counter() - t0
        t1 = time.perf_counter()
        proofs = check_graph(request, graph)
        self.inner.timing["worker_replay"] += time.perf_counter() - t1
        graph_count(self.inner.graphs, graph, proofs)
        return {"payload": request, "graph": graph}, pairs, proofs

    def finalize(self):
        dt = self.worker.close()
        self.inner.wall += dt

    def summary(self):
        s = super().summary()
        s["worker_timing_ms"] = {k: round(v * 1000.0, 3) for k, v in self.worker.timing.items()}
        s["worker_calls"] = self.worker.calls
        return s


class WorkerDemandArm(DemandArm):
    """egg_demand_triage backed by a fresh-E-Graph-per-request persistent worker."""

    def __init__(self, worker_binary):
        super().__init__("egg_demand_triage", worker_binary)
        self.name = "egg_demand_worker"
        self.worker = PersistentEggWorker(worker_binary)

    def _run_egg_demand(self, prepared, guard, feasibility, source_ids, pending, triaged, samples):
        # Monkey-patch invoke_planner locally via a clean override? Even cleaner: delegate via module helper.
        import run_egg_demand_proof as redp
        orig_invoke = redp.invoke_planner

        def worker_invoke(request, _binary, time_counter, arm):
            t0 = time.perf_counter()
            graph, _ = self.worker.request("plan", request)
            time_counter[arm + "_native"] += time.perf_counter() - t0
            t1 = time.perf_counter()
            parsed = parse_candidate_plan(request, graph)
            time_counter[arm + "_plan_parse"] += time.perf_counter() - t1
            return graph, parsed

        redp.invoke_planner = worker_invoke
        try:
            return super()._run_egg_demand(prepared, guard, feasibility, source_ids, pending, triaged, samples)
        finally:
            redp.invoke_planner = orig_invoke

    def finalize(self):
        dt = self.worker.close()
        self.wall += dt

    def summary(self):
        s = super().summary()
        s["worker_timing_ms"] = {k: round(v * 1000.0, 3) for k, v in self.worker.timing.items()}
        s["worker_calls"] = self.worker.calls
        return s


class FifoWorkerArm(FifoArm):
    """FifoArm variant routing prove/plan calls through a persistent Rust worker."""

    def __init__(self, base_name, worker_binary):
        super().__init__(base_name, worker_binary, worker_binary)
        self.worker = PersistentEggWorker(worker_binary)

    def _run_assisted(self, batch):
        import run_fifo16x16_holdout as rfh
        orig_invoke = rfh.invoke
        orig_planner = rfh.invoke_planner

        def w_invoke(request, _bin, time_counter, arm):
            t0 = time.perf_counter()
            graph, _ = self.worker.request("prove", request)
            time_counter[arm + "_native"] += time.perf_counter() - t0
            t1 = time.perf_counter()
            proofs = check_graph(request, graph)
            time_counter[arm + "_replay"] += time.perf_counter() - t1
            return graph, proofs

        def w_planner(request, _bin, time_counter, arm):
            t0 = time.perf_counter()
            graph, _ = self.worker.request("plan", request)
            time_counter[arm + "_native"] += time.perf_counter() - t0
            t1 = time.perf_counter()
            parsed = parse_candidate_plan(request, graph)
            time_counter[arm + "_plan_parse"] += time.perf_counter() - t1
            return graph, parsed

        rfh.invoke = w_invoke
        rfh.invoke_planner = w_planner
        try:
            return super()._run_assisted(batch)
        finally:
            rfh.invoke = orig_invoke
            rfh.invoke_planner = orig_planner

    def finalize(self):
        dt = self.worker.close()
        self.wall += dt

    def summary(self):
        s = super().summary()
        s["worker_timing_ms"] = {k: round(v * 1000.0, 3) for k, v in self.worker.timing.items()}
        s["worker_calls"] = self.worker.calls
        return s


def _make_txn_arm(name, legacy_bin, planner_bin, worker_bin):
    if name == "egg_dependency_subprocess":
        return InstrumentedLegacyArm("egg_dependency_triage", legacy_bin)
    if name == "egg_dependency_worker":
        return WorkerLegacyArm(worker_bin)
    if name == "egg_demand_subprocess":
        return DemandArm("egg_demand_triage", planner_bin)
    if name == "egg_demand_worker":
        return WorkerDemandArm(worker_bin)
    if name == "ordinary_lazy_triage":
        return DemandArm("ordinary_lazy_triage", planner_bin)
    if name == "smt_subscope":
        return InstrumentedLegacyArm("smt_subscope", legacy_bin)
    if name == "smt_xor_only":
        return XorOnlyArm()
    raise ValueError(f"unknown arm {name}")


def _make_fifo_arm(name, legacy_bin, planner_bin, worker_bin):
    if name == "egg_dependency_subprocess":
        return FifoArm("egg_dependency_triage", legacy_bin, planner_bin)
    if name == "egg_dependency_worker":
        return FifoWorkerArm("egg_dependency_triage", worker_bin)
    if name == "egg_demand_subprocess":
        return FifoArm("egg_demand_triage", legacy_bin, planner_bin)
    if name == "egg_demand_worker":
        return FifoWorkerArm("egg_demand_triage", worker_bin)
    if name == "ordinary_lazy_triage":
        return FifoArm("ordinary_lazy_triage", legacy_bin, planner_bin)
    if name == "smt_subscope":
        return FifoArm("smt_subscope", legacy_bin, planner_bin)
    if name == "smt_xor_only":
        return FifoArm("smt_xor_only", legacy_bin, planner_bin)
    raise ValueError(f"unknown fifo arm {name}")


def _non_timing_core(summary):
    """Extract invariant semantic & proof counters for subprocess-vs-worker parity."""
    keys = (
        "requests", "correct", "false_equivalent", "infeasible_as_equivalent",
        "nonidentity_equivalent", "nonidentity_equivalent_proof_backed",
        "nonidentity_equivalent_solver_only", "all_typed_checks", "fact_typed_checks",
        "store_entries", "via",
    )
    return {k: summary[k] for k in keys if k in summary}


def run_ablation(legacy_bin, planner_bin, worker_bin, output, *, repeats=5):
    legacy_bin = Path(legacy_bin).resolve(strict=True)
    planner_bin = Path(planner_bin).resolve(strict=True)
    worker_bin = Path(worker_bin).resolve(strict=True)
    output = Path(output)
    output.mkdir(parents=True, exist_ok=False)

    txn_suites = plan(ARCHIVE, LIVE_ARCHIVE)
    workloads = {
        "portfolio-09": ("txn", txn_suites["portfolio-09"]),
        "ladder": ("txn", txn_suites["ladder"]),
        "matrix": ("txn", txn_suites["matrix"]),
        "fifo16x16_holdout": ("fifo", build_fifo16x16_holdout()),
    }

    proto = {
        "schema": 1,
        "protocol_path": str(WORKER_PROTOCOL.relative_to(ROOT)),
        "protocol_sha256": digest(WORKER_PROTOCOL),
        "archive_sha256": digest(ARCHIVE),
        "live_archive_sha256": digest(LIVE_ARCHIVE),
        "legacy_binary_sha256": digest(legacy_bin),
        "planner_binary_sha256": digest(planner_bin),
        "worker_binary_sha256": digest(worker_bin),
        "arms": list(WORKER_ARMS),
        "repeats": repeats,
        "environment": {"python": platform.python_version(), "z3": z3.get_version_string(), "machine": platform.machine()},
    }
    dump(output / "protocol.json", proto)

    # Compute independent oracle verdicts once (outside all operational timers).
    t_o = time.perf_counter()
    oracles = {}
    for wl, (kind, cases) in workloads.items():
        oracles[wl] = {}
        for c in cases:
            v = fresh_compare(c["left"], c["right"], c["guard"]) if kind == "txn" else fresh_compare_fifo(c["left"], c["right"], c["guard"])
            require(v["relation"] == c["expected_relation"], f"oracle mismatch {wl}/{c['id']}")
            oracles[wl][c["id"]] = v
    oracle_seconds = time.perf_counter() - t_o

    arm_list = list(WORKER_ARMS)
    wall_samples = {wl: {a: [] for a in arm_list} for wl in workloads}
    worker_micro_samples = {wl: {a: [] for a in ("egg_dependency_worker", "egg_demand_worker")} for wl in workloads}
    canonical_summaries = {}
    canonical_stores = {}

    for rep in range(repeats):
        rotated = arm_list[rep % len(arm_list):] + arm_list[:rep % len(arm_list)]
        for wl, (kind, cases) in workloads.items():
            wl_groups = groups(cases)
            rep_wl_sum = {}
            rep_wl_stores = {}
            for a in rotated:
                arm = _make_txn_arm(a, legacy_bin, planner_bin, worker_bin) if kind == "txn" else _make_fifo_arm(a, legacy_bin, planner_bin, worker_bin)
                try:
                    for _, batch in wl_groups:
                        res = arm.group(batch)
                        for i, c in enumerate(batch):
                            v = oracles[wl][c["id"]]
                            row = res["rows"][i]
                            exp = v["relation"] if (a != "smt_xor_only" or v["relation"] in ("equivalent", "infeasible", "unknown")) else "not_equivalent"
                            require(row["relation"] == exp, f"{a} wrong verdict on {wl}/{c['id']}")
                            if v["relation"] != "equivalent":
                                require(row["relation"] != "equivalent", f"{a} FALSE EQUIVALENCE on {wl}/{c['id']}")
                finally:
                    if hasattr(arm, "finalize"):
                        arm.finalize()
                s = arm.summary()
                st = arm.memory.entries if (getattr(arm, "memory", None) is not None and hasattr(arm.memory, "entries")) else (
                    arm.memory if getattr(arm, "memory", None) is not None else arm.store.entries
                )
                rep_wl_sum[a] = s
                rep_wl_stores[a] = st
                wall_samples[wl][a].append(s["wall_seconds"])
                if a in worker_micro_samples[wl]:
                    worker_micro_samples[wl][a].append(s["worker_timing_ms"])

            # Strict parity assertion: worker MUST match subprocess on all semantic counters AND final proof stores!
            for sub_a, wrk_a in (
                ("egg_dependency_subprocess", "egg_dependency_worker"),
                ("egg_demand_subprocess", "egg_demand_worker"),
            ):
                require(
                    _non_timing_core(rep_wl_sum[sub_a]) == _non_timing_core(rep_wl_sum[wrk_a]),
                    f"worker/subprocess counter mismatch on {wl}: {sub_a} vs {wrk_a}",
                )
                require(
                    rep_wl_stores[sub_a] == rep_wl_stores[wrk_a],
                    f"worker/subprocess final proof store mismatch on {wl}: {sub_a} vs {wrk_a}",
                )
            if rep == 0:
                canonical_summaries[wl] = rep_wl_sum
                canonical_stores[wl] = rep_wl_stores
            else:
                for a in arm_list:
                    require(
                        _non_timing_core(rep_wl_sum[a]) == _non_timing_core(canonical_summaries[wl][a]),
                        f"repeat {rep} diverged on {wl}/{a}",
                    )
                    require(rep_wl_stores[a] == canonical_stores[wl][a], f"repeat {rep} store diverged on {wl}/{a}")
        print(f"worker ablation repeat {rep + 1}/{repeats} complete", flush=True)

    # Independent replay audit of all worker stores.
    t_aud = time.perf_counter()
    replayed_txn_egg = 0
    for wl in ("portfolio-09", "ladder", "matrix"):
        for a in ("egg_dependency_worker", "egg_demand_worker"):
            for eid, rec in canonical_stores[wl][a].items():
                _record(eid, rec, SCOPE)
                replayed_txn_egg += 1
    fifo_audit = audit_fifo_stores({
        "egg_dependency_triage": canonical_stores["fifo16x16_holdout"]["egg_dependency_worker"],
        "egg_demand_triage": canonical_stores["fifo16x16_holdout"]["egg_demand_worker"],
        "ordinary_lazy_triage": canonical_stores["fifo16x16_holdout"]["ordinary_lazy_triage"],
    })
    audit_seconds = time.perf_counter() - t_aud

    timing_stats = {wl: {a: _quartiles(wall_samples[wl][a]) for a in arm_list} for wl in workloads}
    micro_medians = {}
    for wl in workloads:
        micro_medians[wl] = {}
        for a in ("egg_dependency_worker", "egg_demand_worker"):
            keys = sorted({k for row in worker_micro_samples[wl][a] for k in row})
            micro_medians[wl][a] = {
                k: round(_quartiles([row.get(k, 0.0) for row in worker_micro_samples[wl][a]])["median"], 3)
                for k in keys
            }

    summary = {
        "complete": True,
        "new_api_calls": 0,
        "repeats": repeats,
        "subprocess_worker_store_parity": True,
        "offline_oracle_seconds": oracle_seconds,
        "audit_seconds": audit_seconds,
        "replayed_txn_worker_egg_proofs": replayed_txn_egg,
        "fifo_worker_audit": fifo_audit,
        "workloads": {wl: {a: _non_timing_core(canonical_summaries[wl][a]) for a in arm_list} for wl in workloads},
        "native_calls": {wl: {a: canonical_summaries[wl][a].get("native_graph_counts", {}).get("graphs", 0) for a in arm_list} for wl in workloads},
        "interleaved_wall_seconds": timing_stats,
        "worker_micro_medians_ms": micro_medians,
        "demand_worker_python_timing_r0_ms": {
            wl: {k: round(v * 1000.0, 3) for k, v in canonical_summaries[wl]["egg_demand_worker"].get("timing_breakdown", {}).items()}
            for wl in ("portfolio-09", "ladder", "matrix")
        },
    }
    dump(output / "stores.json", canonical_stores)
    dump(output / "summary.json", summary)
    return summary


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--legacy-binary", type=Path, required=True)
    p.add_argument("--planner-binary", type=Path, required=True)
    p.add_argument("--worker-binary", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--repeats", type=int, default=5)
    args = p.parse_args()
    run_ablation(args.legacy_binary, args.planner_binary, args.worker_binary, args.output, repeats=args.repeats)
