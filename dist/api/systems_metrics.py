"""Offline aggregate-data scoring primitives. Never changes research status.

Run: python3 systems_metrics.py MS-S011 path/to/aggregate.json
A JSON object of the documented shape is read from a local file (max 8 MiB).
For S001 rows contain y,p. For S002/S013/S017 use group,y,p (S013 also centre).
For S005 use group,total,lower,pred. For S011 use group,n,x,p.
S008 uses n,r,c; S009 uses both,a_only,b_only,neither;
S015 uses a country mapping to n,a,b for strict definitions A and B.
Thresholds, sampling, source selection and independent review remain in the problem specification.
"""
import argparse
import json
import math
from collections import defaultdict
from itertools import combinations
from pathlib import Path
from statistics import fmean


def finite(value):
    if type(value) not in (int, float) or not math.isfinite(value):
        raise ValueError("Expected a finite number")
    return value


def natural(value):
    if type(value) is not int or value < 0:
        raise ValueError("Expected a nonnegative integer")
    return value


def tag(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError("Expected a group label")
    return value


def row_list(payload):
    rows = payload["rows"]
    if not isinstance(rows, list) or not rows:
        raise ValueError("A nonempty list of aggregate rows is required")
    return rows


def grouped_loss(problem, rows):
    by_group = defaultdict(list)
    centres = set()
    for row in rows:
        group = tag(row["group"])
        if problem == "MS-S005":
            total, lower, pred = [natural(row[k]) for k in ("total", "lower", "pred")]
            if total < 20 or max(lower, pred) > total:
                raise ValueError("Invalid ten-year death band")
            loss, weight = abs(lower - pred), total
        elif problem == "MS-S011":
            n, x, p = natural(row["n"]), natural(row["x"]), finite(row["p"])
            if n == 0 or x > n or not 0 <= p <= 1:
                raise ValueError("Invalid grouped binomial observation")
            loss, weight = x * (1-p)**2 + (n-x) * p**2, n
        else:
            y, p = finite(row["y"]), finite(row["p"])
            if problem == "MS-S013":
                centre = (group, tag(row["centre"]))
                if centre in centres:
                    raise ValueError("Supply one observation per centre")
                centres.add(centre)
            loss, weight = abs(y-p), 1
        by_group[group].append((loss, weight))
    scores = {g: math.fsum(v[0] for v in vals)/sum(v[1] for v in vals)
              for g, vals in sorted(by_group.items())}
    return {"per_group": scores, "equal_group_mean": fmean(scores.values())}


def fisher_exact(a, n1, b, n2):
    """Two-sided conditional test in probability ordering, exact integer comparisons."""
    k, total = a+b, n1+n2
    lo, hi = max(0, k-n2), min(n1, k)
    mass = math.comb(n1, a)*math.comb(n2, k-a)
    norm = math.comb(total, k)
    numerator = 0
    other = math.comb(n1, lo)*math.comb(n2, k-lo)
    for x in range(lo, hi+1):
        if other <= mass:
            numerator += other
        if x < hi:
            other = other*(n1-x)*(k-x)//((x+1)*(n2-k+x+1))
    return numerator / norm


def country_tests(countries):
    if not isinstance(countries, dict) or set(countries) != {"FI", "DE", "IT"}:
        raise ValueError("Expected country keys FI, DE, IT")
    for vals in countries.values():
        n, a, b = [natural(vals[k]) for k in ("n","a","b")]
        if not (0 <= b <= a <= n and 0 < n <= 20000):
            raise ValueError("Incompatible country counts")
    tests = []
    for d in ("a", "b"):
        for l, r in combinations(sorted(countries), 2):
            left, right = countries[l], countries[r]
            p = fisher_exact(left[d],left["n"],right[d],right["n"])
            tests.append({"definition": d, "pair": [l,r], "delta": left[d]/left["n"]-right[d]/right["n"], "p": p})
    last = 0.0
    for i, test in enumerate(sorted(tests, key=lambda x: x["p"])):
        last = max(last,min(1.0,(len(tests)-i)*test["p"]))
        test["holm"] = last
    return {"tests": tests}


def compute(problem, payload):
    if problem == "MS-S001":
        vals = [(finite(r["p"])-finite(r["y"]))**2 for r in row_list(payload)]
        return {"n":len(vals),"rmse":math.sqrt(fmean(vals))}
    if problem in {"MS-S002","MS-S005","MS-S011","MS-S013","MS-S017"}:
        return grouped_loss(problem, row_list(payload))
    if problem == "MS-S008":
        n, r, c = [natural(payload[k]) for k in ("n","r","c")]
        if not (0 <= c <= r <= n and n > 0):
            raise ValueError("Incompatible repeat-test counts")
        return {"lower":c/n, "upper":(c+n-r)/n, "n":n}
    if problem == "MS-S009":
        both, a, b, neither = [natural(payload[k]) for k in ("both","a_only","b_only","neither")]
        n = both+a+b+neither
        if n == 0:
            raise ValueError("No jointly observed loci")
        return {"n":n, "either":both+a+b, "both":both, "D":(a+b)/n}
    if problem == "MS-S015":
        return country_tests(payload["countries"])
    raise ValueError("No numerical scoring primitive for this problem")


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("problem")
    parser.add_argument("input", type=Path)
    args=parser.parse_args()
    try:
        with args.input.open("rb") as data:
            raw = data.read(8*1024*1024+1)
        if len(raw) > 8*1024*1024:
            raise ValueError("Input exceeds 8 MiB")
        result = compute(args.problem, json.loads(raw))
        print(json.dumps(result, ensure_ascii=False, allow_nan=False, indent=2))
    except (OSError, ValueError, KeyError, TypeError, OverflowError) as exc:
        parser.exit(2, f"Invalid input: {exc}\n")
