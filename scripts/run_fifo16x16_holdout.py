#!/usr/bin/env python3
"""Evaluate locked M4 demand-driven proof construction on the P3-reserved 16x16 FIFO holdout.

Uses the exact same locked 23 generic Boolean rules, unmodified native Rust
binaries (egg_regression_forms and egg_demand_planner), INITIAL_SAMPLES=64,
SAMPLE_SEED=0x69980004, MAX_DEMAND_ROUNDS=4, TIMEOUT_MS=5000, and the same
five bidirectional arms + separate equivalence-only smt_xor_only comparator.
No existing frozen scripts, RTL, or oracles are modified.
"""
import argparse
from collections import Counter, defaultdict, deque
from copy import deepcopy
import gzip
from hashlib import sha256
import json
import operator
from pathlib import Path
import platform
import random
import re
import statistics
import time

import z3
from z3.z3util import get_vars

from egg_demand_proof import (
    INITIAL_SAMPLES,
    MAX_DEMAND_ROUNDS,
    SAMPLE_SEED,
    invoke_planner,
    parse_candidate_plan,
)
from egg_dependency_reuse import _boolean_fact, _boolean_goal, _core_check, _solver, require
from egg_dependency_workload import digest
from egg_frame_pc_cube_certificate import _apply, _symbols
from egg_frame_terms import BOOL_OPS, CMP_OPS, format_term
from egg_regression_check import PATTERN_RULES, check_graph
from egg_regression_reuse import RULE_SHA256, _digest, _replay as _replay_steps, _schemas
from egg_regression_smt import classify
from egg_txn_context import TIMEOUT_MS, _check, _proposition, _root_literal, _verify_query
from egg_txn_context_check import _fixed_schemas
from m3_proof_dependencies import _plain
from predicates import ROOT, fold, parse
from run_egg_demand_proof import ALL_ARMS, BIDIRECTIONAL_ARMS, EQUIVALENCE_ONLY_ARMS, _cold_warm_split, _quartiles, _strip_timings
from run_egg_regression import dump, graph_count, groups, invoke


FIFO_SCOPE = "fifo16x16-stall-holdout-v1: free two-state consecutive-cycle AXIS FIFO stall snapshots (DEPTH=16, DATA_WIDTH=16, ADDR_WIDTH=4)"
FIFO_BOOLS = frozenset("""
    have_prev prev_rst rst prev_m_valid prev_m_ready m_valid m_ready
    m_last prev_m_last m_user prev_m_user s_valid s_ready
    full empty almost_full almost_empty
""".split())
FIFO_BVS = {
    "m_data": 16, "prev_m_data": 16, "s_data": 16, "prev_s_data": 16,
    "fill_count": 5, "prev_fill_count": 5, "wr_ptr": 5, "rd_ptr": 5,
    "stall_cycles": 8, "watermark": 8, "frame_len": 8,
    "m_keep": 2, "prev_m_keep": 2,
}
FIFO_SCHEMA_SHA256 = _digest({
    "scope": FIFO_SCOPE,
    "bitvectors": FIFO_BVS,
    "booleans": sorted(FIFO_BOOLS),
    "operators": "fifo16x16:v1: bool-and-or-not-xor-eq-ne; unsigned-ult-ule-ugt-uge",
})
HOLDOUT_PROTOCOL = ROOT / "docs/m4_fifo16x16_holdout_protocol.md"
_PY_OPS = {
    "and": operator.and_, "or": operator.or_, "not": operator.not_, "xor": operator.xor,
    "eq": operator.eq, "ne": operator.ne, "ult": operator.lt, "ule": operator.le,
    "ugt": operator.gt, "uge": operator.ge,
}


def _operand_width(left, right):
    if type(left) is int or type(right) is int:
        lit, typed = (left, right) if type(left) is int else (right, left)
        w = typed_width(typed)
        require(w != "bool" and 0 <= lit < (1 << w), "literal width mismatch")
        return w
    w = typed_width(left)
    require(w == typed_width(right), "incompatible comparison widths")
    return w


def typed_width(term):
    if isinstance(term, str):
        if term in FIFO_BOOLS or term in ("true", "false"):
            return "bool"
        if term in FIFO_BVS:
            return FIFO_BVS[term]
        raise ValueError(f"unknown FIFO field {term!r}")
    op, *args = term
    require(op in BOOL_OPS | CMP_OPS and len(args) == (1 if op == "not" else 2), "bad operator")
    if op in BOOL_OPS:
        require(all(typed_width(a) == "bool" for a in args), f"{op} needs bool operands")
    elif _operand_width(*args) == "bool" and op not in ("eq", "ne"):
        raise ValueError(f"{op} requires unsigned bit-vectors")
    return "bool"


def parse_term(source):
    stream = iter(re.findall(r"\(|\)|[^()\s]+", source))
    def read(depth):
        require(depth <= 128, "nesting depth exceeded")
        tok = next(stream, None)
        require(tok is not None and tok != ")", "expected operand")
        if tok != "(":
            return int(tok) if re.fullmatch("[0-9]+", tok) else tok
        op = next(stream, None)
        require(op in BOOL_OPS | CMP_OPS, f"unknown op {op!r}")
        args = tuple(read(depth + 1) for _ in range(1 if op == "not" else 2))
        require(next(stream, None) == ")", f"missing closing paren after {op}")
        return (op, *args)
    term = read(0)
    require(next(stream, None) is None and typed_width(term) == "bool", "expected one Boolean term")
    return term


def _walk(term, sig_fn, lit_fn, ops, width=None):
    if isinstance(term, str):
        return sig_fn(term)
    if type(term) is int:
        return lit_fn(term, width)
    op, *args = term
    w = _operand_width(*args) if op in CMP_OPS else "bool"
    return ops[op](*(_walk(a, sig_fn, lit_fn, ops, w) for a in args))


def evaluate_term(term, env):
    node = parse_term(term) if isinstance(term, str) else term
    def sig(name):
        if name in ("true", "false"):
            return name == "true"
        return env[name]
    return _walk(node, sig, lambda v, w: v, _PY_OPS)


def z3_env():
    return {
        **{n: z3.Bool(n) for n in sorted(FIFO_BOOLS)},
        **{n: z3.BitVec(n, w) for n, w in FIFO_BVS.items()},
    }


def z3_term(term, env):
    node = parse_term(term) if isinstance(term, str) else term
    def sig(name):
        if name in ("true", "false"):
            return z3.BoolVal(name == "true")
        return env[name]
    ops = {**_PY_OPS, "and": z3.And, "or": z3.Or, "not": z3.Not, "xor": z3.Xor,
           "ult": z3.ULT, "ule": z3.ULE, "ugt": z3.UGT, "uge": z3.UGE}
    return _walk(node, sig, z3.BitVecVal, ops)


def abstract(term):
    atoms = {}
    def emit(op, *args):
        return f"({op} {' '.join(args)})"
    def lower(node):
        if isinstance(node, str):
            if node not in ("true", "false"):
                atoms[node] = node
            return node
        op, *args = node
        if op in CMP_OPS and _operand_width(*args) != "bool":
            left, right = args
            if op in ("ugt", "uge"):
                op = {"ugt": "ult", "uge": "ule"}[op]
                left, right = right, left
            negated = (op == "ne")
            if op in ("eq", "ne"):
                op = "eq"
                left, right = sorted((left, right), key=format_term)
            atom = (op, left, right)
            name = "bv_" + sha256(format_term(atom).encode()).hexdigest()[:24]
            require(atoms.setdefault(name, atom) == atom, "atom collision")
            return emit("not", name) if negated else name
        ch = [lower(a) for a in args]
        if op in ("xor", "eq", "ne"):
            a, b = ch
            diff = emit("or", emit("and", a, emit("not", b)), emit("and", emit("not", a), b))
            return emit("not", diff) if op == "eq" else diff
        return emit(op, *ch)
    return lower(parse_term(term)), atoms


def prepare(sources):
    endpoints, atoms = [], {}
    for s in sources:
        proj, binds = abstract(s)
        endpoints.append(proj)
        for k, v in binds.items():
            rend = format_term(v)
            require(atoms.setdefault(k, rend) == rend, "atom binding conflict")
    return {"sources": list(sources), "abstracts": endpoints, "atoms": dict(sorted(atoms.items()))}


def guard_node(guard):
    node = parse_term(guard)
    require(
        guard == "true" or (
            isinstance(node, tuple) and len(node) == 3 and node[0] in ("ult", "eq", "ugt")
            and isinstance(node[1], str) and node[1] in FIFO_BVS and type(node[2]) is int
            and format_term(node) == guard
        ),
        "invalid FIFO guard",
    )
    return node


def context_id(guard):
    guard_node(guard)
    return _digest({"scope": FIFO_SCOPE, "schema_sha256": FIFO_SCHEMA_SHA256, "guard": guard})


def cache_key(guard, op, *typed_sources):
    return (FIFO_SCHEMA_SHA256, guard, op, tuple(typed_sources), "QF_BV", TIMEOUT_MS, z3.get_version_string())


def _witness_from_model(model, env):
    return {
        n: z3.is_true(model.eval(v, model_completion=True)) if z3.is_bool(v)
        else model.eval(v, model_completion=True).as_long()
        for n, v in sorted(env.items())
    }


def fresh_compare_fifo(left, right, guard):
    left, right, guard = (format_term(parse_term(x)) for x in (left, right, guard))
    env = z3_env()
    g = z3_term(guard, env)
    g_rec, g_mod = _check(g)
    if g_mod is not None:
        require(evaluate_term(guard, _witness_from_model(g_mod, env)) is True, "guard witness invalid")
    if g_rec["status"] != "sat":
        rel = "infeasible" if g_rec["status"] == "unsat" else "unknown"
        return {"left": left, "right": right, "guard": guard, "guard_query": g_rec, "directions": {}, "relation": rel}
    dirs = {}
    for dname, a, b in (("old_only", left, right), ("new_only", right, left)):
        expr = z3.And(g, z3.And(z3_term(a, env), z3.Not(z3_term(b, env))))
        rec, mod = _check(expr)
        w = None
        if mod is not None:
            w = _witness_from_model(mod, env)
            require(evaluate_term(guard, w) and evaluate_term(a, w) and not evaluate_term(b, w), "dir witness invalid")
        dirs[dname] = {**rec, "witness": w}
    return {
        "left": left, "right": right, "guard": guard, "guard_query": g_rec, "directions": dirs,
        "relation": classify(dirs["old_only"]["status"], dirs["new_only"]["status"]),
    }


class FifoIncrementalSMT:
    def __init__(self):
        self.env = z3_env()
        self._groups = {}
        self._guards = {}
        self._cache = {}
        self.counts = Counter()

    def _group(self, guard):
        if guard not in self._groups:
            s = _solver()
            s.add(z3_term(guard, self.env))
            self._groups[guard] = s
            self.counts["solver_groups"] += 1
        return self._groups[guard]

    def check_guard(self, guard):
        if guard in self._guards:
            self.counts["guard_cache_hits"] += 1
            return deepcopy(self._guards[guard])
        s = self._group(guard)
        self.counts["guard_checks"] += 1
        self.counts["solver_checks"] += 1
        st = str(s.check())
        rec = {"status": st}
        if st != "unknown":
            self._guards[guard] = deepcopy(rec)
        return rec

    def check_direction(self, left, right, guard):
        g = self.check_guard(guard)
        if g["status"] != "sat":
            return {"guard_query": g, "direction": {"status": "skipped"}}
        key = (guard, left, right)
        if key in self._cache:
            self.counts["cache_hits"] += 1
            return {"guard_query": g, "direction": deepcopy(self._cache[key])}
        s = self._group(guard)
        diff = z3.And(z3_term(left, self.env), z3.Not(z3_term(right, self.env)))
        s.push()
        try:
            s.add(diff)
            self.counts["direction_checks"] += 1
            self.counts["solver_checks"] += 1
            st = str(s.check())
            if st == "sat":
                w = _witness_from_model(s.model(), self.env)
                require(evaluate_term(guard, w) and evaluate_term(left, w) and not evaluate_term(right, w), "SMT dir witness invalid")
        finally:
            s.pop()
        rec = {"status": st}
        if st != "unknown":
            self._cache[key] = deepcopy(rec)
        return {"guard_query": g, "direction": rec}

    def compare(self, left, right, guard):
        self.counts["compare_calls"] += 1
        g = self.check_guard(guard)
        if g["status"] != "sat":
            return {"relation": "infeasible" if g["status"] == "unsat" else "unknown", "guard_query": g}
        d1 = self.check_direction(left, right, guard)["direction"]
        d2 = self.check_direction(right, left, guard)["direction"]
        return {"relation": classify(d1["status"], d2["status"]), "guard_query": g, "directions": {"old_only": d1, "new_only": d2}}

    def check_xor(self, left, right, guard):
        g = self.check_guard(guard)
        if g["status"] != "sat":
            return {"relation": "infeasible" if g["status"] == "unsat" else "unknown", "guard_query": g}
        key = ("xor", guard, tuple(sorted((left, right))))
        if key in self._cache:
            self.counts["cache_hits"] += 1
            return deepcopy(self._cache[key])
        s = self._group(guard)
        diff = z3.Xor(z3_term(left, self.env), z3_term(right, self.env))
        s.push()
        try:
            s.add(diff)
            self.counts["xor_checks"] += 1
            self.counts["solver_checks"] += 1
            st = str(s.check())
            if st == "sat":
                w = _witness_from_model(s.model(), self.env)
                require(evaluate_term(guard, w) and evaluate_term(left, w) != evaluate_term(right, w), "XOR witness invalid")
        finally:
            s.pop()
        rel = {"unsat": "equivalent", "sat": "not_equivalent"}.get(st, "unknown")
        res = {"relation": rel, "guard_query": g, "status": st}
        if st != "unknown":
            self._cache[key] = deepcopy(res)
        return res


def includes_fifo(old, new):
    def interval(g):
        node = guard_node(g)
        if g == "true":
            return None
        op, var, k = node
        lim = (1 << FIFO_BVS[var]) - 1
        return var, (0 if op == "ult" else k if op == "eq" else k + 1), (k - 1 if op == "ult" else k if op == "eq" else lim)
    if old == "true" or old == new:
        return True
    a, b = interval(old), interval(new)
    if a[1] == 0 and a[2] == (1 << FIFO_BVS[a[0]]) - 1:
        return True
    return b is not None and a[0] == b[0] and a[1] <= b[1] <= b[2] <= a[2]


def _shortest_path(entries, left, right, guard, excluded, same_only):
    adj = defaultdict(list)
    for ident, rec in sorted(entries.items()):
        if ident in excluded or (same_only and rec["guard"] != guard):
            continue
        if rec.get("kind") == "exact" and rec["guard"] != guard:
            continue
        adj[rec["left"]].append((rec["right"], ident))
        adj[rec["right"]].append((rec["left"], ident))
    todo = deque([(left, [])])
    seen = {left}
    while todo:
        src, path = todo.popleft()
        if src == right:
            return path
        for dst, ident in adj[src]:
            if dst not in seen:
                seen.add(dst)
                todo.append((dst, path + [(ident, src)]))
    return None


def generate_fifo_samples(guard, prepared, count=INITIAL_SAMPLES, seed=SAMPLE_SEED):
    node = guard_node(guard)
    bounds = {n: (0, (1 << w) - 1) for n, w in FIFO_BVS.items()}
    if guard != "true":
        op, var, k = node
        lim = (1 << FIFO_BVS[var]) - 1
        if op == "eq":
            bounds[var] = (k, k)
        elif op == "ult":
            bounds[var] = (0, k - 1)
        elif op == "ugt":
            bounds[var] = (k + 1, lim)
    by_var, by_width, cross = defaultdict(set), defaultdict(set), set()
    def scan(t):
        if not isinstance(t, tuple):
            return
        op, *args = t
        if op in CMP_OPS and len(args) == 2:
            a, b = args
            if isinstance(a, str) and a in FIFO_BVS and type(b) is int:
                by_var[a].add(b); by_width[FIFO_BVS[a]].add(b)
            elif isinstance(b, str) and b in FIFO_BVS and type(a) is int:
                by_var[b].add(a); by_width[FIFO_BVS[b]].add(a)
            elif isinstance(a, str) and a in FIFO_BVS and isinstance(b, str) and b in FIFO_BVS and a != b:
                cross.add(tuple(sorted((a, b))))
        for a in args:
            scan(a)
    scan(parse_term(guard))
    for n, src in prepared["atoms"].items():
        if n.startswith("bv_"):
            scan(parse_term(src))
    bv_names, bool_names = sorted(FIFO_BVS), sorted(FIFO_BOOLS)
    clamp = lambda v, lo, hi: max(lo, min(hi, v))
    interesting = {}
    for v in bv_names:
        lo, hi = bounds[v]
        cs = {lo, hi, clamp(lo + 1, lo, hi), clamp(hi - 1, lo, hi)}
        for c in by_var[v] | by_width[FIFO_BVS[v]]:
            for d in (-1, 0, 1):
                cs.add(clamp(c + d, lo, hi))
        interesting[v] = sorted(cs)
    rng = random.Random(seed)
    samples = []
    def add(bv_vals):
        st = {b: False for b in bool_names}
        st.update(bv_vals)
        require(evaluate_term(guard, st) is True, "FIFO sample violated guard")
        samples.append(st)
    add({v: bounds[v][0] for v in bv_names})
    add({v: bounds[v][1] for v in bv_names})
    ml = max((len(v) for v in interesting.values()), default=1)
    for idx in range(min(ml, count // 3)):
        add({v: interesting[v][idx % len(interesting[v])] for v in bv_names})
    for a, b in sorted(cross):
        if len(samples) >= count - 8:
            break
        lo_a, hi_a = bounds[a]; lo_b, hi_b = bounds[b]
        olo, ohi = max(lo_a, lo_b), min(hi_a, hi_b)
        if olo <= ohi:
            for anchor in sorted({olo, ohi, clamp((olo + ohi) // 2, olo, ohi)}):
                for delta in (0, -1, 1):
                    if len(samples) >= count - 4:
                        break
                    vals = {v: rng.choice(interesting[v]) for v in bv_names}
                    vals[a] = clamp(anchor, lo_a, hi_a)
                    vals[b] = clamp(anchor + delta, lo_b, hi_b)
                    add(vals)
    while len(samples) < count:
        use_int = (len(samples) % 2 == 0)
        vals = {
            v: bounds[v][0] if bounds[v][0] == bounds[v][1]
            else (rng.choice(interesting[v]) if use_int else rng.randint(bounds[v][0], bounds[v][1]))
            for v in bv_names
        }
        add(vals)
    return samples[:count]


def _atom_sig(parsed_atom, samples):
    op, a, b = parsed_atom
    mask = 0
    for i, st in enumerate(samples):
        va = a if type(a) is int else st[a]
        vb = b if type(b) is int else st[b]
        ok = (va == vb) if op == "eq" else (va < vb) if op == "ult" else (va <= vb) if op == "ule" else evaluate_term(parsed_atom, st)
        if ok:
            mask |= (1 << i)
    return mask


class FifoFactAuthority:
    def __init__(self):
        self.cache = {}
        self.counts = Counter()
        self.events = []

    def start_group(self):
        self.events = []

    def feasibility(self, guard):
        key = cache_key(guard, "feasibility")
        hit = key in self.cache
        if hit:
            rec = deepcopy(self.cache[key])
        else:
            rec, _ = _check(z3_term(guard_node(guard), z3_env()))
            if rec["status"] != "unknown":
                self.cache[key] = deepcopy(rec)
        self.counts["guard_requests"] += 1
        self.counts["guard_hits" if hit else "guard_misses"] += 1
        self.events.append({"kind": "guard", "guard": guard, "cache": "hit" if hit else "miss", "query": rec})
        return rec

    def _query_xor(self, guard, typed_left, typed_right, kind_prefix):
        key = cache_key(guard, "primitive-xor", typed_left, typed_right)
        hit = key in self.cache
        witness = None
        if hit:
            rec = deepcopy(self.cache[key])
            self.counts[kind_prefix + "_hits"] += 1
        else:
            env = z3_env()
            expr = z3.And(z3_term(guard_node(guard), env), z3.Xor(z3_term(typed_left, env), z3_term(typed_right, env)))
            rec, mod = _check(expr)
            if rec["status"] != "unknown":
                self.cache[key] = deepcopy(rec)
            self.counts[kind_prefix + "_misses"] += 1
            if mod is not None:
                witness = _witness_from_model(mod, env)
                require(evaluate_term(guard, witness) and evaluate_term(typed_left, witness) != evaluate_term(typed_right, witness),
                        "FIFO XOR counterexample failed concrete replay")
        self.counts[kind_prefix + "_requests"] += 1
        return hit, rec, witness

    def discover(self, prepared, guard):
        cid = context_id(guard)
        feas = self.feasibility(guard)
        roots = {_root_literal(s) for s in prepared["abstracts"]}
        sources = {n: s for n, s in prepared["atoms"].items() if n.startswith("bv_")}
        facts, receipts = [], {}
        if feas["status"] != "sat":
            return {"context_id": cid, "guard": guard, "feasibility": feas, "facts": facts, "receipts": receipts}

        def try_fact(left_a, right_t, typed_r):
            hit, rec, _ = self._query_xor(guard, sources[left_a], typed_r, "full")
            if rec["status"] != "unsat":
                return False
            name = "ctx-" + _digest([cid, left_a, right_t])[:24]
            facts.append({"name": name, "left": left_a, "right": right_t, "event_context": cid, "proof_status": "unsat"})
            receipts[name] = {"guard": guard, "typed_left": sources[left_a], "typed_right": typed_r, "query": rec}
            return True

        remaining = []
        for atom in sources:
            if atom in roots and roots & {"true", "false"}:
                remaining.append(atom); continue
            if try_fact(atom, "true", "true") or try_fact(atom, "false", "false"):
                continue
            remaining.append(atom)
        reps = []
        for atom in remaining:
            for rep in reps:
                if atom in roots and rep in roots:
                    continue
                if try_fact(atom, rep, sources[rep]) or try_fact(atom, f"(not {rep})", f"(not {sources[rep]})"):
                    break
            else:
                reps.append(atom)
        ev = {"context_id": cid, "guard": guard, "feasibility": feas, "facts": facts, "receipts": receipts}
        self.counts["full_discovery_groups"] += 1
        self.events.append({"kind": "full_discovery", "evidence": ev})
        return ev

    def certify_obligation(self, guard, left_atom, right_text, typed_left, typed_right, kind_prefix):
        require(self.cache.get(cache_key(guard, "feasibility"), {}).get("status") == "sat", "infeasible guard")
        cid = context_id(guard)
        hit, rec, witness = self._query_xor(guard, typed_left, typed_right, kind_prefix)
        ev = {
            "kind": "dependency" if kind_prefix == "dependency" else "demand_obligation",
            "guard": guard, "left": left_atom, "right": right_text,
            "typed_left": typed_left, "typed_right": typed_right,
            "cache": "hit" if hit else "miss", "status": rec["status"], "query": rec, "current_rule": None,
        }
        if rec["status"] == "unsat":
            row = {"name": "ctx-" + _digest([cid, left_atom, right_text])[:24], "left": left_atom, "right": right_text,
                   "event_context": cid, "proof_status": "unsat"}
            receipt = {"guard": guard, "typed_left": typed_left, "typed_right": typed_right, "query": rec}
            ev["current_rule"] = row["name"]
            self.events.append(ev)
            return "unsat", (row, receipt), None
        self.events.append(ev)
        return rec["status"], None, witness


def propose_fifo_candidates(prepared, guard, samples, authority, banned):
    cid = context_id(guard)
    roots = {_root_literal(s) for s in prepared["abstracts"]}
    sources = {n: s for n, s in prepared["atoms"].items() if n.startswith("bv_")}
    all_ones = (1 << len(samples)) - 1
    sigs = {n: _atom_sig(parse_term(s), samples) for n, s in sources.items()}
    def excluded(tl, tr):
        if (tl, tr) in banned:
            return True
        c = authority.cache.get(cache_key(guard, "primitive-xor", tl, tr))
        return c is not None and c["status"] != "unsat"
    cands, remaining = [], []
    def emit(la, rt, tl, tr):
        cands.append({
            "name": "cand-" + _digest([cid, la, rt])[:24], "left": la, "right": rt,
            "typed_left": tl, "typed_right": tr, "event_context": cid, "proof_status": "speculative",
        })
    for a in sources:
        if a in roots and roots & {"true", "false"}:
            remaining.append(a); continue
        if sigs[a] == all_ones and not excluded(sources[a], "true"):
            emit(a, "true", sources[a], "true")
        elif sigs[a] == 0 and not excluded(sources[a], "false"):
            emit(a, "false", sources[a], "false")
        else:
            remaining.append(a)
    buckets = defaultdict(list)
    for a in remaining:
        buckets[min(sigs[a], all_ones ^ sigs[a])].append(a)
    for bucket in buckets.values():
        if len(bucket) < 2:
            continue
        reps = []
        for a in bucket:
            placed = False
            for r in reps:
                if a in roots and r in roots:
                    continue
                if sigs[a] == sigs[r] and not excluded(sources[a], sources[r]):
                    emit(a, r, sources[a], sources[r]); placed = True; break
                if sigs[a] == (all_ones ^ sigs[r]) and not excluded(sources[a], f"(not {sources[r]})"):
                    emit(a, f"(not {r})", sources[a], f"(not {sources[r]})"); placed = True; break
            if not placed:
                reps.append(a)
    return cands


class FifoProofStore:
    def __init__(self, kind):
        self.kind = kind  # 'egg' or 'ordinary'
        self.entries = {}

    def add_egg(self, left, right, guard, evidence, prepared, proof):
        indexed = dict(zip(prepared["sources"], prepared["abstracts"], strict=True))
        by_name = {r["name"]: (r, evidence["receipts"][r["name"]]) for r in evidence["facts"]}
        names = sorted({s["rule"] for s in proof["steps"]} - _fixed_schemas().keys())
        require(names == proof["used_ground_rules"] and all(n in by_name for n in names), "missing ground dep")
        rows = [by_name[n][0] for n in names]
        used, _ = _replay_steps(indexed[left], indexed[right], proof["steps"], _schemas(rows), set(prepared["atoms"]))
        for r in rows:
            used |= _symbols(_plain(r["left"])) | _symbols(_plain(r["right"]))
        rec = {
            "kind": "egg", "scope": FIFO_SCOPE, "schema_sha256": FIFO_SCHEMA_SHA256, "rule_sha256": RULE_SHA256,
            "guard": guard, "context_id": context_id(guard), "left": left, "right": right,
            "abstracts": [indexed[left], indexed[right]],
            "atoms": dict(sorted((k, prepared["atoms"][k]) for k in used)),
            "steps": proof["steps"],
            "dependencies": [{"rule": by_name[n][0], "receipt": by_name[n][1]} for n in names],
        }
        ident = "proof-" + _digest(rec)
        self.entries.setdefault(ident, deepcopy(rec))
        return ident

    def add_ordinary_core(self, case, prepared, evidence, core):
        indexed = dict(zip(prepared["sources"], prepared["abstracts"], strict=True))
        abstracts = [indexed[case["left"]], indexed[case["right"]]]
        names = sorted(set(core["old_only"]["core"]) | set(core["new_only"]["core"]))
        rows = {r["name"]: r for r in evidence["facts"]}
        require(_core_check(abstracts, [rows[k] for k in names]) == "unsat", "ordinary FIFO core insufficient")
        rec = {
            "kind": "core", "scope": FIFO_SCOPE, "schema_sha256": FIFO_SCHEMA_SHA256,
            "guard": case["guard"], "left": case["left"], "right": case["right"],
            "abstracts": abstracts, "atoms": prepared["atoms"],
            "dependencies": [{"rule": rows[k], "receipt": evidence["receipts"][k]} for k in names],
        }
        ident = "ordinary-" + _digest(rec)
        self.entries.setdefault(ident, deepcopy(rec))
        return ident

    def add_exact(self, case):
        rec = {"kind": "exact", "scope": FIFO_SCOPE, "schema_sha256": FIFO_SCHEMA_SHA256,
               "guard": case["guard"], "left": case["left"], "right": case["right"], "source_request": case["id"]}
        ident = "ordinary-" + _digest(rec)
        self.entries.setdefault(ident, deepcopy(rec))
        return ident

    def targeted_lookup(self, authority, left, right, guard, prepared):
        indexed = dict(zip(prepared["sources"], prepared["abstracts"], strict=True))
        if indexed[left] == indexed[right]:
            return {"proved": True, "status": "identity", "edges": [], "blocked": []}
        blocked, excluded, validated = [], set(), {}
        for same in (True, False):
            while (path := _shortest_path(self.entries, left, right, guard, excluded, same)) is not None:
                edges, failed_id = [], None
                for entry_id, src in path:
                    if (entry_id, src) in validated:
                        edges.append(validated[entry_id, src]); continue
                    rec = self.entries[entry_id]
                    remapping, new_rows, fail = {}, [], None
                    for dep in rec.get("dependencies", []):
                        old_r, old_rc = dep["rule"], dep["receipt"]
                        st, cert, _ = authority.certify_obligation(
                            guard, old_r["left"], old_r["right"], old_rc["typed_left"], old_rc["typed_right"], "dependency"
                        )
                        if st != "unsat":
                            fail = {"entry_id": entry_id, "status": st, "typed_left": old_rc["typed_left"], "typed_right": old_rc["typed_right"]}
                            break
                        remapping[old_r["name"]] = cert[0]["name"]
                        new_rows.append(cert[0])
                    if fail is not None:
                        excluded.add(entry_id); blocked.append(fail); failed_id = entry_id; break
                    dst = rec["right"] if src == rec["left"] else rec["left"]
                    if self.kind == "egg":
                        steps = [{**s, "rule": remapping.get(s["rule"], s["rule"])} for s in rec["steps"]]
                        merged_atoms = {**prepared["atoms"], **rec["atoms"]}
                        _, rev = _replay_steps(*rec["abstracts"], steps, _schemas(new_rows), set(merged_atoms))
                        if src == rec["right"]:
                            steps = rev
                            _replay_steps(*reversed(rec["abstracts"]), steps, _schemas(new_rows), set(merged_atoms))
                        edge = {"entry_id": entry_id, "kind": "egg", "left": src, "right": dst, "old_guard": rec["guard"], "new_guard": guard, "steps": steps}
                    else:
                        if rec["kind"] == "core":
                            require(_core_check(rec["abstracts"], new_rows) == "unsat", "rebound FIFO core failed")
                        else:
                            require(rec["guard"] == guard, "exact entry cross-guard rejected")
                        edge = {"entry_id": entry_id, "kind": rec["kind"], "left": src, "right": dst, "old_guard": rec["guard"], "new_guard": guard}
                    validated[entry_id, src] = edge
                    edges.append(edge)
                if failed_id is not None:
                    continue
                status = "reused" if all(e["old_guard"] == guard for e in edges) else "revalidated"
                return {"proved": True, "status": status, "edges": edges, "blocked": blocked}
        return {"proved": False, "status": "blocked" if blocked else "miss", "edges": [], "blocked": blocked}


def build_fifo16x16_holdout():
    """Construct the frozen 16-entry x 16-bit FIFO stall-monitor holdout (16 requests, 15 groups)."""
    active = fold("and", ("have_prev", "(not prev_rst)", "(not rst)", "prev_m_valid", "(not prev_m_ready)"))
    valid_lost = "(not m_valid)"
    data_chg = "(ne m_data prev_m_data)"
    keep_chg = "(ne m_keep prev_m_keep)"
    last_chg = "(xor m_last prev_m_last)"
    user_chg = "(xor m_user prev_m_user)"
    stall_fail = fold("or", (valid_lost, data_chg, keep_chg, last_chg, user_chg))
    stall_core = f"(and {active} {stall_fail})"

    # Additional 16-entry / 16-bit FIFO occupancy, pointer, watermark, and input-hold checks
    # so the full monitor has ~19 distinct BV comparison atoms across 2/5/8/16-bit widths.
    cap_err = fold("or", (
        "(ugt fill_count 16)",
        "(and full (ult fill_count 16))",
        "(and empty (ugt fill_count 0))",
        "(and almost_full (ult fill_count 14))",
        "(and almost_empty (ugt fill_count 2))",
        "(and (eq fill_count 0) (ne wr_ptr rd_ptr))",
        "(and (eq fill_count 16) (eq wr_ptr rd_ptr))",
        "(and (ugt prev_fill_count 16) (not rst))",
        "(and (ugt watermark 16) (uge frame_len 1))",
        "(and (ugt stall_cycles 128) (eq s_data prev_s_data))",
        "(and (and s_valid (not s_ready)) (and (ult fill_count 16) (ne s_data 0)))",
    ))
    m_stall = f"(or {stall_core} {cap_err})"
    m_g16 = f"(and (ule fill_count 16) {m_stall})"
    m_g20 = f"(and (ult fill_count 20) {m_stall})"

    # F10: De Morgan / double negation + guard-dependent stall_cycles simplification under (eq stall_cycles 4).
    m_f10_rhs = (
        f"(and (not (not (ugt stall_cycles 0))) "
        f"(or (ult stall_cycles 2) (not (and (not {stall_core}) (not {cap_err})))))"
    )
    # F11: Exact unsigned 16-bit data (<=65535) and 2-bit keep (<=3) width boundary tautologies under true.
    m_f11_rhs = f"(and (and (ule m_data 65535) (ule m_keep 3)) {m_stall})"
    # F12: Weakened (dropped 16-bit data_chg check).
    m_f12_rhs = f"(or (and {active} {fold('or', (valid_lost, keep_chg, last_chg, user_chg))}) {cap_err})"
    # F13: Strengthened (extra alarm when m_keep == 0).
    m_f13_rhs = f"(or {m_stall} (and {active} (eq m_keep 0)))"
    # F14: Incomparable (swapped m_ready polarity in active trigger).
    active_bug = fold("and", ("have_prev", "(not prev_rst)", "(not rst)", "prev_m_valid", "prev_m_ready"))
    m_f14_rhs = f"(or (and {active_bug} {stall_fail}) {cap_err})"
    # F15: Distributive 4-way split of stall_core (requires distribution absent from frozen 23 rules).
    split_stall = fold("or", (
        f"(and {active} {valid_lost})",
        f"(and {active} {data_chg})",
        f"(and {active} {keep_chg})",
        f"(and {active} {last_chg})",
        f"(and {active} {user_chg})",
    ))
    m_f15_lhs = stall_core
    m_f15_rhs = split_stall

    rows = [
        ("F01", 0, "fifo16x16_stall", "(eq fill_count 8)", m_stall, m_g16, "equivalent", "cold_seed_16"),
        ("F02", 0, "fifo16x16_stall", "(eq fill_count 8)", m_g16, m_g20, "equivalent", "cold_seed_20"),
        ("F03", 1, "fifo16x16_stall", "(eq fill_count 12)", m_stall, m_g20, "equivalent", "cross_scope_2hop"),
        ("F04", 2, "fifo16x16_stall", "(eq fill_count 16)", m_stall, m_g16, "equivalent", "exact_capacity_16"),
        ("F05", 3, "fifo16x16_stall", "(eq fill_count 16)", m_g20, m_g16, "equivalent", "reverse_at_16"),
        ("F06", 4, "fifo16x16_stall", "(eq fill_count 17)", m_stall, m_g20, "equivalent", "blocked_but_equivalent"),
        ("F07", 5, "fifo16x16_stall", "(eq fill_count 17)", m_stall, m_g16, "weakened", "invalid_17_g16"),
        ("F08", 6, "fifo16x16_stall", "(eq fill_count 20)", m_stall, m_g20, "weakened", "invalid_20_g20"),
        ("F09", 7, "fifo16x16_stall", "(eq fill_count 8)", m_g16, m_stall, "equivalent", "return_warm_8"),
        ("F10", 8, "fifo16x16_stall", "(eq stall_cycles 4)", m_stall, m_f10_rhs, "equivalent", "cold_demorgan_guard"),
        ("F11", 9, "fifo16x16_stall", "true", m_stall, m_f11_rhs, "equivalent", "width_boundary_16b_2b"),
        ("F12", 10, "fifo16x16_stall", "(eq fill_count 8)", m_stall, m_f12_rhs, "weakened", "drop_16b_data_check"),
        ("F13", 11, "fifo16x16_stall", "(eq fill_count 8)", m_stall, m_f13_rhs, "strengthened", "extra_2b_keep_zero"),
        ("F14", 12, "fifo16x16_stall", "(eq fill_count 8)", m_stall, m_f14_rhs, "incomparable", "swapped_ready_polarity"),
        ("F15", 13, "fifo16x16_split", "(eq fill_count 8)", m_f15_lhs, m_f15_rhs, "equivalent", "distributive_split_stress"),
        ("F16", 14, "fifo16x16_stall", "(ult fill_count 0)", m_stall, m_g16, "infeasible", "infeasible_unsigned_guard"),
    ]
    cases = []
    for ident, rnd, prop, g, l, r, exp, tag in rows:
        for s in (g, l, r):
            parse_term(s)
        cases.append({
            "id": ident, "round": rnd, "property": prop, "guard": g,
            "left": l, "right": r, "expected_relation": exp,
            "cohort": "fifo16x16_holdout", "control": tag,
        })
    return cases


class FifoArm:
    """Unified runner for the 6 locked arms on the 16x16 FIFO holdout."""

    def __init__(self, name, legacy_bin, planner_bin):
        self.name = name
        self.legacy_bin = legacy_bin
        self.planner_bin = planner_bin
        self.task_contract = "equivalence_only" if name == "smt_xor_only" else "directional_classification"
        self.solver = FifoIncrementalSMT()
        self.authority = None if name.startswith("smt_") else FifoFactAuthority()
        self.store = None if name.startswith("smt_") else FifoProofStore("ordinary" if name.startswith("ordinary_") else "egg")
        self.memory = {} if name.startswith("smt_") else None
        self.boolean = Counter()
        self.graphs = Counter()
        self.timing = Counter()
        self.rows = []
        self.group_stats = []
        self.wall = 0.0

    def _mem_lookup(self, case):
        if parse_term(case["left"]) == parse_term(case["right"]):
            return []
        g = case["guard"]
        l, r = format_term(parse_term(case["left"])), format_term(parse_term(case["right"]))
        cands = {i: e for i, e in self.memory.items() if e["guard"] == g or includes_fifo(e["guard"], g)}
        path = _shortest_path(cands, l, r, g, set(), True) or _shortest_path(cands, l, r, g, set(), False)
        return None if path is None else [i for i, _ in path]

    def _run_smt(self, batch):
        guard = batch[0]["guard"]
        feas = self.solver.check_guard(guard)
        rows = []
        for c in batch:
            if feas["status"] != "sat":
                rec = {"relation": "infeasible" if feas["status"] == "unsat" else "unknown", "via": "guard"}
            else:
                route = self._mem_lookup(c)
                if route is not None:
                    via = "identity" if not route else ("same_scope" if all(self.memory[i]["guard"] == guard for i in route) else "subscope")
                    rec = {"relation": "equivalent", "via": via, "path": route}
                elif self.name == "smt_xor_only":
                    res = self.solver.check_xor(c["left"], c["right"], guard)
                    rec = {"relation": res["relation"], "via": "smt_xor"}
                    if res["relation"] == "equivalent":
                        self.memory[c["id"]] = {"left": format_term(parse_term(c["left"])), "right": format_term(parse_term(c["right"])), "guard": guard}
                else:
                    res = self.solver.compare(c["left"], c["right"], guard)
                    rec = {"relation": res["relation"], "via": "typed_smt"}
                    if res["relation"] == "equivalent":
                        self.memory[c["id"]] = {"left": format_term(parse_term(c["left"])), "right": format_term(parse_term(c["right"])), "guard": guard}
            rec["proof_backed"] = (rec["via"] == "identity")
            rec["solver_only_equivalent"] = (rec["relation"] == "equivalent" and not rec["proof_backed"])
            rows.append({"id": c["id"], **rec})
        return {"feasibility": feas, "rows": rows}

    def _run_assisted(self, batch):
        guard = batch[0]["guard"]
        auth = self.authority
        auth.start_group()
        sources = list(dict.fromkeys(s for c in batch for s in (c["left"], c["right"])))
        prepared = prepare(sources)
        source_ids = {s: f"t{i:03}" for i, s in enumerate(sources)}
        by_id = {v: k for k, v in source_ids.items()}
        feas = auth.feasibility(guard)
        if feas["status"] != "sat":
            rel = "infeasible" if feas["status"] == "unsat" else "unknown"
            rows = [{"id": c["id"], "relation": rel, "via": "guard", "proof_backed": False, "solver_only_equivalent": False} for c in batch]
            return {"prepared": prepared, "feasibility": feas, "fact_events": auth.events, "rows": rows}

        initial, verdicts = {}, {}
        for c in batch:
            lk = self.store.targeted_lookup(auth, c["left"], c["right"], guard, prepared)
            initial[c["id"]] = lk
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
                res = self.solver.compare(c["left"], c["right"], guard)
                triaged[c["id"]] = res
                if res["relation"] in ("strengthened", "weakened", "incomparable"):
                    verdicts[c["id"]] = {"relation": res["relation"], "via": "triage_typed"}
        pending = [c for c in pending if c["id"] not in verdicts]

        is_demand = self.name in ("egg_demand_triage", "ordinary_lazy_triage")
        is_ord = self.name.startswith("ordinary_")

        if pending and not is_demand:
            evidence = auth.discover(prepared, guard)
            if not is_ord:
                pairs = {}
                for c in pending:
                    p = (source_ids[c["left"]], source_ids[c["right"]])
                    pairs.setdefault(frozenset(p), p)
                idx_map = dict(zip(prepared["sources"], prepared["abstracts"], strict=True))
                keys = {k for p in pairs.values() for k in p}
                req = {
                    "context_id": evidence["context_id"],
                    "targets": [{"id": ident, "compact": idx_map[s], "event_context": evidence["context_id"]} for s, ident in source_ids.items() if ident in keys],
                    "pairs": [list(t) for t in pairs.values()],
                    "pattern_rules": PATTERN_RULES,
                    "ground_rules": evidence["facts"],
                }
                graph, proofs = invoke(req, self.legacy_bin, self.timing, self.name)
                graph_count(self.graphs, graph, proofs)
                for c in pending:
                    pair = pairs[frozenset((source_ids[c["left"]], source_ids[c["right"]]))]
                    proof = proofs[pair]
                    if proof["proved"]:
                        pid = self.store.add_egg(by_id[pair[0]], by_id[pair[1]], guard, evidence, prepared, proof)
                        verdicts[c["id"]] = {"relation": "equivalent", "via": "native_proof", "proof_id": pid}
                    else:
                        res = triaged.get(c["id"]) or self.solver.compare(c["left"], c["right"], guard)
                        verdicts[c["id"]] = {"relation": res["relation"], "via": "typed_fallback", "proof_id": None}
            else:
                rows_by_n = {r["name"]: r for r in evidence["facts"]}
                labels = {n: z3.Bool("__a_" + str(i)) for i, n in enumerate(rows_by_n)}
                by_lbl = {l.decl().name(): n for n, l in labels.items()}
                sol = _solver()
                for n, l in labels.items():
                    sol.add(z3.Implies(l, _boolean_fact(rows_by_n[n])))
                idx_map = dict(zip(prepared["sources"], prepared["abstracts"], strict=True))
                for c in pending:
                    ep = [idx_map[c["left"]], idx_map[c["right"]]]
                    core = {}
                    for d in ("old_only", "new_only"):
                        sol.push()
                        try:
                            sol.add(_boolean_goal(ep, d))
                            st = str(sol.check(*labels.values()))
                            self.boolean["boolean_direction_checks"] += 1
                            cr = sorted(by_lbl[x.decl().name()] for x in sol.unsat_core()) if st == "unsat" else []
                        finally:
                            sol.pop()
                        core[d] = {"status": st, "core": cr}
                    if all(v["status"] == "unsat" for v in core.values()):
                        pid = self.store.add_ordinary_core(c, prepared, evidence, core)
                        verdicts[c["id"]] = {"relation": "equivalent", "via": "ordinary_core", "proof_id": pid}
                    elif c["id"] in triaged and triaged[c["id"]]["relation"] == "equivalent":
                        pid = self.store.add_exact(c)
                        verdicts[c["id"]] = {"relation": "equivalent", "via": "typed_fallback", "proof_id": pid}
                    else:
                        sts = {}
                        for d, a, b in (("old_only", c["left"], c["right"]), ("new_only", c["right"], c["left"])):
                            sts[d] = "unsat" if core[d]["status"] == "unsat" else self.solver.check_direction(a, b, guard)["direction"]["status"]
                        rel = classify(sts["old_only"], sts["new_only"])
                        pid = self.store.add_exact(c) if rel == "equivalent" else None
                        verdicts[c["id"]] = {"relation": rel, "via": "typed_fallback", "proof_id": pid}

        elif pending and is_demand:
            samples = generate_fifo_samples(guard, prepared)
            banned, cert_map = set(), {}
            active = list(pending)
            cid = context_id(guard)
            idx_map = dict(zip(prepared["sources"], prepared["abstracts"], strict=True))
            for r_idx in range(1, MAX_DEMAND_ROUNDS + 1):
                if not active:
                    break
                cands = propose_fifo_candidates(prepared, guard, samples, auth, banned)
                cand_by_n = {c["name"]: c for c in cands}
                next_active = []
                if not is_ord:
                    pairs = {}
                    for c in active:
                        p = (source_ids[c["left"]], source_ids[c["right"]])
                        pairs.setdefault(frozenset(p), p)
                    ordered_pairs = list(pairs.values())
                    keys = {k for p in ordered_pairs for k in p}
                    req = {
                        "context_id": cid,
                        "targets": [{"id": ident, "compact": idx_map[s], "event_context": cid} for s, ident in source_ids.items() if ident in keys],
                        "pairs": [list(t) for t in ordered_pairs],
                        "pattern_rules": PATTERN_RULES,
                        "candidate_rules": [{k: c[k] for k in ("name", "left", "right", "event_context", "proof_status")} for c in cands],
                    }
                    graph, parsed = invoke_planner(req, self.planner_bin, self.timing, self.name)
                    self.graphs["graphs"] += 1
                    self.graphs["requested_pairs"] += len(parsed)
                    any_sat = False
                    pdec = {}
                    for pair in ordered_pairs:
                        pr = parsed[pair]
                        if not pr["merged"]:
                            pdec[pair] = ("unmerged", pr); continue
                        ok = True
                        for cn in pr["used_candidate_rules"]:
                            if cn in cert_map:
                                continue
                            cd = cand_by_n[cn]
                            st, ct, w = auth.certify_obligation(guard, cd["left"], cd["right"], cd["typed_left"], cd["typed_right"], "demand")
                            if st == "unsat":
                                cert_map[cn] = ct
                            else:
                                ok = False; banned.add((cd["typed_left"], cd["typed_right"]))
                                if st == "sat":
                                    any_sat = True
                                    if w is not None:
                                        samples.append(w)
                        if ok:
                            used_c = pr["used_candidate_rules"]
                            remap = {cn: cert_map[cn][0]["name"] for cn in used_c}
                            steps = [{**s, "rule": remap.get(s["rule"], s["rule"])} for s in pr["steps"]]
                            ev = {"context_id": cid, "guard": guard, "feasibility": feas,
                                  "facts": [cert_map[cn][0] for cn in used_c],
                                  "receipts": {cert_map[cn][0]["name"]: cert_map[cn][1] for cn in used_c}}
                            pf = {"proved": True, "steps": steps, "status": "checked_derivation",
                                  "used_ground_rules": sorted(remap.values())}
                            pid = self.store.add_egg(by_id[pair[0]], by_id[pair[1]], guard, ev, prepared, pf)
                            self.graphs["proved_pairs"] += 1
                            pdec[pair] = ("proved", pid)
                        else:
                            pdec[pair] = ("refuted", None)
                    for c in active:
                        pair = pairs[frozenset((source_ids[c["left"]], source_ids[c["right"]]))]
                        kind, data = pdec[pair]
                        if kind == "proved":
                            verdicts[c["id"]] = {"relation": "equivalent", "via": "demand_proof", "proof_id": data}
                        elif kind == "refuted" or (kind == "unmerged" and data["status"] == "limited" and any_sat):
                            next_active.append(c)
                        else:
                            res = triaged.get(c["id"]) or self.solver.compare(c["left"], c["right"], guard)
                            verdicts[c["id"]] = {"relation": res["relation"], "via": "typed_fallback", "proof_id": None}
                else:
                    labels = {c["name"]: z3.Bool("__sc_" + str(i)) for i, c in enumerate(cands)}
                    by_lbl = {l.decl().name(): n for n, l in labels.items()}
                    sol = _solver()
                    for c in cands:
                        sol.add(z3.Implies(labels[c["name"]], _boolean_fact(c)))
                    for c in active:
                        ep = [idx_map[c["left"]], idx_map[c["right"]]]
                        spec = {}
                        for d in ("old_only", "new_only"):
                            sol.push()
                            try:
                                sol.add(_boolean_goal(ep, d))
                                st = str(sol.check(*labels.values()))
                                self.boolean["boolean_direction_checks"] += 1
                                cr = sorted(by_lbl[x.decl().name()] for x in sol.unsat_core()) if st == "unsat" else []
                            finally:
                                sol.pop()
                            spec[d] = {"status": st, "core": cr}
                        if all(v["status"] == "unsat" for v in spec.values()):
                            used_c = sorted(set(spec["old_only"]["core"]) | set(spec["new_only"]["core"]))
                            ok = True
                            for cn in used_c:
                                if cn in cert_map:
                                    continue
                                cd = cand_by_n[cn]
                                st, ct, w = auth.certify_obligation(guard, cd["left"], cd["right"], cd["typed_left"], cd["typed_right"], "demand")
                                if st == "unsat":
                                    cert_map[cn] = ct
                                else:
                                    ok = False; banned.add((cd["typed_left"], cd["typed_right"]))
                                    if st == "sat" and w is not None:
                                        samples.append(w)
                            if ok:
                                remap = {cn: cert_map[cn][0]["name"] for cn in used_c}
                                ev = {"context_id": cid, "guard": guard, "feasibility": feas,
                                      "facts": [cert_map[cn][0] for cn in used_c],
                                      "receipts": {cert_map[cn][0]["name"]: cert_map[cn][1] for cn in used_c}}
                                rcore = {d: {"status": "unsat", "core": sorted(remap[cn] for cn in spec[d]["core"])} for d in ("old_only", "new_only")}
                                pid = self.store.add_ordinary_core(c, prepared, ev, rcore)
                                verdicts[c["id"]] = {"relation": "equivalent", "via": "ordinary_lazy_core", "proof_id": pid}
                            else:
                                next_active.append(c)
                        else:
                            if c["id"] in triaged and triaged[c["id"]]["relation"] == "equivalent":
                                pid = self.store.add_exact(c)
                                verdicts[c["id"]] = {"relation": "equivalent", "via": "typed_fallback", "proof_id": pid}
                            else:
                                sts = {}
                                for d, a, b in (("old_only", c["left"], c["right"]), ("new_only", c["right"], c["left"])):
                                    dc = spec[d]["core"]
                                    if spec[d]["status"] == "unsat" and all(cn in cert_map for cn in dc):
                                        require(_core_check(ep, [cert_map[cn][0] for cn in dc], d) == "unsat", "dir core failed")
                                        sts[d] = "unsat"
                                    else:
                                        sts[d] = self.solver.check_direction(a, b, guard)["direction"]["status"]
                                rel = classify(sts["old_only"], sts["new_only"])
                                pid = self.store.add_exact(c) if rel == "equivalent" else None
                                verdicts[c["id"]] = {"relation": rel, "via": "typed_fallback", "proof_id": pid}
                active = next_active
            for c in active:
                res = triaged.get(c["id"]) or self.solver.compare(c["left"], c["right"], guard)
                pid = self.store.add_exact(c) if (is_ord and res["relation"] == "equivalent") else None
                verdicts[c["id"]] = {"relation": res["relation"], "via": "typed_fallback", "proof_id": pid}

        rows = []
        for c in batch:
            v = verdicts[c["id"]]
            lk = initial[c["id"]]
            pb = False
            if v["relation"] == "equivalent":
                if v["via"] in ("identity", "native_proof", "demand_proof", "ordinary_core", "ordinary_lazy_core"):
                    pb = True
                elif v["via"] == "history":
                    pb = all(e.get("kind") != "exact" for e in lk.get("edges", []))
            rows.append({
                "id": c["id"], **v, "lookup": lk,
                "proof_backed": pb, "solver_only_equivalent": (v["relation"] == "equivalent" and not pb),
            })
        return {"prepared": prepared, "feasibility": feas, "fact_events": auth.events, "rows": rows}

    def group(self, batch):
        t0 = time.perf_counter()
        before_solver = self.solver.counts["solver_checks"]
        before_fact = (
            sum(self.authority.counts[k] for k in ("guard_misses", "full_misses", "dependency_misses", "demand_misses"))
            if self.authority else 0
        )
        before_graphs = self.graphs["graphs"]
        res = self._run_smt(batch) if self.name.startswith("smt_") else self._run_assisted(batch)
        dt = time.perf_counter() - t0
        self.wall += dt
        after_fact = (
            sum(self.authority.counts[k] for k in ("guard_misses", "full_misses", "dependency_misses", "demand_misses"))
            if self.authority else 0
        )
        solver_delta = self.solver.counts["solver_checks"] - before_solver
        fact_delta = after_fact - before_fact
        self.group_stats.append({
            "guard": batch[0]["guard"],
            "request_ids": [c["id"] for c in batch],
            "fact_typed_misses": fact_delta,
            "solver_typed_checks": solver_delta,
            "typed_checks": fact_delta + solver_delta,
            "native_calls": self.graphs["graphs"] - before_graphs,
            "wall_seconds": dt,
        })
        for c, r in zip(batch, res["rows"], strict=True):
            self.rows.append((c, r))
        return res

    def summary(self):
        rows = self.rows
        facts = dict(self.authority.counts) if self.authority else {}
        prim = sum(facts.get(k, 0) for k in ("guard_misses", "full_misses", "dependency_misses", "demand_misses"))
        eqs = [(c, r) for c, r in rows if c["expected_relation"] == "equivalent" and c["left"] != c["right"]]
        def ok(c, r):
            if self.name == "smt_xor_only":
                exp = c["expected_relation"] if c["expected_relation"] in ("equivalent", "infeasible", "unknown") else "not_equivalent"
                return r["relation"] == exp
            return r["relation"] == c["expected_relation"]
        return {
            "task_contract": self.task_contract,
            "requests": len(rows),
            "correct": sum(ok(c, r) for c, r in rows),
            "false_equivalent": sum(c["expected_relation"] != "equivalent" and r["relation"] == "equivalent" for c, r in rows),
            "infeasible_as_equivalent": sum(c["expected_relation"] == "infeasible" and r["relation"] == "equivalent" for c, r in rows),
            "via": dict(Counter(r["via"] for _, r in rows)),
            "nonidentity_equivalent": len(eqs),
            "nonidentity_equivalent_proof_backed": sum(r["proof_backed"] for _, r in eqs),
            "nonidentity_equivalent_solver_only": sum(r["solver_only_equivalent"] for _, r in eqs),
            "fact_counts": facts,
            "typed_solver_counts": dict(self.solver.counts),
            "boolean_checks": dict(self.boolean),
            "native_graph_counts": dict(self.graphs),
            "fact_typed_checks": prim,
            "all_typed_checks": prim + self.solver.counts["solver_checks"],
            "store_entries": len(self.memory) if self.memory is not None else len(self.store.entries),
            "wall_seconds": self.wall,
            "group_stats": self.group_stats,
        }


def audit_fifo_stores(stores):
    """Independently re-solve every stored dependency and replay every Egg proof & ordinary core."""
    t0 = time.perf_counter()
    egg_replayed, ord_replayed, deps_rechecked = 0, 0, 0
    for arm_name, entries in stores.items():
        # Verify zero speculative candidate leakage.
        text = json.dumps(entries)
        require('"cand-' not in text and '"speculative"' not in text, f"speculative leak in {arm_name}")
        if arm_name in ("egg_dependency_triage", "egg_demand_triage"):
            for ident, rec in entries.items():
                require(ident == "proof-" + _digest(rec), "tampered FIFO proof ID")
                rows = [d["rule"] for d in rec["dependencies"]]
                _replay_steps(*rec["abstracts"], rec["steps"], _schemas(rows), set(rec["atoms"]))
                for d in rec["dependencies"]:
                    rc = d["receipt"]
                    env = z3_env()
                    fresh, _ = _check(z3.And(z3_term(guard_node(rc["guard"]), env), z3.Xor(z3_term(rc["typed_left"], env), z3_term(rc["typed_right"], env))))
                    require(fresh["status"] == "unsat", "FIFO stored dependency not UNSAT")
                    _verify_query(rc["query"], fresh)
                    deps_rechecked += 1
                egg_replayed += 1
        elif arm_name in ("ordinary_dependency_triage", "ordinary_lazy_triage"):
            for ident, rec in entries.items():
                require(ident == "ordinary-" + _digest(rec), "tampered FIFO ordinary ID")
                if rec["kind"] == "core":
                    rows = [d["rule"] for d in rec["dependencies"]]
                    require(_core_check(rec["abstracts"], rows) == "unsat", "FIFO ordinary core replay failed")
                    for d in rec["dependencies"]:
                        rc = d["receipt"]
                        env = z3_env()
                        fresh, _ = _check(z3.And(z3_term(guard_node(rc["guard"]), env), z3.Xor(z3_term(rc["typed_left"], env), z3_term(rc["typed_right"], env))))
                        require(fresh["status"] == "unsat", "FIFO ordinary dep not UNSAT")
                        _verify_query(rc["query"], fresh)
                        deps_rechecked += 1
                    ord_replayed += 1
    return {
        "complete": True,
        "native_search_invoked": False,
        "replayed_egg_edges": egg_replayed,
        "replayed_ordinary_cores": ord_replayed,
        "rechecked_store_dependencies": deps_rechecked,
        "speculative_leaks": 0,
        "audit_seconds": time.perf_counter() - t0,
    }


def run_holdout(legacy_binary, planner_binary, output, *, repeats=5):
    legacy_binary = Path(legacy_binary).resolve(strict=True)
    planner_binary = Path(planner_binary).resolve(strict=True)
    output = Path(output)
    output.mkdir(parents=True, exist_ok=False)
    cases = build_fifo16x16_holdout()
    wl = "fifo16x16_holdout"
    proto = {
        "schema": 1,
        "protocol_path": str(HOLDOUT_PROTOCOL.relative_to(ROOT)),
        "protocol_sha256": digest(HOLDOUT_PROTOCOL),
        "legacy_binary_sha256": digest(legacy_binary),
        "planner_binary_sha256": digest(planner_binary),
        "scope": FIFO_SCOPE,
        "schema_sha256": FIFO_SCHEMA_SHA256,
        "rule_sha256": RULE_SHA256,
        "arms": list(ALL_ARMS),
        "repeats": repeats,
        "initial_samples": INITIAL_SAMPLES,
        "sample_seed": SAMPLE_SEED,
        "max_demand_rounds": MAX_DEMAND_ROUNDS,
        "environment": {"python": platform.python_version(), "z3": z3.get_version_string(), "machine": platform.machine()},
        "cases": cases,
    }
    dump(output / "protocol.json", proto)

    arm_list = list(ALL_ARMS)
    wall_samples = {a: [] for a in arm_list}
    oracle_seconds = 0.0
    oracles = {}
    canonical_summaries, canonical_stores = None, None
    per_req = {a: [] for a in arm_list}

    for rep in range(repeats):
        rotated = arm_list[rep % len(arm_list):] + arm_list[:rep % len(arm_list)]
        arm_objs = {a: FifoArm(a, legacy_binary, planner_binary) for a in rotated}
        stream = gzip.open(output / "groups.jsonl.gz", "wt", encoding="utf8") if rep == 0 else None
        try:
            for gidx, (key, batch) in enumerate(groups(cases), 1):
                rec = {"workload": wl, "group": gidx, "key": list(key), "cases": batch, "arms": {}}
                for a in rotated:
                    rec["arms"][a] = arm_objs[a].group(batch)
                if rep == 0:
                    rec["oracles"] = []
                    for c in batch:
                        t_o = time.perf_counter()
                        v = fresh_compare_fifo(c["left"], c["right"], c["guard"])
                        oracle_seconds += time.perf_counter() - t_o
                        require(v["relation"] == c["expected_relation"], f"FIFO holdout oracle mismatch {c['id']}: {v['relation']} != {c['expected_relation']}")
                        oracles[c["id"]] = v
                        rec["oracles"].append(v)
                for i, c in enumerate(batch):
                    v = oracles[c["id"]]
                    for a in rotated:
                        row = rec["arms"][a]["rows"][i]
                        exp = v["relation"] if (a != "smt_xor_only" or v["relation"] in ("equivalent", "infeasible", "unknown")) else "not_equivalent"
                        require(row["relation"] == exp, f"{a} wrong verdict on {c['id']}: {row['relation']} != {exp}")
                        if v["relation"] != "equivalent":
                            require(row["relation"] != "equivalent", f"{a} FALSE EQUIVALENCE on {c['id']}")
                if rep == 0:
                    for a in arm_list:
                        gstat = arm_objs[a].group_stats[-1]
                        for i, c in enumerate(batch):
                            row = rec["arms"][a]["rows"][i]
                            per_req[a].append({
                                "id": c["id"], "group": gidx, "guard": c["guard"], "control": c["control"],
                                "expected_relation": c["expected_relation"], "relation": row["relation"],
                                "via": row["via"], "proof_backed": row["proof_backed"],
                                "solver_only_equivalent": row["solver_only_equivalent"],
                                "group_typed_checks": gstat["typed_checks"],
                                "group_native_calls": gstat["native_calls"],
                                "group_wall_seconds": gstat["wall_seconds"],
                            })
                    stream.write(json.dumps(rec, sort_keys=True, separators=(",", ":")) + "\n")
                    stream.flush()
        finally:
            if stream is not None:
                stream.close()

        rep_sum = {a: arm_objs[a].summary() for a in arm_list}
        rep_st = {a: (arm_objs[a].memory if arm_objs[a].memory is not None else arm_objs[a].store.entries) for a in arm_list}
        for a in arm_list:
            wall_samples[a].append(rep_sum[a]["wall_seconds"])
        if rep == 0:
            canonical_summaries, canonical_stores = rep_sum, rep_st
        else:
            require(_strip_timings(rep_sum) == _strip_timings(canonical_summaries), f"FIFO repeat {rep} diverged")
            require(rep_st == canonical_stores, f"FIFO repeat {rep} stores diverged")
        print(f"FIFO holdout repeat {rep + 1}/{repeats} complete", flush=True)

    audit_rep = audit_fifo_stores(canonical_stores)
    timing_stats = {a: _quartiles(wall_samples[a]) for a in arm_list}
    cold_warm = {a: _cold_warm_split(canonical_summaries[a]["group_stats"]) for a in arm_list}
    summary = {
        "complete": True,
        "new_api_calls": 0,
        "repeats": repeats,
        "requests": len(cases),
        "groups": len(groups(cases)),
        "offline_oracle_seconds": oracle_seconds,
        "workloads": {wl: canonical_summaries},
        "cold_warm_typed_split": {wl: cold_warm},
        "interleaved_wall_seconds": {wl: timing_stats},
        "audit": audit_rep,
        "scope": FIFO_SCOPE,
    }
    dump(output / "stores.json", {wl: canonical_stores})
    dump(output / "per_request.json", {wl: per_req})
    dump(output / "summary.json", summary)
    dump(output / "audit.json", {
        **audit_rep,
        "evidence_sha256": {f: digest(output / f) for f in ("protocol.json", "groups.jsonl.gz", "stores.json", "per_request.json", "summary.json")},
    })
    return summary


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--legacy-binary", type=Path, required=True)
    p.add_argument("--planner-binary", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--repeats", type=int, default=5)
    args = p.parse_args()
    run_holdout(args.legacy_binary, args.planner_binary, args.output, repeats=args.repeats)
