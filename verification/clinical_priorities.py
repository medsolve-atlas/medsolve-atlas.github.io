#!/usr/bin/env python3
"""Check aggregate arithmetic for MS-P001–P006 (Python 3 standard library).
Run with a problem ID and path to a JSON object, or --self-test.
Examples of input keys appear in controls(). Numbers may be decimal strings or fractions.
Inputs are aggregate extractions supplied by a researcher. This tool cannot verify
their sources, matched definitions, study eligibility, independence or clinical validity.
"""
import argparse
import json
import re
from fractions import Fraction
from pathlib import Path


def number(item):
    if type(item) not in (int, float, str) or len(str(item)) > 100:
        raise ValueError("expected a bounded real number")
    token = str(item)
    if not re.fullmatch(r"-?[0-9]{1,16}(?:/[1-9][0-9]{0,15}|(?:\.[0-9]{1,16})?(?:[eE][+-]?[0-9]{1,2})?)", token):
        raise ValueError("supply a bounded decimal or fraction")
    value = Fraction(token)
    if abs(value) > 10**15 or value.denominator > 10**15:
        raise ValueError("numerical magnitude or precision is too large")
    return value


def interval(pair):
    low, high = map(number, pair)
    if low > high:
        raise ValueError("reversed interval")
    return low, high


def icc(data):
    values = [interval(pair) for pair in data["intervals"]]
    if len(values) != 2 or any(low < -1 or high > 1 for low, high in values):
        raise ValueError("two valid correlation intervals required")
    margin = min(low for low, _ in values) - Fraction(7, 10)
    return {"minimum_margin": str(margin), "both_above_boundary": margin > 0}


def interaction(data):
    y_stop, y_continue = map(number, data["young"])
    o_stop, o_continue = map(number, data["older"])
    return {"age_interaction_mm": str((y_stop - y_continue) - (o_stop - o_continue))}


def tinnitus(data):
    intervals = [interval(pair) for pair in data["intervals"]]
    if not 2 <= len(intervals) <= 256:
        raise ValueError("two or more properly matched estimates required")
    # TFI improvement is a reduction in score, measured from 0 to 100.
    return {"common_integers": [n for n in range(101) if all(lo <= n <= hi for lo, hi in intervals)]}


def design_witness(data):
    columns = 3  # scheduled contacts, remote delivery and behavioural support
    matrix = [[number(x) for x in row] for row in data["matrix"]]
    vector = [number(x) for x in data["witness"]]
    if not matrix or any(len(row) != columns for row in matrix):
        raise ValueError("three-column contrast matrix required")
    if data["kind"] == "row" and len(vector) == len(matrix):
        combined = [sum(weight * row[j] for weight, row in zip(vector, matrix)) for j in range(columns)]
        return {"frequency_estimable_witness": combined == [1, 0, 0]}
    if data["kind"] == "null" and len(vector) == columns:
        products = [sum(a * b for a, b in zip(row, vector)) for row in matrix]
        return {"frequency_nonidentifiability_witness": vector[0] != 0 and all(p == 0 for p in products)}
    raise ValueError("witness kind or dimensions do not match")


def slope(data):
    # Test a proposed finite slope without dividing by an interval containing zero.
    k = number(data["slope"])
    trials = data["intervals_per_trial"]
    if len(trials) != 2:
        raise ValueError("two independent trial interval rectangles required")
    compatible = []
    for trial in trials:
        low_a, high_a = interval(trial["area"])
        low_v, high_v = interval(trial["vision"])
        lower, upper = sorted((k * low_a, k * high_a))
        compatible.append(max(lower, low_v) <= min(upper, high_v))
    return {"compatible_by_trial": compatible, "compatible_in_both": all(compatible)}


def sensitivity(data):
    fields = ("tp", "gradable_positive", "ungradable_known_positive", "ungradable_unknown")
    tp, positives, known, unknown = [data[name] for name in fields]
    if any(type(v) is not int or v < 0 for v in (tp, positives, known, unknown)) or tp > positives:
        raise ValueError("invalid examination counts")
    if positives + known == 0:
        raise ValueError("no known reference-positive denominator")
    return {"lower": str(Fraction(tp, positives + known + unknown)),
            "upper": str(Fraction(tp, positives + known))}


METHODS = {"MS-P001": icc, "MS-P002": interaction, "MS-P003": tinnitus,
           "MS-P004": design_witness, "MS-P005": slope, "MS-P006": sensitivity}


def controls():
    # Artificial test cases for arithmetic only; never enter the research ledger.
    assert not icc({"intervals": [[0.70, 0.9], [0.8, 0.95]]})["both_above_boundary"]
    assert interaction({"young": ["1/4","1/8"], "older": ["1/8","1/16"]})["age_interaction_mm"] == "1/16"
    assert tinnitus({"intervals": [[2, 4], [4, 8]]})["common_integers"] == [4]
    assert tinnitus({"intervals": [[2, 3], [4, 8]]})["common_integers"] == []
    assert design_witness({"matrix": [[2, 0, 0]], "kind":"row", "witness":["1/2"]})["frequency_estimable_witness"]
    assert design_witness({"matrix": [[1, 1, 0]], "kind":"null", "witness":[1, -1, 0]})["frequency_nonidentifiability_witness"]
    trials = [{"area":[-1,1],"vision":[-2,-1]}, {"area":[0,2],"vision":[0,1]}]
    assert slope({"slope": 1, "intervals_per_trial":trials})["compatible_in_both"]
    assert not slope({"slope": 0, "intervals_per_trial":trials})["compatible_in_both"]
    assert sensitivity({"tp":8,"gradable_positive":10,"ungradable_known_positive":2,"ungradable_unknown":4}) == {"lower":"1/2","upper":"2/3"}
    return {"synthetic_arithmetic_controls": "passed", "disease_claim_validated": False}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("problem", nargs="?", choices=METHODS)
    parser.add_argument("file", type=Path, nargs="?")
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    if args.self_test:
        print(json.dumps(controls()))
    elif args.problem and args.file:
        try:
            with args.file.open("rb") as stream:
                raw = stream.read(2_000_001)
            if len(raw) > 2_000_000:
                raise ValueError("input exceeds 2 MB")
            print(json.dumps(METHODS[args.problem](json.loads(raw))))
        except (KeyError, TypeError, ValueError, OSError, ZeroDivisionError, RecursionError) as err:
            parser.error(str(err))
    else:
        parser.error("provide a problem ID and JSON file, or --self-test")
