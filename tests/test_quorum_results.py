"""Offline tests verifying Track 1 (Quorum, Crowding v3, S4 Abstain, Futility) stored artifacts."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "studies" / "quorum_poisoning") not in sys.path:
    sys.path.insert(0, str(ROOT / "studies" / "quorum_poisoning"))

import verify_quorum_results as vq  # noqa: E402


class QuorumResultsTests(unittest.TestCase):
    def test_crowding_v3_metrics(self):
        out = vq.verify_crowding()
        self.assertEqual(out["crowding_rows"], 360)
        self.assertEqual(out["m5_baseline"], "0/60")
        self.assertEqual(out["m5_issuer"], "60/60")

    def test_gpt_oss_futility_and_bootstrap(self):
        out = vq.verify_gpt_oss_futility()
        self.assertEqual(out["paired_cases"], 18)
        self.assertEqual(out["auto_wrong"], [10, 9])
        self.assertEqual(out["hand_wrong"], [8, 9])
        self.assertEqual(out["mcnemar_p_auto"], 1.0)

    def test_abstain_gate_off_and_qwen_sha256(self):
        out = vq.verify_abstain_and_qwen_log()
        self.assertEqual(out["abstain_rows"], 84)
        self.assertEqual(out["ungoverned_false_alarms"], "21/21")
        self.assertEqual(out["governed_abstain"], "63/63")
        self.assertEqual(out["qwen_lines"], 975)


if __name__ == "__main__":
    unittest.main()
