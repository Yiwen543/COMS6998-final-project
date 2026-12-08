"""Dependency-aware explanation selection and matched ordinary UNSAT-core minimization.

Uses strictly static per-variable unsigned bit-vector domain specificity
(exact interval intersection over declared bit widths) with ZERO knowledge of
future guards or grading oracles. All speculative candidate proofs/cores remain
strictly isolated until every used dependency is certified UNSAT under the
active feasible guard and independently replayed.
"""
from collections import defaultdict
import math

from egg_demand_proof import (
    MAX_DEMAND_ROUNDS,
    SpeculativeCoreSession,
    certify_candidate,
    parse_candidate_plan,
    plan_payload,
    promote_egg_candidate_proof,
    promote_ordinary_candidate_core,
    propose_candidates,
)
from egg_dependency_reuse import require
from egg_txn_terms import BV_WIDTHS as TXN_BV_WIDTHS, parse_term as txn_parse_term


MAX_SELECT_PROBES = 4


def _single_var_intervals(parsed_atom, truth_val, bv_widths):
    """Return (var_name, sorted disjoint inclusive intervals) for a 1-var BV comparison, else None."""
    if not isinstance(parsed_atom, tuple) or len(parsed_atom) != 3:
        return None
    op, a, b = parsed_atom
    if isinstance(a, str) and a in bv_widths and type(b) is int:
        var, k = a, b
    elif isinstance(b, str) and b in bv_widths and type(a) is int:
        flip = {"eq": "eq", "ne": "ne", "ult": "ugt", "ule": "uge", "ugt": "ult", "uge": "ule"}
        op, var, k = flip[op], b, a
    else:
        return None

    hi_max = (1 << bv_widths[var]) - 1
    if not truth_val:
        neg = {"eq": "ne", "ne": "eq", "ult": "uge", "ule": "ugt", "ugt": "ule", "uge": "ult"}
        op = neg[op]

    if op == "eq":
        ivs = [(k, k)] if 0 <= k <= hi_max else []
    elif op == "ne":
        ivs = []
        if k > 0:
            ivs.append((0, min(k - 1, hi_max)))
        if k < hi_max:
            ivs.append((max(k + 1, 0), hi_max))
    elif op == "ult":
        ivs = [(0, k - 1)] if k > 0 else []
    elif op == "ule":
        ivs = [(0, min(k, hi_max))] if k >= 0 else []
    elif op == "ugt":
        ivs = [(k + 1, hi_max)] if k < hi_max else []
    elif op == "uge":
        ivs = [(max(k, 0), hi_max)] if k <= hi_max else []
    else:
        return None
    return var, ivs


def _intersect_intervals(a, b):
    out = []
    for lo1, hi1 in a:
        for lo2, hi2 in b:
            lo, hi = max(lo1, lo2), min(hi1, hi2)
            if lo <= hi:
                out.append((lo, hi))
    return out


def _interval_size(ivs):
    return sum(hi - lo + 1 for lo, hi in ivs)


def dependency_cost(dep_pairs, *, bv_widths=TXN_BV_WIDTHS, parse_fn=txn_parse_term):
    """Compute exact static joint specificity tuple ``(bits, dep_count)``.

    ``dep_pairs`` is an iterable of ``(typed_left, typed_right)`` strings.
    Smaller is better (broader static guard generality, then fewer dependencies).
    Zero future-guard or oracle information is ever used.
    """
    dep_list = list(dep_pairs)
    if not dep_list:
        return (0.0, 0)

    var_domains = {}
    extra_bits = 0.0
    for typed_left, typed_right in dep_list:
        left_node = parse_fn(typed_left)
        if typed_right in ("true", "false"):
            truth = (typed_right == "true")
            single = _single_var_intervals(left_node, truth, bv_widths)
            if single is not None:
                var, ivs = single
                full = [(0, (1 << bv_widths[var]) - 1)]
                prev = var_domains.get(var, full)
                var_domains[var] = _intersect_intervals(prev, ivs)
                continue
            # Cross-variable comparison equated to true/false (e.g. (eq a b) = true).
            op = left_node[0] if isinstance(left_node, tuple) else None
            extra_bits += 16.0 if (op == "eq" and truth) or (op == "ne" and not truth) else 12.5
        else:
            # Relational equality between two BV atoms: e.g. (eq data_index data_n) = (eq 4 data_index).
            op = left_node[0] if isinstance(left_node, tuple) else None
            extra_bits += 16.0 if op in ("eq", "ne") else 12.5

    bits = extra_bits
    for var, ivs in var_domains.items():
        dom_size = 1 << bv_widths[var]
        allowed = max(1, _interval_size(ivs))
        bits += -math.log2(allowed / dom_size)

    return (round(bits, 6), len(dep_list))


def single_dep_cost(typed_left, typed_right, *, bv_widths=TXN_BV_WIDTHS, parse_fn=txn_parse_term):
    """Static specificity cost of a single dependency (for pruning priority)."""
    return dependency_cost([(typed_left, typed_right)], bv_widths=bv_widths, parse_fn=parse_fn)


def select_egg_pair_with_worker(
    case,
    prepared,
    guard,
    feasibility,
    source_ids,
    authority,
    store,
    worker,
    samples,
    *,
    bv_widths=TXN_BV_WIDTHS,
    parse_fn=txn_parse_term,
    max_demand_rounds=MAX_DEMAND_ROUNDS,
    max_select_probes=MAX_SELECT_PROBES,
    propose_fn=propose_candidates,
    certify_fn=certify_candidate,
    promote_fn=promote_egg_candidate_proof,
):
    """Run dependency-aware explanation selection for one pending Egg pair.

    Returns ``(proved_bool, verdict_or_None, telemetry_dict)``.
    """
    pair = (source_ids[case["left"]], source_ids[case["right"]])
    telem = {
        "tier0_proved": False,
        "selection_probes": 0,
        "selection_improvements": 0,
        "initial_cost": None,
        "final_cost": None,
        "native_calls": 0,
    }

    # Tier 0: Try 0-dependency pure algebraic proof first (0 ground rules -> 0 typed queries!).
    req0 = plan_payload(prepared, guard, source_ids, [pair], [])
    g0, _ = worker.request("plan", req0)
    telem["native_calls"] += 1
    p0 = parse_candidate_plan(req0, g0)[pair]
    if p0["merged"] and p0["steps"]:
        proof_id, certified_proof, _ = promote_fn(
            case["left"], case["right"], guard, feasibility, prepared, p0, {}, store
        )
        telem["tier0_proved"] = True
        telem["initial_cost"] = (0.0, 0)
        telem["final_cost"] = (0.0, 0)
        return True, {
            "relation": "equivalent",
            "via": "demand_proof",
            "proof": certified_proof,
            "proof_id": proof_id,
            "graph_pair": list(pair),
            "selection": telem,
        }, telem

    # Step 1: Obtain an initial certified proof via standard demand-driven CEGAR.
    banned = set()
    certified_by_cand = {}
    cand_by_name_global = {}
    incumbent = None  # (cost_tuple, plan_rec, used_cands)

    def run_plan_and_certify(excluded_typed_pairs):
        local_banned = banned | excluded_typed_pairs
        for _ in range(max_demand_rounds):
            cands = propose_fn(prepared, guard, samples, authority, banned=local_banned)
            cby = {c["name"]: c for c in cands}
            cand_by_name_global.update(cby)
            req = plan_payload(prepared, guard, source_ids, [pair], cands)
            graph, _ = worker.request("plan", req)
            telem["native_calls"] += 1
            pr = parse_candidate_plan(req, graph)[pair]
            if not pr["merged"]:
                return None, pr
            used = pr["used_candidate_rules"]
            ok = True
            for cn in used:
                if cn in certified_by_cand:
                    continue
                cd = cby[cn]
                st, ct, w, _ = certify_fn(authority, guard, prepared, cd)
                if st == "unsat":
                    certified_by_cand[cn] = ct
                else:
                    ok = False
                    banned.add((cd["typed_left"], cd["typed_right"]))
                    local_banned.add((cd["typed_left"], cd["typed_right"]))
                    if st == "sat" and w is not None:
                        samples.append(w)
            if ok:
                dep_pairs = [
                    (cand_by_name_global[cn]["typed_left"], cand_by_name_global[cn]["typed_right"])
                    for cn in used
                ]
                cost = dependency_cost(dep_pairs, bv_widths=bv_widths, parse_fn=parse_fn)
                return (cost, pr, used), pr
        return None, {"merged": False, "status": "demand_budget_exhausted", "stop": None}

    incumbent, last_plan = run_plan_and_certify(set())
    if incumbent is None:
        return False, last_plan, telem

    telem["initial_cost"] = incumbent[0]

    # Step 2: Greedy specificity-ordered pruning probes (0 SMT queries if probe doesn't merge!).
    pruned_pairs = set()
    tried_exclusions = set()
    for _ in range(max_select_probes):
        inc_cost, _, inc_used = incumbent
        if not inc_used:
            break
        # Pick the single most brittle (highest specificity) dependency not yet probed.
        ranked = sorted(
            inc_used,
            key=lambda cn: single_dep_cost(
                cand_by_name_global[cn]["typed_left"],
                cand_by_name_global[cn]["typed_right"],
                bv_widths=bv_widths,
                parse_fn=parse_fn,
            ),
            reverse=True,
        )
        pick = next((cn for cn in ranked if cn not in tried_exclusions), None)
        if pick is None:
            break
        tried_exclusions.add(pick)
        pick_pair = (cand_by_name_global[pick]["typed_left"], cand_by_name_global[pick]["typed_right"])
        probe_excl = pruned_pairs | {pick_pair}

        # Speculative probe first — do NOT certify unless the probe merges AND improves static cost!
        cands = propose_fn(prepared, guard, samples, authority, banned=banned | probe_excl)
        cby = {c["name"]: c for c in cands}
        cand_by_name_global.update(cby)
        req = plan_payload(prepared, guard, source_ids, [pair], cands)
        graph, _ = worker.request("plan", req)
        telem["native_calls"] += 1
        telem["selection_probes"] += 1
        pr = parse_candidate_plan(req, graph)[pair]
        if not pr["merged"]:
            continue

        used_p = pr["used_candidate_rules"]
        dep_pairs_p = [(cand_by_name_global[cn]["typed_left"], cand_by_name_global[cn]["typed_right"]) for cn in used_p]
        cand_cost = dependency_cost(dep_pairs_p, bv_widths=bv_widths, parse_fn=parse_fn)
        if cand_cost >= inc_cost:
            continue

        # Candidate probe has strictly better static generality -> certify its used dependencies!
        ok = True
        for cn in used_p:
            if cn in certified_by_cand:
                continue
            cd = cby[cn]
            st, ct, w, _ = certify_fn(authority, guard, prepared, cd)
            if st == "unsat":
                certified_by_cand[cn] = ct
            else:
                ok = False
                banned.add((cd["typed_left"], cd["typed_right"]))
                if st == "sat" and w is not None:
                    samples.append(w)
        if ok:
            incumbent = (cand_cost, pr, used_p)
            pruned_pairs = probe_excl
            telem["selection_improvements"] += 1

    final_cost, final_plan, _ = incumbent
    telem["final_cost"] = final_cost
    proof_id, certified_proof, _ = promote_fn(
        case["left"], case["right"], guard, feasibility, prepared, final_plan, certified_by_cand, store
    )
    return True, {
        "relation": "equivalent",
        "via": "demand_proof",
        "proof": certified_proof,
        "proof_id": proof_id,
        "graph_pair": list(pair),
        "selection": telem,
    }, telem


def select_ordinary_pair(
    case,
    prepared,
    guard,
    feasibility,
    authority,
    store,
    boolean_counts,
    samples,
    *,
    bv_widths=TXN_BV_WIDTHS,
    parse_fn=txn_parse_term,
    max_demand_rounds=MAX_DEMAND_ROUNDS,
    max_select_probes=MAX_SELECT_PROBES,
    propose_fn=propose_candidates,
    certify_fn=certify_candidate,
    promote_fn=promote_ordinary_candidate_core,
):
    """Matched ordinary-lazy UNSAT-core minimization with identical static cost & budget."""
    telem = {
        "tier0_proved": False,
        "selection_probes": 0,
        "selection_improvements": 0,
        "initial_cost": None,
        "final_cost": None,
    }

    # Tier 0: Check pure propositional equivalence with 0 ground assumptions.
    spec0 = SpeculativeCoreSession(prepared, [], boolean_counts).plan_pair(case["left"], case["right"])
    if all(v["status"] == "unsat" for v in spec0.values()):
        proof_id, rcore, _ = promote_fn(case, guard, feasibility, prepared, spec0, {}, store)
        telem["tier0_proved"] = True
        telem["initial_cost"] = (0.0, 0)
        telem["final_cost"] = (0.0, 0)
        return True, {
            "relation": "equivalent",
            "via": "ordinary_lazy_core",
            "core": rcore,
            "proof_id": proof_id,
            "selection": telem,
        }, {}, telem

    banned = set()
    certified_by_cand = {}
    cand_by_name_global = {}
    incumbent = None  # (cost, spec_core, used_cands)
    last_spec = spec0

    for _ in range(max_demand_rounds):
        cands = propose_fn(prepared, guard, samples, authority, banned=banned)
        cby = {c["name"]: c for c in cands}
        cand_by_name_global.update(cby)
        spec = SpeculativeCoreSession(prepared, cands, boolean_counts).plan_pair(case["left"], case["right"])
        last_spec = spec
        if not all(v["status"] == "unsat" for v in spec.values()):
            return False, last_spec, certified_by_cand, telem
        used = sorted(set(spec["old_only"]["core"]) | set(spec["new_only"]["core"]))
        ok = True
        for cn in used:
            if cn in certified_by_cand:
                continue
            cd = cby[cn]
            st, ct, w, _ = certify_fn(authority, guard, prepared, cd)
            if st == "unsat":
                certified_by_cand[cn] = ct
            else:
                ok = False
                banned.add((cd["typed_left"], cd["typed_right"]))
                if st == "sat" and w is not None:
                    samples.append(w)
        if ok:
            dep_pairs = [(cand_by_name_global[cn]["typed_left"], cand_by_name_global[cn]["typed_right"]) for cn in used]
            incumbent = (dependency_cost(dep_pairs, bv_widths=bv_widths, parse_fn=parse_fn), spec, used)
            break

    if incumbent is None:
        return False, last_spec, certified_by_cand, telem

    telem["initial_cost"] = incumbent[0]
    pruned_pairs = set()
    tried_exclusions = set()

    for _ in range(max_select_probes):
        inc_cost, _, inc_used = incumbent
        if not inc_used:
            break
        ranked = sorted(
            inc_used,
            key=lambda cn: single_dep_cost(
                cand_by_name_global[cn]["typed_left"],
                cand_by_name_global[cn]["typed_right"],
                bv_widths=bv_widths,
                parse_fn=parse_fn,
            ),
            reverse=True,
        )
        pick = next((cn for cn in ranked if cn not in tried_exclusions), None)
        if pick is None:
            break
        tried_exclusions.add(pick)
        pick_pair = (cand_by_name_global[pick]["typed_left"], cand_by_name_global[pick]["typed_right"])
        probe_excl = pruned_pairs | {pick_pair}

        cands = propose_fn(prepared, guard, samples, authority, banned=banned | probe_excl)
        cby = {c["name"]: c for c in cands}
        cand_by_name_global.update(cby)
        telem["selection_probes"] += 1
        spec_p = SpeculativeCoreSession(prepared, cands, boolean_counts).plan_pair(case["left"], case["right"])
        if not all(v["status"] == "unsat" for v in spec_p.values()):
            continue

        used_p = sorted(set(spec_p["old_only"]["core"]) | set(spec_p["new_only"]["core"]))
        dep_pairs_p = [(cand_by_name_global[cn]["typed_left"], cand_by_name_global[cn]["typed_right"]) for cn in used_p]
        cand_cost = dependency_cost(dep_pairs_p, bv_widths=bv_widths, parse_fn=parse_fn)
        if cand_cost >= inc_cost:
            continue

        ok = True
        for cn in used_p:
            if cn in certified_by_cand:
                continue
            cd = cby[cn]
            st, ct, w, _ = certify_fn(authority, guard, prepared, cd)
            if st == "unsat":
                certified_by_cand[cn] = ct
            else:
                ok = False
                banned.add((cd["typed_left"], cd["typed_right"]))
                if st == "sat" and w is not None:
                    samples.append(w)
        if ok:
            incumbent = (cand_cost, spec_p, used_p)
            pruned_pairs = probe_excl
            telem["selection_improvements"] += 1

    final_cost, final_spec, _ = incumbent
    telem["final_cost"] = final_cost
    proof_id, rcore, _ = promote_fn(case, guard, feasibility, prepared, final_spec, certified_by_cand, store)
    return True, {
        "relation": "equivalent",
        "via": "ordinary_lazy_core",
        "core": rcore,
        "proof_id": proof_id,
        "selection": telem,
    }, certified_by_cand, telem
