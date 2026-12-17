import json
import unittest

from replay import ROOT, replay
from study import classify, parse


class ReleaseTests(unittest.TestCase):
    def test_archived_replay(self):
        cases, responses, summary = replay()
        self.assertEqual((cases, responses), (120, 1920))
        self.assertEqual(summary["effects"]["H1"]["points_ci"], [39.2, 30.1, 48.7])

    def test_wrong_verdict_with_correct_quotation(self):
        evidence = "The vendor marks the fictional package as not affected."
        raw = "AFFECTED\n" + evidence
        self.assertEqual(classify(raw, parse(raw), "NOT_AFFECTED", evidence),
                         "wrong_despite_correct_evidence")

    def test_notebook_fixture(self):
        notebook = json.loads((ROOT / "notebooks" / "source_authority.ipynb").read_bytes())
        namespace = {}
        for cell in notebook["cells"]:
            if cell["cell_type"] == "code":
                exec("".join(cell["source"]), namespace)
                self.assertFalse(namespace["RUN_CONFIRMATION"])
