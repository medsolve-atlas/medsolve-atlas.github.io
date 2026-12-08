#!/usr/bin/env python3
"""Score MedSolve MS-S011 on six local, published aggregate cells. Python 3.10+; no network or third-party packages."""
import argparse
import hashlib
import json
import sys
from fractions import Fraction
from pathlib import Path

COHORTS=('SONAR','CSA','SEROPOSITIVE')
STRATA=('positive','negative')
DATA_HASH='0b7677e3dd607edb48178e41f0340094febd70a1ef6d15084b7c756ba43fbdbc'

def eval_fold(training, testing, weight):
    """Construct predictions using the two training cohorts alone; held-out cells enter scoring only."""
    totals={k:[sum(c[k][i] for c in training) for i in range(2)] for k in STRATA}
    x,n=(sum(cell[i] for cell in totals.values()) for i in range(2))
    pooled=Fraction(x+1,n+2)
    def loss(p,x,n):
        return x*(1-p)**2+(n-x)*p**2
    candidate=base=Fraction(0)
    for k in STRATA:
        train_x,train_n=totals[k]
        prob=weight*Fraction(train_x+1,train_n+2)+(1-weight)*pooled
        events,size=testing[k]
        candidate+=loss(prob,events,size)
        base+=loss(pooled,events,size)
    denom=sum(cell[1] for cell in testing.values())
    return base/denom,candidate/denom

def check(cells,weight):
    encoded=json.dumps(cells,separators=(',',':'),sort_keys=True).encode('utf-8')
    if hashlib.sha256(encoded).hexdigest()!=DATA_HASH:
        raise ValueError('aggregate input does not match the registered source transcription')
    if not 0<=weight<=1:
        raise ValueError('stratum weight must be between 0 and 1')
    differences=[]; scores=[]
    for name in COHORTS:
        training=[cells[c] for c in COHORTS if c!=name]
        brier_base,brier_new=eval_fold(training,cells[name],weight)
        differences.append(brier_base-brier_new)
        scores.append({'held_out':name,'brier_baseline':float(brier_base),'brier_candidate':float(brier_new),'improvement':float(brier_base-brier_new)})
    avg=sum(differences)/3
    improved=sum(d>0 for d in differences)
    return dict(problem_id='MS-S011',source_sha256=DATA_HASH,model_stratum_weight=str(weight),
                outcome='one-year clinical inflammatory arthritis in published imaging-positive cohorts',
                folds=scores,equal_cohort_improvement=float(avg),improving_cohorts=improved,
                met_numerical_thresholds=avg>=Fraction(5,1000) and improved>=2,
                independent_review=False,release_status_change=False)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('counts',type=Path,help='local JSON of six aggregate [events,total] entries')
    p.add_argument('--stratum-weight',type=Fraction,default=Fraction(1),help='fixed mix weight from 0 (baseline) to 1 (stratified), selected before looking at outcomes')
    a=p.parse_args()
    with a.counts.open('rb') as fh:
        data=fh.read(8193)
    if len(data)>8192:
        raise ValueError('file too large')
    print(json.dumps(check(json.loads(data),a.stratum_weight),indent=2))

if __name__=='__main__':
    try:
        main()
    except (ValueError,KeyError,TypeError,OSError,ZeroDivisionError) as e:
        sys.exit('rejected: '+str(e))
