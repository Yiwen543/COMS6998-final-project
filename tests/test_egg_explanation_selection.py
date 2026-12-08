"""Targeted unit tests for M4 dependency-aware explanation selection & ordinary core minimization."""
from collections import Counter
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from egg_demand_proof import generate_samples
from egg_dependency_reuse import CoreStore, FactAuthority
from egg_explanation_selection import dependency_cost, select_egg_pair_with_worker, select_ordinary_pair
from egg_regression_facts import prepare
from egg_regression_reuse import ProofStore
from egg_worker_client import PersistentEggWorker


WORKER_BIN = ROOT / "build/m4-cargo-target/release/egg_persistent_worker"
P = "m_valid"
G4 = "(eq data_n 4)"


class ExplanationSelectionTests(unittest.TestCase):
    def test_exact_static_interval_intersection_cost(self):
        """Static generality ranks 0-dep < broad joint threshold < narrow threshold < point equality."""
        c0 = dependency_cost([])
        c_taut = dependency_cost([("(ule m_data 255)", "true")])
        c_wide_2 = dependency_cost([("(ult data_n 12)", "true"), ("(ult data_n 16)", "true")])
        c_wide_1 = dependency_cost([("(ult data_n 12)", "true")])
        c_narrow = dependency_cost([("(ult data_n 8)", "true")])
        c_point = dependency_cost([("(eq data_n 4)", "true")])

        self.assertEqual(c0, (0.0, 0))
        self.assertEqual(c_taut, (0.0, 1))
        # Exact interval intersection: (ult data_n 12) & (ult data_n 16) == [0, 11] (12.415 bits),
        # same bits as (ult data_n 12) alone, tie-broken by dep count 1 < 2.
        self.assertAlmostEqual(c_wide_2[0], c_wide_1[0], places=5)
        self.assertLess(c_wide_1, c_wide_2)
        self.assertLess(c_wide_2, c_narrow)
        self.assertLess(c_narrow, c_point)

    def test_tier0_guard_independent_proof_beats_point_shortcut(self):
        """S1: 0-dependency algebraic proof beats 1-dependency (eq data_n 4)=true shortcut."""
        left = f"(and (or (eq data_n 4) (or m_valid (not m_valid))) {P})"
        right = P
        prepared = prepare([left, right])
        case = {"id": "s1", "guard": G4, "left": left, "right": right}
        source_ids = {left: "t000", right: "t001"}

        # Egg selection
        auth_e = FactAuthority()
        f4 = auth_e.feasibility(G4)
        store_e = ProofStore()
        with PersistentEggWorker(WORKER_BIN) as w:
            ok, v, telem = select_egg_pair_with_worker(
                case, prepared, G4, f4, source_ids, auth_e, store_e, w, generate_samples(G4, prepared)
            )
        self.assertTrue(ok)
        self.assertTrue(telem["tier0_proved"])
        self.assertEqual(telem["final_cost"], (0.0, 0))
        self.assertEqual(len(store_e.entries[v["proof_id"]]["dependencies"]), 0)
        self.assertEqual(auth_e.counts["demand_misses"], 0)

        # Ordinary selection
        auth_o = FactAuthority()
        f4o = auth_o.feasibility(G4)
        bcounts = Counter()
        store_o = CoreStore(bcounts)
        ok_o, vo, _, telem_o = select_ordinary_pair(
            case, prepared, G4, f4o, auth_o, store_o, bcounts, generate_samples(G4, prepared)
        )
        self.assertTrue(ok_o)
        self.assertTrue(telem_o["tier0_proved"])
        self.assertEqual(len(store_o.entries[vo["proof_id"]]["dependencies"]), 0)
        self.assertEqual(auth_o.counts["demand_misses"], 0)

    def test_broad_threshold_replaces_brittle_point_equality(self):
        """S2: {(ult data_n 12), (ult data_n 16)} replaces brittle (eq data_n 4)=true without future-guard knowledge."""
        left = f"(and (or (eq data_n 4) (and (ult data_n 12) (ult data_n 16))) {P})"
        right = P
        prepared = prepare([left, right])
        case = {"id": "s2", "guard": G4, "left": left, "right": right}
        source_ids = {left: "t000", right: "t001"}

        auth_e = FactAuthority()
        f4 = auth_e.feasibility(G4)
        store_e = ProofStore()
        with PersistentEggWorker(WORKER_BIN) as w:
            ok, v, telem = select_egg_pair_with_worker(
                case, prepared, G4, f4, source_ids, auth_e, store_e, w, generate_samples(G4, prepared)
            )
        self.assertTrue(ok)
        self.assertGreater(telem["selection_improvements"], 0)
        deps_e = sorted(d["receipt"]["typed_left"] for d in store_e.entries[v["proof_id"]]["dependencies"])
        self.assertEqual(deps_e, ["(ult data_n 12)", "(ult data_n 16)"])

        auth_o = FactAuthority()
        f4o = auth_o.feasibility(G4)
        bcounts = Counter()
        store_o = CoreStore(bcounts)
        ok_o, vo, _, telem_o = select_ordinary_pair(
            case, prepared, G4, f4o, auth_o, store_o, bcounts, generate_samples(G4, prepared)
        )
        self.assertTrue(ok_o)
        deps_o = sorted(d["receipt"]["typed_left"] for d in store_o.entries[vo["proof_id"]]["dependencies"])
        self.assertEqual(deps_o, ["(ult data_n 12)", "(ult data_n 16)"])


if __name__ == "__main__":
    unittest.main()
