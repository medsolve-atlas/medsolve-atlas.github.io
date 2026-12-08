#!/usr/bin/env python3
"""Recalculate MS-N007 from Metz & Dadar's public aggregate table (no network).
Download regional_results_all.csv from https://zenodo.org/records/17516941
and run: python3 ftd_rank.py regional_results_all.csv
The checksum pins the published v1 table. No subject-level data are used.
"""
import argparse
import csv
import hashlib
from io import StringIO
from itertools import groupby
import json
from math import isfinite
from pathlib import Path
from statistics import correlation

EXPECTED = 'd60fe8fcf12ebf5c0a67587877ec88cd3394088f8bb53a8c7627df22bc058553'
SUBTYPES = ('BV', 'SV', 'PNFA')
METHODS = ('DBM', 'dirDBM')


def midranks(values):
    ordered = sorted(values, key=values.get)
    rank = {}
    start = 1
    for _, tied in groupby(ordered, key=values.get):
        names = list(tied)
        average = start + (len(names) - 1) / 2
        rank.update(dict.fromkeys(names, average))
        start += len(names)
    return rank


def analyze(source):
    content = source.read_bytes()
    if hashlib.sha256(content).hexdigest() != EXPECTED:
        raise ValueError('Source differs from the pinned v1 release.')
    pairs = {group: {method: {} for method in METHODS} for group in SUBTYPES}
    for row in csv.DictReader(StringIO(content.decode('utf-8'))):
        group, method = row['EffectType'], row['method']
        if group not in pairs or method not in METHODS:
            continue
        parcel = row['measure']
        effect = float(row['est'])
        if not isfinite(effect) or parcel in pairs[group][method]:
            raise ValueError('Duplicate parcel or nonfinite estimate.')
        pairs[group][method][parcel] = effect
    result = {}
    for group, records in pairs.items():
        a, b = (records[m] for m in METHODS)
        shared = sorted(a.keys() & b.keys())
        if len(shared) < 10:
            raise ValueError('Insufficient paired parcels.')
        # More-negative estimated group differences indicate greater volume loss.
        # Compute ranks only among matched parcels; use mean ranks for ties.
        ra, rb = (midranks({k: v[k] for k in shared}) for v in (a, b))
        rho = correlation([ra[k] for k in shared], [rb[k] for k in shared])
        top_a, top_b = (sorted(shared, key=lambda k: (v[k], k))[:10] for v in (a, b))
        overlap = len(set(top_a) & set(top_b))
        result[group] = {
            'matched': len(shared), 'spearman_rho': rho, 'shared_top10': overlap,
            'jaccard_top10': overlap / (20 - overlap),
            'passes_within_release': rho >= 0.8 and overlap >= 7,
            'indirect_top10': top_a, 'direct_top10': top_b,
        }
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('table', type=Path)
    args = parser.parse_args()
    print(json.dumps(analyze(args.table), indent=2, allow_nan=False))
