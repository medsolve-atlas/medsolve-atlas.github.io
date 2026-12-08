#!/usr/bin/env python3
"""Audit a public aggregate evidence-availability review. No network or external code.

Run python sbu_evidence_accounting.py search_ids.json extraction.csv
search_ids.json: JSON array of unique public report keys from deduplicated search exports.
CSV: report_id,url,group,r1,r2,final,reason,locator,values
r1/r2 are independently locked ratings: extractable, eligible-no-values, ineligible.
For extractable rows, values is a JSON object of >=2 named finite numerical aggregates,
and locator identifies the exact original table, figure or page. No patient data.
"""
import argparse
import csv
import json
import math
from pathlib import Path
from urllib.parse import urlsplit

CLASSES={"extractable","eligible-no-values","ineligible"}
COLUMNS="report_id url group r1 r2 final reason locator values".split()

def audit(ids, rows):
    if not isinstance(ids,list) or any(not isinstance(x,str) or not x.strip() for x in ids) or len(set(ids))!=len(ids):
        raise ValueError("A unique list of report keys is required.")
    seen=set()
    groups=set()
    missing=set()
    agreement=0
    for row in rows:
        key=row["report_id"]
        if key in seen or key not in ids: raise ValueError("Unexpected or duplicate report: "+key)
        seen.add(key)
        url=urlsplit(row["url"])
        if url.scheme!="https" or not url.hostname: raise ValueError("Missing public source URL: "+key)
        a,b,c=(row[k] for k in ["r1","r2","final"])
        if not {a,b,c} <= CLASSES: raise ValueError("Unknown classification: "+key)
        agreement+=int(a==b)
        if (a!=b or c!=a or c=="ineligible") and not row["reason"].strip(): raise ValueError("Missing decision reason: "+key)
        if c!="ineligible" and not row["group"].strip(): raise ValueError("Missing independent study/cohort key: "+key)
        if c=="extractable":
            if not row["locator"].strip(): raise ValueError("Need a table/figure/page: "+key)
            v=json.loads(row["values"])
            if not isinstance(v,dict) or len(v)<2 or any(not str(k).strip() or type(n) not in (int,float) or not math.isfinite(n) for k,n in v.items()):
                raise ValueError("Need named finite published aggregate numbers: "+key)
            groups.add(row["group"])
        elif c=="eligible-no-values": missing.add(row["group"])
    if set(ids)!=seen: raise ValueError("Missing screened report keys.")
    n=len(groups)
    return {"reports":len(ids),"raw_rater_agreement":agreement/len(ids) if ids else None,
            "distinct_groups_with_values":n,"eligible_groups_without_extractable_values":len(missing-groups),
            "availability":"none-located" if n==0 else "single-group" if n==1 else "multiple-groups",
            "certainty":"requires independent source, cohort-overlap and risk-of-bias review"}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("ids",type=Path)
    p.add_argument("extraction",type=Path)
    a=p.parse_args()
    with a.extraction.open(encoding="utf-8-sig",newline="") as f:
        reader=csv.DictReader(f)
        if reader.fieldnames!=COLUMNS: raise ValueError("Expected "+",".join(COLUMNS))
        result=audit(json.loads(a.ids.read_text()),reader)
    print(json.dumps(result,indent=2))

if __name__=="__main__":main()
