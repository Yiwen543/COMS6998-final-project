"""Unit tests for M4 persistent Rust worker isolation and subprocess parity."""
from collections import Counter
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from egg_demand_proof import generate_samples, invoke_planner, parse_candidate_plan, plan_payload, propose_candidates
from egg_dependency_reuse import FactAuthority
from egg_regression_check import PATTERN_RULES, check_graph
from egg_regression_facts import context_id, prepare
from egg_worker_client import PersistentEggWorker
from run_egg_regression import invoke, payload as legacy_payload


CARGO_REL = ROOT / "build/m4-cargo-target/release"
WORKER_BIN = CARGO_REL / "egg_persistent_worker"
PLANNER_BIN = CARGO_REL / "egg_demand_planner"
LEGACY_BIN = CARGO_REL / "egg_regression_forms"


class PersistentWorkerTests(unittest.TestCase):
    def test_cross_request_fresh_egraph_isolation(self):
        """A candidate equality in request 1 must NEVER leak into request 2 on the same worker."""
        ctx1 = "ctx-iso-1"
        ctx2 = "ctx-iso-2"
        req1 = {
            "context_id": ctx1,
            "targets": [
                {"id": "t0", "compact": "(and bv_a m_valid)", "event_context": ctx1},
                {"id": "t1", "compact": "m_valid", "event_context": ctx1},
            ],
            "pairs": [["t0", "t1"]],
            "pattern_rules": PATTERN_RULES,
            "candidate_rules": [{
                "name": "cand-a-true", "left": "bv_a", "right": "true",
                "event_context": ctx1, "proof_status": "speculative",
            }],
        }
        req2 = {
            "context_id": ctx2,
            "targets": [
                {"id": "t0", "compact": "(and bv_a m_valid)", "event_context": ctx2},
                {"id": "t1", "compact": "m_valid", "event_context": ctx2},
            ],
            "pairs": [["t0", "t1"]],
            "pattern_rules": PATTERN_RULES,
            "candidate_rules": [],
        }
        with PersistentEggWorker(WORKER_BIN) as w:
            g1, _ = w.request("plan", req1)
            p1 = parse_candidate_plan(req1, g1)
            self.assertTrue(p1[("t0", "t1")]["merged"])
            g2, _ = w.request("plan", req2)
            p2 = parse_candidate_plan(req2, g2)
            self.assertFalse(p2[("t0", "t1")]["merged"])
            self.assertEqual(w.calls, 2)

    def test_mode_isolation_and_exact_parity_with_subprocess(self):
        """Worker plan/prove outputs match subprocess binaries exactly and reject crossed modes."""
        p, q, g4 = "m_valid", "(and (ult data_n 8) m_valid)", "(eq data_n 4)"
        prepared = prepare([p, q])
        src_ids = {p: "t000", q: "t001"}
        auth = FactAuthority()
        auth.feasibility(g4)
        samples = generate_samples(g4, prepared)
        cands = propose_candidates(prepared, g4, samples, auth)
        plan_req = plan_payload(prepared, g4, src_ids, [("t000", "t001")], cands)
        sub_plan_graph, sub_plan = invoke_planner(plan_req, PLANNER_BIN, Counter(), "sub")

        ev = auth.discover(prepared, g4)
        prove_req = legacy_payload(prepared, ev, src_ids, [("t000", "t001")])
        sub_prove_graph, sub_prove = invoke(prove_req, LEGACY_BIN, Counter(), "sub")

        with PersistentEggWorker(WORKER_BIN) as w:
            w_plan_graph, _ = w.request("plan", plan_req)
            w_plan = parse_candidate_plan(plan_req, w_plan_graph)
            self.assertEqual(w_plan_graph, sub_plan_graph)
            self.assertEqual(w_plan, sub_plan)

            w_prove_graph, _ = w.request("prove", prove_req)
            w_prove = check_graph(prove_req, w_prove_graph)
            self.assertEqual(w_prove_graph, sub_prove_graph)
            self.assertEqual(w_prove, sub_prove)

            # Sending a plan payload to 'prove' or prove payload to 'plan' must raise.
            with self.assertRaises(ValueError):
                w.request("prove", plan_req)
            with self.assertRaises(ValueError):
                w.request("plan", prove_req)


if __name__ == "__main__":
    unittest.main()
