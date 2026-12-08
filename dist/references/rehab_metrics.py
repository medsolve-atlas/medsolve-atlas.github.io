#!/usr/bin/env python3
"""Offline checks on aggregate/synthetic inputs for MS-R002, R004, and R006.

Each command reads a local JSON object (numbers, no records on individuals).
knee: {"force":100,"moment":0,"medial":[-2,-2],"lateral":[3,3],"torque":0}
case-mix: {"differences":[-0.1,0.2,0.3],"radius":0.2}
ranks: {"a":{"hand":2,"walking":1,"bowel":3,"pain":0},
        "b":{"hand":3,"walking":1,"bowel":2,"pain":0}}
The last two modes calculate point estimates. To include rounding bounds,
apply each endpoint to admissible published inputs as specified in the catalog.
"""
import argparse
from fractions import Fraction
from itertools import combinations
import json
from math import isfinite, sqrt
from pathlib import Path


def rational(x):
    if isinstance(x, bool):
        raise ValueError('Expected a number.')
    return Fraction(str(x))


def knee(force, moment, medial, lateral, torque):
    f, m, u = map(rational, (force, moment, torque))
    a0, a1 = map(rational, medial)
    b0, b1 = map(rational, lateral)
    if f <= 0 or u < 0 or not a0 <= a1 < 0 < b0 <= b1:
        raise ValueError('Invalid model domain.')
    # Lower/upper attainable moments at a given fraction use the interval
    # endpoints. Both affine moment envelopes strictly decrease in that fraction.
    lo = max(Fraction(0), (b0 - (m + u) / f) / (b0 - a0))
    hi = min(Fraction(1), (b1 - (m - u) / f) / (b1 - a1))
    return {'feasible':lo<=hi, 'bounds':[str(lo),str(hi)] if lo<=hi else []}


def highest(diffs, radius):
    n = len(diffs)
    w = [Fraction(1,n)] * n
    idx = sorted(range(n), key=diffs.__getitem__)
    target, remaining = idx[-1], radius
    for donor in idx[:-1]:
        if diffs[donor] == diffs[target] or remaining <= 0:
            break
        amount = min(w[donor], remaining)
        w[donor] -= amount
        w[target] += amount
        remaining -= amount
    return sum(k * v for k,v in zip(w,diffs)), w


def case_mix(differences, radius=0.2):
    diff = list(map(rational, differences))
    radius = rational(radius)
    if not diff or not 0 <= radius <= 1 or any(abs(d)>1 for d in diff):
        raise ValueError('Use proportions and a valid total-variation radius.')
    top, w1 = highest(diff, radius)
    neg, w0 = highest([-x for x in diff], radius)
    return {'min':str(-neg),'max':str(top),'weights_min':list(map(str,w0)),'weights_max':list(map(str,w1))}


def tau(a, b, labels):
    num = a_count = b_count = 0
    for i,j in combinations(labels, 2):
        sa = (a[i] > a[j]) - (a[i] < a[j])
        sb = (b[i] > b[j]) - (b[i] < b[j])
        num += sa * sb
        a_count += sa != 0
        b_count += sb != 0
    denom = sqrt(a_count*b_count)
    return num/denom if denom else None


def ranks(a,b):
    if set(a)!=set(b) or len(a)<4:
        raise ValueError('At least four identically named domains are required.')
    if any(type(x) not in (int,float) or not isfinite(x) for v in (a,b) for x in v.values()):
        raise ValueError('Expected finite aggregate frequencies.')
    labels = sorted(a)
    return {'tau_b':tau(a,b,labels),'after_removing':{k:tau(a,b,[s for s in labels if s!=k]) for k in labels}}


if __name__ == '__main__':
    funcs={'knee':knee,'case-mix':case_mix,'ranks':ranks}
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode',choices=funcs)
    parser.add_argument('aggregate',type=Path)
    args=parser.parse_args()
    print(json.dumps(funcs[args.mode](**json.loads(args.aggregate.read_text())),allow_nan=False))
