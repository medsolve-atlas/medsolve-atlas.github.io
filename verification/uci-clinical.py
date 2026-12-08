#!/usr/bin/env python3
"""Score a frozen prediction CSV against a pinned public UCI table, entirely locally.

Keep uci-clinical-sources.json from this same verification directory beside this file.
It lists each canonical CSV URL, SHA-256, allowed predictors and reference software versions.
Dependencies: Python 3, NumPy and scikit-learn (versions in the source manifest).
split writes local row numbers (header excluded, zero-based). score reads
row,prediction CSV. Keep individual rows and predictions on the local machine.
"""
import argparse
import csv
import hashlib
import json
import math
from collections import Counter
from pathlib import Path

REGISTRY = Path(__file__).with_name('uci-clinical-sources.json')
MISSING = {'', '?', 'nan', 'na', 'null'}


def clean(value):
    value = value.strip()
    if value.lower() in MISSING:
        return ''
    try:
        n = float(value)
    except ValueError:
        return value
    if not math.isfinite(n):
        raise ValueError('Invalid number in source data')
    return str(int(n)) if n.is_integer() else repr(n)


def hashed(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, separators=(',', ':')).encode()).hexdigest()


def dataset(path, spec):
    if hashlib.sha256(path.read_bytes()).hexdigest() != spec['sha256']:
        raise ValueError('Data file does not match the pinned public source')
    with path.open(encoding='utf-8-sig', newline='') as handle:
        reader = csv.reader(handle)
        header = next(reader)
        cols = spec['features']
        required = cols + [spec['target']] + spec.get('label_aux', [])
        if spec.get('subject'): required.append(spec['subject'])
        if any(header.count(k) != 1 for k in required):
            raise ValueError('Missing or ambiguous protocol column')
        position = {k: header.index(k) for k in required}
        items = []
        for idx, row in enumerate(reader):
            if len(row) != len(header):
                raise ValueError('Invalid row width')
            get = lambda k: clean(row[position[k]])
            y = get(spec['target'])
            if not y:
                continue
            rule = spec.get('label_rule')
            if rule == 'presence': y = str(int(float(y) > 0))
            if rule == 'horizon':
                time = float(get(spec['label_aux'][0]))
                if y not in ('0','1') or time < 0: raise ValueError('Invalid follow-up encoding')
                if y == '0' and time < spec['horizon']: continue
                y = str(int(y == '1' and time <= spec['horizon']))
            x = tuple(get(k) for k in cols)
            group = get(spec['subject']) if spec.get('subject') else None
            if group and spec.get('subject_suffix'):
                if '_' not in group: raise ValueError('Unrecognized recording code')
                group = group.rsplit('_',1)[0]
            items.append((idx,x,y,group))
    return items


def partition(data, spec):
    if spec.get('chronological'):
        train_end = len(data) * 3 // 4
        test_start = len(data) * 4 // 5
        seen = {r[1] for r in data[:train_end]}
        return data[:train_end], [r for r in data[test_start:] if r[1] not in seen]
    # Union identical feature profiles and repeated observations of any known subject.
    parent = {}
    def find(key):
        parent.setdefault(key,key)
        while parent[key] != key:
            parent[key] = parent[parent[key]]
            key = parent[key]
        return key
    def join(a,b):
        p,q=sorted([find(a), find(b)])
        parent[q]=p
    for _,x,_,subject in data:
        if subject: join('v'+hashed(x), 's'+hashed(subject))
    row_groups=[find('v'+hashed(row[1])) for row in data]
    groups=sorted(set(row_groups),key=lambda val:hashed([spec['uci_id'],val]))
    held=set(groups[:math.ceil(len(groups)/5)])
    return ([r for r,g in zip(data,row_groups) if g not in held],
            [r for r,g in zip(data,row_groups) if g in held])


def evaluate(truth, predictions, regression):
    if len(truth)!=len(predictions) or not truth: raise ValueError('Invalid prediction count')
    if regression:
        pred=[float(v) for v in predictions]
        if not all(map(math.isfinite,pred)): raise ValueError('Invalid prediction')
        return sum(abs(float(y)-p) for y,p in zip(truth,pred))/len(truth)
    classes=Counter(truth)
    if set(predictions)-set(classes): raise ValueError('Unknown prediction label')
    hits=Counter(y for y,p in zip(truth,predictions) if y==p)
    return sum(hits[c]/n for c,n in classes.items())/len(classes)


def baseline(train, test, spec):
    import numpy as np
    import sklearn
    from sklearn.tree import DecisionTreeClassifier, DecisionTreeRegressor
    # Values declared numeric are median-imputed on development data. Discrete
    # values receive one column per training category, with all-zero for unseen.
    ntrain=len(train)
    combined=train+test
    columns=[]
    for i,feature in enumerate(spec['features']):
        values=[r[1][i] for r in combined]
        if feature in spec['numeric']:
            observed=[float(v) for v in values[:ntrain] if v]
            fill=float(np.median(observed)) if observed else 0.
            columns.append([float(v) if v else fill for v in values])
        else:
            categories=sorted(set(values[:ntrain]))
            columns.extend([[float(v==c) for v in values] for c in categories])
    X=np.asarray(columns,dtype=np.float32).T
    ys=[r[2] for r in train]
    if spec['mode']=='regression':
        model=DecisionTreeRegressor(max_depth=3,min_samples_leaf=5,random_state=0)
        ys=[float(v) for v in ys]
    else:
        model=DecisionTreeClassifier(max_depth=3,min_samples_leaf=5,random_state=0,class_weight='balanced')
    model.fit(X[:ntrain],ys)
    pred=model.predict(X[ntrain:]).tolist()
    score=evaluate([r[2] for r in test],pred,spec['mode']=='regression')
    return score, sklearn.__version__


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command',choices=['split','baseline','score'])
    parser.add_argument('id',help='MedSolve ID, e.g. MS-B1000')
    parser.add_argument('data', type=Path,help='Pinned UCI data.csv downloaded locally')
    parser.add_argument('predictions',type=Path,nargs='?')
    a=parser.parse_args()
    spec=next(r for r in json.loads(REGISTRY.read_text())['records'] if r['id']==a.id)
    data=dataset(a.data,spec); train,test=partition(data,spec)
    if a.command=='split':
        print(json.dumps({'train':[r[0] for r in train],'test':[r[0] for r in test]})); return
    reg=spec['mode']=='regression'
    classes=sorted(set(r[2] for r in data)) if not reg else []
    if not reg and (any({r[2] for r in subset}!=set(classes) for subset in (train,test))):
        raise ValueError('A class is unrepresented in development or test')
    b,v=baseline(train,test,spec)
    output={'id':a.id,'train':len(train),'test':len(test),'baseline':b,'metric':'MAE' if reg else 'balanced_accuracy','sklearn':v,'classes':classes}
    if a.command=='score':
        if not a.predictions: parser.error('Provide a local row,prediction CSV')
        with a.predictions.open(newline='',encoding='utf-8-sig') as f:
            reader=csv.DictReader(f)
            if reader.fieldnames!=['row','prediction']:raise ValueError('Expected header row,prediction')
            pred={}
            for row in reader:
                idx=int(row['row'])
                if idx in pred: raise ValueError('Repeated prediction row')
                pred[idx]=clean(row['prediction'])
        if set(pred)!={r[0] for r in test}:raise ValueError('Predictions must cover exactly the registered holdout')
        s=evaluate([r[2] for r in test],[pred[r[0]] for r in test],reg)
        output.update(score=s,numeric_target_met=(s<=0.95*b if reg else s>=b+0.05*(1-b)))
    print(json.dumps(output,sort_keys=True))


if __name__=='__main__':
    main()
