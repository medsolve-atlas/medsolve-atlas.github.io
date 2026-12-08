#!/usr/bin/env python3
"""Arithmetic checks for MS-K001–K007 on aggregate, source-located extracts.
Run: python development.py MS-K004 input.json or python development.py --self-test.
The controls() function illustrates accepted input for each problem. Incomplete
source data should be documented as insufficient, never filled with control data.
This local helper cannot authenticate data, verify clinical judgments, certify
cross-language independence or replace the registered problem's external review.
"""
import argparse
import json
import math
import re
from collections import defaultdict
from fractions import Fraction
from pathlib import Path


def rational(value):
    token = str(value)
    if not re.fullmatch(r'-?[0-9]{1,16}(?:/[1-9][0-9]{0,15}|(?:\.[0-9]{1,16})?(?:[Ee][+-]?[0-9]{1,2})?)', token):
        raise ValueError("expected a bounded decimal or rational")
    return Fraction(token)


def probability(value):
    v = rational(value)
    if not 0 <= v <= 1:
        raise ValueError("a probability must lie in [0,1]")
    return v


def count(v):
    if type(v) is not int or not 0 <= v <= 10**10:
        raise ValueError("invalid nonnegative count")
    return v


def wordbank(data):
    differences = defaultdict(list)
    for family, actual, age_only, concept_age in data["rows"]:
        if not isinstance(family,str) or not family.strip():
            raise ValueError("language-family label required")
        y, base, model = map(probability, (actual, age_only, concept_age))
        differences[family].append(abs(y-base) - abs(y-model))
    if len(differences) < 2:
        raise ValueError("two or more held-out families required")
    means = {key:sum(vals)/len(vals) for key,vals in differences.items()}
    return {"family_gains": {k:str(v) for k,v in means.items()},
            "macro_gain": str(sum(means.values())/len(means))}


def stutter(data):
    n, a, b = map(count, (data["n"], data["below_threshold"], data["persistent"]))
    if not 0 < n or max(a,b)>n:
        raise ValueError("inconsistent margins")
    return {"lower_joint": max(0, a+b-n), "upper_joint":min(a,b)}


def zscores(data):
    cells = {}
    boundaries = defaultdict(list)
    for b, d, zl, zp in data["grid"]:
        b,d,zl,zp = map(rational,(b,d,zl,zp))
        if not Fraction(1,2)<=b<=Fraction(18,10) or not 10<=d<=45 or (b*100).denominator!=1 or (d*10).denominator!=1:
            raise ValueError("outside the prespecified phantom grid")
        key = (b,d)
        if key in cells:
            raise ValueError("duplicate phantom cell")
        cells[key]=(zl >= 2) != (zp >= 2)
        if cells[key]:
            boundaries[b].append(d)
    if not cells:
        raise ValueError("empty grid")
    return {"graded_cells":len(cells),"disagreements":sum(cells.values()),
            "disagreement_extrema_mm":{str(b):[str(min(ds)),str(max(ds))] for b,ds in sorted(boundaries.items())}}


def knots(data):
    chart=[tuple(map(rational,row)) for row in data["points"]]
    if not 2<=len(chart)<=300 or any(len(p)!=2 for p in chart):
        raise ValueError("expected 2 to 300 (age, score) points")
    if any(chart[i][0]>=chart[i+1][0] for i in range(len(chart)-1)):
        raise ValueError("ages must increase strictly")
    if any(not 0<=y<=100 for _,y in chart):
        raise ValueError("invalid GMFM-66 score")
    best=[len(chart)+1]*len(chart)
    parent=[None]*len(chart)
    best[0]=1
    for left,(x0,y0) in enumerate(chart[:-1]):
        low=high=None
        for right in range(left+1,len(chart)):
            x,y=chart[right]
            dx=x-x0
            slope=(y-y0)/dx
            if (low is None or low<=slope<=high) and best[left]+1<best[right]:
                best[right]=best[left]+1
                parent[right]=left
            # Every later segment must pass within one point at this intermediate age.
            lo,hi=(y-y0-1)/dx,(y-y0+1)/dx
            low=lo if low is None else max(low,lo)
            high=hi if high is None else min(high,hi)
            if low>high:
                break
    out=[]
    i=len(chart)-1
    while i is not None:
        out.append(str(chart[i][0]))
        i=parent[i]
    return {"minimum_knot_count":best[-1],"age_knots":out[::-1]}


def agreement(data):
    groups={}
    for group in ("shared", "disjoint"):
        yes,n=map(count,data[group])
        if yes>n:
            raise ValueError("agreements exceed comparable pairs")
        groups[group]=(yes,n)
    if min(n for _,n in groups.values()) < 20:
        return {"status":"insufficient comparable pairs"}
    delta=Fraction(*groups["shared"])-Fraction(*groups["disjoint"])
    return {"difference":str(delta)}


def delays(data):
    # Replay ONE feasible table. Attainment and optimality require submitted certificates.
    results,contacts=defaultdict(int),defaultdict(int)
    timely=total=0
    for r,c,n in data["cells"]:
        r,c,n=map(count,(r,c,n))
        if c<r:
            raise ValueError("contact precedes result")
        total+=n
        timely+=n if c-r<=2 else 0
        results[r]+=n
        contacts[c]+=n
    if not total:
        raise ValueError("no observed cohort size")
    def median(hist):
        targets=((total-1)//2,total//2)
        ranks=[]
        cumulative=0
        for d,n in sorted(hist.items()):
            ranks.extend(d for x in targets if cumulative<=x<cumulative+n)
            cumulative+=n
        return str(Fraction(sum(ranks),2))
    return {"n":total,"fraction_within_two_days":str(Fraction(timely,total)),
            "median_result_day":median(results),"median_contact_day":median(contacts),
            "scope":"candidate witness arithmetic; source constraints and optimality need separate checks"}


def power(data):
    unresolved=known=missing=zero=0
    for value in data["expected"]:
        if value is None:
            missing+=1
            continue
        e=rational(value)
        if e<0:
            raise ValueError("negative expected count")
        if e==0:
            zero+=1
            continue
        known+=1
        if -math.log(0.05)/float(e)>=0.5:
            unresolved+=1
    return {"positive_expected":known,"zero_expected":zero,"missing_expected":missing,
            "below_resolution":unresolved,"fraction":str(Fraction(unresolved,known)) if known else None}


METHODS=dict(zip(("MS-K%03d"%n for n in range(1,8)),
                 (wordbank,stutter,zscores,knots,agreement,delays,power)))


def controls():
    assert wordbank({"rows":[["A","1/2",0,"1/2"],["B",0,0,0]]})["macro_gain"]=="1/4"
    assert stutter({"n":10,"below_threshold":9,"persistent":4})=={"lower_joint":3,"upper_joint":4}
    assert zscores({"grid":[[1,30,2,1.9],[1,31,2.1,2.2]]})["disagreements"]==1
    assert knots({"points":[[1,5],[2,6],[3,7]]})["minimum_knot_count"]==2
    assert knots({"points":[[1,5],[2,9],[3,5]]})["minimum_knot_count"]==3
    assert agreement({"shared":[15,20],"disjoint":[10,20]})["difference"]=="1/4"
    assert agreement({"shared":[0,0],"disjoint":[5,6]})["status"].startswith("insufficient")
    assert delays({"cells":[[1,2,2],[1,5,1],[2,3,1]]})["fraction_within_two_days"]=="3/4"
    assert power({"expected":[0,None,4,10]})["fraction"]=="1/2"
    return {"synthetic_arithmetic_controls":"passed","research_claim_validated":False}


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("problem",choices=METHODS,nargs="?")
    parser.add_argument("input",type=Path,nargs="?")
    parser.add_argument("--self-test",action="store_true")
    args=parser.parse_args()
    if args.self_test:
        print(json.dumps(controls()))
    elif args.problem and args.input:
        try:
            with args.input.open("rb") as stream:
                raw=stream.read(8_000_001)
            if len(raw)>8_000_000:
                raise ValueError("input exceeds 8 MB")
            print(json.dumps(METHODS[args.problem](json.loads(raw))))
        except (ValueError,TypeError,OSError,KeyError,IndexError,ZeroDivisionError,RecursionError) as err:
            parser.error(str(err))
    else:
        parser.error("supply a problem ID and JSON file, or --self-test")
