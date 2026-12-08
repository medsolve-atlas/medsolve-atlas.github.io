import importlib.util
import math
from pathlib import Path
import unittest

path=Path(__file__).resolve().parents[1]/'dist'/'verification'/'hematology_priorities.py'
spec=importlib.util.spec_from_file_location('priority_metrics',path)
mod=importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)

class PriorityChecks(unittest.TestCase):
    def test_controlled_aggregate_inputs(self):
        self.assertEqual(mod.contrast(1,{'cells':[[2,10],[1,10],[1,10],[1,10]]})['Q'],2)
        self.assertEqual(mod.contrast(2,[dict(id='x',lean=[3,1],grip=[1,2])])['x']['point_estimate_directions'],'opposite')
        self.assertEqual(mod.contrast(4,{'monitor':.1,'usual':.2})['1'],[-.9,.8])
        self.assertEqual(mod.contrast(5,[dict(id='z',n=10,female=2,unknown=3,stratified=None)])['bounds'],[.2,.5])
        self.assertEqual(mod.contrast(6,[dict(id='a',pfs24=.8,at_risk=5),dict(id='b',pfs24=None,at_risk=None)])['range'],None)

    def test_signature_limits_and_clonal_tie_bounds(self):
        contexts=[a+'['+b+'>'+c+']'+d for a in 'ACGT' for b in 'CT' for c in 'ACGT' if b!=c for d in 'ACGT']
        profile={key:['0.01041667','0.01041667'] for key in contexts}
        r=mod.contrast(8,{'channels':profile})['bounds']
        self.assertAlmostEqual(float(r['100'][0]),0.5)
        self.assertAlmostEqual(float(r['10000'][1]),0.5)
        ch=mod.contrast(9,{'tiers':[[2,0],[2,1],[2,2]]})
        self.assertEqual(ch['auc'],'17/18')
        self.assertEqual(ch['refined_bounds'],['8/9','1'])

    def test_perfect_trial_effect_construction(self):
        trials=[]
        for i in range(1,10):
            x=math.log((i+.5)/(20-i+.5))-math.log(4.5/16.5)
            trials.append(dict(id=str(i),treated=[i,20],control=[4,20],os_hr=math.exp(-x)))
        result=mod.contrast(3,trials)
        self.assertAlmostEqual(result['r'],1)
        self.assertLess(result['mse'],1e-20)
        self.assertGreater(result['baseline_mse'],0.1)

    def test_seer_synthetic_identity_and_missing_controls(self):
        groups={'black':{'weight':[47,43,8],'survival':[94,77.9,25.9]},
                'white':{'weight':[55,39,5],'survival':[97.4,88.3,40.6]}}
        out=mod.contrast(7,groups)
        direct=(47*94+43*77.9+8*25.9)/98-(55*97.4+39*88.3+5*40.6)/99
        self.assertAlmostEqual(out['synthetic_gap_pp'][0],direct)
        self.assertLess(out['abs_identity_error_pp'][-1],1e-8)
        invalid=dict(id='z',n=2,female=3,unknown=0,stratified=False)
        with self.assertRaises(ValueError):mod.contrast(5,[invalid])

if __name__=='__main__':unittest.main()
