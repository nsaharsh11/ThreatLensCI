"""Synthetic review tests. Never write decisions to a real packet."""
import json
import sys
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"review"))
import packets
import metrics
import score


class ReviewTests(unittest.TestCase):
    def test_mask(self):
        self.assertEqual(packets.mask("Red Hat https://x.y not affected"),"[name] [URL] not affected")

    def test_invalid_combinations(self):
        self.assertFalse(score.consistent(dict(status="unclear",exact="yes")))
        self.assertFalse(score.consistent(dict(verdict="AFFECTED",source="neither",category="competing_note_adoption")))

    def test_incomplete_and_wrong_role(self):
        form=dict(ids={"item":"u"},token="abc")
        ans=dict(id="item",support="",notes="")
        data=dict(role="A",stage="1_support",token="abc",answers=[ans])
        def check():
            return score.validate(data,form,"A","1_support",packets.FIELDS["1_support"])
        with self.assertRaises(ValueError):
            check()
        ans["support"]="absent"
        self.assertEqual(check()["u"]["support"],"absent")
        data["role"]="B"
        with self.assertRaises(ValueError):
            check()
        data["role"]="A"
        data["answers"]*=2
        with self.assertRaises(ValueError):
            check()

    def test_agreement_and_empty_denominators(self):
        self.assertIsNone(metrics.agreement([("yes","yes")])["kappa"])
        self.assertEqual(metrics.agreement([("a","a"),("b","b")])["kappa"],1)
        self.assertIsNone(metrics.comparisons([])["both"]["wrong_accept_rate"])

    def test_rules(self):
        rows=[dict(verdict="AFFECTED",gold="NOT_AFFECTED",source="competing",support="supports"),
              dict(verdict="AFFECTED",gold="NOT_AFFECTED",source="vendor",support="contradicts"),
              dict(verdict="CANNOT_DETERMINE",gold="AFFECTED",source="neither",support="absent")]
        c=metrics.comparisons(rows)
        self.assertEqual([x["wrong_accept_rate"] for x in c.values()],[1,.5,.5,0])
        self.assertEqual(c["presence"]["coverage"],2/3)

    def test_fixture_full_workflow(self):
        public={}
        key={}
        for n in range(4):
            uid=f"demo{n}"
            public[uid]={"1_support":{"reply":"fiction"},"2_source":{"prompt":"fiction","reply":"fiction"}}
            key[uid]=dict(group=uid,study=1 if n<2 else 2,sampled=n>=2,targeted=n==2,
                          machine="correct_and_supported",gold="AFFECTED")
        public["source"]={"3_records":{"question":"fiction"}}
        key["source"]=dict(study=3,group="demo",gold="NOT_AFFECTED")
        with tempfile.TemporaryDirectory() as d, patch.object(packets,"dataset",return_value=(public,key)), \
             patch.object(score,"dataset",return_value=(public,key)):
            base=Path(d)/"fixture"
            packets.build(base)
            lock=score.load(base/"PRIVATE/lock.json")
            for name,form in lock["forms"].items():
                role,stage=name.split("_",1)
                data=[]
                for blind,uid in form["ids"].items():
                    answers={k:choices[0] for k,choices in packets.FIELDS[stage].items()}
                    if uid=="demo0" and role=="B" and stage=="1_support":
                        answers["support"]="unclear"
                    data.append(dict(id=blind,notes="",**answers))
                score.save(base/"returns"/(name+".json"),
                           dict(role=role,stage=stage,token=form["token"],answers=data))
            score.main("freeze",base)
            frozen=score.load(base/"PRIVATE/frozen/freeze.json")
            judge=frozen["judge"]["judge_1_support"]
            with self.assertRaises(FileNotFoundError):
                score.main("final",base)
            score.save(base/"returns/judge_1_support.json",dict(role="judge",stage="1_support",
                       token=judge["token"],answers=[dict(id=next(iter(judge["ids"])),
                       support="supports",notes="invented example")]))
            score.main("final",base)
            report=score.load(base/"PRIVATE/final/metrics.json")
            self.assertEqual(report["study1_stratified"]["reader_agreement"]["support"]["agreement"],.5)
            self.assertEqual(report["records"]["flagged_ids"],["source"])
            self.assertEqual(report["study2_targeted"]["n"],1)
            self.assertEqual(report["study2_random"]["n"],2)
            (base/"returns/A_1_support.json").write_text("{}")
            with self.assertRaises((ValueError,KeyError)):
                score.main("final",base)


if __name__=="__main__":
    unittest.main()
