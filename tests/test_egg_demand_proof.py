"""Targeted unit tests and negative/control checks for M4 demand-driven proof construction."""
from collections import Counter
import json
import os
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from egg_demand_proof import (
    SpeculativeCoreSession,
    certify_candidate,
    generate_samples,
    invoke_planner,
    parse_candidate_plan,
    plan_payload,
    promote_egg_candidate_proof,
    promote_ordinary_candidate_core,
    propose_candidates,
)
from egg_dependency_reuse import CoreStore, FactAuthority
from egg_regression_check import check_graph
from egg_regression_facts import context_id, prepare
from egg_regression_reuse import ProofStore
from run_egg_demand_proof import DemandArm, XorOnlyArm


def _resolve_bin(env_key, name):
    if env_key in os.environ:
        return Path(os.environ[env_key])
    for rel in (f"build/m4-cargo-target/release/{name}", f"egraph/target/release/{name}"):
        p = ROOT / rel
        if p.exists():
            return p
    return ROOT / f"egraph/target/release/{name}"


PLANNER_BIN = _resolve_bin("M4_PLANNER_BIN", "egg_demand_planner")
LEGACY_BIN = _resolve_bin("M4_LEGACY_BIN", "egg_regression_forms")

P = "m_valid"
Q = "(and (ult data_n 8) m_valid)"
R = "(and (ult data_n 9) m_valid)"
G4 = "(eq data_n 4)"
G5 = "(eq data_n 5)"
G8 = "(eq data_n 8)"
G_INF = "(ult data_n 0)"


class DemandDrivenProofTests(unittest.TestCase):
    def test_negative_wrong_guard_rejected_for_egg_and_ordinary(self):
        """Premise certified under N=4 must be rejected if promoted under N=8 or N=5."""
        prepared = prepare([P, Q])
        auth = FactAuthority()
        f4 = auth.feasibility(G4)
        f8 = auth.feasibility(G8)
        self.assertEqual(f4["status"], "sat")
        self.assertEqual(f8["status"], "sat")

        # Generate candidate under G4 and certify it under G4.
        samples4 = generate_samples(G4, prepared)
        cands4 = propose_candidates(prepared, G4, samples4, auth)
        cand_lt8 = next(c for c in cands4 if c["typed_left"] == "(ult data_n 8)" and c["typed_right"] == "true")
        status, cert4, _, _ = certify_candidate(auth, G4, prepared, cand_lt8)
        self.assertEqual(status, "unsat")

        # Build a candidate plan under G4 (which uses cand_lt8).
        src_ids = {P: "t000", Q: "t001"}
        req4 = plan_payload(prepared, G4, src_ids, [("t000", "t001")], cands4)
        _, parsed4 = invoke_planner(req4, PLANNER_BIN, Counter(), "test")
        plan4 = parsed4[("t000", "t001")]
        self.assertTrue(plan4["merged"])
        self.assertEqual(plan4["used_candidate_rules"], [cand_lt8["name"]])

        # Attempt to promote G4-certified receipt under G8 or G5 -> MUST RAISE!
        egg_store = ProofStore()
        for wrong_guard, wrong_feas in ((G8, f8), (G5, auth.feasibility(G5))):
            with self.assertRaisesRegex(ValueError, "different guard|uncertified"):
                promote_egg_candidate_proof(
                    P, Q, wrong_guard, wrong_feas, prepared, plan4, {cand_lt8["name"]: cert4}, egg_store
                )
        self.assertEqual(len(egg_store.entries), 0)

        # Same wrong-guard rejection for ordinary-lazy core promotion.
        bcounts = Counter()
        spec = SpeculativeCoreSession(prepared, cands4, bcounts).plan_pair(P, Q)
        ord_store = CoreStore(bcounts)
        case8 = {"id": "neg-wrong-guard", "guard": G8, "left": P, "right": Q}
        with self.assertRaisesRegex(ValueError, "different guard|uncertified"):
            promote_ordinary_candidate_core(case8, G8, f8, prepared, spec, {cand_lt8["name"]: cert4}, ord_store)
        self.assertEqual(len(ord_store.entries), 0)

        # Also: certifying a G4-context candidate under G8 directly must fail context check.
        with self.assertRaisesRegex(ValueError, "cross-context"):
            certify_candidate(auth, G8, prepared, cand_lt8)

    def test_negative_uncertified_premise_and_planner_isolation(self):
        """Speculative candidate facts cannot be promoted without UNSAT certification or fed to check_graph."""
        prepared = prepare([P, Q])
        auth = FactAuthority()
        f4 = auth.feasibility(G4)
        samples4 = generate_samples(G4, prepared)
        cands4 = propose_candidates(prepared, G4, samples4, auth)
        src_ids = {P: "t000", Q: "t001"}
        req4 = plan_payload(prepared, G4, src_ids, [("t000", "t001")], cands4)
        graph4, parsed4 = invoke_planner(req4, PLANNER_BIN, Counter(), "test")
        plan4 = parsed4[("t000", "t001")]

        # 1. Feeding speculative planner output to trusted check_graph must fail.
        with self.assertRaises(ValueError):
            check_graph(req4, graph4)

        # 2. Promoting Egg plan with empty certified_by_cand must fail.
        egg_store = ProofStore()
        with self.assertRaisesRegex(ValueError, "uncertified candidate premise"):
            promote_egg_candidate_proof(P, Q, G4, f4, prepared, plan4, {}, egg_store)
        self.assertEqual(len(egg_store.entries), 0)

        # 3. Promoting ordinary speculative core with empty certified_by_cand must fail.
        bcounts = Counter()
        spec = SpeculativeCoreSession(prepared, cands4, bcounts).plan_pair(P, Q)
        ord_store = CoreStore(bcounts)
        case4 = {"id": "neg-uncert", "guard": G4, "left": P, "right": Q}
        with self.assertRaisesRegex(ValueError, "uncertified ordinary core premise"):
            promote_ordinary_candidate_core(case4, G4, f4, prepared, spec, {}, ord_store)
        self.assertEqual(len(ord_store.entries), 0)

        # 4. Planner binary rejects a ground rule claiming proof_status="unsat" or ctx- prefix.
        bad_req = json.loads(json.dumps(req4))
        bad_req["candidate_rules"][0]["proof_status"] = "unsat"
        proc = subprocess.run([str(PLANNER_BIN)], input=json.dumps(bad_req), text=True, capture_output=True)
        self.assertNotEqual(proc.returncode, 0)

    def test_control_speculative_cegar_sat_refines_and_finds_alternate_proof(self):
        """A spurious SAT candidate is rejected, refined via Z3 counterexample, and an alternative proof succeeds."""
        # Under G8 = (eq data_n 8):
        #   (eq 4 data_index) = true is FALSE (SAT),
        #   (ult data_n 9) = true and (ult data_n 10) = true are TRUE (UNSAT).
        # Path 1 via spurious (eq data_index 4)=true is shorter (1 premise, 3 rewrites);
        # Path 2 via valid (ult data_n 9)=true & (ult data_n 10)=true is longer (2 premises).
        # With an intentionally weak 1-sample initial set where data_index == 4, Round 1
        # proposes the spurious candidate and both Egg and ordinary-lazy must refute it via
        # exact-width Z3 SAT, refine samples with the counterexample, and prove via Path 2.
        left = "(and (or (eq data_index 4) (and (ult data_n 9) (ult data_n 10))) m_valid)"
        right = "m_valid"
        prepared = prepare([left, right])
        weak_sample = [{
            "rst": False, "s_valid": False, "s_last": False, "s_ready": False,
            "m_valid": False, "m_last": False, "m_ready": False, "h_valid": False,
            "h_ready": False, "h_pad": False, "h_truncate": False, "phase_post": False,
            "final_sample": False, "input_open": False, "data_done": False, "header_done": False,
            "s_data": 0, "m_data": 0, "data_byte": 0, "h_length": 0, "h_original_length": 0,
            "input_count": 0, "data_count": 0, "header_count": 0, "data_index": 4,
            "data_n": 8, "header_n": 0,
        }]

        for arm_name in ("egg_demand_triage", "ordinary_lazy_triage"):
            with self.subTest(arm=arm_name):
                arm = DemandArm(arm_name, PLANNER_BIN)
                feas = arm.authority.feasibility(G8)
                samples = list(weak_sample)
                case = {"id": "cegar-1", "round": 0, "property": "ctrl", "guard": G8,
                        "left": left, "right": right, "expected_relation": "equivalent"}
                cands_r1 = propose_candidates(prepared, G8, samples, arm.authority)
                self.assertTrue(
                    any(c["typed_left"] == "(eq 4 data_index)" and c["typed_right"] == "true" for c in cands_r1),
                    "expected weak 1-sample set to emit spurious (eq 4 data_index)=true candidate",
                )
                if arm.ordinary:
                    verdicts, rounds = arm._run_ordinary_lazy(prepared, G8, feas, [case], {}, samples)
                else:
                    src_ids = {left: "t000", right: "t001"}
                    verdicts, rounds = arm._run_egg_demand(prepared, G8, feas, src_ids, [case], {}, samples)
                v = verdicts["cegar-1"]
                self.assertEqual(v["relation"], "equivalent")
                self.assertIn(v["via"], ("demand_proof", "ordinary_lazy_core"))
                self.assertIsNotNone(v["proof_id"])
                # Verify CEGAR actually refuted the spurious candidate in Round 1 and succeeded in Round 2 (Egg),
                # and in both arms never stored the false premise (eq 4 data_index).
                if arm_name == "egg_demand_triage":
                    self.assertEqual(len(rounds), 2)
                    self.assertTrue(
                        any(f["typed_left"] == "(eq 4 data_index)" and f["status"] == "sat" for f in rounds[0]["failed_candidates"])
                    )
                rec = arm.store.entries[v["proof_id"]]
                deps = sorted((d["receipt"]["typed_left"], d["receipt"]["typed_right"]) for d in rec["dependencies"])
                self.assertEqual(deps, [("(ult data_n 10)", "true"), ("(ult data_n 9)", "true")])

    def test_control_blocked_but_equivalent_historical_and_budget_fallback(self):
        """Historical blocked-but-equivalent (C05 pattern) reproves on-demand; unprovable equivalent stays solver-only."""
        # Part A: Historical blocked-but-equivalent (P<->Q, Q<->R at N=4; then P<->R at N=8).
        for arm_name in ("egg_demand_triage", "ordinary_lazy_triage"):
            with self.subTest(arm=arm_name):
                arm = DemandArm(arm_name, PLANNER_BIN)
                g1 = [
                    {"id": "B01", "round": 0, "property": "p", "guard": G4, "left": P, "right": Q, "expected_relation": "equivalent"},
                    {"id": "B02", "round": 0, "property": "p", "guard": G4, "left": Q, "right": R, "expected_relation": "equivalent"},
                ]
                r1 = arm.group(g1)
                self.assertTrue(all(row["proof_backed"] for row in r1["rows"]))
                # Now P<->R under N=8: old path through Q is blocked by SAT (ult data_n 8)=true,
                # yet P<->R is still equivalent and gets a fresh demand-driven proof!
                g2 = [
                    {"id": "B03", "round": 1, "property": "p", "guard": G8, "left": P, "right": R, "expected_relation": "equivalent"},
                ]
                r2 = arm.group(g2)
                row = r2["rows"][0]
                self.assertEqual(row["relation"], "equivalent")
                self.assertEqual(row["lookup"]["status"], "blocked")
                self.assertTrue(row["proof_backed"])
                self.assertFalse(row["solver_only_equivalent"])
                self.assertIn(row["via"], ("demand_proof", "ordinary_lazy_core"))
                # Must have certified ONLY 1 demand obligation ((ult data_n 9)=true) in group 2!
                self.assertEqual(arm.group_stats[-1]["demand_cert_typed_misses"], 1)
                self.assertEqual(arm.group_stats[-1]["full_discovery_typed_misses"], 0)

        # Part B: Solver-only vs proof-backed distinction on BV arithmetic equivalence beyond primitive facts.
        arith_left = "(or (ult data_index 4) (eq data_index 4))"
        arith_right = "(ule data_index 4)"
        arith_batch = [
            {"id": "AR01", "round": 0, "property": "arith", "guard": "true",
             "left": arith_left, "right": arith_right, "expected_relation": "equivalent"}
        ]
        for arm_name in ("egg_demand_triage", "ordinary_lazy_triage"):
            with self.subTest(arith_arm=arm_name):
                arm = DemandArm(arm_name, PLANNER_BIN)
                res = arm.group(arith_batch)
                row = res["rows"][0]
                self.assertEqual(row["relation"], "equivalent")
                self.assertEqual(row["via"], "typed_fallback")
                self.assertFalse(row["proof_backed"])
                self.assertTrue(row["solver_only_equivalent"])

    def test_negative_infeasible_guard_and_unsigned_width_semantics(self):
        """Infeasible guard (ult data_n 0) must never pass as equivalent; exact unsigned width limits respected."""
        batch_inf = [
            {"id": "INF01", "round": 0, "property": "p", "guard": G_INF,
             "left": P, "right": Q, "expected_relation": "infeasible"}
        ]
        for arm_name in ("egg_demand_triage", "ordinary_lazy_triage"):
            arm = DemandArm(arm_name, PLANNER_BIN)
            res = arm.group(batch_inf)
            row = res["rows"][0]
            self.assertEqual(row["relation"], "infeasible")
            self.assertEqual(row["via"], "guard")
            self.assertFalse(row["proof_backed"])
            self.assertFalse(row["solver_only_equivalent"])
            # Direct certify_candidate under infeasible guard must raise.
            prepared = prepare([P, Q])
            fake_cand = {
                "name": "cand-fake", "left": next(k for k in prepared["atoms"] if k.startswith("bv_")),
                "right": "true", "typed_left": "(ult data_n 8)", "typed_right": "true",
                "event_context": context_id(G_INF), "proof_status": "speculative",
            }
            with self.assertRaisesRegex(ValueError, "feasible"):
                certify_candidate(arm.authority, G_INF, prepared, fake_cand)

        # Also test XorOnlyArm on infeasible guard.
        xor_arm = XorOnlyArm()
        xres = xor_arm.group(batch_inf)
        self.assertEqual(xres["rows"][0]["relation"], "infeasible")

        # Exact 8-bit unsigned width boundary: (ule m_data 255) is always true on 8-bit unsigned m_data.
        w_left = "m_valid"
        w_right = "(and (ule m_data 255) m_valid)"
        w_batch = [
            {"id": "W8-01", "round": 0, "property": "w8", "guard": "true",
             "left": w_left, "right": w_right, "expected_relation": "equivalent"}
        ]
        for arm_name in ("egg_demand_triage", "ordinary_lazy_triage"):
            arm = DemandArm(arm_name, PLANNER_BIN)
            res = arm.group(w_batch)
            row = res["rows"][0]
            self.assertEqual(row["relation"], "equivalent")
            self.assertTrue(row["proof_backed"])
            self.assertEqual(arm.group_stats[-1]["demand_cert_typed_misses"], 1)


if __name__ == "__main__":
    unittest.main()
