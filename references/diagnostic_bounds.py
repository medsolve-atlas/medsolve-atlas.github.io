"""MS-L001: score exactly two independent aggregate tables [TP,FN,TN,FP].
Usage: python3 diagnostic_bounds.py counts.json
The caller verifies cohort eligibility before invoking this numerical helper.
"""
import json
import math
from pathlib import Path
import sys
from statistics import NormalDist


def lower(success, total, z):
    if total == 0:
        raise ValueError('an empty reference group is unevaluable')
    p = success / total
    return (p + z*z/(2*total) - z*math.sqrt(p*(1-p)/total+z*z/(4*total**2))) / (1+z*z/total)


def score(tables):
    if not isinstance(tables, list) or len(tables) != 2:
        raise ValueError('exactly two independent cohort tables are required')
    z = NormalDist().inv_cdf(1-0.05/4)
    out = []
    for table in tables:
        if not isinstance(table, list) or len(table) != 4 or any(type(n) != int or not 0 <= n <= 10**9 for n in table):
            raise ValueError('use four nonnegative integer aggregate counts per cohort')
        tp, fn, tn, fp = table
        se, sp = lower(tp,tp+fn,z), lower(tn,tn+fp,z)
        out.append(dict(sensitivity=tp/(tp+fn), specificity=tn/(tn+fp), sensitivity_lower=se, specificity_lower=sp, thresholds_met=se>=0.94 and sp>=0.79))
    return {'cohorts':out, 'numeric_criterion':all(r['thresholds_met'] for r in out)}


if __name__ == '__main__':
    print(json.dumps(score(json.loads(Path(sys.argv[1]).read_text())), indent=2))
