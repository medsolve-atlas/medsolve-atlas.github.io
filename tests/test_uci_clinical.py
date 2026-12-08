"""Protocol boundary checks using synthetic values only."""
import csv
import importlib.util
import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('uci_local_checker',ROOT/'dist/verification/uci-clinical.py')
checker=importlib.util.module_from_spec(spec)
spec.loader.exec_module(checker)


class ClinicalScoring(unittest.TestCase):
    def test_manifest_catalog_and_replay_sizes(self):
        items=json.loads((ROOT/'catalog/uci_clinical.json').read_text())
        registry=json.loads((ROOT/'dist/verification/uci-clinical-sources.json').read_text())['records']
        self.assertEqual({r['id'] for r in items},{r['id'] for r in registry})
        for r in registry:
            self.assertRegex(r['sha256'],r'^[0-9a-f]{64}$')
            self.assertTrue(r['doi'].startswith('10.'))
            self.assertEqual(r['license'],'CC BY 4.0')
            self.assertGreater(r['rows']['test'],0)
            self.assertLess(r['rows']['test'],r['rows']['eligible'])
            self.assertNotIn(r['target'],r['features'])
            self.assertFalse(set(r['features']) & set(r.get('label_aux',[])))
            self.assertNotIn(r.get('subject'),r['features'])
    def test_chain_grouping(self):
        rows=[(0,('a',),'1','donor-1'),(1,('b',),'0','donor-1'),(2,('b',),'1','donor-2')]
        rows.extend((i,(str(i),),'0',str(i)) for i in range(3,18))
        train,test=checker.partition(rows,{'uci_id':123})
        self.assertFalse({r[1] for r in train} & {r[1] for r in test})
        self.assertFalse({r[3] for r in train} & {r[3] for r in test})
        self.assertTrue(any({0,1,2}.issubset({r[0] for r in fold}) for fold in (train,test)))
    def test_one_year_censoring_and_checksum(self):
        data=b'x,t,event\n1,30,1\n2,30,0\n3,365,0\n4,400,1\n5,365,1\n'
        s={'features':['x'],'target':'event','label_aux':['t'],'label_rule':'horizon','horizon':365,'sha256':hashlib.sha256(data).hexdigest()}
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'table.csv';p.write_bytes(data)
            self.assertEqual([(r[0],r[2]) for r in checker.dataset(p,s)],[(0,'1'),(2,'0'),(3,'0'),(4,'1')])
            p.write_bytes(data+b' ')
            with self.assertRaisesRegex(ValueError,'pinned'):checker.dataset(p,s)
    def test_time_gap_and_duplicate_checks(self):
        rows=[(i,(str(i),),'1',None) for i in range(20)]
        rows[17]=(17,('0',),'0',None)
        train,test=checker.partition(rows,{'chronological':True})
        self.assertEqual([r[0] for r in train],list(range(15)))
        self.assertEqual([r[0] for r in test],[16,18,19])
    def test_scores(self):
        self.assertEqual(checker.evaluate(['0','0','0','1'],['0','0','0','0'],False),0.5)
        self.assertEqual(checker.evaluate(['1','2'],['2','4'],True),1.5)
        with self.assertRaises(ValueError):checker.evaluate(['1'],['nan'],True)
        with self.assertRaises(ValueError):checker.evaluate(['1'],['x'],False)

if __name__=='__main__':unittest.main()
