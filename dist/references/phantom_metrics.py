#!/usr/bin/env python3
"""Numerical reference metrics for MS-I005 (ECG), MS-I006 (CT), MS-I007 (texture).
Accept only locally prepared synthetic/phantom arrays in JSON. Examples:
  python phantom_metrics.py ecg beats.json       # {"truth":[...],"pred":[...],"hz":250}
  python phantom_metrics.py ct values.json       # {"truth":[...],"pred":[...],"mask":[0,1,...]}
  python phantom_metrics.py entropy roi.json     # {"levels":[[[...]]],"mask":[[[0,1,...]]]}
ECG times are integer samples, CT arrays are flattened in the same order, and
entropy expects an already discretized aligned 3D ROI. Preprocessing and
independent validation are separate parts of the individual protocols.
"""
import argparse
from collections import Counter
from itertools import product
import json
from math import isfinite, log2, sqrt
from pathlib import Path


def qrs(truth, pred, hz):
    if type(hz) is not int or hz < 1:
        raise ValueError('Sampling rate must be a positive integer.')
    for events in (truth, pred):
        if not isinstance(events, list) or events != sorted(events) or len(set(events)) != len(events):
            raise ValueError('Events must be sorted, distinct sample numbers.')
        if any(type(k) is not int or k < 0 for k in events):
            raise ValueError('Expected nonnegative integer sample numbers.')
    if not truth:
        raise ValueError('The registered fetal-beat test requires a nonempty reference.')
    i = j = matched = 0
    while i < len(truth) and j < len(pred):
        lag = 20 * (pred[j] - truth[i])  # compare to 50 ms exactly, also at 250 Hz
        if lag < -hz:
            j += 1
        elif lag > hz:
            i += 1
        else:
            matched += 1
            i += 1
            j += 1
    return {'tp': matched, 'fp': len(pred) - matched, 'fn': len(truth) - matched,
            'f1': 2 * matched / (len(truth) + len(pred))}


def ct(truth, pred, mask):
    if not len(truth) == len(pred) == len(mask):
        raise ValueError('Arrays differ in length.')
    if any(type(v) not in (int, float) or not isfinite(v) for vector in (truth, pred) for v in vector):
        raise ValueError('Expected finite numerical values.')
    if any(type(v) not in (bool, int) or v not in (0, 1) for v in mask):
        raise ValueError('Expected a binary mask.')
    power = sum(v * v for v, m in zip(truth, mask) if m)
    if power <= 0:
        raise ValueError('Reference norm over the mask must be positive.')
    squared_error = sum((v - w) ** 2 for v, w, m in zip(truth, pred, mask) if m)
    return {'masked_voxels': sum(mask), 'nrmse': sqrt(squared_error / power)}


def dimensions(volume):
    if not volume or not volume[0] or not volume[0][0]:
        raise ValueError('Expected a nonempty 3D array.')
    z, y, x = len(volume), len(volume[0]), len(volume[0][0])
    if any(len(plane) != y or any(len(row) != x for row in plane) for plane in volume):
        raise ValueError('Expected a rectangular 3D array.')
    return z, y, x


def entropy(levels, mask):
    size = dimensions(levels)
    if dimensions(mask) != size:
        raise ValueError('Mask grid does not match levels.')
    # Using every signed offset enumerates both orders of each undirected pair.
    # This is the symmetric, Chebyshev-distance-one 3D merged GLCM.
    offsets = [u for u in product((-1, 0, 1), repeat=3) if any(u)]
    included = {}
    for z, y, x in product(*(range(dim) for dim in size)):
        value, valid = levels[z][y][x], mask[z][y][x]
        if type(valid) not in (int, bool) or valid not in (0, 1):
            raise ValueError('Expected a binary mask.')
        if valid:
            if type(value) is not int:
                raise ValueError('Discretized in-mask grey levels must be integers.')
            included[z, y, x] = value
    counts = Counter()
    for (z, y, x), val in included.items():
        for dz, dy, dx in offsets:
            neighbor = (z + dz, y + dy, x + dx)
            if neighbor in included:
                counts[val, included[neighbor]] += 1
    n = sum(counts.values())
    if not n:
        raise ValueError('ROI must include a neighboring pair.')
    bits = -sum((c/n) * log2(c/n) for c in counts.values())
    return {'directed_pairs': n, 'joint_entropy_bits': bits}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    funcs = {'ecg': qrs, 'ct': ct, 'entropy': entropy}
    parser.add_argument('metric', choices=funcs)
    parser.add_argument('local_data', type=Path)
    opts = parser.parse_args()
    with opts.local_data.open() as f:
        data = json.load(f)
    print(json.dumps(funcs[opts.metric](**data), allow_nan=False))
