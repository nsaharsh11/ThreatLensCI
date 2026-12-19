import json
import unittest
from research.verdicts_v4.study3.analyze import analyze, _expected


def fixture(alternate=False):
    rows=[]
    for model in ("invented_a","invented_b"):
        for unit,group,gold in (("u1","g1","AFFECTED"),("u2","g1","NOT_AFFECTED"),("u3","g2","AFFECTED")):
            for variant in (("main","alternate") if alternate else ("main",)):
                for p,c,o,reverse,v in sorted(_expected(variant)):
                    answer = gold
                    if c=="conflict" and p!="authority":
                        answer="NOT_AFFECTED" if gold=="AFFECTED" else "AFFECTED"
                    rows.append(dict(model=model,unit=unit,group=group,gold=gold,answer=answer,
                                     category="unsupported_verdict",prefix=p,context=c,order=o,reverse=reverse,variant=v))
    return rows


class AnalysisTest(unittest.TestCase):
    def test_known_interaction_and_serializable(self):
        result=analyze(fixture(),bootstrap=100)
        self.assertEqual(result["variants"]["main"]["pooled"]["interaction"]["estimate_pp"],100)
        self.assertEqual(result["n_groups"],2)
        json.dumps(result,allow_nan=False)
        model=result["variants"]["main"]["per_model"]["invented_a"]
        self.assertEqual(model["mitigation"]["neutral"]["wrong_per_100"],100)
        self.assertEqual(model["mitigation"]["authority"]["wrong_per_100"],0)

    def test_reject_missing_duplicate_changed_gold(self):
        rows=fixture()
        for invalid in (rows[:-1],rows+[rows[0]],rows[:-1]+[dict(rows[-1],gold="NOT_AFFECTED")]):
            with self.assertRaises(ValueError): analyze(invalid,bootstrap=100)

    def test_alternate_and_disagreement_deferral(self):
        rows=fixture(True)
        for r in rows:
            if r["prefix"]=="authority" and r["context"]=="conflict" and r["reverse"]:
                r["answer"]="CANNOT_DETERMINE"
        result=analyze(rows,bootstrap=100)
        self.assertIn("alternate",result["variants"])
        mitigation=result["variants"]["main"]["per_model"]["invented_a"]["mitigation"]["authority"]
        self.assertEqual(mitigation["coverage_pct"],0)
        self.assertEqual(mitigation["wrong_per_100"],0)
        self.assertEqual(result,analyze(rows,bootstrap=100))


if __name__=="__main__": unittest.main()
