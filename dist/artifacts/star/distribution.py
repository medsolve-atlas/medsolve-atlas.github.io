"""Exact check of the time distribution on stars. Python 3.9+, standard library.
Compare the proposed generating function with direct forward copying.
The forward implementation keeps the type at EACH vertex, canonicalizing
type names only. No backward lineages or table of partitions are used.
"""
from fractions import Fraction as F
from collections import defaultdict
import json
from pathlib import Path

def canonical(types):
    ids = {}
    return tuple(ids.setdefault(t,len(ids)) for t in types)

def forward_law(n,p,K):
    # Integer path weights. There are n * p.denominator equally weighted choices.
    den = n*p.denominator
    w, v = p.numerator, p.denominator-p.numerator
    states = {tuple(range(n+1)):1}
    law = [F(0)]
    cache = {}
    absorbed = 0
    for time in range(1,K+1):
        nxt = defaultdict(int)
        hits = 0
        for state, mass in states.items():
            if state not in cache:
                counts = defaultdict(int)
                for i in range(1,n+1):
                    for parent, victim, weight in [(0,i,w),(i,0,v)]:
                        if not weight:
                            continue
                        arr = list(state)
                        arr[victim] = arr[parent]
                        counts[canonical(arr)] += weight
                if sum(counts.values()) != den:
                    raise ArithmeticError("transition weights")
                cache[state] = tuple(counts.items())
            for target, weight in cache[state]:
                if not any(target):
                    hits += weight*mass
                else:
                    nxt[target] += weight*mass
        absorbed = den*absorbed+hits
        if absorbed+sum(nxt.values()) != den**time:
            raise ArithmeticError("mass balance")
        law.append(F(hits,den**time))
        states = nxt
    return law

def pgf(n,p,K):
    # Multiply z by the factors c L / (1 - (1-c)L) as truncated series.
    # L=z[p+(1-p) a z/(1-(1-a)z)]. Multiply numerator and denominator
    # by 1-(1-a)z before computing coefficients by linear recurrence.
    x=[F(0),F(1)]+[F(0)]*(K-1)
    for j in range(2,n+1):
        a,c = p*j/n,F(j-1,n)
        y=[F(0)]*(K+1)
        for k in range(1,K+1):
            y[k] = c*p*x[k-1]+(1-a+(1-c)*p)*y[k-1]
            if k>=2:
                y[k] += (a-p)*(c*x[k-2]+(1-c)*y[k-2])
        x=y
    return x

def mean(n,p):
    return n*sum(F(1,i) for i in range(1,n+1)) + n*(n-1)*(1-p)/p

def run():
    K=50
    cases=[]
    for n in range(1,8):
        for name,p in [('bd',F(1,n+1)),('db',F(n,n+1)),('mixed',F(2,7)),('outward',F(1))]:
            f=forward_law(n,p,K)
            g=pgf(n,p,K)
            if f!=g:
                raise ArithmeticError((n,p,next(k for k in range(K+1) if f[k]!=g[k])))
            cases.append(dict(N=n+1,rule=name,p=str(p),exact_matches=K+1,
                first_mass=str(f[n]),tail_beyond_50=str(1-sum(f)),formula_mean=str(mean(n,p))))
    return dict(method="exact forward copying vs PGF coefficients",first_time=0,last_time=K,
                rule_size_cases=len(cases),comparisons=sum(a["exact_matches"] for a in cases),cases=cases)

if __name__ == '__main__':
    results=run()
    Path(__file__).with_name('distribution.json').write_text(json.dumps(results,indent=2)+'\n', encoding='utf-8')
    print('PGF coefficients match:',results['comparisons'])
