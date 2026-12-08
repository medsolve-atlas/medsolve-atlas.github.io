"""Participant-side arithmetic for MS-D001, D002, D003 and D007 (Python 3.10+).

Use decimals written as strings when passing proportions. The script never reads
patient records, executes submissions, accesses networks or changes registry state.

curve: list of [month, PACE_CIF, PACE_SE, RAPSODI_CIF, RAPSODI_SE], fractional units.
switch: list of {"id": "cohort-id", "low": [TP,FP,TN,FN], "high": [TP,FP,TN,FN]}.
weeks: [N,a,b,c], where a,b are six-week component responders, c simultaneous.
tails: three [lower,upper] bounds for P(X>=.50), P(X>=.75), P(X>=.90), in order.
"""
import argparse
import itertools
import json
import math
from fractions import Fraction
from pathlib import Path
from statistics import NormalDist


def require(condition, message):
    if not condition:
        raise ValueError(message)


def probability(value):
    require(type(value) in (int, str), "Use integers or quoted decimal/rational strings")
    q = Fraction(value)
    require(0 <= q <= 1, "Probability must lie in [0,1]")
    return q


def curve(rows):
    require(len(rows) == 2 and sorted(r[0] for r in rows) == [12, 24], "Expected months 12 and 24")
    result = {}
    quantile = NormalDist().inv_cdf(1 - 0.05 / 4)
    for month, rate1, se1, rate2, se2 in rows:
        rate1, se1, rate2, se2 = map(probability, (rate1, se1, rate2, se2))
        diff = float(rate1 - rate2)
        half = quantile * math.hypot(se1, se2)
        low, high = diff - half, diff + half
        flag = "inside" if low > -0.05 and high < 0.05 else "overlap"
        if high < -0.05 or low > 0.05:
            flag = "outside"
        result[str(month)] = {"difference": diff, "ci97.5": [low, high], "comparison": flag}
    return result


def switch(rows):
    require(isinstance(rows, list) and 1 <= len(rows) <= 200, "Expected 1 to 200 study records")
    names, changes = set(), []
    for row in rows:
        name, low, high = row["id"], row["low"], row["high"]
        require(type(name) is str and name and name not in names, "Use unique study IDs")
        names.add(name)
        for table in (low, high):
            require(len(table) == 4 and all(type(x) is int and x >= 0 for x in table), "Invalid counts")
        a, b, c, d = low
        aa, bb, cc, dd = high
        require(a+d == aa+dd and b+c == bb+cc and a+d and b+c, "Denominator mismatch or zero")
        require(a >= aa and b >= bb, "Thresholds must be nested in the same sample")
        changes.append((name, Fraction(a-aa, a+d), Fraction(cc-c, b+c)))

    def boundaries(selected):
        delta_se = sum(x[1] for x in selected) / len(selected)
        delta_sp = sum(x[2] for x in selected) / len(selected)
        if delta_se == delta_sp == 0:
            return {"case": "tie for all loss ratios"}
        if delta_se == 0:
            return {"case": "high threshold dominates for positive loss ratios"}
        if delta_sp == 0:
            return {"case": "low threshold dominates for positive loss ratios"}
        return {str(p): str((1-p)*delta_sp/(p*delta_se)) for p in map(Fraction, ("0.1", "0.3", "0.5"))}

    return {"all": boundaries(changes), "without": {
        x[0]: boundaries([v for v in changes if v[0] != x[0]]) for x in changes if len(changes) > 1}}


def weeks(counts):
    require(len(counts) == 4 and all(type(x) is int and x >= 0 for x in counts), "Expected four counts")
    n, a, b, c = counts
    if max(a,b) > n or c > min(a,b):
        return {"feasible": False}
    return {"feasible": True, "hidden_min": max(0,a+b-n-c), "hidden_max": min(a,b)-c}


def exhaustive_weeks():
    # A single participant's weekly totals A, B and overlap uniquely determine
    # these four flags. The overlap range is sufficient for a 12-slot schedule.
    flags = set()
    for a, b in itertools.product(range(13), repeat=2):
        for overlap in range(max(0,a+b-12), min(a,b)+1):
            flags.add((a>=6,b>=6,overlap>=6,a>=6 and b>=6 and overlap<6))
    checked = 0
    for n in range(5):
        attainable = {}
        for group in itertools.product(flags, repeat=n):
            a, b, c, h = [sum(row[j] for row in group) for j in range(4)]
            attainable.setdefault((a,b,c),set()).add(h)
        for a, b, c in itertools.product(range(n+1), repeat=3):
            out = weeks([n,a,b,c])
            predicted = set(range(out["hidden_min"],out["hidden_max"]+1)) if out["feasible"] else set()
            require(attainable.get((a,b,c),set()) == predicted, "Finite-oracle mismatch")
            checked += 1
    return {"counts_checked": checked, "max_N": 4, "mismatches": 0}


def tails(rows):
    require(len(rows) == 3 and all(len(pair)==2 for pair in rows), "Expected three tail intervals")
    lower = [probability(pair[0]) for pair in rows]
    upper = [probability(pair[1]) for pair in rows]
    lo = [max(lower[j:]) for j in range(3)]
    hi = [min(upper[:j+1]) for j in range(3)]
    if any(a>b for a,b in zip(lo,hi)):
        return {"feasible": False}
    thresholds = list(map(Fraction, ("0", ".50", ".75", ".90", "1")))
    widths = [b-a for a,b in zip(thresholds, thresholds[1:])]
    low_mean = sum(p*w for p,w in zip(lo,widths))
    high_mean = widths[0] + sum(p*w for p,w in zip(hi,widths[1:]))
    return {"feasible": True, "infimum": str(low_mean), "supremum": str(high_mean),
            "maximum_attained": hi[-1] == 1}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("mode", choices=["curve","switch","weeks","tails","selftest"])
    parser.add_argument("json_file", type=Path, nargs="?")
    args = parser.parse_args()
    try:
        if args.mode == "selftest":
            result = exhaustive_weeks()
            assert tails([[".4",".4"],[".2",".2"],[".1",".1"]])["infimum"] == "53/200"
            assert not tails([[".2",".2"],[".5",".5"],["0","1"]])["feasible"]
            assert switch([{"id":"test","low":[8,4,6,2],"high":[6,2,8,4]}])["all"]["1/2"] == "1"
            assert curve([[12,".1","0",".1","0"],[24,".2","0",".1","0"]])["24"]["comparison"] == "outside"
            result["additional_arithmetic_cases"] = 4
        else:
            require(args.json_file is not None and args.json_file.stat().st_size <= 200000, "Invalid input file")
            values = json.loads(args.json_file.read_text(encoding="utf-8"))
            result = {"curve":curve,"switch":switch,"weeks":weeks,"tails":tails}[args.mode](values)
        print(json.dumps(result, ensure_ascii=False, indent=2))
    except (ValueError, OSError, ArithmeticError, KeyError, TypeError) as exc:
        parser.exit(2, str(exc)+"\n")
