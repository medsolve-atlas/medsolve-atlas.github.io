#!/usr/bin/env python3
"""Reference calculations for MS-H001–H009. Python standard library; no network.
Read aggregate JSON only. Figures and assumptions must be audited separately.
Run with --formats to see the prepared-input contract for one evaluation unit.
"""
import argparse
import itertools
import json
import math
from decimal import Decimal, localcontext, InvalidOperation
from fractions import Fraction
from pathlib import Path
from statistics import mean

FORMATS = {
    1: 'One sex/country: {"cells":[[cases,person_years],...]} order: young late, older late, young early, older early',
    2: 'Trials: [{"id":"trial","lean":[intervention,control],"grip":[intervention,control]}]; change estimates in original units; use null for unavailable endpoints',
    3: 'Independent trials: [{"id":"trial","treated":[negative_CR,randomized],"control":[negative_CR,randomized],"os_hr":number}]; one comparison per trial',
    4: '{"monitor":two_year_risk,"usual":two_year_risk} as fractions',
    5: 'One start period: [{"id":"trial","n":baseline_total,"female":confirmed_female,"unknown":unresolved_count,"stratified":true_or_false_or_null}]',
    6: 'Cessation cohorts: [{"id":"cohort","pfs24":estimate_or_null,"at_risk":integer_or_null}]; probabilities as fractions',
    7: '{"black":{"weight":[local,regional,distant],"survival":[local,regional,distant]},"white":{...}} for a single age group; percentages (0–100); each leaf is a number or [lower,upper].',
}

FORMATS[8]='{"channels":{"A[C>A]A":["SBS5 probability","SBS40a probability"],...}}: all 96 distinct GRCh37 contexts; decimals as strings'
FORMATS[9]='{"tiers":[[persons,observed_events],...]}: low, intermediate, high in one cohort'

def need(value, msg):
    if not value: raise ValueError(msg)

def number(value):
    need(type(value) in (float,int) and math.isfinite(value), 'expected finite number')
    return value

def fraction(value):
    out=number(value)
    need(0<=out<=1,'probability must be in [0,1]')
    return out

def count(value):
    need(type(value) is int and value>=0,'need nonnegative integer count')
    return value

def unique(rows):
    need(isinstance(rows,list) and 0<len(rows)<=10000,'expected 1..10000 rows')
    ids=[r['id'] for r in rows]
    need(all(isinstance(t,str) and 0<len(t)<=200 for t in ids) and len(set(ids))==len(ids),'duplicate or invalid study ID')

def contrast(i,d):
    if i==1:
        cells=d['cells']
        need(len(cells)==4 and all(len(cell)==2 for cell in cells),'need four count / person-year cells')
        counts=[count(c) for c,n in cells]
        denominators=[number(n) for c,n in cells]
        need(min(counts)>0 and min(denominators)>0,'zero cell cannot be log transformed')
        rates=[c/n for c,n in zip(counts,denominators)]
        q=(rates[0]/rates[1])/(rates[2]/rates[3])
        h=1.959963984540054*math.sqrt(sum(1/c for c in counts))
        return {'Q':q,'descriptive_CI95':[q*math.exp(-h),q*math.exp(h)]}
    if i==4:
        m,u=fraction(d['monitor']),fraction(d['usual'])
        return {str(c):[m-u-(1-u)*c,m-u+(1-m)*c] for c in (0,.05,.10,.20,1)}
    if i==7: return stage(d)
    if i==8:
        rows=d['channels']
        need(isinstance(rows,dict) and len(rows)==96,'expected 96 labelled channels')
        with localcontext() as ctx:
            ctx.prec=70
            p,s=[],[]
            valid={a+'['+b+'>'+c+']'+e for a in 'ACGT' for b in 'CT' for c in 'ACGT' if b!=c for e in 'ACGT'}
            need(set(rows)==valid,'unexpected channel names')
            for pair in rows.values():
                need(len(pair)==2 and all(isinstance(t,str) and len(t)<=40 for t in pair),'supply probabilities as decimal strings')
                a,b=map(Decimal,pair)
                need(a.is_finite() and b.is_finite() and 0<=a<=1 and 0<=b<=1,'invalid probability')
                p.append(a)
                s.append(b)
            pp,ss=sum(p),sum(s)
            need(abs(pp-1)<Decimal('0.001') and abs(ss-1)<Decimal('0.001'),'profile sums differ from one')
            p=[x/pp for x in p]
            s=[x/ss for x in s]
            b=min(Decimal(1),sum((x*(Decimal('.9')*x+Decimal('.1')*y)).sqrt() for x,y in zip(p,s)))
            result={'affinity':str(b),'bounds':{}}
            for n in (100,1000,10000):
                bn=b**n
                lower=bn**2/(2*(1+(1-bn**2).sqrt()))
                result['bounds'][str(n)]=[str(lower),str(bn/2)]
            return result
    if i==9:
        rows=d['tiers']
        need(isinstance(rows,list) and len(rows)==3,'supply three ordered tiers')
        total_events=total_nonevents=concordant=tied=0
        for n,e in rows:
            n,e=count(n),count(e)
            need(e<=n,'events above group size')
            concordant+=e*total_nonevents
            tied+=e*(n-e)
            total_events+=e
            total_nonevents+=n-e
        pairs=total_events*total_nonevents
        need(pairs>0,'need observed event and nonevent')
        return {'auc':str(Fraction(2*concordant+tied,2*pairs)),'refined_bounds':[str(Fraction(x,pairs)) for x in (concordant,concordant+tied)],
                'event_nonevent_pairs':pairs,'within_tier_pairs':tied}

    unique(d)
    if i==2:
        out={}
        for row in d:
            diffs=[]
            for k in ('lean','grip'):
                pair=row[k]
                if pair is None: diffs.append(None); continue
                need(len(pair)==2,'need two arm changes')
                diffs.append(number(pair[0])-number(pair[1]))
            if None in diffs: direction='missing'
            elif min(diffs)>0: direction='both_positive'
            elif max(diffs)<0: direction='both_negative'
            elif 0 in diffs: direction='zero_in_at_least_one'
            else: direction='opposite'
            out[row['id']]={'lean_difference':diffs[0],'grip_difference':diffs[1],'point_estimate_directions':direction}
        return out
    if i==3:
        x,y=[],[]
        for row in d:
            cells=[]
            for k in ('treated','control'):
                success,n=map(count,row[k])
                need(0<=success<=n and n>0,'invalid randomized denominator')
                cells.append(math.log((success+0.5)/(n-success+0.5)))
            x.append(cells[0]-cells[1])
            hr=number(row['os_hr'])
            need(hr>0,'positive HR required')
            y.append(-math.log(hr))
        if len(x)<8:return {'comparisons':len(x),'adequate':False}
        x0,y0=mean(x),mean(y)
        xx=sum((v-x0)**2 for v in x)
        yy=sum((v-y0)**2 for v in y)
        xy=sum((a-x0)*(b-y0) for a,b in zip(x,y))
        need(min(xx,yy)>0,'constant trial effects')
        misses,intercepts=[],[]
        for index in range(len(x)):
            a=x[:index]+x[index+1:]
            b=y[:index]+y[index+1:]
            a0,b0=mean(a),mean(b)
            spread=sum((v-a0)**2 for v in a)
            need(spread>0,'constant training covariate')
            slope=sum((v-a0)*(w-b0) for v,w in zip(a,b))/spread
            misses.append((y[index]-b0-slope*(x[index]-a0))**2)
            intercepts.append((y[index]-b0)**2)
        return {'comparisons':len(x),'adequate':True,'r':xy/math.sqrt(xx*yy),'mse':mean(misses),'baseline_mse':mean(intercepts)}
    if i==5:
        n=f=u=reports=unreported=0
        for row in d:
            nn,ff,uu=(count(row[k]) for k in ('n','female','unknown'))
            tag=row['stratified']
            need(nn>0 and ff+uu<=nn and (tag is None or type(tag) is bool),'invalid study counts')
            n+=nn; f+=ff; u+=uu
            reports+=tag is True; unreported+=tag is None
        return {'n':n,'bounds':[f/n,(f+u)/n],'reporting_yes':reports,'reporting_unclear':unreported,'trials':len(d)}
    if i==6:
        observed=[]
        for row in d:
            if row['at_risk'] is not None: count(row['at_risk'])
            if row['pfs24'] is not None:
                need(row['at_risk'] is None or row['at_risk']>0,'no observation at 24 months')
                observed.append(fraction(row['pfs24']))
        return {'observed':len(observed),'missing':len(d)-len(observed),'range':([min(observed),max(observed)] if len(observed)>=2 else None)}
    raise ValueError('unknown task')

def stage(d):
    choices=[]
    for group in ('black','white'):
        for key in ('weight','survival'):
            vv=d[group][key]
            need(len(vv)==3,'expected three known stages')
            for v in vv:
                endpoints=v if type(v) is list else [v]
                need(len(endpoints) in (1,2) and all(0<=number(a)<=100 for a in endpoints) and endpoints[0]<=endpoints[-1],'invalid percentage or interval')
                choices.append(tuple(set(endpoints)))
    vals=[[],[],[],[]]
    for coords in itertools.product(*choices):
        wb,sb,ww,sw=(coords[j:j+3] for j in (0,3,6,9))
        need(min(sum(wb),sum(ww))>0,'zero total stage weight')
        wb=[a/sum(wb) for a in wb]; ww=[a/sum(ww) for a in ww]
        mix=sum((b-w)*(s+t)/2 for b,w,s,t in zip(wb,ww,sb,sw))
        within=sum((b+w)*(s-t)/2 for b,w,s,t in zip(wb,ww,sb,sw))
        delta=sum(b*s-w*t for b,w,s,t in zip(wb,ww,sb,sw))
        for col,v in zip(vals,(mix,within,delta,abs(mix+within-delta))): col.append(v)
    return {name:[min(col),max(col)] for name,col in zip(('stage_mix_pp','within_stage_pp','synthetic_gap_pp','abs_identity_error_pp'),vals)}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('id',nargs='?')
    p.add_argument('file',type=Path,nargs='?')
    p.add_argument('--formats',action='store_true')
    a=p.parse_args()
    if a.formats:
        for i,s in FORMATS.items():print(f'MS-H{i:03}  {s}')
        return
    try:
        need(a.id in {f'MS-H{i:03}' for i in FORMATS} and a.file,'known ID and input JSON required')
        need(a.file.is_file() and a.file.stat().st_size<8*1024*1024,'input exceeds limit')
        print(json.dumps(contrast(int(a.id[4:]),json.loads(a.file.read_text())),allow_nan=False))
    except (ValueError,TypeError,KeyError,IndexError,OverflowError,OSError,InvalidOperation) as exc:
        p.exit(2,'Invalid input: '+str(exc)+'\n')
if __name__=='__main__': main()
