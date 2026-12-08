"""Opt-in demand-driven proof construction for scoped RTL monitor equivalence.

Strictly isolates speculative candidate planning from the trusted certificate
store and exact-width SMT fact authority:
- Candidate equalities are generated from zero-SMT concrete sample signatures
  under the current feasible guard and marked ``proof_status = "speculative"``
  with ``cand-`` rule names.
- Neither Egg candidate planning nor speculative propositional core search can
  authorize equivalence on its own.
- Every candidate dependency actually used by a candidate proof/core must be
  certified UNSAT under the active feasible guard via exact-width QF_BV XOR,
  bound to a ``ctx-`` receipt, and independently replayed step-by-step (Egg)
  or checked via independent Boolean core verification (ordinary-lazy) before
  entering the trusted store or being accepted as proof-backed equivalence.
- SAT on a candidate premise never implies target non-equivalence: it bans the
  premise, refines concrete samples with the verified Z3 counterexample model,
  and retries alternative paths within ``MAX_DEMAND_ROUNDS``.
- Unknown outcomes, unmerged candidates, or budget exhaustion fall back safely
  to complete typed directional SMT (recorded as solver-only equivalence when
  equivalent, never conflated with proof-backed equivalence).
"""
from collections import Counter, defaultdict
from copy import deepcopy
import json
import random
import subprocess
import time

import z3

from egg_dependency_reuse import (
    CoreStore,
    FactAuthority,
    _boolean_fact,
    _boolean_goal,
    _core_check,
    _solver,
    require,
)
from egg_frame_pc_cube_certificate import _symbols
from egg_regression_check import PATTERN_RULES, _atom
from egg_regression_facts import (
    SCOPE,
    SCHEMA_SHA256,
    _cache_key,
    _guard_node,
    _inventory,
    context_id,
    prepare,
)
from egg_regression_reuse import (
    ProofStore,
    _commitment,
    _digest,
    _replay as _replay_steps,
    _schemas,
)
from egg_regression_smt import _witness
from egg_txn_context import TIMEOUT_MS, _check, _proposition, _verify_query
from egg_txn_context_check import (
    _FROZEN,
    GOAL_STOP,
    LIMIT,
    SATURATED,
    _fields,
    _fixed_schemas,
    _replay as _replay_flat,
)
from egg_txn_terms import (
    BOOL_NAMES,
    BV_WIDTHS,
    evaluate_term,
    format_term,
    parse_term,
    z3_env,
    z3_term,
)
from m3_proof_dependencies import _plain


INITIAL_SAMPLES = 64
SAMPLE_SEED = 0x69980004
MAX_DEMAND_ROUNDS = 4


def _guard_bounds(guard):
    """Extract per-variable unsigned [lo, hi] bounds for canonical threshold guards."""
    node = _guard_node(guard)
    bounds = {name: (0, (1 << width) - 1) for name, width in BV_WIDTHS.items()}
    if guard == "true":
        return bounds
    op, var, k = node
    max_val = (1 << BV_WIDTHS[var]) - 1
    if op == "eq":
        require(0 <= k <= max_val, "guard constant out of width bounds")
        bounds[var] = (k, k)
    elif op == "ult":
        require(0 < k <= max_val, "infeasible unsigned ult guard in sample generator")
        bounds[var] = (0, k - 1)
    elif op == "ugt":
        require(0 <= k < max_val, "infeasible unsigned ugt guard in sample generator")
        bounds[var] = (k + 1, max_val)
    return bounds


def _collect_constants_and_pairs(guard, prepared):
    """Collect constants and co-occurring BV variable pairs from guard and BV atoms."""
    by_var = defaultdict(set)
    by_width = defaultdict(set)
    cross_pairs = set()

    def scan(node):
        if not isinstance(node, tuple):
            return
        op, *args = node
        if op in ("eq", "ne", "ult", "ule", "ugt", "uge") and len(args) == 2:
            a, b = args
            if isinstance(a, str) and a in BV_WIDTHS and type(b) is int:
                by_var[a].add(b)
                by_width[BV_WIDTHS[a]].add(b)
            elif isinstance(b, str) and b in BV_WIDTHS and type(a) is int:
                by_var[b].add(a)
                by_width[BV_WIDTHS[b]].add(a)
            elif isinstance(a, str) and a in BV_WIDTHS and isinstance(b, str) and b in BV_WIDTHS and a != b:
                cross_pairs.add(tuple(sorted((a, b))))
        for arg in args:
            scan(arg)

    scan(parse_term(guard))
    for name, src in prepared["atoms"].items():
        if name.startswith("bv_"):
            scan(parse_term(src))
    return by_var, by_width, sorted(cross_pairs)


def _clamp(value, lo, hi):
    return max(lo, min(hi, value))


def generate_samples(guard, prepared, *, count=INITIAL_SAMPLES, seed=SAMPLE_SEED):
    """Deterministically generate two-state concrete bit-vector states satisfying guard."""
    bounds = _guard_bounds(guard)
    by_var, by_width, cross_pairs = _collect_constants_and_pairs(guard, prepared)
    bv_names = sorted(BV_WIDTHS)
    bool_names = sorted(BOOL_NAMES)

    interesting = {}
    for var in bv_names:
        lo, hi = bounds[var]
        cands = {lo, hi, _clamp(lo + 1, lo, hi), _clamp(hi - 1, lo, hi)}
        for c in by_var[var] | by_width[BV_WIDTHS[var]]:
            for delta in (-1, 0, 1):
                cands.add(_clamp(c + delta, lo, hi))
        interesting[var] = sorted(cands)

    rng = random.Random(seed)
    samples = []

    def add_state(bv_vals):
        state = {b: False for b in bool_names}
        state.update(bv_vals)
        require(evaluate_term(guard, state) is True, "generated sample violated active guard")
        samples.append(state)

    # Corner states: all-min and all-max within guard bounds.
    add_state({v: bounds[v][0] for v in bv_names})
    add_state({v: bounds[v][1] for v in bv_names})

    # Structured boundary sweep across interesting constants.
    max_len = max((len(v) for v in interesting.values()), default=1)
    for idx in range(min(max_len, max(0, count // 3))):
        add_state({v: interesting[v][idx % len(interesting[v])] for v in bv_names})

    # Structured cross-variable equality / off-by-one relations for shared comparisons.
    for a, b in cross_pairs:
        if len(samples) >= count - 8:
            break
        lo_a, hi_a = bounds[a]
        lo_b, hi_b = bounds[b]
        overlap_lo, overlap_hi = max(lo_a, lo_b), min(hi_a, hi_b)
        if overlap_lo <= overlap_hi:
            for anchor in sorted({overlap_lo, overlap_hi, _clamp((overlap_lo + overlap_hi) // 2, overlap_lo, overlap_hi)}):
                if len(samples) >= count - 4:
                    break
                for delta in (0, -1, 1):
                    if len(samples) >= count - 4:
                        break
                    vals = {v: rng.choice(interesting[v]) for v in bv_names}
                    vals[a] = _clamp(anchor, lo_a, hi_a)
                    vals[b] = _clamp(anchor + delta, lo_b, hi_b)
                    add_state(vals)

    # Fill remainder with deterministic mixed boundary + uniform unsigned samples.
    while len(samples) < count:
        vals = {}
        use_interesting = (len(samples) % 2 == 0)
        for v in bv_names:
            lo, hi = bounds[v]
            if lo == hi:
                vals[v] = lo
            elif use_interesting:
                vals[v] = rng.choice(interesting[v])
            else:
                vals[v] = rng.randint(lo, hi)
        add_state(vals)

    return samples[:count]


def _atom_signature(parsed_atom, samples):
    """Compute exact bitmask signature of one parsed BV comparison atom across samples."""
    op, a, b = parsed_atom
    mask = 0
    if op == "eq":
        for i, st in enumerate(samples):
            va = a if type(a) is int else st[a]
            vb = b if type(b) is int else st[b]
            if va == vb:
                mask |= (1 << i)
    elif op == "ult":
        for i, st in enumerate(samples):
            va = a if type(a) is int else st[a]
            vb = b if type(b) is int else st[b]
            if va < vb:
                mask |= (1 << i)
    elif op == "ule":
        for i, st in enumerate(samples):
            va = a if type(a) is int else st[a]
            vb = b if type(b) is int else st[b]
            if va <= vb:
                mask |= (1 << i)
    else:
        for i, st in enumerate(samples):
            if evaluate_term(parsed_atom, st):
                mask |= (1 << i)
    return mask


def propose_candidates(prepared, guard, samples, authority, banned=frozenset()):
    """Propose speculative ground equality candidates with zero SMT queries.

    Uses the exact same admissible primitive grammar and direct-goal exclusions
    as ``egg_regression_facts.certify()``. Any true primitive equality under
    ``guard`` must agree on every sample satisfying ``guard``, so this filter
    has zero false negatives relative to ``certify()``. Candidates are strictly
    speculative (``cand-`` prefix, ``proof_status = "speculative"``).
    """
    require(len(samples) > 0, "expected at least one concrete sample")
    cid = context_id(guard)
    roots, sources = _inventory(prepared)
    all_ones = (1 << len(samples)) - 1
    parsed = {name: parse_term(src) for name, src in sources.items()}
    sigs = {name: _atom_signature(node, samples) for name, node in parsed.items()}

    def excluded(left_src, right_src):
        if (left_src, right_src) in banned:
            return True
        key = _cache_key(guard, "primitive-xor", left_src, right_src)
        cached = authority.cache.get(key)
        return cached is not None and cached["status"] != "unsat"

    candidates = []
    remaining = []

    def emit(left_atom, right_text, typed_left, typed_right):
        name = "cand-" + _digest([cid, left_atom, right_text])[:24]
        candidates.append({
            "name": name,
            "left": left_atom,
            "right": right_text,
            "typed_left": typed_left,
            "typed_right": typed_right,
            "event_context": cid,
            "proof_status": "speculative",
        })

    for atom in sources:
        if atom in roots and roots & {"true", "false"}:
            remaining.append(atom)
            continue
        sig = sigs[atom]
        if sig == all_ones and not excluded(sources[atom], "true"):
            emit(atom, "true", sources[atom], "true")
        elif sig == 0 and not excluded(sources[atom], "false"):
            emit(atom, "false", sources[atom], "false")
        else:
            remaining.append(atom)

    buckets = defaultdict(list)
    for atom in remaining:
        sig = sigs[atom]
        buckets[min(sig, all_ones ^ sig)].append(atom)

    for bucket in buckets.values():
        if len(bucket) < 2:
            continue
        reps = []
        for atom in bucket:
            placed = False
            for rep in reps:
                if atom in roots and rep in roots:
                    continue
                if sigs[atom] == sigs[rep]:
                    if not excluded(sources[atom], sources[rep]):
                        emit(atom, rep, sources[atom], sources[rep])
                        placed = True
                        break
                elif sigs[atom] == (all_ones ^ sigs[rep]):
                    if not excluded(sources[atom], f"(not {sources[rep]})"):
                        emit(atom, f"(not {rep})", sources[atom], f"(not {sources[rep]})")
                        placed = True
                        break
            if not placed:
                reps.append(atom)

    return candidates


def certify_candidate(authority, guard, prepared, candidate):
    """Certify one candidate equality under the active feasible guard via QF_BV XOR.

    Returns ``(status, certified_tuple_or_None, counterexample_state_or_None, event)``.
    Never admits an uncertified candidate into ``authority.cache`` as ``unsat``
    and never certifies under an infeasible or unchecked guard.
    """
    feas_key = _cache_key(guard, "feasibility")
    require(
        authority.cache.get(feas_key, {}).get("status") == "sat",
        "demand certification requires a certified feasible current guard",
    )
    cid = context_id(guard)
    require(
        candidate["event_context"] == cid and candidate["proof_status"] == "speculative",
        "malformed or cross-context speculative candidate",
    )
    left_atom = candidate["left"]
    right_text = candidate["right"]
    typed_left = candidate["typed_left"]
    typed_right = candidate["typed_right"]
    require(
        left_atom in prepared["atoms"] and prepared["atoms"][left_atom] == typed_left,
        "candidate left atom binding mismatch",
    )
    # Validate right binding against prepared atoms.
    rhs = _plain(right_text)
    if isinstance(rhs, str) and rhs in ("true", "false"):
        require(typed_right == rhs, "candidate constant right binding mismatch")
    elif isinstance(rhs, str):
        require(rhs in prepared["atoms"] and prepared["atoms"][rhs] == typed_right, "candidate right atom binding mismatch")
    else:
        require(
            isinstance(rhs, tuple) and len(rhs) == 2 and rhs[0] == "not" and rhs[1] in prepared["atoms"]
            and typed_right == f"(not {prepared['atoms'][rhs[1]]})",
            "candidate complemented right binding mismatch",
        )

    key = _cache_key(guard, "primitive-xor", typed_left, typed_right)
    hit = key in authority.cache
    witness = None
    if hit:
        record = deepcopy(authority.cache[key])
        authority.counts["demand_requests"] += 1
        authority.counts["demand_hits"] += 1
    else:
        env = z3_env()
        query = z3.And(
            z3_term(_guard_node(guard), env),
            z3.Xor(z3_term(parse_term(typed_left), env), z3_term(parse_term(typed_right), env)),
        )
        record, model = _check(query)
        if record["status"] != "unknown":
            authority.cache[key] = deepcopy(record)
        authority.counts["demand_requests"] += 1
        authority.counts["demand_misses"] += 1
        if model is not None:
            witness = _witness(model, env)
            require(
                evaluate_term(guard, witness) is True
                and evaluate_term(typed_left, witness) != evaluate_term(typed_right, witness),
                "demand SAT counterexample failed independent concrete replay",
            )

    authority.counts["demand_status_" + record["status"]] += 1
    event = {
        "kind": "demand_obligation",
        "guard": guard,
        "cand_name": candidate["name"],
        "left": left_atom,
        "right": right_text,
        "typed_left": typed_left,
        "typed_right": typed_right,
        "cache": "hit" if hit else "miss",
        "status": record["status"],
        "query": record,
        "current_rule": None,
    }
    if record["status"] == "unsat":
        row = {
            "name": "ctx-" + _digest([cid, left_atom, right_text])[:24],
            "left": left_atom,
            "right": right_text,
            "event_context": cid,
            "proof_status": "unsat",
        }
        receipt = {
            "guard": guard,
            "typed_left": typed_left,
            "typed_right": typed_right,
            "query": record,
        }
        _commitment(guard, row, receipt, prepared["atoms"])
        event["current_rule"] = row["name"]
        authority.events.append(event)
        return "unsat", (row, receipt), None, event

    authority.events.append(event)
    return record["status"], None, witness, event


def plan_payload(prepared, guard, source_ids, ordered_pairs, candidates):
    """Build an isolated speculative planner payload for egg_demand_planner."""
    cid = context_id(guard)
    index = dict(zip(prepared["sources"], prepared["abstracts"], strict=True))
    keys = {k for pair in ordered_pairs for k in pair}
    targets = [
        {"id": ident, "compact": index[s], "event_context": cid}
        for s, ident in source_ids.items()
        if ident in keys
    ]
    wire_candidates = [
        {
            "name": c["name"],
            "left": c["left"],
            "right": c["right"],
            "event_context": c["event_context"],
            "proof_status": c["proof_status"],
        }
        for c in candidates
    ]
    return {
        "context_id": cid,
        "targets": targets,
        "pairs": [list(t) for t in ordered_pairs],
        "pattern_rules": PATTERN_RULES,
        "candidate_rules": wire_candidates,
    }


def _validate_plan_payload(payload):
    _fields(
        payload,
        ("context_id", "targets", "pattern_rules", "candidate_rules", "pairs"),
        "unexpected demand planner request schema",
    )
    scope = payload["context_id"]
    require(isinstance(scope, str) and scope.strip(), "empty planner context_id")
    endpoints = {}
    vocabulary = set()
    for row in payload["targets"]:
        _fields(row, ("id", "compact", "event_context"), "invalid planner target")
        name = row["id"]
        require(name not in endpoints and row["event_context"] == scope, "invalid planner target")
        endpoints[name] = _plain(row["compact"])
        leaves = _symbols(endpoints[name])
        require(all(_atom(leaf) for leaf in leaves), "planner target contains invalid Boolean atom")
        vocabulary.update(leaves)
    pairs = [tuple(p) for p in payload["pairs"]]
    require(
        tuple((r["name"], r["left"], r["right"]) for r in payload["pattern_rules"]) == _FROZEN,
        "planner generic rule inventory differs from frozen 23 rules",
    )
    schemas = dict(_fixed_schemas())
    cand_names = set()
    for row in payload["candidate_rules"]:
        _fields(row, ("name", "left", "right", "event_context", "proof_status"), "malformed candidate rule")
        name = row["name"]
        require(
            name.startswith("cand-") and row["event_context"] == scope and row["proof_status"] == "speculative",
            "candidate rule isolation violated",
        )
        require(name not in schemas, "duplicate candidate rule name")
        left, right = _plain(row["left"]), _plain(row["right"])
        vocabulary.update(_symbols(left) | _symbols(right))
        schemas[name] = (left, right)
        cand_names.add(name)
    return endpoints, pairs, vocabulary, schemas, cand_names


def parse_candidate_plan(payload, graph):
    """Parse speculative candidate derivations and extract used candidate rule names.

    NEVER returns a certified equivalence verdict; every result is explicitly
    tagged ``speculative=True, certified=False``.
    """
    endpoints, pairs, vocabulary, schemas, cand_names = _validate_plan_payload(payload)
    if graph is None:
        return {
            pair: {
                "merged": False,
                "speculative": True,
                "certified": False,
                "steps": [],
                "status": "no_graph",
                "stop": None,
                "used_candidate_rules": [],
            }
            for pair in pairs
        }
    _fields(
        graph,
        (
            "mode",
            "engine",
            "context_id",
            "stop_reason",
            "iterations",
            "enodes",
            "eclasses",
            "pattern_rule_count",
            "candidate_rule_count",
            "targets",
            "rewrite_explanations",
        ),
        "unexpected candidate plan graph schema",
    )
    require(
        graph["mode"] == "candidate_plan"
        and graph["engine"] == "egg 0.11.0"
        and graph["context_id"] == payload["context_id"],
        "invalid candidate plan mode, engine, or context",
    )
    require(
        graph["pattern_rule_count"] == len(_FROZEN)
        and graph["candidate_rule_count"] == len(cand_names),
        "candidate planner rule count mismatch",
    )
    stop = graph["stop_reason"]
    require(isinstance(stop, str) and (stop in (GOAL_STOP, SATURATED) or LIMIT.fullmatch(stop)), "unknown planner stop reason")
    classes = {}
    for (name, _), row in zip(endpoints.items(), graph["targets"], strict=True):
        _fields(row, ("id", "eclass_before", "eclass"), "invalid planner target class record")
        require(row["id"] == name, "planner target ordering mismatch")
        classes[name] = row["eclass"]
    explanations = {}
    requested = set(pairs)
    for edge in graph["rewrite_explanations"]:
        pair = (edge["left"], edge["right"])
        require(pair in requested and pair not in explanations, "unexpected planner explanation pair")
        explanations[pair] = edge

    results = {}
    for pair in pairs:
        a, b = pair
        identical = endpoints[a] == endpoints[b]
        merged = classes[a] == classes[b]
        if identical:
            results[pair] = {
                "merged": True,
                "speculative": True,
                "certified": False,
                "steps": [],
                "status": "structural_identity",
                "stop": stop,
                "used_candidate_rules": [],
            }
        elif merged:
            require(pair in explanations, "merged candidate pair missing explanation")
            steps = _replay_flat(explanations[pair], list(pair), [endpoints[a], endpoints[b]], schemas, vocabulary)
            used = sorted({s["rule"] for s in steps} & cand_names)
            results[pair] = {
                "merged": True,
                "speculative": True,
                "certified": False,
                "steps": steps,
                "status": "candidate_derivation",
                "stop": stop,
                "used_candidate_rules": used,
            }
        else:
            results[pair] = {
                "merged": False,
                "speculative": True,
                "certified": False,
                "steps": [],
                "status": "saturated_miss" if stop == SATURATED else "limited",
                "stop": stop,
                "used_candidate_rules": [],
            }
    return results


def invoke_planner(request, binary, time_counter, arm):
    """Run opt-in native egg_demand_planner and parse speculative derivations."""
    start = time.perf_counter()
    try:
        proc = subprocess.run(
            [str(binary)],
            input=json.dumps(request),
            text=True,
            capture_output=True,
            check=True,
            timeout=30,
        )
        graph = json.loads(proc.stdout)
    except subprocess.TimeoutExpired:
        graph = None
    time_counter[arm + "_native"] += time.perf_counter() - start
    start = time.perf_counter()
    parsed = parse_candidate_plan(request, graph)
    time_counter[arm + "_plan_parse"] += time.perf_counter() - start
    return graph, parsed


def promote_egg_candidate_proof(
    left_src,
    right_src,
    guard,
    feasibility,
    prepared,
    candidate_plan,
    certified_by_cand,
    store,
):
    """Rebind used candidate rules to certified ctx- rules and independently replay.

    Raises ValueError on any uncertified premise, wrong guard, remaining cand-
    name, or failed independent step-by-step replay. Only returns a valid
    ``proof_id`` and certified ``proof`` record after ``ProofStore.add`` accepts.
    """
    require(feasibility["status"] == "sat", "cannot promote proof under infeasible guard")
    require(candidate_plan["merged"] and candidate_plan["steps"], "cannot promote unmerged or empty derivation")
    cid = context_id(guard)
    used_cands = candidate_plan["used_candidate_rules"]
    remapping = {}
    facts = []
    receipts = {}
    for cand_name in used_cands:
        require(cand_name.startswith("cand-"), "expected speculative candidate rule name")
        require(cand_name in certified_by_cand, f"uncertified candidate premise: {cand_name}")
        row, receipt = certified_by_cand[cand_name]
        require(
            row["event_context"] == cid
            and row["proof_status"] == "unsat"
            and receipt["guard"] == guard
            and receipt["query"]["status"] == "unsat",
            "premise receipt is uncertified or bound to a different guard",
        )
        _commitment(guard, row, receipt, prepared["atoms"])
        remapping[cand_name] = row["name"]
        if row["name"] not in receipts:
            facts.append(row)
            receipts[row["name"]] = receipt

    rebound_steps = [{**s, "rule": remapping.get(s["rule"], s["rule"])} for s in candidate_plan["steps"]]
    require(
        all(not s["rule"].startswith("cand-") for s in rebound_steps),
        "speculative candidate rule remained in rebound proof",
    )
    used_ground_rules = sorted({s["rule"] for s in rebound_steps} - _fixed_schemas().keys())
    require(set(used_ground_rules) == set(receipts.keys()), "rebound proof dependencies do not match certified receipts")

    minimal_evidence = {
        "context_id": cid,
        "guard": guard,
        "feasibility": feasibility,
        "facts": facts,
        "receipts": receipts,
    }
    certified_proof = {
        "proved": True,
        "steps": rebound_steps,
        "status": "checked_derivation",
        "stop": candidate_plan["stop"],
        "used_ground_rules": used_ground_rules,
    }
    # Independent step-by-step replay and cryptographic proof-ID binding inside ProofStore.add.
    proof_id = store.add(left_src, right_src, guard, minimal_evidence, prepared, certified_proof)
    require(proof_id is not None, "ProofStore.add failed to accept certified derivation")
    return proof_id, certified_proof, minimal_evidence


class SpeculativeCoreSession:
    """Propositional assumption-core planner over uncertified speculative candidates.

    Shares the exact same candidate inventory and budget as demand-driven Egg.
    Outputs are strictly speculative until every candidate in the returned core
    is certified UNSAT under the active feasible guard and replayed in CoreStore.
    """

    def __init__(self, prepared, candidates, counts):
        self.prepared = prepared
        self.counts = counts
        self.candidates = {c["name"]: c for c in candidates}
        self.labels = {name: z3.Bool("__spec_cand_" + str(i)) for i, name in enumerate(self.candidates)}
        self.solver = _solver()
        for name, label in self.labels.items():
            c = self.candidates[name]
            self.solver.add(z3.Implies(label, _boolean_fact(c)))

    def plan_pair(self, left_src, right_src):
        indexed = dict(zip(self.prepared["sources"], self.prepared["abstracts"], strict=True))
        endpoints = [indexed[left_src], indexed[right_src]]
        by_label = {label.decl().name(): name for name, label in self.labels.items()}
        result = {}
        for direction in ("old_only", "new_only"):
            self.solver.push()
            try:
                self.solver.add(_boolean_goal(endpoints, direction))
                status = str(self.solver.check(*self.labels.values()))
                self.counts["boolean_direction_checks"] += 1
                core = (
                    sorted(by_label[label.decl().name()] for label in self.solver.unsat_core())
                    if status == "unsat"
                    else []
                )
            finally:
                self.solver.pop()
            result[direction] = {"status": status, "core": core}
        return result


def promote_ordinary_candidate_core(
    case,
    guard,
    feasibility,
    prepared,
    spec_core,
    certified_by_cand,
    store,
):
    """Promote a speculative Boolean UNSAT core after certifying all used candidates."""
    require(feasibility["status"] == "sat", "cannot promote ordinary core under infeasible guard")
    require(
        all(item["status"] == "unsat" for item in spec_core.values()),
        "cannot promote non-equivalence core",
    )
    cid = context_id(guard)
    used_cands = sorted(set(spec_core["old_only"]["core"]) | set(spec_core["new_only"]["core"]))
    remapping = {}
    facts = []
    receipts = {}
    for cand_name in used_cands:
        require(cand_name.startswith("cand-"), "expected speculative candidate name")
        require(cand_name in certified_by_cand, f"uncertified ordinary core premise: {cand_name}")
        row, receipt = certified_by_cand[cand_name]
        require(
            row["event_context"] == cid
            and row["proof_status"] == "unsat"
            and receipt["guard"] == guard
            and receipt["query"]["status"] == "unsat",
            "ordinary premise receipt is uncertified or bound to a different guard",
        )
        _commitment(guard, row, receipt, prepared["atoms"])
        remapping[cand_name] = row["name"]
        if row["name"] not in receipts:
            facts.append(row)
            receipts[row["name"]] = receipt

    rebound_core = {
        direction: {
            "status": "unsat",
            "core": sorted(remapping[c] for c in spec_core[direction]["core"]),
        }
        for direction in ("old_only", "new_only")
    }
    minimal_evidence = {
        "context_id": cid,
        "guard": guard,
        "feasibility": feasibility,
        "facts": facts,
        "receipts": receipts,
    }
    # CoreStore.add independently checks _core_check(abstracts, rows) == 'unsat'
    # and validates every commitment and cryptographic proof ID.
    proof_id = store.add(case, prepared, minimal_evidence, rebound_core)
    return proof_id, rebound_core, minimal_evidence
