import unittest

from studies.source_authority import paired_decisions as paired


class PairedDecisionTests(unittest.TestCase):
    def test_archived_pairs(self):
        results = paired.replay()
        expected = {
            "Qwen3-4B": [-39.1, -43.5, -35.0],
            "Qwen2.5-3B-Instruct": [1.2, -3.7, 5.8],
            "Qwen2.5-7B-Instruct": [-31.2, -38.8, -24.1],
            "Phi-3.5-mini-instruct": [9.7, 6.1, 13.8],
        }
        self.assertEqual(set(results), set(expected))
        for model, change in expected.items():
            panel = results[model]
            self.assertEqual(panel["groups"], 60)
            self.assertEqual(panel["pairs_per_order"], 504)
            self.assertEqual(sum(panel["transitions"]["all"].values()), 1008)
            self.assertEqual(panel["gap_pp_and_95pct_interval"]["change"], change)
        self.assertEqual(results["Qwen2.5-3B-Instruct"]["transitions"]["all"], {
            "CC": 267, "CA": 16, "CW": 101, "AC": 196, "AA": 66, "AW": 92,
            "WC": 183, "WA": 4, "WW": 83,
        })

    def test_rejects_incomplete_and_duplicate_inputs(self):
        row = dict(unit="case", arm="conflict:forum", method="plain", order="vendor_first")
        with self.assertRaisesRegex(ValueError, "Incomplete"):
            paired.analyze([row], {})
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            paired.analyze([row, row], {})
        with self.assertRaisesRegex(ValueError, "Unrecognized"):
            paired.outcome(dict(answer="UNPARSED", gold="AFFECTED"))
