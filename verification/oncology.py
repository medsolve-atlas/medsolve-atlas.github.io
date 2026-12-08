#!/usr/bin/env python3
"""Offline reference checks for prepared MedSolve oncology input. Python 3.10+.

Usage: python oncology.py MS-O001 candidate.json. Use --formats for input keys.
Numbers in proof certificates are integers or quoted rational strings. This
tool reads JSON data only. It never runs programs supplied by participants.
Metric outputs do not attest to splits, biological replication or significance.
"""
import argparse
import json
import math
from collections import Counter, defaultdict
from fractions import Fraction as Q
from itertools import combinations, product
from pathlib import Path
from statistics import mean, median

FORMATS = {
    1: '{"w":["1","2"],"q":"9/10"}: check uniform first-moment bound only',
    2: '{"schedules":["000..."],"loss":"n/d"}: all minimizing schedules and exact minimax loss',
    3: '{"left":["a","p","b"],"right":["a","p","b"]}: exact observational equivalence of two triples',
    4: '[{"group":"mouse","y":4,"pred":4.1,"base":4.3}]: one row/mouse; positive volumes',
    5: '[{"group":"gene","y":1,"pred":0.7,"base":0.4}]: y=0/1, higher score=stronger dependency',
    6: '[{"group":"compound","y":0.3,"pred":0.4,"base":0.5}]: per-compound rank correlations',
    7: '[{"group":"gene","r":-0.2,"extreme":70}]: 20 preselected genes; extreme=0..10000 one-sided within-lineage permutation counts',
    8: '[{"y":1,"pred":0.7,"base":0.5}]: P/LP=1, P/LP probabilities in [0,1]',
    9: '[{"y":1,"score":-2.31}]: pathogenic=1; lower function score predicts pathogenicity',
    10: '{"a":1,"b":2,"u":3,"v":4,"L":1,"U":4,"bounds":["n/d","n/d"]}: check claimed sensitivity extremes by independent enumeration; null if undefined',
    11: '[{"y":0.4,"pred":0.5,"base":0.8}]: imaging uptake, map uptake, map abundance',
    12: '[{"group":"disorder","rank":1,"baseline_rank":2}]: positive integer ranks',
    13: '{"trees":[[0,1,1,2,3],...]}: complete unique parent lists for A–E, root=0, A=1,...,E=5',
    14: '[{"group":"state","y":30.2,"pred":31.0,"base":31.6}]: published state-year rates per 100000',
    15: '[{"y":"TUM","pred":"TUM","base":"STR"}]: labels ADI BACK DEB LYM MUC MUS NORM STR TUM',
    16: '{"left":["h","lambda","mu"],"right":["h","lambda","mu"]}: check exact curve equivalence of two triples',
}

FORMATS[17] = '[{"group":"drug","y":1,"pred":0.7,"base":6}]: measured binding labels and profile/target-frequency priorities'

def require(condition, msg):
    if not condition:
        raise ValueError(msg)

def rational(x):
    require(type(x) is int or isinstance(x, str) and len(x) <= 100, "use integer or short quoted rational")
    return Q(x)

def rank(values):
    values = list(values)
    order = sorted(range(len(values)), key=values.__getitem__)
    ranks = [0.0] * len(values)
    start = 0
    while start < len(order):
        end = start + 1
        while end < len(order) and values[order[end]] == values[order[start]]:
            end += 1
        for index in order[start:end]:
            ranks[index] = (start + end + 1) / 2
        start = end
    return ranks

def rho(a, b, constant=0.0):
    a, b = rank(a), rank(b)
    x, y = mean(a), mean(b)
    den = math.sqrt(sum((t-x)**2 for t in a) * sum((t-y)**2 for t in b))
    return sum((s-x)*(t-y) for s,t in zip(a,b)) / den if den else constant

def column(rows, key):
    values = [r[key] for r in rows]
    require(all(type(v) in (int,float) and math.isfinite(v) for v in values), "need finite numeric "+key)
    return values

def groups(rows):
    groups_ = defaultdict(list)
    for r in rows:
        groups_[r['group']].append(r)
    return groups_.values()

def probabilities(rows):
    return all(0 <= x <= 1 for k in ('pred','base') for x in column(rows,k))

def ap(y, scores):
    """Tie-aware, non-interpolated area sum at distinct score thresholds."""
    require(set(y) <= {0,1} and sum(y)>0, 'need binary labels and positives')
    bins = defaultdict(list)
    for label, score in zip(y,scores):
        bins[score].append(label)
    n = hits = 0
    area = 0
    for score in sorted(bins,reverse=True):
        new = sum(bins[score])
        hits += new
        n += len(bins[score])
        area += new*hits/n
    return area/sum(y)

def contraction(data):
    w = list(map(rational,data['w']))
    q = rational(data['q'])
    require(len(w)==2 and min(w)>0 and 0<=q<1,"invalid weights or q")
    matrices = [((Q(1,2),Q(1,5)),(Q(3,5),Q(1,2))),((Q(1,4),Q(1,4)),(1,Q(2,5)))]
    ratios=[(r[0]*w[0]+r[1]*w[1])/w[i] for m in matrices for i,r in enumerate(m)]
    return {"certificate_valid":max(ratios)<=q,"max_ratio":str(max(ratios)),"scope":"first-moment upper bound only"}

def minimax(data):
    require(isinstance(data['schedules'],list) and len(data['schedules'])<=924,"invalid list")
    optimum, winners = None,set()
    # Every entry of a schedule product is nondecreasing in a: nonnegative
    # matrices and entrywise monotonicity make a=3/25 a worst-case endpoint.
    for indices in combinations(range(12),6):
        chosen=set(indices)
        x,y = Q(1),Q(0)
        for t in range(12):
            if t in chosen:
                x,y = Q(65,100)*x+Q(2,100)*y,Q(12,100)*x+Q(105,100)*y
            else:
                x,y = Q(110,100)*x+Q(3,100)*y,Q(1,100)*x+Q(95,100)*y
        loss=x+2*y
        schedule=''.join('1' if t in chosen else '0' for t in range(12))
        if optimum is None or loss<optimum:
            optimum,winners=loss,{schedule}
        elif loss==optimum:
            winners.add(schedule)
    given=data['schedules']
    return {"matches":rational(data['loss'])==optimum and len(given)==len(winners) and set(given)==winners,"schedules_examined":924}

def triples(i, data):
    def key(args):
        require(isinstance(args,list) and len(args)==3, 'expected triple')
        a,b,c=map(rational,args)
        if i==3:
            require(a>0 and 0<=b<=1 and c>0, 'need a>0, 0<=p<=1, b>0')
            return (0,) if not b else (a*b,c)
        require(0<=a<=1 and min(b,c)>0,'need h in [0,1], positive rates')
        # If two ideal first moments agree, finite sums of distinct exponential
        # polynomials have unique coefficients. This handles coincident rates.
        poly=defaultdict(lambda:[Q(0),Q(0)])
        poly[b][0]+=a
        poly[c][0]+=1-a
        poly[c][1]+=(1-a)*c
        return {r:coef for r,coef in poly.items() if any(coef)}
    return {"equivalent":key(data['left'])==key(data['right']),"scope":"fixed parameter pair; general theorem needs proof review"}

def sensitivity(data):
    a,b,u,v,L,U = [data[k] for k in ('a','b','u','v','L','U')]
    require(all(type(n) is int and n>=0 for n in (a,b,u,v,L,U)) and L<=U<=u+v,'invalid counts')
    require((u+1)*(v+1)<=250000,'reference enumerator supports up to 250000 assignments')
    values = [Q(a+x,a+b+x+y) for x in range(u+1) for y in range(v+1)
              if L<=x+y<=U and a+b+x+y>0]
    submitted=data['bounds']
    match = submitted is None if not values else list(map(rational,submitted))==[min(values),max(values)]
    return {'matches':match,'scope':'fixed finite case'}

def trees(data):
    f=((100,100),(75,70),(45,25),(26,38),(18,10),(9,16))
    eligible=set()
    for p in product(range(6),repeat=5):
        parent=(0,)+p
        # Strict prevalence decrease along each chosen edge ensures acyclicity
        # for this fixed dataset (all five profiles and the root are distinct).
        if any(not all(f[parent[i]][s]>=f[i][s] for s in (0,1)) or parent[i]==i for i in range(1,6)):
            continue
        if all(sum(f[j][s] for j in range(1,6) if parent[j]==i)<=f[i][s] for i in range(6) for s in (0,1)):
            eligible.add(p)
    given=data['trees']
    require(isinstance(given,list) and len(given)<=7776,'invalid trees')
    require(all(isinstance(p,list) and len(p)==5 and all(type(v) is int for v in p) for p in given),'invalid parent array')
    return {'matches':len(given)==len(eligible) and {tuple(p) for p in given}==eligible,'scope':'finite enumeration'}

def score(i, rows):
    require(isinstance(rows,list) and 0<len(rows)<=1000000 and all(isinstance(r,dict) for r in rows),'need nonempty rows array')
    if i==7:
        require(len(rows)==len({r['group'] for r in rows})==20,'require 20 unique genes')
        ordered=[]
        for row in rows:
            n=row['extreme']
            require(type(n) is int and 0<=n<=10000 and -1<=column([row],'r')[0]<=1,'invalid permutation evidence')
            ordered.append(((1+n)/10001,row))
        ordered.sort(key=lambda pair:pair[0])
        qmin=1.0
        support=0
        for k in range(len(ordered),0,-1):
            p,row=ordered[k-1]
            qmin=min(qmin,20*p/k)
            support+=qmin<0.05 and row['r']<0
        return {'negative_bh_005':support,'scope':'prespecified one-sided permutation counts only'}
    if i==9:
        labels=column(rows,'y')
        require(set(labels)=={0,1},'need both binary classes')
        sizes=Counter(labels)
        ranks=rank([-n for n in column(rows,'score')])
        n=sizes[1]
        u=sum(r for r,y in zip(ranks,labels) if y==1)-n*(n+1)/2
        return {'auroc':u/(n*sizes[0]),'class_counts':dict(sizes)}
    if i==12:
        require(len({r['group'] for r in rows})==len(rows),'one row per disease')
        for k in ('rank','baseline_rank'):
            require(all(type(r[k]) is int and r[k]>=1 for r in rows),'need positive integer rank')
        return {k+'_mrr':mean(1/r[k] for r in rows) for k in ('rank','baseline_rank')}
    if i==15:
        labels='ADI BACK DEB LYM MUC MUS NORM STR TUM'.split()
        require(all(r[k] in labels for r in rows for k in ('y','pred','base')),'invalid tissue code')
        require(set(r['y'] for r in rows)==set(labels),'need all nine classes')
        result={}
        for k in ('pred','base'):
            m=Counter((r['y'],r[k]) for r in rows)
            result[k]=mean(2*m[c,c]/(sum(m[c,j]+m[j,c] for j in labels)) for c in labels)
        return result
    if i==8:
        require(probabilities(rows) and set(column(rows,'y'))=={0,1},'need probabilities and both binary classes')
    if i==4:
        require(len({r['group'] for r in rows})==len(rows),'one row per mouse')
    result={}
    for key in ('pred','base'):
        y,p=column(rows,'y'),column(rows,key)
        if i==4:
            require(min(y+p)>0,'volumes must be positive')
            value=median(abs(math.log(v)-math.log(w)) for v,w in zip(y,p))
        elif i in (5,6,17):
            scores=[]
            for g in groups(rows):
                yy,pp=column(g,'y'),column(g,key)
                if i==17: require(set(yy)=={0,1}, 'need both binding classes per drug')
                scores.append(ap(yy,pp) if i in (5,17) else rho(yy,pp))
            value=(mean if i in (5,17) else median)(scores)
        elif i==8:
            value=mean((v-w)**2 for v,w in zip(y,p))
        elif i==11:
            require(len(set(y))>1 and len(set(p))>1,'undefined rank correlation')
            value=rho(y,p)
        elif i==14:
            value=mean(abs(v-w) for v,w in zip(y,p))
        else:
            raise ValueError('unknown task')
        result[key]=value
    return result

def check(i, data):
    if i==1:return contraction(data)
    if i==2:return minimax(data)
    if i in (3,16):return triples(i,data)
    if i==10:return sensitivity(data)
    if i==13:return trees(data)
    return score(i,data)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('problem',nargs='?')
    parser.add_argument('input',type=Path,nargs='?')
    parser.add_argument('--formats',action='store_true')
    args=parser.parse_args()
    if args.formats:
        for i,desc in FORMATS.items(): print(f'MS-O{i:03}  {desc}')
        return
    try:
        require(args.problem in {f'MS-O{i:03}' for i in FORMATS} and args.input,'supply known problem ID and a JSON file')
        require(args.input.is_file() and args.input.stat().st_size<=64*1024*1024,'input limit is 64 MiB')
        result=check(int(args.problem[4:]),json.loads(args.input.read_text(encoding='utf-8')))
        print(json.dumps(result, allow_nan=False))
        if result.get('matches') is False or result.get('certificate_valid') is False:
            raise SystemExit(1)
    except (OSError, ValueError, KeyError, TypeError, OverflowError, ZeroDivisionError) as exc:
        parser.exit(2, 'Invalid input: '+str(exc)+'\n')

if __name__=='__main__':
    main()
