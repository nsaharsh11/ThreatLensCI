"""Offline checks; never write synthetic ratings into active packets."""
import json
from pathlib import Path
import unittest
import audit

class AuditTests(unittest.TestCase):
    def test_frozen_real_sample(self):
        public,key=audit.dataset()
        lock=json.loads((audit.BASE/'PRIVATE/lock.json').read_bytes())
        self.assertEqual(key,lock['key'])
        self.assertEqual(len(public),180)
        self.assertEqual(sum(m['targeted'] for m in key.values()),25)
        self.assertEqual(sum(not m['targeted'] for m in key.values()),155)
        self.assertTrue(all(set(v)=={'1_support','2_source'} for v in public.values()))
        for role in 'AB':
            for stage in audit.FIELDS:
                form=lock['forms'][role+'_'+stage]
                self.assertEqual(set(form['ids'].values()),set(key))
                path=audit.BASE/role/(role+'_'+stage+'.html')
                self.assertEqual(audit.packets.digest(path.read_bytes()),form['sha256'])
                self.assertNotIn('"machine":',path.read_text(encoding='utf8'))

    def test_blank_returns_are_rejected(self):
        lock=json.loads((audit.BASE/'PRIVATE/lock.json').read_bytes())
        form=lock['forms']['A_1_support']
        invalid=dict(token=form['token'],role='A',stage='1_support',answers=[])
        with self.assertRaises(ValueError):
            audit.score.validate(invalid,form,'A','1_support',audit.FIELDS['1_support'])

if __name__=='__main__': unittest.main()
