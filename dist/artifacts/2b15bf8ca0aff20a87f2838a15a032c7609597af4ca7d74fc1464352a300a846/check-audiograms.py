"""Verify the MS-E001 finite instance from a local transcription of Tables 2 and 4.

Input JSON maps N1..N7 and S1..S3 to ten decimal dB values in the published
frequency order. The file is read locally. No dependencies or network calls.
"""
import hashlib
import itertools
import json
import sys
from decimal import Decimal
from pathlib import Path


FREQUENCIES = (250, 375, 500, 750, 1000, 1500, 2000, 3000, 4000, 6000)
CURVES = ("N1", "N2", "N3", "N4", "N5", "N6", "N7", "S1", "S2", "S3")


def read_curves(path):
    if path.stat().st_size > 4096:
        raise ValueError("Unexpected input size")
    source = json.loads(path.read_text(encoding="utf-8"), parse_float=Decimal)
    if not isinstance(source, dict) or set(source) != set(CURVES):
        raise ValueError("Expected keys N1 through N7 and S1 through S3")
    rows = []
    for label in CURVES:
        row = source[label]
        if not isinstance(row, list) or len(row) != len(FREQUENCIES):
            raise ValueError("Each curve needs ten thresholds")
        doubled = []
        for value in row:
            if type(value) not in (int, Decimal):
                raise ValueError("Thresholds must be numbers")
            number = Decimal(value) * 2
            if not number.is_finite() or not 0 <= number <= 300 or number != number.to_integral_value():
                raise ValueError("Expected a nonnegative half-integer dB threshold")
            doubled.append(int(number))
        rows.append(doubled)
    return rows


def enumerate_subsets(rows):
    masks = []
    for first, second in itertools.combinations(rows, 2):
        # Values are in half-decibels. Distinct closed error intervals
        # require a gap strictly greater than ten dB, i.e. 20 units.
        mask = sum(1 << i for i, (a, b) in enumerate(zip(first, second)) if abs(a - b) > 20)
        masks.append(mask)
    counts = [0] * (len(FREQUENCIES) + 1)
    examples = {}
    for subset in range(1 << len(FREQUENCIES)):
        if all((subset & mask).bit_count() >= 2 for mask in masks):
            size = subset.bit_count()
            counts[size] += 1
            examples.setdefault(size, [f for i, f in enumerate(FREQUENCIES) if subset & (1 << i)])
    optimum = next((size for size, count in enumerate(counts) if count), None)
    normalized = json.dumps(rows, separators=(",", ":")).encode("ascii")
    return {
        "problem_id": "MS-E001",
        "scale": "half_dB",
        "input_sha256": hashlib.sha256(normalized).hexdigest(),
        "pairs": len(masks),
        "subsets_checked": 1 << len(FREQUENCIES),
        "feasible_by_size": counts,
        "optimum": optimum,
        "example_hz": examples.get(optimum),
    }


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Usage: python3 check-audiograms.py input.json (Python 3.10+)")
    try:
        print(json.dumps(enumerate_subsets(read_curves(Path(sys.argv[1]))), indent=2))
    except (ValueError, OSError, ArithmeticError) as exc:
        sys.exit(str(exc))
