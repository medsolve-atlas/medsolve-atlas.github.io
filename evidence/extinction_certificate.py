"""Find the first primitive positive integer weight with q <= 9/10, up to 24.
The search uses only the preregistered model, with exact rational arithmetic.
"""
from fractions import Fraction
from math import gcd
from pathlib import Path
import json


def find_weights(protocol):
    matrices = [[[Fraction(a) for a in row] for row in m] for m in protocol['matrices']]
    for a in range(1,25):
        for b in range(1,25):
            if gcd(a,b) != 1:
                continue
            w=(a,b)
            ratios=[sum(x*y for x,y in zip(row,w))/w[i] for m in matrices for i,row in enumerate(m)]
            if max(ratios) <= Fraction(protocol['factor']):
                return w,ratios
    raise ValueError('no bounded witness found')


if __name__=='__main__':
    protocol=json.loads((Path(__file__).resolve().parents[1]/'protocols/MS-O001.json').read_text())
    weights, ratios=find_weights(protocol)
    print(json.dumps([{'type':'weighted_contraction','weights':list(map(str,weights))}]))
