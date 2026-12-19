import json,unittest
from collections import Counter
from design import HERE, MODELS, jobs, score
import analyze, pilot, runner, integrate


class StudyTests(unittest.TestCase):
    def test_locked_pilot(self):
        rows=runner.verify()
        self.assertEqual(len(rows),64)
        self.assertEqual(len({r["unit"] for r in rows}),4)
        self.assertEqual(len({r["group"] for r in rows}),4)
        for m in MODELS:
            panel=[r for r in rows if r["model"]==m]
            self.assertEqual(len(Counter((r["gold"],r["order"],r["reverse"],r["prefix"],r["context"]) for r in panel)),32)
            scored=[score(r,r["gold"]) for r in panel]
            self.assertEqual(pilot.analyze(scored)["interaction"],0)
            with self.assertRaises(ValueError):
                pilot.analyze(scored[:-1])

    def test_full_synthetic(self):
        cases=[dict(item_id=str(i),group=str(i),product="Example on OS",
                    versions=[dict(explicit_src_suffix=False)],revision_date="2026-01-01",
                    cve=f"CVE-X-{i}",source_url="https://example.invalid",
                    status=s,query_date="2026-12-18") for i,s in enumerate(("AFFECTED","NOT_AFFECTED"))]
        panel=jobs(cases,pilot=False)
        self.assertEqual(len(panel),184)
        scored=[score(r,r["gold"]+"\n"+r["vendor"]) for r in panel]
        result=analyze.analyze(scored,bootstrap=100)
        for data in result["variants"].values():
            self.assertEqual(data["pooled"]["interaction"]["estimate_pp"],0)

    def test_archived(self):
        text=integrate.archived()
        self.assertIn("45.0 [39.2, 51.5]",text)
        self.assertIn("54 | 0 | 27.00 / 2.70",text)


if __name__=="__main__":
    unittest.main()
