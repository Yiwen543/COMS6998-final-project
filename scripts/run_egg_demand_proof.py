#!/usr/bin/env python3
"""M4 opt-in demand-driven proof construction runner with interleaved repeats.

Preserves all existing entrypoints, frozen data, and old certificates untouched.
Compares on the same machine:
  1. egg_dependency_triage        (existing baseline, unmodified egg_regression_forms)
  2. ordinary_dependency_triage   (existing baseline, full-discovery UNSAT core + triage)
  3. smt_subscope                 (direct incremental QF_BV SMT with guard inclusion)
  4. egg_demand_triage            (opt-in demand-driven Egg + dependency reuse + triage)
  5. ordinary_lazy_triage         (opt-in demand-driven ordinary/core, same candidates & budget)
Plus separately reported equivalence-only baseline:
  6. smt_xor_only                 (incremental QF_BV full-formula XOR with guard inclusion)
"""
import argparse
from collections import Counter
from copy import deepcopy
import gzip
from hashlib import sha256
import json
from pathlib import Path
import platform
import statistics
import sys
import time

import z3

from egg_demand_proof import (
    INITIAL_SAMPLES,
    MAX_DEMAND_ROUNDS,
    SAMPLE_SEED,
    SpeculativeCoreSession,
    certify_candidate,
    generate_samples,
    invoke_planner,
    plan_payload,
    promote_egg_candidate_proof,
    promote_ordinary_candidate_core,
    propose_candidates,
)
from egg_dependency_reuse import (
    CoreSession,
    CoreStore,
    FactAuthority,
    ScopedMemory,
    _core_check,
    require,
    targeted_lookup,
)
from egg_dependency_workload import ARCHIVE, LIVE_ARCHIVE, digest, plan
from egg_regression_check import PATTERN_RULES
from egg_regression_facts import SCOPE, SCHEMA_SHA256, _cache_key, context_id, prepare
from egg_regression_reuse import ProofStore, RULE_SHA256
from egg_regression_smt import (
    TYPE_SIGNATURE,
    IncrementalSMT,
    _canonical,
    _form,
    _record as _smt_record,
    _solver as _smt_solver,
    classify,
    fresh_compare,
)
from egg_txn_context import TIMEOUT_MS
from egg_txn_terms import evaluate_term, parse_term, z3_env, z3_term
from predicates import ROOT
from run_egg_dependencies import Arm as LegacyArm, _direction, _typed
from run_egg_regression import dump, graph_count, groups


BIDIRECTIONAL_ARMS = (
    "egg_dependency_triage",
    "ordinary_dependency_triage",
    "smt_subscope",
    "egg_demand_triage",
    "ordinary_lazy_triage",
)
EQUIVALENCE_ONLY_ARMS = ("smt_xor_only",)
ALL_ARMS = BIDIRECTIONAL_ARMS + EQUIVALENCE_ONLY_ARMS
M4_PROTOCOL = ROOT / "docs/m4_demand_driven_proof_protocol.md"
PROOF_BACKED_VIAS = frozenset({
    "identity",
    "native_proof",
    "demand_proof",
    "ordinary_core",
    "ordinary_lazy_core",
})


def _is_proof_backed(row):
    """Distinguish replayable proof-backed equivalence from solver-only equivalence."""
    if row["relation"] != "equivalent":
        return False
    via = row["via"]
    if via in PROOF_BACKED_VIAS:
        return True
    if via in ("history", "forest_history"):
        lookup = row["forest_lookup"] if via == "forest_history" else row["lookup"]
        edges = lookup.get("edges", [])
        if not edges:
            return lookup.get("status") == "identity"
        # An ordinary 'exact' edge is a solver-only exact-guard prefix, not a replayable core.
        return all(e.get("kind") != "exact" for e in edges)
    return False


def _event_typed_counts(fact_events):
    guard_m = sum(1 for e in fact_events if e["kind"] == "guard" and e["cache"] == "miss")
    dep_m = sum(1 for e in fact_events if e["kind"] == "dependency" and e["cache"] == "miss")
    full_m = sum(e["evidence"]["counts"]["cache_misses"] for e in fact_events if e["kind"] == "full_discovery")
    demand_m = sum(1 for e in fact_events if e["kind"] == "demand_obligation" and e["cache"] == "miss")
    return {
        "guard_typed_misses": guard_m,
        "dep_typed_misses": dep_m,
        "full_discovery_typed_misses": full_m,
        "demand_cert_typed_misses": demand_m,
        "fact_typed_misses": guard_m + dep_m + full_m + demand_m,
    }


def _failed_premises_from_events(fact_events):
    failed = []
    for e in fact_events:
        if e["kind"] in ("dependency", "demand_obligation") and e["status"] not in ("unsat",):
            failed.append({
                "kind": e["kind"],
                "status": e["status"],
                "typed_left": e["typed_left"],
                "typed_right": e["typed_right"],
                "guard": e.get("new_guard", e.get("guard")),
            })
    return failed


class IncrementalXorSMT:
    """Equivalence-only incremental QF_BV baseline solving G ∧ (L ⊕ R)."""

    def __init__(self, timeout_ms=TIMEOUT_MS):
        self.timeout_ms = timeout_ms
        self.env = z3_env()
        self._groups = {}
        self._guards = {}
        self._cache = {}
        self.counts = {
            "xor_calls": 0,
            "solver_checks": 0,
            "guard_checks": 0,
            "xor_checks": 0,
            "cache_hits": 0,
            "guard_cache_hits": 0,
            "solver_groups": 0,
        }

    def _group(self, guard):
        key = (TYPE_SIGNATURE, guard)
        if key not in self._groups:
            solver = _smt_solver(self.timeout_ms)
            solver.add(_form(self.env, guard))
            self._groups[key] = solver
            self.counts["solver_groups"] += 1
        return self._groups[key]

    def check_guard(self, guard):
        guard = _canonical(guard)
        key = (TYPE_SIGNATURE, guard)
        if key in self._guards:
            self.counts["guard_cache_hits"] += 1
            return deepcopy(self._guards[key])
        solver = self._group(guard)
        self.counts["guard_checks"] += 1
        self.counts["solver_checks"] += 1
        status = solver.check()
        receipt = _smt_record(solver, status, _form(self.env, guard), self.env, guard, self.timeout_ms)
        if status != z3.unknown:
            self._guards[key] = deepcopy(receipt)
        return receipt

    def check_xor(self, left, right, guard):
        left, right, guard = map(_canonical, (left, right, guard))
        self.counts["xor_calls"] += 1
        feasibility = self.check_guard(guard)
        if feasibility["status"] != "sat":
            rel = "infeasible" if feasibility["status"] == "unsat" else "unknown"
            return {"relation": rel, "guard_query": feasibility, "xor_query": None}
        pair_key = tuple(sorted((left, right)))
        key = (TYPE_SIGNATURE, guard, pair_key)
        if key in self._cache:
            self.counts["cache_hits"] += 1
            return {"relation": self._cache[key]["relation"], "guard_query": feasibility, "xor_query": deepcopy(self._cache[key]["xor_query"])}
        solver = self._group(guard)
        diff = z3.Xor(_form(self.env, left), _form(self.env, right))
        whole = z3.And(_form(self.env, guard), diff)
        solver.push()
        try:
            solver.add(diff)
            self.counts["xor_checks"] += 1
            self.counts["solver_checks"] += 1
            status = solver.check()
            smt2_expr = whole
            # Record witness and independently replay guard + XOR difference.
            receipt = _smt_record(solver, status, smt2_expr, self.env, guard, self.timeout_ms)
            if status == z3.sat:
                w = receipt["witness"]
                require(
                    evaluate_term(left, w) != evaluate_term(right, w),
                    "SMT XOR SAT witness failed independent concrete replay",
                )
        finally:
            solver.pop()
        rel = {"unsat": "equivalent", "sat": "not_equivalent"}.get(str(status), "unknown")
        if status != z3.unknown:
            self._cache[key] = {"relation": rel, "xor_query": deepcopy(receipt)}
        return {"relation": rel, "guard_query": feasibility, "xor_query": receipt}


class XorOnlyArm:
    """Separately tracked equivalence-only baseline (not 4-way directional)."""

    def __init__(self):
        self.name = "smt_xor_only"
        self.task_contract = "equivalence_only"
        self.solver = IncrementalXorSMT()
        self.memory = ScopedMemory(True)
        self.rows = []
        self.group_stats = []
        self.wall = 0.0

    def group(self, batch):
        t0 = time.perf_counter()
        before_checks = self.solver.counts["solver_checks"]
        guard = batch[0]["guard"]
        feasibility = self.solver.check_guard(guard)
        rows = []
        for c in batch:
            if feasibility["status"] != "sat":
                rec = {"relation": "infeasible" if feasibility["status"] == "unsat" else "unknown", "via": "guard"}
            else:
                route = self.memory.lookup(c, audit=False)
                if route is not None:
                    via = (
                        "identity"
                        if not route
                        else "same_scope"
                        if all(self.memory.entries[i]["guard"] == guard for i in route)
                        else "subscope"
                    )
                    rec = {"relation": "equivalent", "via": via, "path": route}
                else:
                    res = self.solver.check_xor(c["left"], c["right"], guard)
                    rec = {"relation": res["relation"], "via": "smt_xor", "xor": res}
                    if res["relation"] == "equivalent":
                        self.memory.add(c)
            rec["proof_backed"] = (rec["via"] == "identity")
            rec["solver_only_equivalent"] = (rec["relation"] == "equivalent" and not rec["proof_backed"])
            rows.append({"id": c["id"], **rec})
        dt = time.perf_counter() - t0
        self.wall += dt
        delta_checks = self.solver.counts["solver_checks"] - before_checks
        self.group_stats.append({
            "guard": guard,
            "request_ids": [c["id"] for c in batch],
            "typed_checks": delta_checks,
            "wall_seconds": dt,
            "native_calls": 0,
            "failed_premises": [],
        })
        for c, r in zip(batch, rows, strict=True):
            self.rows.append((c, r))
        return {"feasibility": feasibility, "rows": rows, "group_wall_seconds": dt, "group_typed_checks": delta_checks}

    def summary(self):
        rows = self.rows
        def expected_eq_only(rel):
            if rel in ("equivalent", "infeasible", "unknown"):
                return rel
            return "not_equivalent"

        equivalents = [(c, r) for c, r in rows if c["expected_relation"] == "equivalent" and c["left"] != c["right"]]
        return {
            "task_contract": self.task_contract,
            "requests": len(rows),
            "correct": sum(expected_eq_only(c["expected_relation"]) == r["relation"] for c, r in rows),
            "false_equivalent": sum(c["expected_relation"] != "equivalent" and r["relation"] == "equivalent" for c, r in rows),
            "infeasible_as_equivalent": sum(c["expected_relation"] == "infeasible" and r["relation"] == "equivalent" for c, r in rows),
            "via": dict(Counter(r["via"] for _, r in rows)),
            "nonidentity_equivalent": len(equivalents),
            "nonidentity_equivalent_proof_backed": 0,
            "nonidentity_equivalent_solver_only": sum(r["solver_only_equivalent"] for _, r in equivalents),
            "all_typed_checks": self.solver.counts["solver_checks"],
            "fact_typed_checks": 0,
            "typed_solver_counts": dict(self.solver.counts),
            "native_graph_counts": {},
            "store_entries": len(self.memory.entries),
            "wall_seconds": self.wall,
            "group_stats": self.group_stats,
        }


class DemandArm:
    """Opt-in demand-driven Egg or ordinary-lazy comparator with matched candidates & budget."""

    def __init__(self, name, planner_binary, *, max_demand_rounds=MAX_DEMAND_ROUNDS, initial_samples=INITIAL_SAMPLES):
        require(name in ("egg_demand_triage", "ordinary_lazy_triage"), f"unsupported demand arm {name}")
        self.name = name
        self.task_contract = "directional_classification"
        self.ordinary = (name == "ordinary_lazy_triage")
        self.triage = True
        self.planner_binary = planner_binary
        self.max_demand_rounds = max_demand_rounds
        self.initial_samples = initial_samples
        self.solver = IncrementalSMT()
        self.authority = FactAuthority()
        self.boolean = Counter()
        self.graphs = Counter()
        self.timing = Counter()
        self.demand_counts = Counter()
        self.store = CoreStore(self.boolean) if self.ordinary else ProofStore()
        self.rows = []
        self.group_stats = []
        self.wall = 0.0

    def _run_egg_demand(self, prepared, guard, feasibility, source_ids, pending, triaged, samples):
        """Demand-driven candidate planning + exact-width certification + independent replay."""
        by_id = {v: k for k, v in source_ids.items()}
        banned = set()
        certified_by_cand = {}
        rounds_log = []
        verdicts = {}
        active = list(pending)

        for round_idx in range(1, self.max_demand_rounds + 1):
            if not active:
                break
            t_cand = time.perf_counter()
            candidates = propose_candidates(prepared, guard, samples, self.authority, banned=banned)
            self.timing[self.name + "_candidate_gen"] += time.perf_counter() - t_cand
            cand_by_name = {c["name"]: c for c in candidates}

            pairs = {}
            for c in active:
                pair = (source_ids[c["left"]], source_ids[c["right"]])
                require(pair[0] != pair[1], "identity must not enter demand planner")
                pairs.setdefault(frozenset(pair), pair)
            ordered_pairs = list(pairs.values())
            req = plan_payload(prepared, guard, source_ids, ordered_pairs, candidates)
            graph, parsed = invoke_planner(req, self.planner_binary, self.timing, self.name)
            self.graphs["graphs"] += 1
            self.graphs["requested_pairs"] += len(parsed)
            if graph is not None:
                self.graphs["enodes_sum"] += graph["enodes"]
                self.graphs["iterations_sum"] += graph["iterations"]
                self.graphs["targets_sum"] += len(graph["targets"])
                self.graphs["stop_" + graph["stop_reason"].split("(")[1]] += 1
            else:
                self.graphs["timeout"] += 1

            round_record = {
                "round": round_idx,
                "candidate_count": len(candidates),
                "payload": req,
                "graph": graph,
                "pair_outcomes": {},
                "failed_candidates": [],
                "certified_candidates": [],
            }
            next_active = []
            any_sat_refuted = False
            # Map each unique unordered pair to its candidate outcome once.
            pair_decisions = {}
            for pair in ordered_pairs:
                plan_rec = parsed[pair]
                if not plan_rec["merged"]:
                    pair_decisions[pair] = ("unmerged", plan_rec)
                    continue
                used_cands = plan_rec["used_candidate_rules"]
                all_ok = True
                failed_here = []
                t_cert = time.perf_counter()
                for cname in used_cands:
                    if cname in certified_by_cand:
                        continue
                    cand = cand_by_name[cname]
                    status, cert_tuple, witness, _ = certify_candidate(self.authority, guard, prepared, cand)
                    if status == "unsat":
                        certified_by_cand[cname] = cert_tuple
                        round_record["certified_candidates"].append(cname)
                    else:
                        all_ok = False
                        banned.add((cand["typed_left"], cand["typed_right"]))
                        failed_here.append({"cand_name": cname, "status": status, "typed_left": cand["typed_left"], "typed_right": cand["typed_right"]})
                        round_record["failed_candidates"].append(failed_here[-1])
                        if status == "sat":
                            any_sat_refuted = True
                            if witness is not None:
                                samples.append(witness)
                self.timing[self.name + "_demand_cert"] += time.perf_counter() - t_cert

                if all_ok:
                    t_rep = time.perf_counter()
                    proof_id, certified_proof, _ = promote_egg_candidate_proof(
                        by_id[pair[0]],
                        by_id[pair[1]],
                        guard,
                        feasibility,
                        prepared,
                        plan_rec,
                        certified_by_cand,
                        self.store,
                    )
                    self.timing[self.name + "_replay"] += time.perf_counter() - t_rep
                    self.graphs["proved_pairs"] += 1
                    self.graphs["checked_steps"] += len(certified_proof["steps"])
                    pair_decisions[pair] = ("proved", (proof_id, certified_proof, round_idx))
                    round_record["pair_outcomes"][f"{pair[0]}:{pair[1]}"] = {"status": "certified_proved", "proof_id": proof_id, "used_candidates": used_cands}
                else:
                    pair_decisions[pair] = ("refuted", failed_here)
                    round_record["pair_outcomes"][f"{pair[0]}:{pair[1]}"] = {"status": "candidate_refuted", "failed": failed_here}

            for c in active:
                pair = pairs[frozenset((source_ids[c["left"]], source_ids[c["right"]]))]
                kind, data = pair_decisions[pair]
                if kind == "proved":
                    proof_id, certified_proof, r_idx = data
                    verdicts[c["id"]] = {
                        "relation": "equivalent",
                        "via": "demand_proof",
                        "proof": certified_proof,
                        "proof_id": proof_id,
                        "graph_pair": list(pair),
                        "demand_round": r_idx,
                    }
                elif kind == "refuted":
                    next_active.append(c)
                else:
                    # Unmerged pair: if saturated_miss (all true facts already present), no retry can help.
                    # If limited and a spurious rule was just refuted, allow retry within budget.
                    if data["status"] == "limited" and any_sat_refuted:
                        next_active.append(c)
                    else:
                        verdicts[c["id"]] = self._fallback_egg(c, data, pair, triaged, round_idx)

            rounds_log.append(round_record)
            self.demand_counts["demand_rounds_total"] += 1
            active = next_active

        # Budget exhausted for any still-active pairs -> safe complete typed directional SMT fallback.
        for c in active:
            self.demand_counts["budget_exhausted_fallbacks"] += 1
            pair = (source_ids[c["left"]], source_ids[c["right"]])
            verdicts[c["id"]] = self._fallback_egg(
                c,
                {"proved": False, "steps": [], "status": "demand_budget_exhausted", "stop": None, "used_ground_rules": []},
                pair,
                triaged,
                self.max_demand_rounds,
            )

        return verdicts, rounds_log

    def _fallback_egg(self, case, plan_data, pair, triaged, round_idx):
        t0 = time.perf_counter()
        result = triaged.get(case["id"])
        if result is None or result["relation"] == "unknown":
            result = _typed(self.solver, case)
        self.timing[self.name + "_fallback"] += time.perf_counter() - t0
        self.demand_counts["typed_fallbacks"] += 1
        return {
            "relation": result["relation"],
            "via": "typed_fallback",
            "proof": {
                "proved": False,
                "steps": [],
                "status": plan_data.get("status", "unproved"),
                "stop": plan_data.get("stop"),
                "used_ground_rules": [],
            },
            "proof_id": None,
            "graph_pair": list(pair),
            "smt": result,
            "demand_round": round_idx,
        }

    def _run_ordinary_lazy(self, prepared, guard, feasibility, pending, triaged, samples):
        """Demand-driven ordinary/core with exact same candidate source and round budget."""
        banned = set()
        certified_by_cand = {}
        rounds_log = []
        verdicts = {}
        active = list(pending)

        for round_idx in range(1, self.max_demand_rounds + 1):
            if not active:
                break
            t_cand = time.perf_counter()
            candidates = propose_candidates(prepared, guard, samples, self.authority, banned=banned)
            self.timing[self.name + "_candidate_gen"] += time.perf_counter() - t_cand
            cand_by_name = {c["name"]: c for c in candidates}

            t_plan = time.perf_counter()
            session = SpeculativeCoreSession(prepared, candidates, self.boolean)
            self.timing[self.name + "_plan"] += time.perf_counter() - t_plan

            round_record = {
                "round": round_idx,
                "candidate_count": len(candidates),
                "pair_outcomes": {},
                "failed_candidates": [],
                "certified_candidates": [],
            }
            next_active = []
            for c in active:
                t_plan = time.perf_counter()
                spec_core = session.plan_pair(c["left"], c["right"])
                self.timing[self.name + "_plan"] += time.perf_counter() - t_plan

                if all(item["status"] == "unsat" for item in spec_core.values()):
                    used_cands = sorted(set(spec_core["old_only"]["core"]) | set(spec_core["new_only"]["core"]))
                    all_ok = True
                    failed_here = []
                    t_cert = time.perf_counter()
                    for cname in used_cands:
                        if cname in certified_by_cand:
                            continue
                        cand = cand_by_name[cname]
                        status, cert_tuple, witness, _ = certify_candidate(self.authority, guard, prepared, cand)
                        if status == "unsat":
                            certified_by_cand[cname] = cert_tuple
                            round_record["certified_candidates"].append(cname)
                        else:
                            all_ok = False
                            banned.add((cand["typed_left"], cand["typed_right"]))
                            failed_here.append({"cand_name": cname, "status": status, "typed_left": cand["typed_left"], "typed_right": cand["typed_right"]})
                            round_record["failed_candidates"].append(failed_here[-1])
                            if status == "sat" and witness is not None:
                                samples.append(witness)
                    self.timing[self.name + "_demand_cert"] += time.perf_counter() - t_cert

                    if all_ok:
                        t_rep = time.perf_counter()
                        proof_id, rebound_core, _ = promote_ordinary_candidate_core(
                            c, guard, feasibility, prepared, spec_core, certified_by_cand, self.store
                        )
                        self.timing[self.name + "_replay"] += time.perf_counter() - t_rep
                        verdicts[c["id"]] = {
                            "relation": "equivalent",
                            "via": "ordinary_lazy_core",
                            "core": rebound_core,
                            "proof_id": proof_id,
                            "demand_round": round_idx,
                        }
                        round_record["pair_outcomes"][c["id"]] = {"status": "certified_core", "proof_id": proof_id, "used_candidates": used_cands}
                    else:
                        next_active.append(c)
                        round_record["pair_outcomes"][c["id"]] = {"status": "candidate_refuted", "failed": failed_here}
                else:
                    # Propositional implication fails even with all speculative candidates -> immediate safe fallback.
                    verdicts[c["id"]] = self._fallback_ordinary(c, prepared, spec_core, certified_by_cand, triaged, round_idx)
                    round_record["pair_outcomes"][c["id"]] = {"status": "propositional_miss_fallback"}

            rounds_log.append(round_record)
            self.demand_counts["demand_rounds_total"] += 1
            active = next_active

        for c in active:
            self.demand_counts["budget_exhausted_fallbacks"] += 1
            verdicts[c["id"]] = self._fallback_ordinary(
                c,
                prepared,
                {"old_only": {"status": "unknown", "core": []}, "new_only": {"status": "unknown", "core": []}},
                certified_by_cand,
                triaged,
                self.max_demand_rounds,
            )

        return verdicts, rounds_log

    def _fallback_ordinary(self, case, prepared, spec_core, certified_by_cand, triaged, round_idx):
        t0 = time.perf_counter()
        self.demand_counts["typed_fallbacks"] += 1
        if case["id"] in triaged and triaged[case["id"]]["relation"] == "equivalent":
            ident = self.store.add_exact(case)
            self.timing[self.name + "_fallback"] += time.perf_counter() - t0
            return {
                "relation": "equivalent",
                "via": "typed_fallback",
                "core": spec_core,
                "typed_directions": {},
                "proof_id": ident,
                "demand_round": round_idx,
            }
        indexed = dict(zip(prepared["sources"], prepared["abstracts"], strict=True))
        abstracts = [indexed[case["left"]], indexed[case["right"]]]
        directions = {}
        statuses = {}
        for direction, a, b in (("old_only", case["left"], case["right"]), ("new_only", case["right"], case["left"])):
            # Only trust a propositional UNSAT direction if 100% of its core assumptions are already certified UNSAT
            # (e.g., empty core [] = pure propositional tautology), independently verified by _core_check.
            dir_core = spec_core[direction]["core"]
            if spec_core[direction]["status"] == "unsat" and all(cn in certified_by_cand for cn in dir_core):
                rows = [certified_by_cand[cn][0] for cn in dir_core]
                require(_core_check(abstracts, rows, direction) == "unsat", "certified directional core replay failed")
                statuses[direction] = "unsat"
            else:
                rec = _direction(self.solver, a, b, case["guard"])
                directions[direction] = rec
                statuses[direction] = rec["direction"]["status"]
        relation = classify(statuses["old_only"], statuses["new_only"])
        ident = self.store.add_exact(case) if relation == "equivalent" else None
        self.timing[self.name + "_fallback"] += time.perf_counter() - t0
        return {
            "relation": relation,
            "via": "typed_fallback",
            "core": spec_core,
            "typed_directions": directions,
            "proof_id": ident,
            "demand_round": round_idx,
        }

    def group(self, batch):
        t0 = time.perf_counter()
        before_solver = self.solver.counts["solver_checks"]
        before_graphs = self.graphs["graphs"]
        guard = batch[0]["guard"]
        authority = self.authority
        authority.start_group()
        sources = list(dict.fromkeys(s for c in batch for s in (c["left"], c["right"])))
        prepared = prepare(sources)
        source_ids = {s: f"t{i:03}" for i, s in enumerate(sources)}

        feasibility = authority.feasibility(guard)
        if feasibility["status"] != "sat":
            rel = "infeasible" if feasibility["status"] == "unsat" else "unknown"
            rows = [{"id": c["id"], "relation": rel, "via": "guard", "proof_backed": False, "solver_only_equivalent": False} for c in batch]
            dt = time.perf_counter() - t0
            self.wall += dt
            fc = _event_typed_counts(authority.events)
            self.group_stats.append({
                "guard": guard,
                "request_ids": [c["id"] for c in batch],
                **fc,
                "solver_typed_checks": self.solver.counts["solver_checks"] - before_solver,
                "typed_checks": fc["fact_typed_misses"] + (self.solver.counts["solver_checks"] - before_solver),
                "native_calls": 0,
                "demand_rounds": 0,
                "failed_premises": [],
                "wall_seconds": dt,
            })
            for c, r in zip(batch, rows, strict=True):
                self.rows.append((c, r))
            return {"prepared": prepared, "feasibility": feasibility, "fact_events": authority.events, "demand_rounds": [], "rows": rows}

        initial = {}
        verdicts = {}
        for c in batch:
            lookup = targeted_lookup(
                self.store,
                authority,
                c["left"],
                c["right"],
                guard,
                prepared,
                True,
                kind="ordinary" if self.ordinary else "egg",
            )
            initial[c["id"]] = lookup
            if lookup["proved"]:
                verdicts[c["id"]] = {
                    "relation": "equivalent",
                    "via": "identity" if lookup["status"] == "identity" else "history",
                    "history_scope": lookup["status"] if lookup["status"] != "identity" else None,
                }

        pending = [c for c in batch if c["id"] not in verdicts]
        triaged = {}
        if self.triage:
            for c in pending:
                if any(b["status"] == "sat" for b in initial[c["id"]]["blocked"]):
                    result = _typed(self.solver, c)
                    triaged[c["id"]] = result
                    if result["relation"] in ("strengthened", "weakened", "incomparable"):
                        verdicts[c["id"]] = {"relation": result["relation"], "via": "triage_typed"}
            pending = [c for c in pending if c["id"] not in verdicts]

        rounds_log = []
        if pending:
            t_samp = time.perf_counter()
            samples = generate_samples(guard, prepared, count=self.initial_samples, seed=SAMPLE_SEED)
            self.timing[self.name + "_sample_gen"] += time.perf_counter() - t_samp
            if self.ordinary:
                new_verdicts, rounds_log = self._run_ordinary_lazy(prepared, guard, feasibility, pending, triaged, samples)
            else:
                new_verdicts, rounds_log = self._run_egg_demand(prepared, guard, feasibility, source_ids, pending, triaged, samples)
            verdicts.update(new_verdicts)

        rows = []
        for c in batch:
            row = {
                "id": c["id"],
                **verdicts[c["id"]],
                "lookup": initial[c["id"]],
                **({"triage": triaged[c["id"]]} if c["id"] in triaged else {}),
            }
            row["proof_backed"] = _is_proof_backed(row)
            row["solver_only_equivalent"] = (row["relation"] == "equivalent" and not row["proof_backed"])
            rows.append(row)

        dt = time.perf_counter() - t0
        self.wall += dt
        fc = _event_typed_counts(authority.events)
        solver_delta = self.solver.counts["solver_checks"] - before_solver
        self.group_stats.append({
            "guard": guard,
            "request_ids": [c["id"] for c in batch],
            **fc,
            "solver_typed_checks": solver_delta,
            "typed_checks": fc["fact_typed_misses"] + solver_delta,
            "native_calls": self.graphs["graphs"] - before_graphs,
            "demand_rounds": len(rounds_log),
            "failed_premises": _failed_premises_from_events(authority.events),
            "wall_seconds": dt,
        })
        for c, r in zip(batch, rows, strict=True):
            self.rows.append((c, r))
        return {
            "prepared": prepared,
            "feasibility": feasibility,
            "fact_events": authority.events,
            "demand_rounds": rounds_log,
            "rows": rows,
        }

    def summary(self):
        rows = self.rows
        facts = dict(self.authority.counts)
        primitive = sum(facts.get(k, 0) for k in ("guard_misses", "full_misses", "dependency_misses", "demand_misses"))
        equivalents = [(c, r) for c, r in rows if c["expected_relation"] == "equivalent" and c["left"] != c["right"]]
        reuse = [r for _, r in rows if r["via"] in ("history", "forest_history")]
        return {
            "task_contract": self.task_contract,
            "requests": len(rows),
            "correct": sum(c["expected_relation"] == r["relation"] for c, r in rows),
            "false_equivalent": sum(c["expected_relation"] != "equivalent" and r["relation"] == "equivalent" for c, r in rows),
            "infeasible_as_equivalent": sum(c["expected_relation"] == "infeasible" and r["relation"] == "equivalent" for c, r in rows),
            "via": dict(Counter(r["via"] for _, r in rows)),
            "nonidentity_equivalent": len(equivalents),
            "nonidentity_equivalent_proof_backed": sum(r["proof_backed"] for _, r in equivalents),
            "nonidentity_equivalent_solver_only": sum(r["solver_only_equivalent"] for _, r in equivalents),
            "nonidentity_equivalent_without_full_target_solver": sum(
                r["via"] not in ("typed_smt", "typed_fallback") and "triage" not in r for _, r in equivalents
            ),
            "history_scope": dict(Counter(r["history_scope"] for r in reuse)),
            "first_lookup_status": dict(Counter(r["lookup"]["status"] for _, r in rows if "lookup" in r)),
            "typed_solver_counts": dict(self.solver.counts),
            "fact_counts": facts,
            "demand_counts": dict(self.demand_counts),
            "boolean_checks": dict(self.boolean),
            "native_graph_counts": dict(self.graphs),
            "fact_typed_checks": primitive,
            "all_typed_checks": primitive + self.solver.counts["solver_checks"],
            "store_entries": len(self.store.entries),
            "store_dependency_count": sum(len(r.get("dependencies", [])) for r in self.store.entries.values()),
            "triage_checked": sum("triage" in r for _, r in rows),
            "triage_relation_counts": dict(Counter(r["triage"]["relation"] for _, r in rows if "triage" in r)),
            "triage_discharge": sum(r["via"] == "triage_typed" for _, r in rows),
            "wall_seconds": self.wall,
            "timing_breakdown": dict(self.timing),
            "group_stats": self.group_stats,
        }


class InstrumentedLegacyArm:
    """Thin telemetry wrapper around unmodified run_egg_dependencies.Arm."""

    def __init__(self, name, legacy_binary):
        self.name = name
        self.task_contract = "directional_classification"
        self.inner = LegacyArm(name, legacy_binary)
        self.group_stats = []

    @property
    def store(self):
        return self.inner.store

    @property
    def memory(self):
        return self.inner.memory

    @property
    def rows(self):
        return self.inner.rows

    def group(self, batch):
        before_wall = self.inner.wall
        before_solver = self.inner.solver.counts["solver_checks"]
        before_graphs = self.inner.graphs["graphs"]
        result = self.inner.group(batch, replay=None)
        dt = self.inner.wall - before_wall
        solver_delta = self.inner.solver.counts["solver_checks"] - before_solver
        if self.inner.authority is not None:
            fc = _event_typed_counts(result["fact_events"])
            failed = _failed_premises_from_events(result["fact_events"])
        else:
            fc = {"guard_typed_misses": 0, "dep_typed_misses": 0, "full_discovery_typed_misses": 0, "demand_cert_typed_misses": 0, "fact_typed_misses": 0}
            failed = []
        for r in result["rows"]:
            r["proof_backed"] = _is_proof_backed(r)
            r["solver_only_equivalent"] = (r["relation"] == "equivalent" and not r["proof_backed"])
        self.group_stats.append({
            "guard": batch[0]["guard"],
            "request_ids": [c["id"] for c in batch],
            **fc,
            "solver_typed_checks": solver_delta,
            "typed_checks": fc["fact_typed_misses"] + solver_delta,
            "native_calls": self.inner.graphs["graphs"] - before_graphs,
            "demand_rounds": 0,
            "failed_premises": failed,
            "wall_seconds": dt,
        })
        return result

    def summary(self):
        base = self.inner.summary()
        rows = self.inner.rows
        equivalents = [(c, r) for c, r in rows if c["expected_relation"] == "equivalent" and c["left"] != c["right"]]
        base["task_contract"] = self.task_contract
        base["infeasible_as_equivalent"] = sum(
            c["expected_relation"] == "infeasible" and r["relation"] == "equivalent" for c, r in rows
        )
        base["nonidentity_equivalent_proof_backed"] = sum(_is_proof_backed(r) for _, r in equivalents)
        base["nonidentity_equivalent_solver_only"] = sum(
            r["relation"] == "equivalent" and not _is_proof_backed(r) for _, r in equivalents
        )
        base["group_stats"] = self.group_stats
        return base


def _make_arm(name, legacy_binary, planner_binary):
    if name in ("egg_demand_triage", "ordinary_lazy_triage"):
        return DemandArm(name, planner_binary)
    if name == "smt_xor_only":
        return XorOnlyArm()
    return InstrumentedLegacyArm(name, legacy_binary)


def _strip_timings(summary):
    """Strip timing fields so repeat determinism can be asserted strictly."""
    def clean(obj):
        if isinstance(obj, dict):
            return {
                k: clean(v)
                for k, v in obj.items()
                if k not in ("wall_seconds", "native_timing", "timing_breakdown", "group_wall_seconds")
            }
        if isinstance(obj, list):
            return [clean(x) for x in obj]
        return obj
    return clean(summary)


def _quartiles(values):
    vals = sorted(values)
    n = len(vals)
    med = statistics.median(vals)
    if n >= 4:
        qs = statistics.quantiles(vals, n=4, method="inclusive")
        q1, q3 = qs[0], qs[2]
    else:
        q1, q3 = vals[0], vals[-1]
    return {
        "n": n,
        "median": med,
        "q1": q1,
        "q3": q3,
        "iqr": q3 - q1,
        "min": vals[0],
        "max": vals[-1],
        "samples": list(values),
    }


def _cold_warm_split(group_stats):
    """Split group 1 (cold start) vs remaining groups (warm / subsequent)."""
    cold = group_stats[0]["typed_checks"] if group_stats else 0
    warm = sum(g["typed_checks"] for g in group_stats[1:]) if len(group_stats) > 1 else 0
    return {"cold_group1_typed_checks": cold, "subsequent_groups_typed_checks": warm}


def run(
    archive,
    live_archive,
    legacy_binary,
    planner_binary,
    output,
    *,
    workloads=("portfolio-09", "ladder"),
    repeats=5,
    arms=ALL_ARMS,
    custom_suites=None,
    protocol_path=M4_PROTOCOL,
):
    archive = Path(archive)
    live_archive = Path(live_archive)
    legacy_binary = Path(legacy_binary).resolve(strict=True)
    planner_binary = Path(planner_binary).resolve(strict=True)
    output = Path(output)
    require(repeats >= 1, "repeats must be >= 1")
    output.mkdir(parents=True, exist_ok=False)

    t_src = time.perf_counter()
    if custom_suites is not None:
        selected = custom_suites
    else:
        all_suites = plan(archive, live_archive)
        selected = {}
        for wl in workloads:
            require(wl in all_suites, f"unknown workload {wl!r}")
            selected[wl] = all_suites[wl]
    source_seconds = time.perf_counter() - t_src

    proto = {
        "schema": 1,
        "protocol_path": str(protocol_path.relative_to(ROOT)) if protocol_path.is_relative_to(ROOT) else str(protocol_path),
        "protocol_sha256": digest(protocol_path),
        "archive_sha256": digest(archive) if archive.exists() else None,
        "live_archive_sha256": digest(live_archive) if live_archive.exists() else None,
        "legacy_binary_sha256": digest(legacy_binary),
        "planner_binary_sha256": digest(planner_binary),
        "scope": SCOPE,
        "schema_sha256": SCHEMA_SHA256,
        "rule_sha256": RULE_SHA256,
        "rules": PATTERN_RULES,
        "arms": list(arms),
        "bidirectional_arms": [a for a in arms if a in BIDIRECTIONAL_ARMS],
        "equivalence_only_arms": [a for a in arms if a in EQUIVALENCE_ONLY_ARMS],
        "repeats": repeats,
        "initial_samples": INITIAL_SAMPLES,
        "sample_seed": SAMPLE_SEED,
        "max_demand_rounds": MAX_DEMAND_ROUNDS,
        "smt_timeout_ms": TIMEOUT_MS,
        "native_limits": {"iter_limit": 20, "node_limit": 20000, "time_limit_s": 5, "subprocess_timeout_s": 30},
        "environment": {
            "python": platform.python_version(),
            "z3": z3.get_version_string(),
            "platform": platform.platform(),
            "machine": platform.machine(),
        },
        "workloads": selected,
    }
    dump(output / "protocol.json", proto)

    # First pass (repeat 0): run full auditable receipt capture + independent oracle grading.
    # Subsequent passes (repeats 1..repeats-1): run interleaved with rotated arm order and verify identical non-timing outputs.
    arm_list = list(arms)
    wall_samples = {wl: {a: [] for a in arm_list} for wl in selected}
    repeat_order = []
    oracle_seconds = 0.0
    oracle_verdicts = {wl: {} for wl in selected}
    canonical_summaries = None
    canonical_stores = None
    per_request_rows = {wl: {a: [] for a in arm_list} for wl in selected}

    for rep in range(repeats):
        rotated = arm_list[rep % len(arm_list):] + arm_list[:rep % len(arm_list)]
        repeat_order.append({"repeat": rep, "arm_order": rotated})
        rep_summaries = {}
        rep_stores = {}

        stream = gzip.open(output / "groups.jsonl.gz", "wt", encoding="utf8") if rep == 0 else None
        try:
            for wl, cases in selected.items():
                arm_objs = {a: _make_arm(a, legacy_binary, planner_binary) for a in rotated}
                wl_groups = groups(cases)
                for group_index, (key, batch) in enumerate(wl_groups, 1):
                    record = {"workload": wl, "group": group_index, "key": list(key), "cases": batch, "arms": {}}
                    for name in rotated:
                        record["arms"][name] = arm_objs[name].group(batch)

                    # Evaluate independent fresh typed directional oracle strictly AFTER operational choices (on repeat 0).
                    if rep == 0:
                        record["oracles"] = []
                        for i, c in enumerate(batch):
                            t_o = time.perf_counter()
                            verdict = fresh_compare(c["left"], c["right"], c["guard"])
                            oracle_seconds += time.perf_counter() - t_o
                            require(verdict["relation"] == c["expected_relation"], f"frozen label mismatch {wl}/{c['id']}")
                            oracle_verdicts[wl][c["id"]] = verdict
                            record["oracles"].append(verdict)

                    # Grade every arm against the independent oracle.
                    for i, c in enumerate(batch):
                        verdict = oracle_verdicts[wl][c["id"]]
                        for name in rotated:
                            row = record["arms"][name]["rows"][i]
                            if name == "smt_xor_only":
                                expected_rel = verdict["relation"] if verdict["relation"] in ("equivalent", "infeasible", "unknown") else "not_equivalent"
                                require(row["relation"] == expected_rel, f"{name}: wrong eq-only classification {wl}/{c['id']}")
                            else:
                                require(row["relation"] == verdict["relation"], f"{name}: wrong classification {wl}/{c['id']}")
                            if verdict["relation"] != "equivalent":
                                require(row["relation"] != "equivalent", f"{name}: FALSE EQUIVALENCE ACCEPTED on {wl}/{c['id']}")
                            if verdict["relation"] == "infeasible":
                                require(row["relation"] == "infeasible", f"{name}: infeasible guard misclassified on {wl}/{c['id']}")

                    if rep == 0:
                        # Record per-request telemetry cleanly.
                        for name in arm_list:
                            gstat = arm_objs[name].group_stats[-1]
                            for i, c in enumerate(batch):
                                row = record["arms"][name]["rows"][i]
                                per_request_rows[wl][name].append({
                                    "id": c["id"],
                                    "group": group_index,
                                    "round": c["round"],
                                    "property": c["property"],
                                    "guard": c["guard"],
                                    "expected_relation": c["expected_relation"],
                                    "relation": row["relation"],
                                    "via": row["via"],
                                    "proof_backed": row["proof_backed"],
                                    "solver_only_equivalent": row["solver_only_equivalent"],
                                    "proof_id": row.get("proof_id"),
                                    "lookup_status": row.get("lookup", {}).get("status"),
                                    "group_typed_checks": gstat["typed_checks"],
                                    "group_fact_typed_misses": gstat.get("fact_typed_misses", 0),
                                    "group_demand_cert_misses": gstat.get("demand_cert_typed_misses", 0),
                                    "group_full_discovery_misses": gstat.get("full_discovery_typed_misses", 0),
                                    "group_dep_misses": gstat.get("dep_typed_misses", 0),
                                    "group_guard_misses": gstat.get("guard_typed_misses", 0),
                                    "group_solver_checks": gstat.get("solver_typed_checks", gstat["typed_checks"]),
                                    "group_native_calls": gstat["native_calls"],
                                    "group_demand_rounds": gstat.get("demand_rounds", 0),
                                    "group_failed_premises": gstat["failed_premises"],
                                    "fallback_used": row["via"] in ("typed_fallback", "typed_smt"),
                                    "group_wall_seconds": gstat["wall_seconds"],
                                })
                        stream.write(json.dumps(record, sort_keys=True, separators=(",", ":")) + "\n")
                        stream.flush()

                rep_summaries[wl] = {a: arm_objs[a].summary() for a in arm_list}
                rep_stores[wl] = {
                    a: (arm_objs[a].memory.entries if getattr(arm_objs[a], "memory", None) is not None else arm_objs[a].store.entries)
                    for a in arm_list
                }
                for a in arm_list:
                    wall_samples[wl][a].append(rep_summaries[wl][a]["wall_seconds"])
        finally:
            if stream is not None:
                stream.close()

        if rep == 0:
            canonical_summaries = rep_summaries
            canonical_stores = rep_stores
        else:
            require(
                _strip_timings(rep_summaries) == _strip_timings(canonical_summaries),
                f"repeat {rep}: non-timing operational counts diverged from repeat 0",
            )
            require(
                rep_stores == canonical_stores,
                f"repeat {rep}: final stores diverged from repeat 0",
            )
        print(f"repeat {rep + 1}/{repeats} complete (order={rotated})", flush=True)

    timing_stats = {
        wl: {a: _quartiles(wall_samples[wl][a]) for a in arm_list}
        for wl in selected
    }
    cold_warm = {
        wl: {a: _cold_warm_split(canonical_summaries[wl][a]["group_stats"]) for a in arm_list}
        for wl in selected
    }

    # Gate checks against current Egg baseline.
    gates = {}
    for wl in selected:
        base_egg = canonical_summaries[wl].get("egg_dependency_triage")
        dem_egg = canonical_summaries[wl].get("egg_demand_triage")
        ord_lazy = canonical_summaries[wl].get("ordinary_lazy_triage")
        wl_gate = {
            "all_arms_100pct_oracle_match": all(
                canonical_summaries[wl][a]["correct"] == canonical_summaries[wl][a]["requests"] for a in arm_list
            ),
            "zero_false_equivalent": all(canonical_summaries[wl][a]["false_equivalent"] == 0 for a in arm_list),
            "zero_infeasible_as_equivalent": all(canonical_summaries[wl][a]["infeasible_as_equivalent"] == 0 for a in arm_list),
        }
        if base_egg and dem_egg:
            wl_gate["egg_demand_preserves_proof_coverage"] = (
                dem_egg["nonidentity_equivalent_proof_backed"] >= base_egg["nonidentity_equivalent_proof_backed"]
            )
            wl_gate["egg_demand_cold_typed_reduction"] = (
                cold_warm[wl]["egg_demand_triage"]["cold_group1_typed_checks"]
                < cold_warm[wl]["egg_dependency_triage"]["cold_group1_typed_checks"]
            )
            wl_gate["egg_demand_total_typed_reduction"] = (
                dem_egg["all_typed_checks"] < base_egg["all_typed_checks"]
            )
            wl_gate["egg_demand_median_wall_faster_than_egg_dep"] = (
                timing_stats[wl]["egg_demand_triage"]["median"] < timing_stats[wl]["egg_dependency_triage"]["median"]
            )
        if ord_lazy and dem_egg:
            wl_gate["ordinary_lazy_matches_or_beats_egg_demand_typed"] = (
                ord_lazy["all_typed_checks"] <= dem_egg["all_typed_checks"]
            )
            wl_gate["ordinary_lazy_matches_or_beats_egg_demand_wall"] = (
                timing_stats[wl]["ordinary_lazy_triage"]["median"] <= timing_stats[wl]["egg_demand_triage"]["median"]
            )
        gates[wl] = wl_gate

    summary = {
        "complete": True,
        "new_api_calls": 0,
        "repeats": repeats,
        "repeat_order": repeat_order,
        "requests": sum(len(v) for v in selected.values()),
        "groups": sum(len(groups(v)) for v in selected.values()),
        "source_validation_seconds": source_seconds,
        "offline_oracle_seconds": oracle_seconds,
        "workloads": canonical_summaries,
        "cold_warm_typed_split": cold_warm,
        "interleaved_wall_seconds": timing_stats,
        "gates": gates,
        "scope": "M4 offline demand-driven proof construction on free typed two-state monitor snapshots; no paid API or RTL mutation.",
    }
    dump(output / "stores.json", canonical_stores)
    dump(output / "per_request.json", per_request_rows)
    dump(output / "summary.json", summary)
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, default=ARCHIVE)
    parser.add_argument("--live-archive", type=Path, default=LIVE_ARCHIVE)
    parser.add_argument("--legacy-binary", type=Path, required=True)
    parser.add_argument("--planner-binary", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--workloads", type=str, default="portfolio-09,ladder")
    parser.add_argument("--repeats", type=int, default=5)
    args = parser.parse_args()
    wls = tuple(w.strip() for w in args.workloads.split(",") if w.strip())
    run(
        args.archive,
        args.live_archive,
        args.legacy_binary,
        args.planner_binary,
        args.output,
        workloads=wls,
        repeats=args.repeats,
    )
