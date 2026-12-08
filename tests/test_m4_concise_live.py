"""Unit tests for M4 Stage 3 concise live LLM runner, fail-closed USD ledger, and fixture mode."""
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from audit_m4_concise_live import audit_live
from egg_fifo_loop_provider import ProviderError
from run_m4_concise_live import BudgetLedger, run


WORKER_BIN = ROOT / "build/m4-cargo-target/release/egg_persistent_worker"


class ConciseLiveRunnerTests(unittest.TestCase):
    def test_budget_ledger_fail_closed_and_retains_error_reserve(self):
        with tempfile.TemporaryDirectory() as tmp:
            ledger = BudgetLedger(Path(tmp) / "ledger.jsonl", ceiling_usd=0.15, max_output_tokens=2048)
            r1 = ledger.reserve("c1", "hello")
            self.assertGreater(r1, 0.05)
            # Second reserve would exceed 0.15 -> MUST fail closed BEFORE dispatch!
            with self.assertRaisesRegex(RuntimeError, "Budget ceiling"):
                ledger.reserve("c2", "hello")
            # Error retains full reserve (never releases unknown spend).
            ledger.retain_on_error("c1", r1, "timeout")
            self.assertAlmostEqual(ledger.committed_usd, r1, places=6)
            self.assertAlmostEqual(ledger.unresolved_reserved_usd, r1, places=6)

            # Separate ledger settling cleanly releases unused reserve.
            l2 = BudgetLedger(Path(tmp) / "ledger2.jsonl", ceiling_usd=5.0, max_output_tokens=2048)
            r2 = l2.reserve("c1", "hello")
            actual = l2.settle("c1", r2, {"input_tokens": 1000, "output_tokens": 500, "total_tokens": 1500})
            self.assertAlmostEqual(l2.unresolved_reserved_usd, 0.0, places=6)
            self.assertAlmostEqual(l2.settled_usd, actual, places=6)
            self.assertLess(actual, r2)

    def test_fixture_end_to_end_and_prompt_parity(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "fixture-run"
            summary = run(worker_binary=WORKER_BIN, output=out, mode="fixture", attempts=3)
            self.assertTrue(summary["complete"])
            self.assertEqual(summary["paid_api_calls"], 0)
            for tname, arms in summary["tasks"].items():
                for arm_name, st in arms.items():
                    self.assertEqual(st["qualified_stages"], 3, f"{tname}/{arm_name}")
                    self.assertEqual(st["total_attempts"], 3)
                ord_b = arms["ordinary_lazy_concise"]["prompt_bytes"]
                egg_b = arms["egg_demand_concise"]["prompt_bytes"]
                # Verify prompt parity (eliminating M3's 2x-3x Egg token bloat).
                self.assertLessEqual(egg_b / ord_b, 1.15, f"{tname}: egg prompt bloat {egg_b}/{ord_b}")
            # Also exercise the standalone offline auditor on the fixture output.
            (out / "budget-ledger.jsonl").write_text("", encoding="utf8")
            aud = audit_live(out, out / "audit.json")
            self.assertTrue(aud["complete"])
            self.assertEqual(aud["rechecked_oracle_calls"], 18)
            self.assertEqual(aud["secret_leaks"], 0)

    def test_live_mode_rejects_missing_key_and_handles_provider_error_safely(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaisesRegex(ValueError, "key-file"):
                run(worker_binary=WORKER_BIN, output=Path(tmp) / "no-key", mode="live")

            # Mock provider raising ProviderError -> retains reserve, never crashes silently.
            def failing_provider(_msgs, _schema):
                raise ProviderError("synthetic error", {"status": "failed"})

            summary = run(
                worker_binary=WORKER_BIN,
                output=Path(tmp) / "mock-err",
                mode="live",
                attempts=1,
                ceiling_usd=0.20,
                provider_fn=failing_provider,
            )
            self.assertFalse(summary["complete"])
            self.assertIn("Budget ceiling", summary["halted_reason"])
            self.assertGreater(summary["budget"]["unresolved_reserved_usd"], 0.0)
            self.assertLessEqual(summary["budget"]["total_committed_upper_usd"], 0.20 + 1e-9)


if __name__ == "__main__":
    unittest.main()
