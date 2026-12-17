"""Offline verification of Study 1 (84 cases, 4 models, 15,120 responses) and its audit."""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
AUDIT_DIR = ROOT / "studies" / "source_authority" / "audit"
if str(AUDIT_DIR) not in sys.path:
    sys.path.insert(0, str(AUDIT_DIR))

import audit as study1_audit  # noqa: E402


class Study1AuditTests(unittest.TestCase):
    def test_full_15120_reply_audit_reproduces_saved_summary(self):
        with tempfile.TemporaryDirectory() as tmp:
            recomputed = study1_audit.run(out=Path(tmp), write_full=False)
        saved = json.loads((AUDIT_DIR / "audit_summary.json").read_bytes())
        self.assertEqual(recomputed, saved)

        expected = {
            "Qwen3-4B": [[45.3, 43.3, 47.2], [24.2, 22.0, 26.2], [0, 0.0, 0.0]],
            "Qwen2.5-3B-Instruct": [[48.8, 43.7, 55.1], [26.4, 18.8, 33.3], [39.3, 26.6, 50.6]],
            "Qwen2.5-7B-Instruct": [[25.0, 18.3, 32.6], [5.5, 4.2, 7.0], [0, 0.0, 0.0]],
            "Phi-3.5-mini-instruct": [[37.8, 27.5, 49.3], [32.5, 25.4, 40.4], [0, 0.0, 0.0]],
        }
        models = saved["models"]
        for model, contrasts in expected.items():
            self.assertEqual(models[model]["rows"], 3780)
            self.assertEqual(models[model]["unique_prompts"], 2520)
            self.assertEqual(models[model]["reparse_disagreements"], 0)
            self.assertEqual([models[model]["contrasts"][h]["group"] for h in ("H1", "H2", "H3")], contrasts)
        self.assertEqual(sum(models[m]["categories"]["wrong_despite_correct_evidence"] for m in expected), 302)


if __name__ == "__main__":
    unittest.main()
