#!/usr/bin/env python3
"""Unreviewed aggregate-data demonstration for MS-H007 (no patient records).

Input: NCI SEER Cancer Statistics Review 1975–2016, Table 4.13, columns for
Black and White females, ages <50 and 50+, period 2009–2015. Source PDF:
https://seer.cancer.gov/archive/csr/1975_2016/results_single/sect_04_table.13.pdf
Rows in each triple are localized, regional, distant. Unknown stage is omitted
before renormalizing. Unknown percentages: Black <50=2, White <50=1, Black
50+=2, White 50+=2. Percentages are independently rounded in the original.
The synthetic survival gap is descriptive; it is not a clinical treatment
effect or an estimate of the contribution of any causal mechanism.
Run: python3 evidence/seer_stage_mix.py, from any location in this checkout.
"""
import json
import sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'dist'/'verification'))
from hematology_priorities import stage

VALUES = {
    "age_under_50":{
        "black":{"weight":[47,43,8],"survival":[94.0,77.9,25.9]},
        "white":{"weight":[55,39,5],"survival":[97.4,88.3,40.6]}},
    "age_50_and_over":{
        "black":{"weight":[57,33,9],"survival":[96.0,76.7,17.4]},
        "white":{"weight":[66,27,6],"survival":[99.7,86.0,25.8]}}}

def rounding_envelope(groups):
    """Allow +/- half a displayed unit. Bounds are not sampling intervals."""
    return {group:{key:[[max(0,x-(0.5 if key=='weight' else .05)),
                        min(100,x+(0.5 if key=='weight' else .05))] for x in values]
                   for key,values in fields.items()} for group,fields in groups.items()}

if __name__=='__main__':
    data={}
    for group,inputs in VALUES.items():
        data[group]={'rounded_point':stage(inputs),'rounding_only_envelope':stage(rounding_envelope(inputs))}
    print(json.dumps(data,indent=2,allow_nan=False))
