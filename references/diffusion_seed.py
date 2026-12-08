#!/usr/bin/env python3
"""MS-N001: deterministic rational fixture, independent of clinical observations.

Run without arguments to see the first separating observation for every seed pair
in three small graphs. Use --test for the audited regression cases. This finite
checker is not a certificate for arbitrary graphs or clinical mechanisms.
"""
import argparse
from fractions import Fraction
from itertools import combinations
import json
import unittest


def seed_signatures(weights, sensors, step, horizon):
    """Sensor vectors at times 0 through horizon, recorded for each unit seed."""
    n = len(weights)
    if n < 2 or any(len(row) != n for row in weights):
        raise ValueError("At least two vertices and a square matrix are required.")
    if type(horizon) is not int or horizon < 0:
        raise ValueError("The horizon must be a nonnegative integer.")
    if isinstance(step, float) or any(isinstance(v, float) for row in weights for v in row):
        raise ValueError("Use integers, Fraction objects or rational strings.")
    if not sensors or len(set(sensors)) != len(sensors) or any(type(s) is not int or not 0 <= s < n for s in sensors):
        raise ValueError("Supply distinct in-range integer sensors.")
    w = [[Fraction(v) for v in row] for row in weights]
    if any(w[i][j] < 0 or w[i][j] != w[j][i] for i in range(n) for j in range(n)) or any(w[i][i] for i in range(n)):
        raise ValueError("Weights must be nonnegative, symmetric and loop-free.")
    connected = {0}
    stack = [0]
    while stack:
        i = stack.pop()
        for j, weight in enumerate(w[i]):
            if weight > 0 and j not in connected:
                connected.add(j)
                stack.append(j)
    if len(connected) != n:
        raise ValueError("A connected graph is required.")
    step = Fraction(step)
    degree = [sum(row) for row in w]
    if not 0 < step <= 1 / max(degree):
        raise ValueError("Step exceeds the model domain.")
    signatures = []
    for seed in range(n):
        x = [Fraction(int(seed == i)) for i in range(n)]
        observations = []
        for k in range(horizon + 1):
            observations.append(tuple(x[i] for i in sensors))
            if k < horizon:
                x = [(1 - step * degree[i]) * x[i] + step * sum(w[i][j] * x[j] for j in range(n)) for i in range(n)]
        signatures.append(tuple(observations))
    return signatures


def comparisons(weights, sensors, step, horizon):
    series = seed_signatures(weights, sensors, step, horizon)
    return [
        {"seeds": [a, b], "first_distinct_time": next((k for k in range(horizon + 1) if series[a][k] != series[b][k]), None)}
        for a, b in combinations(range(len(weights)), 2)
    ]


PATH = [[0, 1, 0], [1, 0, 1], [0, 1, 0]]
TRIANGLE = [[0, 1, 1], [1, 0, 1], [1, 1, 0]]


class ReferenceTests(unittest.TestCase):
    def test_path_endpoint(self):
        row = seed_signatures(PATH, [0], '1/3', 2)
        self.assertEqual([entry[0] for entry in row[2]], [0, 0, Fraction(1, 9)])
        self.assertEqual([item['first_distinct_time'] for item in comparisons(PATH, [0], '1/3', 2)], [0, 0, 1])

    def test_symmetry(self):
        result = comparisons(PATH, [1], '1/2', 4)
        self.assertIsNone(result[1]['first_distinct_time'])

    def test_repeated_eigenvalue(self):
        self.assertIsNone(comparisons(TRIANGLE, [0], '1/3', 4)[2]['first_distinct_time'])

    def test_mass(self):
        for signature in seed_signatures(PATH, [0, 1, 2], '2/7', 5):
            self.assertTrue(all(sum(obs) == 1 for obs in signature))

    def test_edge_validation(self):
        for args in ((PATH, [], 1, 0), (PATH, [0], 1, 1), ([[0, 0], [0, 0]], [0], 1, 0),
                     (PATH, [0, 0], '1/3', 1), (PATH, [0], 0.1, 2), (PATH, [0], '1/3', -1)):
            with self.subTest(args=args), self.assertRaises(ValueError):
                seed_signatures(*args)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--test', action='store_true')
    if parser.parse_args().test:
        unittest.main(argv=[__file__])
    else:
        fixtures = [('path-endpoint', PATH, [0]), ('path-center', PATH, [1]), ('triangle', TRIANGLE, [0])]
        print(json.dumps({name: comparisons(w, sensors, '1/3', len(w)-1) for name, w, sensors in fixtures}, indent=2))
