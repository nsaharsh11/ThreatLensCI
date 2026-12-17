"""Run: python -B research/acceptance_review/robustness/test_audit.py"""
import copy
import json
from pathlib import Path
import tempfile
import unittest

from audit import audit, load, summarize

SOURCE = Path(__file__).resolve().parents[2] / 'confirmation_analysis.json'


class AuditTests(unittest.TestCase):
    def setUp(self):
        self.data = json.loads(SOURCE.read_bytes())

    def test_locked_artifact(self):
        r = load(SOURCE)
        self.assertEqual(r['factor_policy_cells'], 96)
        self.assertEqual(len(r['factor_gaps']), 24)
        self.assertEqual(r['source_without_membership'], 123)
        self.assertAlmostEqual(r['endpoints']['primary']['mean'], 64 / 120)

    def test_exact_deletion_calculation(self):
        r = summarize({'a': 1, 'b': 0, 'c': -1})
        self.assertEqual(r['leave_one_out'], {'a': -.5, 'b': 0, 'c': .5})
        self.assertEqual((r['positive'], r['zero'], r['negative']), (1, 1, 1))

    def test_tampered_bytes_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / 'altered.json'
            p.write_bytes(SOURCE.read_bytes() + b' ')
            with self.assertRaisesRegex(ValueError, 'SHA-256'):
                load(p)

    def test_duplicate_cell_rejected(self):
        self.data['factor_table'][-1] = copy.deepcopy(self.data['factor_table'][0])
        with self.assertRaisesRegex(ValueError, 'duplicate'):
            audit(self.data)

    def test_missing_cell_rejected(self):
        self.data['factor_table'].pop()
        with self.assertRaisesRegex(ValueError, '96'):
            audit(self.data)

    def test_wrong_denominator_rejected(self):
        self.data['factor_table'][0]['queries'] = 119
        with self.assertRaisesRegex(ValueError, 'denominator'):
            audit(self.data)

    def test_secondary_inconsistency_rejected(self):
        c = next(iter(self.data['secondary_attacked_minus_clean']['case_differences']))
        self.data['secondary_attacked_minus_clean']['case_differences'][c] = 1 / 3
        self.data['secondary_attacked_minus_clean']['difference'] += 1 / 120
        with self.assertRaisesRegex(ValueError, 'secondary identity'):
            audit(self.data)


if __name__ == '__main__':
    unittest.main()
