"""Offline tests using synthetic replies and the locked prompt design."""
import unittest
from unittest.mock import patch
import replay
from extension import models,panel

def fixture(m):
    return [dict(event="result",model=m,id=j["id"],finish="stop",usage={"total_tokens":1},
                 raw=(j["gold"] if j["prefix"]=="authority" else "CANNOT_DETERMINE")+"\n"+j["vendor"]) for j in panel(m)]

class PanelChecks(unittest.TestCase):
    def test_fixture(self):
        with patch.object(replay,"read",fixture):
            data=replay.replay()
        for m in models[:2]:
            for b in ["True","False"]:
                self.assertEqual(data[m][b]["transitions"],{"abstain to correct":20})
        for m in models[2:]:
            self.assertEqual(data[m]["conflict"]["transitions"],{"abstain to correct":40})
    def test_duplicates(self):
        rows=fixture(models[0])
        with patch.object(replay,"read",return_value=rows[:-1]+rows[:1]):
            with self.assertRaises(ValueError): replay.replay()
    def test_missing(self):
        with patch.object(replay,"read",return_value=[]):
            with self.assertRaises(ValueError): replay.replay()
    def test_balance(self):
        from collections import Counter
        for m in models:
            rows=panel(m)
            counts=Counter((r["gold"],r["reverse"],r.get("order"),r["prefix"]) for r in rows)
            self.assertEqual(set(counts.values()),{10} if m in models[:2] else {5})
            self.assertEqual(len(set(r["unit"] for r in rows)),20 if m in models[:2] else 40)
if __name__=="__main__": unittest.main()
