#!/usr/bin/env python3
"""M4 Stage 2: Dependency-Aware Explanation Selection vs Shortest-Step vs Ordinary Core Minimization.

Evaluates P3 §IV's second research hypothesis using strictly static per-variable
unsigned bit-vector domain specificity (zero future-guard or oracle knowledge):
  1. egg_demand_shortest    (baseline demand-driven Egg, persistent worker)
  2. egg_demand_dep_aware   (demand-driven Egg + dependency-aware explanation selection, persistent worker)
  3. ordinary_lazy_default  (baseline demand-driven ordinary/core)
  4. ordinary_lazy_mincore  (demand-driven ordinary/core + matched static-specificity core minimization)
  5. smt_subscope           (direct incremental QF_BV SMT reference)
"""
import argparse
from collections import Counter
import json
from pathlib import Path
import platform
import time

import z3

from egg_demand_proof import INITIAL_SAMPLES, MAX_DEMAND_ROUNDS, SAMPLE_SEED, generate_samples
from egg_dependency_reuse import CoreStore, FactAuthority, _core_check, require, targeted_lookup
from egg_dependency_workload import ARCHIVE, LIVE_ARCHIVE, digest, plan
from egg_explanation_selection import (
    MAX_SELECT_PROBES,
    dependency_cost,
    select_egg_pair_with_worker,
    select_ordinary_pair,
)
from egg_regression_facts import SCOPE, prepare
from egg_regression_reuse import ProofStore, _record
from egg_regression_smt import IncrementalSMT, classify, fresh_compare
from egg_regression_workload import load_versions
from egg_worker_client import PersistentEggWorker
from predicates import ROOT, fold
from run_egg_demand_proof import (
    DemandArm,
    InstrumentedLegacyArm,
    _is_proof_backed,
    _quartiles,
)
from run_egg_dependencies import _direction, _typed
from run_egg_regression import dump, groups
from run_fifo16x16_holdout import (
    FIFO_BVS,
    FifoArm,
    FifoFactAuthority,
    FifoIncrementalSMT,
    FifoProofStore,
    audit_fifo_stores,
    build_fifo16x16_holdout,
    fresh_compare_fifo,
    generate_fifo_samples,
    parse_term as fifo_parse_term,
    prepare as fifo_prepare,
    propose_fifo_candidates,
)
from run_m4_worker_ablation import FifoWorkerArm, WorkerDemandArm


SELECTION_ARMS = (
    "egg_demand_shortest",
    "egg_demand_dep_aware",
    "ordinary_lazy_default",
    "ordinary_lazy_mincore",
    "smt_subscope",
)
SELECTION_PROTOCOL = ROOT / "docs/m4_explanation_selection_protocol.md"


def build_selection_scenarios(archive=ARCHIVE):
    """Build the 4 predeclared multi-proof guard-migration scenarios (24 requests)."""
    versions = load_versions(archive)
    p = versions["trial-01/initial"]["monitors"]["data_last"]

    def make_rows(prefix, prop, lhs, rhs, guards_and_expected):
        return [
            {
                "id": f"{prefix}-{i+1:02d}", "round": i, "property": prop,
                "guard": f"(eq data_n {n})", "left": lhs, "right": rhs,
                "expected_relation": exp, "cohort": "selection_ablation",
            }
            for i, (n, exp) in enumerate(guards_and_expected)
        ]

    # S1: 0-dependency pure algebraic proof vs 1-dependency brittle (eq data_n 4)=true shortcut.
    s1_rhs = f"(and (or (eq data_n 4) (or m_valid (not m_valid))) {p})"
    s1 = make_rows("S1", "data_last", p, s1_rhs, [
        (4, "equivalent"), (5, "equivalent"), (6, "equivalent"),
        (7, "equivalent"), (8, "equivalent"), (9, "equivalent"),
    ])

    # S2: Brittle point equality (eq data_n 4) vs broader threshold pair {(ult data_n 12), (ult data_n 16)}.
    s2_rhs = f"(and (or (eq data_n 4) (and (ult data_n 12) (ult data_n 16))) {p})"
    s2 = make_rows("S2", "data_last", p, s2_rhs, [
        (4, "equivalent"), (5, "equivalent"), (6, "equivalent"),
        (7, "equivalent"), (8, "equivalent"), (12, "weakened"),
    ])

    # S3: Narrow threshold (ult data_n 8) vs broader threshold pair {(ult data_n 12), (ult data_n 15)}.
    s3_rhs = f"(and (or (ult data_n 8) (and (ult data_n 12) (ult data_n 15))) {p})"
    s3 = make_rows("S3", "data_last", p, s3_rhs, [
        (4, "equivalent"), (5, "equivalent"), (8, "equivalent"),
        (9, "equivalent"), (11, "equivalent"), (12, "weakened"),
    ])

    # S4: 16x16 FIFO stall monitor — brittle (eq fill_count 8) vs broad capacity {(ule fill_count 16), (ult fill_count 20)}.
    fifo_base = build_fifo16x16_holdout()[0]["left"]  # M_stall
    s4_rhs = f"(and (or (eq fill_count 8) (and (ule fill_count 16) (ult fill_count 20))) {fifo_base})"
    s4 = [
        {
            "id": f"S4-{i+1:02d}", "round": i, "property": "fifo16x16_stall",
            "guard": f"(eq fill_count {n})", "left": fifo_base, "right": s4_rhs,
            "expected_relation": exp, "cohort": "selection_ablation_fifo",
        }
        for i, (n, exp) in enumerate([
            (8, "equivalent"), (10, "equivalent"), (12, "equivalent"),
            (16, "equivalent"), (17, "weakened"), (20, "weakened"),
        ])
    ]

    return {
        "S1_guard_independent": ("txn", s1),
        "S2_point_vs_broad": ("txn", s2),
        "S3_narrow_vs_wide": ("txn", s3),
        "S4_fifo16x16_multipath": ("fifo", s4),
    }


class DepAwareTxnArm:
    """Dependency-aware Egg (persistent worker) or matched ordinary_lazy_mincore for txn schema."""

    def __init__(self, name, worker_binary):
        require(name in ("egg_demand_dep_aware", "ordinary_lazy_mincore"), f"unsupported arm {name}")
        self.name = name
        self.ordinary = (name == "ordinary_lazy_mincore")
        self.worker = None if self.ordinary else PersistentEggWorker(worker_binary)
        self.solver = IncrementalSMT()
        self.authority = FactAuthority()
        self.boolean = Counter()
        self.store = CoreStore(self.boolean) if self.ordinary else ProofStore()
        self.rows = []
        self.wall = 0.0
        self.selection_stats = Counter()

    def group(self, batch):
        t0 = time.perf_counter()
        guard = batch[0]["guard"]
        auth = self.authority
        auth.start_group()
        sources = list(dict.fromkeys(s for c in batch for s in (c["left"], c["right"])))
        prepared = prepare(sources)
        source_ids = {s: f"t{i:03}" for i, s in enumerate(sources)}

        feas = auth.feasibility(guard)
        if feas["status"] != "sat":
            rel = "infeasible" if feas["status"] == "unsat" else "unknown"
            rows = [{"id": c["id"], "relation": rel, "via": "guard", "proof_backed": False, "solver_only_equivalent": False} for c in batch]
            self.wall += time.perf_counter() - t0
            for c, r in zip(batch, rows, strict=True):
                self.rows.append((c, r))
            return {"rows": rows}

        initial, verdicts = {}, {}
        for c in batch:
            lk = targeted_lookup(
                self.store, auth, c["left"], c["right"], guard, prepared, True,
                kind="ordinary" if self.ordinary else "egg",
            )
            initial[c["id"]] = lk
            if lk["status"] == "blocked":
                self.selection_stats["blocked_lookups"] += 1
            if lk["proved"]:
                verdicts[c["id"]] = {
                    "relation": "equivalent",
                    "via": "identity" if lk["status"] == "identity" else "history",
                    "history_scope": lk["status"] if lk["status"] != "identity" else None,
                }

        pending = [c for c in batch if c["id"] not in verdicts]
        triaged = {}
        for c in pending:
            if any(b["status"] == "sat" for b in initial[c["id"]]["blocked"]):
                res = _typed(self.solver, c)
                triaged[c["id"]] = res
                if res["relation"] in ("strengthened", "weakened", "incomparable"):
                    verdicts[c["id"]] = {"relation": res["relation"], "via": "triage_typed"}
        pending = [c for c in pending if c["id"] not in verdicts]

        if pending:
            samples = generate_samples(guard, prepared, count=INITIAL_SAMPLES, seed=SAMPLE_SEED)
            for c in pending:
                was_blocked = (initial[c["id"]]["status"] == "blocked")
                if self.ordinary:
                    ok, data, cert_map, telem = select_ordinary_pair(
                        c, prepared, guard, feas, auth, self.store, self.boolean, list(samples),
                    )
                    self.selection_stats["selection_probes"] += telem["selection_probes"]
                    self.selection_stats["selection_improvements"] += telem["selection_improvements"]
                    self.selection_stats["tier0_proved"] += int(telem["tier0_proved"])
                    if ok:
                        verdicts[c["id"]] = data
                        if was_blocked:
                            self.selection_stats["reproofs_after_block"] += 1
                    else:
                        if c["id"] in triaged and triaged[c["id"]]["relation"] == "equivalent":
                            pid = self.store.add_exact(c)
                            verdicts[c["id"]] = {"relation": "equivalent", "via": "typed_fallback", "proof_id": pid}
                        else:
                            indexed = dict(zip(prepared["sources"], prepared["abstracts"], strict=True))
                            ep = [indexed[c["left"]], indexed[c["right"]]]
                            sts = {}
                            for d, a, b in (("old_only", c["left"], c["right"]), ("new_only", c["right"], c["left"])):
                                dc = data[d]["core"]
                                if data[d]["status"] == "unsat" and all(cn in cert_map for cn in dc):
                                    require(_core_check(ep, [cert_map[cn][0] for cn in dc], d) == "unsat", "dir core failed")
                                    sts[d] = "unsat"
                                else:
                                    sts[d] = _direction(self.solver, a, b, guard)["direction"]["status"]
                            rel = classify(sts["old_only"], sts["new_only"])
                            pid = self.store.add_exact(c) if rel == "equivalent" else None
                            verdicts[c["id"]] = {"relation": rel, "via": "typed_fallback", "proof_id": pid}
                else:
                    ok, data, telem = select_egg_pair_with_worker(
                        c, prepared, guard, feas, source_ids, auth, self.store, self.worker, list(samples),
                    )
                    self.selection_stats["selection_probes"] += telem["selection_probes"]
                    self.selection_stats["selection_improvements"] += telem["selection_improvements"]
                    self.selection_stats["tier0_proved"] += int(telem["tier0_proved"])
                    self.selection_stats["native_calls"] += telem["native_calls"]
                    if ok:
                        verdicts[c["id"]] = data
                        if was_blocked:
                            self.selection_stats["reproofs_after_block"] += 1
                    else:
                        res = triaged.get(c["id"]) or _typed(self.solver, c)
                        verdicts[c["id"]] = {"relation": res["relation"], "via": "typed_fallback", "proof_id": None}

        rows = []
        for c in batch:
            row = {"id": c["id"], **verdicts[c["id"]], "lookup": initial[c["id"]]}
            row["proof_backed"] = _is_proof_backed(row)
            row["solver_only_equivalent"] = (row["relation"] == "equivalent" and not row["proof_backed"])
            rows.append(row)
        self.wall += time.perf_counter() - t0
        for c, r in zip(batch, rows, strict=True):
            self.rows.append((c, r))
        return {"rows": rows}

    def finalize(self):
        if self.worker is not None:
            self.wall += self.worker.close()

    def summary(self):
        rows = self.rows
        facts = dict(self.authority.counts)
        prim = sum(facts.get(k, 0) for k in ("guard_misses", "full_misses", "dependency_misses", "demand_misses"))
        eqs = [(c, r) for c, r in rows if c["expected_relation"] == "equivalent" and c["left"] != c["right"]]
        entries = self.store.entries
        dep_costs = [
            dependency_cost([(d["receipt"]["typed_left"], d["receipt"]["typed_right"]) for d in rec.get("dependencies", [])])[0]
            for rec in entries.values()
            if rec.get("kind") != "exact"
        ]
        return {
            "requests": len(rows),
            "correct": sum(c["expected_relation"] == r["relation"] for c, r in rows),
            "false_equivalent": sum(c["expected_relation"] != "equivalent" and r["relation"] == "equivalent" for c, r in rows),
            "infeasible_as_equivalent": sum(c["expected_relation"] == "infeasible" and r["relation"] == "equivalent" for c, r in rows),
            "nonidentity_equivalent": len(eqs),
            "nonidentity_equivalent_proof_backed": sum(r["proof_backed"] for _, r in eqs),
            "nonidentity_equivalent_solver_only": sum(r["solver_only_equivalent"] for _, r in eqs),
            "all_typed_checks": prim + self.solver.counts["solver_checks"],
            "fact_typed_checks": prim,
            "solver_typed_checks": self.solver.counts["solver_checks"],
            "blocked_lookups": self.selection_stats["blocked_lookups"],
            "reproofs_after_block": self.selection_stats["reproofs_after_block"],
            "tier0_proved": self.selection_stats["tier0_proved"],
            "selection_probes": self.selection_stats["selection_probes"],
            "selection_improvements": self.selection_stats["selection_improvements"],
            "store_entries": len(entries),
            "store_total_deps": sum(len(rec.get("dependencies", [])) for rec in entries.values() if rec.get("kind") != "exact"),
            "store_mean_specificity_bits": round(sum(dep_costs) / len(dep_costs), 3) if dep_costs else 0.0,
            "native_calls": self.selection_stats["native_calls"],
            "wall_seconds": self.wall,
        }


class DepAwareFifoArm:
    """Dependency-aware Egg (persistent worker) or ordinary_lazy_mincore on FIFO 16x16 schema."""

    def __init__(self, name, worker_binary):
        require(name in ("egg_demand_dep_aware", "ordinary_lazy_mincore"), f"unsupported fifo arm {name}")
        self.name = name
        self.ordinary = (name == "ordinary_lazy_mincore")
        self.worker = None if self.ordinary else PersistentEggWorker(worker_binary)
        self.solver = FifoIncrementalSMT()
        self.authority = FifoFactAuthority()
        self.boolean = Counter()
        self.store = FifoProofStore("ordinary" if self.ordinary else "egg")
        self.rows = []
        self.wall = 0.0
        self.selection_stats = Counter()

    def _certify_fifo(self, authority, guard, prepared, cand):
        st, ct, w = authority.certify_obligation(
            guard, cand["left"], cand["right"], cand["typed_left"], cand["typed_right"], "demand"
        )
        return st, ct, w, None

    def _promote_egg_fifo(self, left_src, right_src, guard, feas, prepared, plan_rec, cert_map, store):
        used_c = plan_rec["used_candidate_rules"]
        remap = {cn: cert_map[cn][0]["name"] for cn in used_c}
        steps = [{**s, "rule": remap.get(s["rule"], s["rule"])} for s in plan_rec["steps"]]
        ev = {
            "context_id": feas.get("context_id", ""), "guard": guard, "feasibility": feas,
            "facts": [cert_map[cn][0] for cn in used_c],
            "receipts": {cert_map[cn][0]["name"]: cert_map[cn][1] for cn in used_c},
        }
        pf = {"proved": True, "steps": steps, "status": "checked_derivation", "used_ground_rules": sorted(remap.values())}
        pid = store.add_egg(left_src, right_src, guard, ev, prepared, pf)
        return pid, pf, ev

    def _promote_ord_fifo(self, case, guard, feas, prepared, spec_core, cert_map, store):
        used_c = sorted(set(spec_core["old_only"]["core"]) | set(spec_core["new_only"]["core"]))
        remap = {cn: cert_map[cn][0]["name"] for cn in used_c}
        ev = {
            "context_id": "", "guard": guard, "feasibility": feas,
            "facts": [cert_map[cn][0] for cn in used_c],
            "receipts": {cert_map[cn][0]["name"]: cert_map[cn][1] for cn in used_c},
        }
        rcore = {d: {"status": "unsat", "core": sorted(remap[cn] for cn in spec_core[d]["core"])} for d in ("old_only", "new_only")}
        pid = store.add_ordinary_core(case, prepared, ev, rcore)
        return pid, rcore, ev

    def _fifo_plan_payload(self, prepared, guard, source_ids, pairs, cands):
        from run_fifo16x16_holdout import context_id as fifo_cid
        from egg_regression_check import PATTERN_RULES
        cid = fifo_cid(guard)
        idx_map = dict(zip(prepared["sources"], prepared["abstracts"], strict=True))
        keys = {k for p in pairs for k in p}
        return {
            "context_id": cid,
            "targets": [{"id": ident, "compact": idx_map[s], "event_context": cid} for s, ident in source_ids.items() if ident in keys],
            "pairs": [list(t) for t in pairs],
            "pattern_rules": PATTERN_RULES,
            "candidate_rules": [{k: c[k] for k in ("name", "left", "right", "event_context", "proof_status")} for c in cands],
        }

    def group(self, batch):
        t0 = time.perf_counter()
        guard = batch[0]["guard"]
        auth = self.authority
        auth.start_group()
        sources = list(dict.fromkeys(s for c in batch for s in (c["left"], c["right"])))
        prepared = fifo_prepare(sources)
        source_ids = {s: f"t{i:03}" for i, s in enumerate(sources)}
        feas = auth.feasibility(guard)
        if feas["status"] != "sat":
            rel = "infeasible" if feas["status"] == "unsat" else "unknown"
            rows = [{"id": c["id"], "relation": rel, "via": "guard", "proof_backed": False, "solver_only_equivalent": False} for c in batch]
            self.wall += time.perf_counter() - t0
            for c, r in zip(batch, rows, strict=True):
                self.rows.append((c, r))
            return {"rows": rows}

        initial, verdicts = {}, {}
        for c in batch:
            lk = self.store.targeted_lookup(auth, c["left"], c["right"], guard, prepared)
            initial[c["id"]] = lk
            if lk["status"] == "blocked":
                self.selection_stats["blocked_lookups"] += 1
            if lk["proved"]:
                verdicts[c["id"]] = {"relation": "equivalent", "via": "identity" if lk["status"] == "identity" else "history"}

        pending = [c for c in batch if c["id"] not in verdicts]
        triaged = {}
        for c in pending:
            if any(b["status"] == "sat" for b in initial[c["id"]]["blocked"]):
                res = self.solver.compare(c["left"], c["right"], guard)
                triaged[c["id"]] = res
                if res["relation"] in ("strengthened", "weakened", "incomparable"):
                    verdicts[c["id"]] = {"relation": res["relation"], "via": "triage_typed"}
        pending = [c for c in pending if c["id"] not in verdicts]

        if pending:
            samples = generate_fifo_samples(guard, prepared)
            import egg_explanation_selection as ees
            orig_pp = ees.plan_payload
            ees.plan_payload = self._fifo_plan_payload
            try:
                for c in pending:
                    was_blocked = (initial[c["id"]]["status"] == "blocked")
                    if self.ordinary:
                        ok, data, cert_map, telem = select_ordinary_pair(
                            c, prepared, guard, feas, auth, self.store, self.boolean, list(samples),
                            bv_widths=FIFO_BVS, parse_fn=fifo_parse_term,
                            propose_fn=lambda p, g, s, a, banned=frozenset(): propose_fifo_candidates(p, g, s, a, banned),
                            certify_fn=self._certify_fifo, promote_fn=self._promote_ord_fifo,
                        )
                        self.selection_stats["selection_probes"] += telem["selection_probes"]
                        self.selection_stats["selection_improvements"] += telem["selection_improvements"]
                        self.selection_stats["tier0_proved"] += int(telem["tier0_proved"])
                        if ok:
                            verdicts[c["id"]] = data
                            if was_blocked:
                                self.selection_stats["reproofs_after_block"] += 1
                        else:
                            res = triaged.get(c["id"]) or self.solver.compare(c["left"], c["right"], guard)
                            pid = self.store.add_exact(c) if res["relation"] == "equivalent" else None
                            verdicts[c["id"]] = {"relation": res["relation"], "via": "typed_fallback", "proof_id": pid}
                    else:
                        ok, data, telem = select_egg_pair_with_worker(
                            c, prepared, guard, feas, source_ids, auth, self.store, self.worker, list(samples),
                            bv_widths=FIFO_BVS, parse_fn=fifo_parse_term,
                            propose_fn=lambda p, g, s, a, banned=frozenset(): propose_fifo_candidates(p, g, s, a, banned),
                            certify_fn=self._certify_fifo, promote_fn=self._promote_egg_fifo,
                        )
                        self.selection_stats["selection_probes"] += telem["selection_probes"]
                        self.selection_stats["selection_improvements"] += telem["selection_improvements"]
                        self.selection_stats["tier0_proved"] += int(telem["tier0_proved"])
                        self.selection_stats["native_calls"] += telem["native_calls"]
                        if ok:
                            verdicts[c["id"]] = data
                            if was_blocked:
                                self.selection_stats["reproofs_after_block"] += 1
                        else:
                            res = triaged.get(c["id"]) or self.solver.compare(c["left"], c["right"], guard)
                            verdicts[c["id"]] = {"relation": res["relation"], "via": "typed_fallback", "proof_id": None}
            finally:
                ees.plan_payload = orig_pp

        rows = []
        for c in batch:
            v = verdicts[c["id"]]
            lk = initial[c["id"]]
            pb = (
                v["relation"] == "equivalent"
                and (
                    v["via"] in ("identity", "demand_proof", "ordinary_lazy_core")
                    or (v["via"] == "history" and all(e.get("kind") != "exact" for e in lk.get("edges", [])))
                )
            )
            rows.append({"id": c["id"], **v, "lookup": lk, "proof_backed": pb, "solver_only_equivalent": (v["relation"] == "equivalent" and not pb)})
        self.wall += time.perf_counter() - t0
        for c, r in zip(batch, rows, strict=True):
            self.rows.append((c, r))
        return {"rows": rows}

    def finalize(self):
        if self.worker is not None:
            self.wall += self.worker.close()

    def summary(self):
        rows = self.rows
        facts = dict(self.authority.counts)
        prim = sum(facts.get(k, 0) for k in ("guard_misses", "full_misses", "dependency_misses", "demand_misses"))
        eqs = [(c, r) for c, r in rows if c["expected_relation"] == "equivalent" and c["left"] != c["right"]]
        entries = self.store.entries
        dep_costs = [
            dependency_cost(
                [(d["receipt"]["typed_left"], d["receipt"]["typed_right"]) for d in rec.get("dependencies", [])],
                bv_widths=FIFO_BVS, parse_fn=fifo_parse_term,
            )[0]
            for rec in entries.values()
            if rec.get("kind") != "exact"
        ]
        return {
            "requests": len(rows),
            "correct": sum(c["expected_relation"] == r["relation"] for c, r in rows),
            "false_equivalent": sum(c["expected_relation"] != "equivalent" and r["relation"] == "equivalent" for c, r in rows),
            "infeasible_as_equivalent": sum(c["expected_relation"] == "infeasible" and r["relation"] == "equivalent" for c, r in rows),
            "nonidentity_equivalent": len(eqs),
            "nonidentity_equivalent_proof_backed": sum(r["proof_backed"] for _, r in eqs),
            "nonidentity_equivalent_solver_only": sum(r["solver_only_equivalent"] for _, r in eqs),
            "all_typed_checks": prim + self.solver.counts["solver_checks"],
            "fact_typed_checks": prim,
            "solver_typed_checks": self.solver.counts["solver_checks"],
            "blocked_lookups": self.selection_stats["blocked_lookups"],
            "reproofs_after_block": self.selection_stats["reproofs_after_block"],
            "tier0_proved": self.selection_stats["tier0_proved"],
            "selection_probes": self.selection_stats["selection_probes"],
            "selection_improvements": self.selection_stats["selection_improvements"],
            "store_entries": len(entries),
            "store_total_deps": sum(len(rec.get("dependencies", [])) for rec in entries.values() if rec.get("kind") != "exact"),
            "store_mean_specificity_bits": round(sum(dep_costs) / len(dep_costs), 3) if dep_costs else 0.0,
            "native_calls": self.selection_stats["native_calls"],
            "wall_seconds": self.wall,
        }


def _extract_baseline_metrics(arm, kind):
    """Extract matched invalidation, reproof, and dependency generality stats from baseline arms."""
    s = arm.summary()
    rows = arm.rows
    blocked = sum(1 for _, r in rows if r.get("lookup", {}).get("status") == "blocked")
    reproofs = sum(
        1 for _, r in rows
        if r.get("lookup", {}).get("status") == "blocked" and r["via"] in ("demand_proof", "ordinary_lazy_core", "native_proof", "ordinary_core")
    )
    entries = {} if getattr(arm, "store", None) is None else arm.store.entries
    bv_w = FIFO_BVS if kind == "fifo" else None
    p_fn = fifo_parse_term if kind == "fifo" else None
    dep_costs = []
    for rec in entries.values():
        if rec.get("kind") == "exact":
            continue
        pairs = [(d["receipt"]["typed_left"], d["receipt"]["typed_right"]) for d in rec.get("dependencies", [])]
        dep_costs.append(dependency_cost(pairs, bv_widths=bv_w, parse_fn=p_fn)[0] if bv_w else dependency_cost(pairs)[0])
    return {
        "requests": s["requests"],
        "correct": s["correct"],
        "false_equivalent": s["false_equivalent"],
        "infeasible_as_equivalent": s["infeasible_as_equivalent"],
        "nonidentity_equivalent": s["nonidentity_equivalent"],
        "nonidentity_equivalent_proof_backed": s["nonidentity_equivalent_proof_backed"],
        "nonidentity_equivalent_solver_only": s["nonidentity_equivalent_solver_only"],
        "all_typed_checks": s["all_typed_checks"],
        "fact_typed_checks": s["fact_typed_checks"],
        "solver_typed_checks": s["typed_solver_counts"].get("solver_checks", 0),
        "blocked_lookups": blocked,
        "reproofs_after_block": reproofs,
        "tier0_proved": 0,
        "selection_probes": 0,
        "selection_improvements": 0,
        "store_entries": len(entries),
        "store_total_deps": sum(len(rec.get("dependencies", [])) for rec in entries.values() if rec.get("kind") != "exact"),
        "store_mean_specificity_bits": round(sum(dep_costs) / len(dep_costs), 3) if dep_costs else 0.0,
        "native_calls": s.get("native_graph_counts", {}).get("graphs", 0),
        "wall_seconds": s["wall_seconds"],
    }


def _make_arm(name, kind, worker_bin, legacy_bin):
    if kind == "txn":
        if name == "egg_demand_shortest":
            return WorkerDemandArm(worker_bin)
        if name == "egg_demand_dep_aware":
            return DepAwareTxnArm(name, worker_bin)
        if name == "ordinary_lazy_default":
            return DemandArm("ordinary_lazy_triage", worker_bin)
        if name == "ordinary_lazy_mincore":
            return DepAwareTxnArm(name, worker_bin)
        if name == "smt_subscope":
            return InstrumentedLegacyArm("smt_subscope", legacy_bin)
    else:
        if name == "egg_demand_shortest":
            return FifoWorkerArm("egg_demand_triage", worker_bin)
        if name == "egg_demand_dep_aware":
            return DepAwareFifoArm(name, worker_bin)
        if name == "ordinary_lazy_default":
            return FifoArm("ordinary_lazy_triage", legacy_bin, worker_bin)
        if name == "ordinary_lazy_mincore":
            return DepAwareFifoArm(name, worker_bin)
        if name == "smt_subscope":
            return FifoArm("smt_subscope", legacy_bin, worker_bin)
    raise ValueError(f"unknown selection arm {name}/{kind}")


def run_selection_ablation(legacy_bin, worker_bin, output, *, repeats=5):
    legacy_bin = Path(legacy_bin).resolve(strict=True)
    worker_bin = Path(worker_bin).resolve(strict=True)
    output = Path(output)
    output.mkdir(parents=True, exist_ok=False)

    txn_suites = plan(ARCHIVE, LIVE_ARCHIVE)
    workloads = {
        **build_selection_scenarios(ARCHIVE),
        "portfolio-09": ("txn", txn_suites["portfolio-09"]),
        "ladder": ("txn", txn_suites["ladder"]),
        "matrix": ("txn", txn_suites["matrix"]),
    }

    proto = {
        "schema": 1,
        "protocol_path": str(SELECTION_PROTOCOL.relative_to(ROOT)),
        "protocol_sha256": digest(SELECTION_PROTOCOL),
        "worker_binary_sha256": digest(worker_bin),
        "arms": list(SELECTION_ARMS),
        "repeats": repeats,
        "max_select_probes": MAX_SELECT_PROBES,
        "environment": {"python": platform.python_version(), "z3": z3.get_version_string(), "machine": platform.machine()},
    }
    dump(output / "protocol.json", proto)

    t_o = time.perf_counter()
    oracles = {}
    for wl, (kind, cases) in workloads.items():
        oracles[wl] = {}
        for c in cases:
            v = fresh_compare(c["left"], c["right"], c["guard"]) if kind == "txn" else fresh_compare_fifo(c["left"], c["right"], c["guard"])
            require(v["relation"] == c["expected_relation"], f"oracle mismatch {wl}/{c['id']}: {v['relation']} != {c['expected_relation']}")
            oracles[wl][c["id"]] = v
    oracle_seconds = time.perf_counter() - t_o

    arm_list = list(SELECTION_ARMS)
    wall_samples = {wl: {a: [] for a in arm_list} for wl in workloads}
    canonical_metrics = {}
    canonical_stores = {}

    for rep in range(repeats):
        rotated = arm_list[rep % len(arm_list):] + arm_list[:rep % len(arm_list)]
        for wl, (kind, cases) in workloads.items():
            wl_groups = groups(cases)
            rep_m, rep_s = {}, {}
            for a in rotated:
                arm = _make_arm(a, kind, worker_bin, legacy_bin)
                try:
                    for _, batch in wl_groups:
                        res = arm.group(batch)
                        for i, c in enumerate(batch):
                            v = oracles[wl][c["id"]]
                            row = res["rows"][i]
                            require(row["relation"] == v["relation"], f"{a} wrong verdict on {wl}/{c['id']}")
                            if v["relation"] != "equivalent":
                                require(row["relation"] != "equivalent", f"{a} FALSE EQUIVALENCE on {wl}/{c['id']}")
                finally:
                    if hasattr(arm, "finalize"):
                        arm.finalize()
                m = arm.summary() if a in ("egg_demand_dep_aware", "ordinary_lazy_mincore") else _extract_baseline_metrics(arm, kind)
                st = {} if getattr(arm, "store", None) is None else arm.store.entries
                rep_m[a] = m
                rep_s[a] = st
                wall_samples[wl][a].append(m["wall_seconds"])
            if rep == 0:
                canonical_metrics[wl] = rep_m
                canonical_stores[wl] = rep_s
            else:
                for a in arm_list:
                    m0 = {k: v for k, v in canonical_metrics[wl][a].items() if k != "wall_seconds"}
                    m1 = {k: v for k, v in rep_m[a].items() if k != "wall_seconds"}
                    require(m0 == m1, f"repeat {rep} diverged on {wl}/{a}: {m0} != {m1}")
                    require(rep_s[a] == canonical_stores[wl][a], f"repeat {rep} store diverged on {wl}/{a}")
        print(f"selection ablation repeat {rep + 1}/{repeats} complete", flush=True)

    # Independent replay audit of all stored Egg proofs and ordinary cores!
    t_aud = time.perf_counter()
    replayed_txn_egg, replayed_txn_ord = 0, 0
    for wl, (kind, _) in workloads.items():
        if kind == "txn":
            for a in ("egg_demand_shortest", "egg_demand_dep_aware"):
                for eid, rec in canonical_stores[wl][a].items():
                    _record(eid, rec, SCOPE)
                    replayed_txn_egg += 1
            for a in ("ordinary_lazy_default", "ordinary_lazy_mincore"):
                for eid, rec in canonical_stores[wl][a].items():
                    CoreStore.validate_record(eid, rec)
                    if rec["kind"] == "core":
                        require(_core_check(rec["abstracts"], [d["rule"] for d in rec["dependencies"]]) == "unsat", "core replay failed")
                        replayed_txn_ord += 1
    fifo_audit = audit_fifo_stores({
        "egg_dependency_triage": canonical_stores["S4_fifo16x16_multipath"]["egg_demand_shortest"],
        "egg_demand_triage": canonical_stores["S4_fifo16x16_multipath"]["egg_demand_dep_aware"],
        "ordinary_lazy_triage": canonical_stores["S4_fifo16x16_multipath"]["ordinary_lazy_mincore"],
    })
    audit_seconds = time.perf_counter() - t_aud

    timing_stats = {wl: {a: _quartiles(wall_samples[wl][a]) for a in arm_list} for wl in workloads}
    summary = {
        "complete": True,
        "new_api_calls": 0,
        "repeats": repeats,
        "offline_oracle_seconds": oracle_seconds,
        "audit_seconds": audit_seconds,
        "replayed_txn_egg_proofs": replayed_txn_egg,
        "replayed_txn_ordinary_cores": replayed_txn_ord,
        "fifo_audit": fifo_audit,
        "workloads": canonical_metrics,
        "interleaved_wall_seconds": timing_stats,
    }
    dump(output / "stores.json", canonical_stores)
    dump(output / "summary.json", summary)
    return summary


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--legacy-binary", type=Path, required=True)
    p.add_argument("--worker-binary", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--repeats", type=int, default=5)
    args = p.parse_args()
    run_selection_ablation(args.legacy_binary, args.worker_binary, args.output, repeats=args.repeats)
