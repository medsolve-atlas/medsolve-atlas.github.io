#!/usr/bin/env python3
"""Replay aggregate arithmetic locally. No network, third-party packages, or code execution.

Usage: python priority_aggregate.py PROBLEM.json EXTRACTIONS.json
The problem is the published per-ID record. EXTRACTIONS.json has problem_id,
a preregistered matching_rule and a cohorts array. Every cohort has a distinct
recruitment_id, a nonempty locator (e.g. Table 2), an https source URL, a stratum
and a values object. Only cohorts with the same stratum enter each range.
Input keys in values:
  md, paired: mean_first, mean_second in the same scale
  rd: events_first, n_first, events_second, n_second
  rate: events, n
  corr: r, n (unadjusted Pearson pairs)
  accuracy: tp, fn, tn, fp
  device: tp, fn, false_alarms, recording_days

The calculator cannot certify population, independence, eligibility, or reported
uncertainty. These require original reports and independent review.
"""
import argparse
import json
from math import atanh, isfinite
from pathlib import Path
from urllib.parse import urlsplit

def scalar(v):
    if type(v) not in (int,float) or abs(v)>1e16 or not isfinite(v):
        raise ValueError("finite, bounded numeric aggregate required")
    return v

def count(d,k):
    v=d[k]
    if type(v) is not int or not 0<=v<=10**12:
        raise ValueError("invalid event or sample count: "+k)
    return v

def proportion(e,n):
    if n<=0 or not 0<=e<=n:
        raise ValueError("invalid numerator or denominator")
    return e/n

def calculate(mode, d):
    if mode in ("md","paired"):
        return {"mean_difference":scalar(d["mean_first"])-scalar(d["mean_second"])}
    if mode=="rate":
        return {"proportion":proportion(count(d,"events"),count(d,"n"))}
    if mode=="rd":
        a=proportion(count(d,"events_first"),count(d,"n_first"))
        b=proportion(count(d,"events_second"),count(d,"n_second"))
        return {"risk_difference":a-b}
    if mode=="corr":
        r=scalar(d["r"])
        if not -1<=r<=1 or count(d,"n")<3:
            raise ValueError("invalid Pearson correlation")
        return {"pearson_r":r,"fisher_z":atanh(r) if abs(r)<1 else None}
    if mode in ("accuracy","device"):
        tp,fn=count(d,"tp"),count(d,"fn")
        result={"sensitivity":proportion(tp,tp+fn)}
        if mode=="accuracy":
            tn,fp=count(d,"tn"),count(d,"fp")
            result["specificity"]=proportion(tn,tn+fp)
        else:
            days=scalar(d["recording_days"])
            if days<=0:
                raise ValueError("recording duration must be positive")
            result["false_alarms_per_recording_day"]=count(d,"false_alarms")/days
        return result
    raise ValueError("unrecognised measurement")

def label(d,k):
    v=d.get(k)
    if not isinstance(v,str) or not v.strip() or len(v)>2048:
        raise ValueError("missing or invalid "+k)
    return v.strip()

def verify(problem,data):
    if problem["id"]!=data.get("problem_id"):
        raise ValueError("wrong problem ID")
    mode=problem["prioritySource"]["measure"]
    label(data,"matching_rule")
    cohorts=data["cohorts"]
    if not isinstance(cohorts,list) or not 1<=len(cohorts)<=5000:
        raise ValueError("require between 1 and 5000 cohort extractions")
    grouped={}
    seen=set()
    for c in cohorts:
        group,key=label(c,"stratum"),label(c,"recruitment_id")
        if key in seen:
            raise ValueError("recruitment group appears more than once")
        seen.add(key)
        label(c,"locator")
        u=urlsplit(label(c,"url"))
        if u.scheme!="https" or not u.hostname or u.username or u.password:
            raise ValueError("public https locator required")
        estimate=calculate(mode,c["values"])
        grouped.setdefault(group,[]).append({"recruitment_id":key,"components":estimate})
    output={}
    for group,studies in grouped.items():
        ranges={}
        for component in studies[0]["components"]:
            numbers=[row["components"][component] for row in studies]
            ranges[component]=None if len(studies)<2 or None in numbers else max(numbers)-min(numbers)
        output[group]={"study_count":len(studies),"study_estimates":studies,"ranges":ranges}
    return {"problem_id":problem["id"],"measure":mode,"strata":output}

def selftest():
    def check(a,b):
        if a!=b: raise AssertionError((a,b))
    check(calculate("rate",{"events":1,"n":4}),{"proportion":0.25})
    check(calculate("rd",dict(events_first=3,n_first=4,events_second=1,n_second=4)),{"risk_difference":0.5})
    for mode in ["md","paired"]:
        check(calculate(mode,dict(mean_first=4.5,mean_second=2.0)),{"mean_difference":2.5})
    check(calculate("corr",dict(r=1,n=20)),{"pearson_r":1,"fisher_z":None})
    check(calculate("accuracy",dict(tp=8,fn=2,tn=9,fp=1)),dict(sensitivity=0.8,specificity=0.9))
    check(calculate("device",dict(tp=9,fn=1,false_alarms=5,recording_days=10)),dict(sensitivity=0.9,false_alarms_per_recording_day=0.5))
    p={"id":"fixture","prioritySource":{"measure":"rate"}}
    c={"stratum":"a","recruitment_id":"a","locator":"fixture","url":"https://example.org","values":{"events":1,"n":2}}
    d={"problem_id":"fixture","matching_rule":"fixture","cohorts":[c,dict(c,recruitment_id="b",values={"events":1,"n":4})]}
    check(verify(p,d)["strata"]["a"]["ranges"],{"proportion":0.25})
    d["cohorts"][1]["stratum"]="other"
    check(verify(p,d)["strata"]["a"]["ranges"],{"proportion":None})
    for mutated in (dict(d,cohorts=[c,c]),dict(d,problem_id="wrong"),dict(d,cohorts=[dict(c,values={"events":3,"n":2})])):
        try: verify(p,mutated)
        except ValueError: continue
        raise AssertionError("invalid fixture was accepted")
    print("Seven measurement modes, unmatched/single cohorts and input rejection checks passed")

if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("files",nargs="*",type=Path);ap.add_argument("--self-test",action="store_true")
    args=ap.parse_args()
    if args.self_test:
        selftest()
    elif len(args.files)==2:
        try:
            print(json.dumps(verify(*(json.loads(p.read_text(encoding="utf-8")) for p in args.files)),ensure_ascii=False,indent=2,allow_nan=False))
        except (KeyError,ValueError,TypeError,OSError) as ex:
            ap.exit(2,"Check failed: "+str(ex)+"\n")
    else:
        ap.error("supply PROBLEM.json and EXTRACTIONS.json, or --self-test")
