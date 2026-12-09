"""A re-delivered packet must be harmless and the previous ledger must be immutable."""
from datetime import date, timedelta
from pathlib import Path
from unittest.mock import patch
import json,sys,tempfile,unittest
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
import curated_release as c

class BatchTests(unittest.TestCase):
    def test_preserve_ledger(self):
        item={'id':'MS-L9999','origin':'literature','history':[],'status':'OPEN',
              'curationUrl':'api/v1/curation/MS-L9999.json'}
        old={'old':{'status':'SUBMITTED'}}
        c.assert_records(old,{**old,item['id']:item},{item['id']})
        for new in ({item['id']:item},{**old,item['id']:dict(item,status='SOLVED')},
                    {**old,item['id']:item,'extra':item},{'old':{},item['id']:item}):
            with self.assertRaises(ValueError):
                c.assert_records(old,new,{item['id']})

    def test_batch_bounds_expiry_and_replay(self):
        day=date(2026,12,9)
        p={'id':'MS-L9999','checked':day.isoformat()}
        x={'problem':p,'audit':{},'review':{}}
        with tempfile.TemporaryDirectory() as tmp, patch.object(c.gate,'verify_existing'), \
             patch.object(c.gate.gate,'known_problems',return_value={}), patch.object(c.gate,'inspect'):
            source=Path(tmp)/'input.json'
            for payload in [[], [x]*9, x]:
                source.write_text(json.dumps(payload))
                with self.assertRaises(ValueError):
                    c.eligible(source,day+timedelta(days=2))
            with patch.object(c.gate.gate,'known_problems',return_value={p['id']:p}), \
                 patch.object(c,'read',return_value={'audit':{},'review':{}}):
                self.assertEqual(c.eligible(source,day+timedelta(days=2)),[])
                source.write_text(json.dumps(dict(x,review={'changed':True})))
                with self.assertRaises(ValueError):
                    c.eligible(source,day)
            source.write_text(json.dumps([x,x]))
            with self.assertRaises(ValueError):
                c.eligible(source,day)
            source.write_text(' '*(c.LIMIT+1))
            with self.assertRaises(ValueError):
                c.eligible(source,day)
