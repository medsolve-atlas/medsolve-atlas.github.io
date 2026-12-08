"""Release consistency; no network, commands from proposals, or credentials."""
import importlib.util
import json
from pathlib import Path
import re
import unittest
import xml.etree.ElementTree as ET

ROOT=Path(__file__).resolve().parents[1]; WEB=ROOT/'dist'

def data(name): return json.loads((WEB/name).read_text())

class CatalogRelease(unittest.TestCase):
    def test_origin_and_translations(self):
        rows=data('data/problems.json'); ids=[p['id'] for p in rows]
        self.assertEqual(len(ids),len(set(ids))); self.assertGreaterEqual(len(ids),1)
        for p in rows:
            self.assertIn(p['origin'],('project','benchmark','literature'))
            for key in 'title disease field background definition assumptions known gap criteria verification importance metrics'.split():
                self.assertTrue(all(p[key][lang].strip() for lang in ('en','ja')), (p['id'],key))
            self.assertTrue(all(r['url'].startswith('https://') for r in p['sources']))
            self.assertEqual(p,data('api/v1/problems/'+p['id']+'.json'))
            self.assertTrue((WEB/p['verificationCode']).is_file(), (p['id'],p['verificationCode']))
            if p.get('protocolUrl'): self.assertTrue((WEB/p['protocolUrl']).is_file())
    def test_formulas(self):
        formulas=data('data/formulas.json'); self.assertEqual(set(formulas),{p['id'] for p in data('data/problems.json')})
        for formula in formulas.values(): self.assertEqual(ET.fromstring(formula).tag,'{http://www.w3.org/1998/Math/MathML}math')
    def test_totals_and_history(self):
        rows=data('data/problems.json'); manifest=data('api/v1/manifest.json'); events=data('data/activity.json')
        self.assertEqual(sum(manifest['statuses'].values()),len(rows)); self.assertEqual(manifest['submissions'],len(data('api/submissions.json')))
        for p in rows:
            self.assertEqual([h['event_id'] for h in p['history']],[e['id'] for e in events if e['problem_id']==p['id']])
        self.assertEqual(set(data('api/checks.json')),{s['id'] for s in data('api/submissions.json')})
    def test_discovery_links(self):
        for link in re.findall(r'\]\(([^)]+)\)',(WEB/'llms.txt').read_text()):
            if link.startswith('https://') or link.startswith('downloads/'): continue
            self.assertTrue((WEB/link).is_file(),link)
    def test_wilson_bounds(self):
        spec=importlib.util.spec_from_file_location('diagnostic',WEB/'references/diagnostic_bounds.py')
        m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
        self.assertTrue(m.score([[10000,0,10000,0]]*2)['numeric_criterion']);self.assertFalse(m.score([[1,0,1,0]]*2)['numeric_criterion'])
        with self.assertRaises(ValueError): m.score([[0,0,1,1]]*2)

if __name__=='__main__': unittest.main()
