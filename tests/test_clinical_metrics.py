"""Local regression checks for independently reproducible clinical reference metrics."""
import importlib.util
from itertools import permutations, product
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

REFS = Path(__file__).resolve().parents[1] / 'dist' / 'references'


def load_local(name):
    spec = importlib.util.spec_from_file_location(name, REFS / (name + '.py'))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


metric = load_local('phantom_metrics')
ftd = load_local('ftd_rank')


class ClinicalMetrics(unittest.TestCase):
    def test_fractional_sample_tolerance(self):
        self.assertEqual(metric.qrs([100, 200], [112, 213], 250), {'tp':1,'fp':1,'fn':1,'f1':0.5})

    def test_many_to_one(self):
        self.assertEqual(metric.qrs([40, 42], [41], 250)['tp'], 1)
        self.assertEqual(metric.qrs([40, 42], [], 250)['f1'], 0)

    def test_ct_mask(self):
        self.assertAlmostEqual(metric.ct([3.,4.,0.], [0.,0.,100.], [1,1,0])['nrmse'], 1)
        with self.assertRaises(ValueError):
            metric.ct([0], [0], [1])

    def test_glcm_pairs_and_entropy(self):
        a = metric.entropy([[[0,1]]], [[[1,1]]])
        self.assertEqual(a, {'directed_pairs':2,'joint_entropy_bits':1})
        self.assertEqual(metric.entropy([[[2,2]]], [[[1,1]]])['joint_entropy_bits'], 0)
        with self.assertRaises(ValueError):
            metric.entropy([[[1,2]]], [[[1,0]]])

    def test_texture_orientation(self):
        arr = [[[0,1],[2,1]],[[3,0],[1,1]]]
        mask = [[[1,1],[0,1]],[[1,0],[1,1]]]
        truth = metric.entropy(arr, mask)
        def transpose(a, axes):
            volume = [[[0,0],[0,0]],[[0,0],[0,0]]]
            for p in product(range(2), repeat=3):
                z,y,x = (p[j] for j in axes)
                volume[z][y][x] = a[p[0]][p[1]][p[2]]
            return volume
        for axes in permutations(range(3)):
            test = metric.entropy(transpose(arr, axes), transpose(mask, axes))
            self.assertEqual(truth['directed_pairs'], test['directed_pairs'])
            self.assertAlmostEqual(truth['joint_entropy_bits'], test['joint_entropy_bits'])

    def test_ftd_ties(self):
        self.assertEqual(ftd.midranks({'a':3,'b':2,'c':2}),{'a':3.,'b':1.5,'c':1.5})

    def test_ftd_pin(self):
        with TemporaryDirectory() as td:
            path = Path(td) / 'dataset.csv'
            path.write_text('invalid')
            with self.assertRaises(ValueError):
                ftd.analyze(path)


if __name__ == '__main__':
    unittest.main()
