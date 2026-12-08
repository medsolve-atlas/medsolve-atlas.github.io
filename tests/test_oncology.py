"""Regression tests for finite certificates and numeric score definitions."""
import importlib.util
import sys
import unittest
from fractions import Fraction
from itertools import combinations, product
from pathlib import Path

source = Path(__file__).resolve().parents[1] / 'dist' / 'verification' / 'oncology.py'
spec = importlib.util.spec_from_file_location('oncology_reference', source)
reference = importlib.util.module_from_spec(spec)
sys.dont_write_bytecode = True
spec.loader.exec_module(reference)

class OncologyVerification(unittest.TestCase):
    def test_extinction_bound_and_boundary(self):
        self.assertTrue(reference.check(1,dict(w=[1,2],q='9/10'))['certificate_valid'])
        self.assertFalse(reference.check(1,dict(w=[1,2],q='89/100'))['certificate_valid'])
        with self.assertRaises(ValueError):
            reference.check(1,dict(w=[0,2],q='9/10'))

    def test_schedule_exact_using_integer_arithmetic(self):
        costs = {}
        for ones in combinations(range(12),6):
            x,y = 1,0
            for i in range(12):
                x,y = (65*x+2*y,12*x+105*y) if i in ones else (110*x+3*y,x+95*y)
            code = ''.join(str(int(i in ones)) for i in range(12))
            costs[code] = x+2*y
        best = min(costs.values())
        schedules = [s for s,n in costs.items() if n==best]
        payload = dict(loss=str(Fraction(best,100**12)),schedules=schedules)
        self.assertTrue(reference.check(2,payload)['matches'])
        self.assertFalse(reference.check(2,{**payload,'schedules':[]})['matches'])

    def test_detection_and_bilateral_identifiability(self):
        same = [(3,[1,'1/2',2],[2,'1/4',2]), (3,[1,0,2],[4,0,7]),
                (16,[0,2,5],[0,1,5]), (16,[1,2,5],[1,2,7])]
        for i,left,right in same:
            self.assertTrue(reference.check(i,dict(left=left,right=right))['equivalent'])
        for i,left,right in [(3,[1,'1/2',2],[1,'1/2',3]),(16,['1/2',2,2],['1/2',2,3])]:
            self.assertFalse(reference.check(i,dict(left=left,right=right))['equivalent'])

    def test_all_prepared_score_endpoints(self):
        labels = 'ADI BACK DEB LYM MUC MUS NORM STR TUM'.split()
        self.assertEqual(reference.check(4,[dict(group='a',y=2,pred=2,base=1)])['pred'],0)
        pairs = [dict(group='A',y=n,pred=n,base=0) for n in (1,0)]
        for i in (5,17):
            self.assertEqual(reference.check(i,pairs),{'pred':1,'base':0.5})
        self.assertEqual(reference.check(6,pairs),{'pred':1,'base':0})
        self.assertEqual(reference.check(8,pairs),{'pred':0,'base':0.5})
        self.assertEqual(reference.check(9,[dict(y=1,score=0),dict(y=0,score=0)])['auroc'],0.5)
        self.assertAlmostEqual(reference.check(11,[dict(y=n,pred=n,base=-n) for n in range(3)])['base'],-1)
        self.assertEqual(reference.check(12,[dict(group='a',rank=2,baseline_rank=1)])['rank_mrr'],0.5)
        self.assertEqual(reference.check(14,[dict(group='A',y=3,pred=5,base=2)]),{'pred':2,'base':1})
        self.assertEqual(reference.check(15,[dict(y=c,pred=c,base=c) for c in labels])['pred'],1)
        with self.assertRaises(ValueError):
            reference.check(17,[dict(group='A',y=1,pred=1,base=0)])

    def test_multiplicity_and_undefined_sensitivity(self):
        genes = [dict(group=i,r=-0.2,extreme=0 if i==0 else 9999) for i in range(20)]
        self.assertEqual(reference.check(7,genes)['negative_bh_005'],1)
        first=genes[0].copy()
        first['extreme']=400
        self.assertEqual(reference.check(7,[first]+genes[1:])['negative_bh_005'],0)
        self.assertTrue(reference.check(10,dict(a=0,b=0,u=0,v=0,L=0,U=0,bounds=None))['matches'])
        self.assertTrue(reference.check(10,dict(a=1,b=1,u=2,v=2,L=1,U=2,bounds=['1/4','3/4']))['matches'])

    def test_tree_checker_with_independent_prufer_enumeration(self):
        profiles = [(100,100),(75,70),(45,25),(26,38),(18,10),(9,16)]
        trees = []
        for word in product(range(6),repeat=4):
            adjacency = [set() for _ in range(6)]
            degrees = [1+word.count(v) for v in range(6)]
            for vertex in word:
                leaf=next(i for i,d in enumerate(degrees) if d==1)
                adjacency[leaf].add(vertex)
                adjacency[vertex].add(leaf)
                degrees[leaf]-=1
                degrees[vertex]-=1
            a,b = (i for i,d in enumerate(degrees) if d==1)
            adjacency[a].add(b)
            adjacency[b].add(a)
            pending=[(0,-1)]
            parents=[None]*6
            feasible=True
            while pending:
                node,anc=pending.pop()
                children=adjacency[node]-{anc}
                if any(sum(profiles[c][s] for c in children)>profiles[node][s] for s in (0,1)):
                    feasible=False
                    break
                parents[node]=anc
                pending.extend((c,node) for c in children)
            if feasible: trees.append(parents[1:])
        self.assertTrue(reference.check(13,dict(trees=trees))['matches'])
        self.assertFalse(reference.check(13,dict(trees=trees[:-1]))['matches'])

if __name__ == '__main__':
    unittest.main()
