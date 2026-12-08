"""Regression checks for the public aggregate-data scorers; all records here are toy inputs."""
import importlib.util
from pathlib import Path
import sys
import unittest

public_file = Path(__file__).resolve().parents[1] / 'dist' / 'api' / 'systems_metrics.py'
spec = importlib.util.spec_from_file_location('systems_metrics', public_file)
metrics = importlib.util.module_from_spec(spec)
with_cache = sys.dont_write_bytecode
try:
    sys.dont_write_bytecode = True
    spec.loader.exec_module(metrics)
finally:
    sys.dont_write_bytecode = with_cache


class AggregateMetricsTests(unittest.TestCase):
    def test_equal_state_weights(self):
        rows = [{'group': g, 'p': 0, 'y': y} for g, y in [('A',0),('A',0),('B',6)]]
        self.assertEqual(metrics.compute('MS-S002', {'rows':rows})['equal_group_mean'], 3)

    def test_paired_missingness_bounds(self):
        self.assertEqual(metrics.compute('MS-S008', {'n':10, 'r':8, 'c':5}),
                         {'n':10,'lower':0.5,'upper':0.7})
        with self.assertRaises(ValueError):
            metrics.compute('MS-S008', {'n':10,'r':3,'c':5})

    def test_repeated_centres_are_not_extra_votes(self):
        row = {'group':'A','centre':'C','p':1,'y':2}
        with self.assertRaises(ValueError):
            metrics.compute('MS-S013', {'rows':[row,row]})

    def test_count_scores(self):
        res = metrics.compute('MS-S011', {'rows':[{'group':'A','n':10,'x':2,'p':0.3}]})
        self.assertAlmostEqual(res['per_group']['A'],(2*(0.7**2)+8*(0.3**2))/10)
        self.assertAlmostEqual(metrics.compute('MS-S009', dict(both=2,a_only=1,b_only=2,neither=5))['D'],0.3)

    def test_fisher_conditional_order(self):
        # With four successes among eight cups only two of the 70 allocations are this extreme.
        self.assertAlmostEqual(metrics.fisher_exact(4,4,0,4),2/70)
        self.assertAlmostEqual(metrics.fisher_exact(1,3,1,3),1.0)
        self.assertEqual(metrics.fisher_exact(0,2,0,3),1.0)

    def test_fisher_holm_monotonic(self):
        res = metrics.compute('MS-S015', {'countries':{
            'FI':dict(n=10,a=5,b=1),'DE':dict(n=8,a=0,b=0),'IT':dict(n=9,a=3,b=1)}})
        pvals=sorted(res['tests'],key=lambda it:it['p'])
        self.assertEqual(len(pvals),6)
        self.assertEqual([it['holm'] for it in pvals],sorted(it['holm'] for it in pvals))
        self.assertTrue(all(it['p'] <= it['holm'] <= 1 for it in pvals))
