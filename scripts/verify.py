#!/usr/bin/env python3
"""Offline verifier. All proposed content is parsed as bounded data; nothing is imported from a submission."""
import argparse
import hashlib
import json
import math
import os
import re
import subprocess
import sys
import tempfile
from collections import defaultdict
from datetime import date
from fractions import Fraction
from pathlib import Path
from urllib.parse import urlsplit

from schema_build import CHECKS, DATE, HANDLE, GROUP, PROBLEM, RATIONAL, REVIEW, SUB, obj, string

ROOT = Path(__file__).resolve().parents[1]
MAX_FILE = 2_000_000
MAX_REGISTRY = 64_000_000
class Invalid(ValueError):
    """Rejected or unsupported input."""

def require(ok, message):
    if not ok:
        raise Invalid(message)

def object_pairs(pairs):
    result = {}
    for key, val in pairs:
        require(key not in result, 'duplicate JSON key')
        result[key] = val
    return result

def read(path, byte_limit=MAX_FILE):
    require(path.is_file() and not path.is_symlink(), f'expected regular file: {path.name}')
    with path.open('rb') as f:
        data = f.read(byte_limit+1)
    require(len(data) <= byte_limit, 'file exceeds its configured byte limit')
    def reject(value):
        raise Invalid('non-finite JSON number')
    return json.loads(data, object_pairs_hook=object_pairs, parse_constant=reject)

def digest(value):
    b = json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=False, allow_nan=False).encode('utf-8')
    return hashlib.sha256(b).hexdigest()

def validate(v, rule, loc='record'):
    """Validator for exactly the keyword subset in our versioned schema."""
    if 'const' in rule:
        require(type(v) is type(rule['const']) and v==rule['const'], f'{loc}: wrong constant')
    if 'enum' in rule:
        require(any(type(v) is type(e) and v==e for e in rule['enum']), f'{loc}: invalid value')
    for alt in ['oneOf','anyOf']:
        if alt in rule:
            passed = 0
            for option in rule[alt]:
                try:
                    validate(v, option, loc)
                    passed += 1
                except Invalid:
                    pass
            require(passed == 1 if alt=='oneOf' else passed > 0,f'{loc}: unsupported evidence or value')
    t = rule.get('type')
    if t:
        require(type(v) is {'string':str,'array':list,'object':dict,'null':type(None),'boolean':bool,'integer':int}[t],f'{loc}: expected {t}')
    if t=='integer':
        require(rule['minimum']<=v<=rule['maximum'],f'{loc}: count outside bounds')
    if t=='string':
        require(rule.get('minLength',0)<=len(v)<=rule.get('maxLength',MAX_FILE) and v.strip(), f'{loc}: empty or oversized string')
        if 'pattern' in rule:
            require(re.fullmatch(rule['pattern'],v) is not None,f'{loc}: invalid format')
        if rule.get('pattern','').startswith('^https://'):
            u = urlsplit(v)
            require(u.scheme=='https' and u.hostname and not u.username and not u.password, f'{loc}: expected public HTTPS source')
    if t=='array':
        require(rule['minItems']<=len(v)<=rule['maxItems'],f'{loc}: array size')
        if rule.get('uniqueItems'):
            require(len({digest(x) for x in v})==len(v),f'{loc}: duplicate item')
        for i,x in enumerate(v):
            validate(x,rule['items'],f'{loc}[{i}]')
    if t=='object':
        require(rule.get('minProperties',0)<=len(v)<=rule.get('maxProperties',MAX_FILE),f'{loc}: object size')
        require(set(rule.get('required',[]))<=v.keys(),f'{loc}: missing field')
        for k,x in v.items():
            if 'propertyNames' in rule:
                validate(k,rule['propertyNames'],loc+'.key')
            child = rule.get('properties',{}).get(k,rule.get('additionalProperties',False))
            require(isinstance(child,dict),f'{loc}: unexpected field {k}')
            validate(x,child,loc+'.'+k)

def matrix_certificate(protocol, ev):
    """For nonnegative M, Mv <= qv with v>0 implies ||M||_{inf,v} <= q."""
    def exact(x):
        require(isinstance(x,str) and re.fullmatch(RATIONAL,x),'bounded rational string expected')
        return Fraction(x)
    q = exact(protocol['factor'])
    require(0 <= q < 1, 'contraction factor must be in [0,1)')
    w = [exact(x) for x in ev['weights']]
    family = protocol['matrices']
    require(0<len(w)<=64 and min(w)>0 and 0<len(family)<=64, 'positive weights and bounded nonempty family required')
    ratios = []
    for m in family:
        require(len(m)==len(w), 'matrix and weights must have equal dimension')
        for row, wi in zip(m,w):
            require(len(row)==len(w),'square matrix required')
            coefficients = [exact(x) for x in row]
            require(min(coefficients)>=0,'nonnegative matrix required')
            ratios.append(sum(a*b for a,b in zip(coefficients,w))/wi)
    bound = max(ratios)
    return {'passed':bound<=q,'upper_bound':str(bound),'target':str(q),'scope':'common weighted norm bound for the registered finite matrix family'}

def dual_jsr_interval(protocol, ev):
    """A common left subeigenvector bounds every product. Repeating M0 gives the lower bound."""
    weights = [Fraction(x) for x in ev['left_weights']]
    require(len(weights) == 2 and min(weights) > 0, 'two positive left weights required')
    lower, upper = Fraction(ev['lower']), Fraction(ev['upper'])
    matrices = [[[Fraction(x) for x in row] for row in m] for m in protocol['matrices']]
    require(len(matrices) == 2 and all(len(m) == 2 and all(len(row) == 2 and min(row) >= 0 for row in m)
                                       for m in matrices), 'two nonnegative 2-by-2 matrices required')
    residuals = [[upper*weights[j] - sum(weights[i]*m[i][j] for i in range(2))
                  for j in range(2)] for m in matrices]
    (a, b), (c, d) = matrices[0]
    # A nonpositive monic characteristic polynomial at lower implies a real root >= lower.
    det_lower = (lower-a)*(lower-d) - b*c
    width = upper-lower
    passed = (0 <= lower <= upper < 1 and width <= Fraction(protocol['max_interval_width'])
              and det_lower <= 0 and all(min(row) >= 0 for row in residuals))
    return dict(passed=passed, lower_bound=str(lower), upper_bound=str(upper), width=str(width),
                left_residuals=[[str(x) for x in row] for row in residuals],
                lower_characteristic_value=str(det_lower),
                scope='registered matrix-family spectral enclosure; independent reviewers check the uniform extinction proof')

def holm(ps):
    ranked = sorted(range(len(ps)),key=ps.__getitem__)
    out = [Fraction(0)]*len(ps)
    prev = Fraction(0)
    for i,idx in enumerate(ranked):
        prev = max(prev, min(1, (len(ps)-i)*ps[idx]))
        out[idx] = prev
    return out

def paired_binary(protocol, ev):
    """Exact paired sign tests of superior accuracy, corrected across the fixed list of cohorts."""
    cohorts = protocol['cohorts']
    require(2 <= len(cohorts) <=16, 'two or more independent test cohorts required')
    names = [c['name'] for c in cohorts]
    require(set(names)==set(ev['predictions']) and len(set(names))==len(names),'predictions must cover all and only registered cohorts')
    require(len({c['independence_group'] for c in cohorts})==len(cohorts),'shared cohort provenance')
    # Curator commits the training-group inventory and the scoring protocol, independently of the submission.
    require(set(protocol['training_groups'])==set(ev['training_groups']),'declared training inventory differs from protocol')
    used = set(ev['training_groups'])
    results, ps = [], []
    for c in cohorts:
        labels, baseline, groups = c['labels'],c['baseline'],c['groups']
        pred = ev['predictions'][c['name']]
        require(0<len(labels)<=2048 and set(labels)==set(pred)==set(baseline)==set(groups),'missing or additional test entities')
        gids = set(groups.values())
        require(len(gids)==len(groups) and not used.intersection(gids),'overlapping or repeated independent groups')
        used.update(gids)
        wins = losses = 0
        for row,y in labels.items():
            require(all(type(v) is int and v in (0,1) for v in (y,baseline[row],pred[row])),'binary labels required')
            wins += int(pred[row]==y and baseline[row]!=y)
            losses += int(pred[row]!=y and baseline[row]==y)
        n = wins+losses
        p = Fraction(sum(math.comb(n,j) for j in range(wins,n+1)), 2**n)
        ps.append(p)
        results.append({'cohort':c['name'],'n':len(labels),'wins':wins,'losses':losses,'accuracy_gain':(wins-losses)/len(labels),'p':float(p)})
    correction=holm(ps)
    for r,p in zip(results,correction):
        r['holm_p'] = float(p)
    threshold = Fraction(protocol['min_accuracy_gain'])
    alpha = Fraction(protocol['family_alpha'])
    require(0 < alpha <= Fraction('1/20') and 0 < threshold <= 1,'invalid prespecified threshold')
    passed=all(p<=alpha and Fraction(r['wins']-r['losses'],r['n'])>=threshold for r,p in zip(results,correction))
    return {'passed':passed,'scope':'fixed public benchmarks; external blinded reproduction required','cohorts':results}

def locus_marker_audit(protocol, ev):
    """Recount marker support at locus level. Missing measurements are excluded from D."""
    source=protocol['published_categories']
    expected_total=sum(source.values())
    reported=ev['published_categories']
    passes=reported==source
    fields=['both','cystatin_only','bun_only','neither_reported']
    require(set(source)==set(fields) and all(type(x) is int and x>=0 for x in source.values()),'invalid published reference')
    out={'passed':passes,'published_supported_union':sum(reported[k] for k in fields[:3]),
         'published_total':sum(reported.values()),'independent_patient_cohort':False,
         'scope':'published figure margins only','reference_only':True}
    if ev['loci'] is None:
        return out
    pairs=list(ev['loci'].values())
    require(len(pairs)==expected_total,'locus manifest must cover the whole published population')
    categories=dict.fromkeys(fields,0)
    joint=dict.fromkeys(fields,0)
    grid=[[0]*3 for _ in range(3)]
    labels=['supported','unsupported','unmeasured']
    for a,b in pairs:
        grid[labels.index(a)][labels.index(b)]+=1
        k=fields[0] if a==b=='supported' else fields[1] if a=='supported' else fields[2] if b=='supported' else fields[3]
        categories[k]+=1
        if 'unmeasured' not in (a,b):
            joint[k]+=1
    n=sum(joint.values())
    out.update(passed=passes and categories==source and n>0,published_reconstructed=categories,jointly_measured=joint,
               grid=grid,grid_order=labels,missing_any=len(pairs)-n,joint_denominator=n,
               D=str(Fraction(joint['cystatin_only']+joint['bun_only'],n)) if n else None,
               reference_only=False,scope='submitted locus manifest; independently reproduce locus identity, classification and missingness')
    return out

def finite_erasure_cover(protocol, ev):
    """Exhaust all frequency subsets for the exact registered table-derived pair masks."""
    frequencies=protocol['frequencies_hz']
    masks=protocol['pair_separation_masks']
    require(len(frequencies)==len(set(frequencies))==10 and len(masks)==45 and protocol['template_count']==10,'invalid finite instance')
    require(protocol['error_radius_db']==5 and protocol['known_erasure_budget']==1 and all(type(m) is int and 0<=m<1024 for m in masks),'invalid masks or uncertainty model')
    require(ev['table_sha256']==protocol['table_sha256'],'source-table digest mismatch')
    require(set(ev['witness_hz'])<=set(frequencies),'unregistered frequency')
    chosen=sum(1<<frequencies.index(f) for f in ev['witness_hz'])
    def feasible(s):
        return all((m&s).bit_count()>=2 for m in masks)
    counts=[0]*11
    for s in range(1024):
        if feasible(s):
            counts[s.bit_count()]+=1
    minimum=next((k for k,c in enumerate(counts) if c),None)
    passed=feasible(chosen) and chosen.bit_count()==minimum==ev['minimum'] and counts==ev['feasible_counts']
    return dict(passed=passed,minimum=minimum,feasible_counts=counts,witness_feasible=feasible(chosen),
                subsets_checked=1024,template_pairs=45,scope='exact finite template identification with one known erasure and closed ±5 dB coordinate errors')

def isolated_compute(protocol,evidence):
    args=json.dumps(dict(method=protocol['method'],protocol=protocol,evidence=evidence),allow_nan=False).encode()
    require(len(args)<=2*MAX_FILE,'worker input exceeds limit')
    worker=Path(__file__).resolve().with_name('isolated_worker.py')
    with tempfile.TemporaryDirectory() as tmp:
        proc=subprocess.run([sys.executable,'-I','-B',str(worker)],input=args,cwd=tmp,
                            capture_output=True,env={'LC_ALL':'C'},close_fds=True,timeout=12)
    require(proc.returncode==0,proc.stderr.decode(errors='replace')[:400] or 'isolated check failed')
    result=json.loads(proc.stdout)
    result['isolation']='linux-seccomp/no-new-privileges/rlimits'
    return result

def catalog(root):
    rows=read(root/'dist/data/problems.json', MAX_REGISTRY)
    require(isinstance(rows,list) and len({p['id'] for p in rows})==len(rows),'duplicate or invalid catalog')
    return {p['id']:p for p in rows}

def assess(sub, problems, root):
    validate(sub, SUB)
    require(sub['problem_id'] in problems,'unknown problem_id')
    require(sub['supersedes'] != sub['id'],'self revision')
    if 'date' in sub:
        date.fromisoformat(sub['date'])
    protocol_path=root/'protocols'/(sub['problem_id']+'.json')
    protocol=read(protocol_path) if protocol_path.exists() else None
    if protocol is not None:
        require(protocol.get('problem_id')==sub['problem_id'] and protocol.get('version')==1,'protocol scope mismatch')
    evs = [e for e in sub['evidence'] if e['type']!='artifact']
    require(len(evs)<=1,'one registered test family per submission')
    check = None
    if evs:
        ev = evs[0]
        if ev['type'] == 'dual_jsr_interval':
            require(sub['problem_id'] == 'MS-O001' and protocol is not None, 'MS-O001 model required')
            exact_protocol = read(root/'protocols/MS-O001.exact.json')
            require(exact_protocol.get('version') == 1 and exact_protocol.get('problem_id') == sub['problem_id']
                    and exact_protocol.get('base_protocol_sha256') == digest(protocol)
                    and exact_protocol.get('matrices') == protocol['matrices']
                    and exact_protocol.get('max_interval_width') == '1/1000000', 'exact protocol does not match the registered model or tolerance')
            protocol = exact_protocol
        require(protocol and ev['type']==protocol['method'],'registered protocol required for computable evidence')
        typ=problems[sub['problem_id']]['type']
        if ev['type'] in ('weighted_contraction','dual_jsr_interval','finite_erasure_cover'):
            require(typ=='A' and sub['kind']=='proof','proof protocol scope mismatch')

        else:
            require(typ=='B' and sub['kind']=='analysis','benchmark protocol scope mismatch')
        check=isolated_compute(protocol,ev)
    return {'submission_sha256':digest(sub),'protocol_sha256':digest(protocol) if protocol else None,'deterministic_check':check,
            'cap_partial':bool(protocol and protocol.get('max_state')=='PARTIAL'),'same_data_audit':bool(protocol and protocol['method']=='locus_marker_audit'),'allow_solved':bool(protocol and protocol.get('full_criterion') is True),'artifacts':[e for e in sub['evidence'] if e['type']=='artifact'],'status':'SUBMITTED'}

def duplicate_info(sub, others, problems):
    """Surface exact normalized claim/title matches and citations shared with catalog or other claims."""
    norm=lambda s:' '.join(re.findall(r'\w+',s.casefold()))
    urls=set(sub['sources'])
    matches = []
    for o in others:
        if o['id']==sub['id']:
            continue
        same=norm(sub['claim'])==norm(o['claim']) or norm(sub['title'])==norm(o['title'])
        shared=sorted(urls.intersection(o['sources']))
        if same or shared:
            matches.append({'submission':o['id'],'same_claim_or_title':same,'shared_sources':shared})
    return {'records':matches,'catalog_sources':sorted(urls.intersection(s['url'] for s in problems[sub['problem_id']].get('sources',[]))),
            'requires_external_prior_art_review':True}

def check_review(review, sub, result):
    validate(review,REVIEW)
    date.fromisoformat(review['date'])
    require(review['submission_id']==sub['id'] and review['submission_sha256']==result['submission_sha256'] and review['protocol_sha256']==result['protocol_sha256'],'review does not bind this submission/protocol revision')
    require(review['reviewer'].casefold()!=sub['author'].casefold() and review['checks']['independent'],'reviewer independence required')
    require(not sub.get('date') or review['date']>=sub['date'],'review predates its submission')

def signer(root, rev, path, trust):
    """Verify a detached OpenSSH signature in a research-specific namespace, using a single registered key."""
    reg=trust.get(rev['reviewer'])
    require(reg and re.fullmatch(r'ssh-ed25519 [A-Za-z0-9+/]{64,100}={0,2}',reg['public_key']) and reg['group'],'unregistered reviewer or invalid public key')
    sig=path.with_suffix('.json.sig')
    require(sig.is_file() and not sig.is_symlink() and sig.stat().st_size<8192,'detached review signature required')
    with tempfile.TemporaryDirectory() as home:
        authorized=Path(home)/'allowed_signers'
        authorized.write_text(rev['reviewer']+' '+reg['public_key']+'\n')
        proc=subprocess.run(['ssh-keygen','-Y','verify','-f',str(authorized),'-I',rev['reviewer'],
                '-n','medsolve-review-v1','-s',str(sig.resolve())],input=path.read_bytes(),capture_output=True,
                timeout=10,cwd=home,env={'LC_ALL':'C','PATH':os.defpath})
    require(proc.returncode==0,'invalid detached review signature')
    return reg['group']

def decision(sub,result,reviews,problem_type):
    """reviews is a list of tuples (authenticated review, maintainer-assigned independent group)."""
    if not reviews:
        return 'SUBMITTED',0
    if result['deterministic_check'] and result['deterministic_check'].get('reference_only'):
        return 'UNDER REVIEW',0
    if any(r['decision']=='refuted' for r,_ in reviews):
        return 'UNDER REVIEW',0
    priority=[('solved','SOLVED',5),('verified','COMPUTATIONALLY VERIFIED',3),('experiment_required','EXPERIMENT REQUIRED',0),('partial','PARTIAL',1)]
    for decision_name,state,score in priority:
        if state=='PARTIAL' and result['deterministic_check'] and not result['deterministic_check']['passed']:
            continue
        if state in ('SOLVED','COMPUTATIONALLY VERIFIED') and result.get('cap_partial'):
            continue
        if state=='SOLVED' and not result['allow_solved']:
            continue
        if problem_type=='C' and state in ('SOLVED','COMPUTATIONALLY VERIFIED'):
            continue
        if state in ('SOLVED','COMPUTATIONALLY VERIFIED') and (not result['deterministic_check'] or not result['deterministic_check']['passed']):
            continue
        keys=['independent','provenance','prior_art','scope']
        if state in ('SOLVED','COMPUTATIONALLY VERIFIED'):
            keys+=['reproduced']
            if problem_type=='B':
                keys+=['statistics']
                if not result.get('same_data_audit'):
                    keys+=['split','external_data']
                if not {'code','data'} <= {a['role'] for a in result['artifacts']}:
                    continue
        groups={g for r,g in reviews if r['decision']==decision_name and all(r['checks'][k] for k in keys)}
        if len(groups)>=2:
            return state,score
    return 'UNDER REVIEW',0

def load_proposals(root, problems):
    subs,by_id={},{}
    for path in sorted((root/'submissions').glob('*.json')):
        s=read(path)
        info=assess(s,problems,root)
        require(path.stem==s['id'], 'submission filename must match id')
        subs[s['id']]=s
        by_id[s['id']]=info
    for s in subs.values():
        seen={s['id']}
        prev=s['supersedes']
        while prev:
            require(prev in subs and prev not in seen,'unknown or cyclic revision')
            old=subs[prev]
            require(old['author']==s['author'] and old['problem_id']==s['problem_id'],'revision changed author or problem')
            seen.add(prev)
            prev=old['supersedes']
    return subs,by_id

def release(root, release_date):
    problems=catalog(root)
    subs,results=load_proposals(root,problems)
    trust=read(root/'trust/reviewers.json')
    # A key cannot represent two different groups or reviewer handles.
    fingerprints=[v['public_key'] for v in trust.values()]
    require(len(set(fingerprints))==len(fingerprints),'duplicate reviewer keys')
    actors=read(root/'trust/actors.json')
    reviews,accepted=[],defaultdict(list)
    for p in sorted((root/'reviews').glob('*.json')):
        r=read(p)
        require(r.get('id')==p.stem and r.get('submission_id') in subs,'review filename/submission mismatch')
        k=r['submission_id']
        check_review(r,subs[k],results[k])
        team=signer(root,r,p,trust)
        author_group=actors.get(subs[k]['author'],{}).get('group')
        require(not author_group or team!=author_group,'reviewer shares the author independence group')
        require(not any(e['reviewer']==r['reviewer'] for e,_ in accepted[k]), 'one signed decision per reviewer and revision; archive and supersede reviews via steward review')
        accepted[k].append((r,team))
        reviews.append(r)
    def is_ai(author):
        return actors.get(author,{}).get('kind')=='ai'
    events=[]
    reg_schema=obj({'id':string(52,r'^reg-[a-z0-9][a-z0-9-]{7,47}$'),'problem_id':string(80,PROBLEM),'author':string(64,HANDLE),'date':string(10,DATE),'title':string(200)})
    for path in sorted((root/'registrations').glob('*.json')):
        reg=read(path)
        validate(reg,reg_schema)
        date.fromisoformat(reg['date'])
        require(reg['id']==path.stem and reg['problem_id'] in problems and reg['date']<=release_date,'invalid study registration')
        events.append(dict(id=reg['id'],date=reg['date'],author=reg['author'],kind='registration',status='IN PROGRESS',
            title={'ja':reg['title'],'en':reg['title']},problem_id=reg['problem_id'],submission_id=None,
            ranking_points=0,independent=False,isAI=is_ai(reg['author'])))
    superseded={s['supersedes'] for s in subs.values() if s['supersedes']}
    for k,s in subs.items():
        a=accepted[k]
        current,score=decision(s,results[k],a,problems[s['problem_id']]['type'])
        require('date' in s,'steward must record the original intake date before releasing a browser draft')
        d=s['date']
        require(d<=release_date and all(r['date']<=release_date for r,_ in a),'record dated after release')
        def event(i,when,author,kind,state,title,points=0,independent=False):
            return dict(id=i,date=when,author=author,kind=kind,status=state,title=title,problem_id=s['problem_id'],submission_id=k,ranking_points=points,independent=independent,isAI=is_ai(author))
        title=dict(ja=s['title'],en=s['title'])
        events.append(event(k,d,s['author'],'submission','SUBMITTED',title))
        for r,_ in a:
            kind='review'
            # A single objection goes into the review log. Two independent substantive refutations enter the failure archive.
            events.append(event(r['id'],r['date'],r['reviewer'],kind,'UNDER REVIEW',dict(ja=r['rationale'],en=r['rationale']),independent=True))
        if a:
            refuted=len({g for r,g in a if r['decision']=='refuted' and all(r['checks'][key] for key in ('independent','scope','provenance'))})>=2
            kind='refutation' if refuted else 'decision'
            entry=event('decision-'+k,max(r['date'] for r,_ in a),s['author'],kind,current,title,score if k not in superseded else 0,independent=current not in ('UNDER REVIEW','SUBMITTED') or refuted)
            events.append(entry)
    # Credit a given author's best current contribution per problem, independently of proposal volume.
    winners={}
    for e in events:
        if e['ranking_points']:
            k=(e['author'].casefold(),e['problem_id'])
            prior=winners.get(k)
            if prior and e['ranking_points']<=prior['ranking_points']:
                e['ranking_points']=0
            else:
                if prior:
                    prior['ranking_points']=0
                winners[k]=e
    levels=['OPEN','IN PROGRESS','SUBMITTED','UNDER REVIEW','PARTIAL','EXPERIMENT REQUIRED','COMPUTATIONALLY VERIFIED','SOLVED']
    statuses={k:'OPEN' for k in problems}
    for e in events:
        k=e['problem_id']
        if e['submission_id'] not in superseded and levels.index(e['status'])>levels.index(statuses[k]):
            statuses[k]=e['status']
    event_order={'registration':0,'submission':1,'review':2,'decision':3,'refutation':3}
    events.sort(key=lambda e:(e['date'],event_order.get(e['kind'],3),e['id']))
    return events,statuses,list(subs.values()),reviews

def write_json(path,data):
    path.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile('w',dir=path.parent,encoding='utf-8',delete=False) as f:
        json.dump(data,f,ensure_ascii=False,indent=2,allow_nan=False)
        f.write('\n')
    os.replace(f.name,path)

def artifact_bytes(path, expected):
    require(path.is_file() and not path.is_symlink(),'artifact must be a regular local file')
    h=hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda:f.read(1024*1024),b''):
            h.update(chunk)
    require(h.hexdigest()==expected,'artifact bytes do not match the registered digest')
    return h.hexdigest()

def check_submission(s,problems,root):
    res=assess(s,problems,root)
    existing,_=load_proposals(root,problems)
    if s['supersedes']:
        old=existing.get(s['supersedes'])
        require(old and old['author']==s['author'] and old['problem_id']==s['problem_id'],'revision requires matching previous submission')
    if s['id'] in existing:
        require(digest(existing[s['id']])==digest(s),'existing id bound to different content; make a revision')
    res['overlap']=duplicate_info(s,existing.values(),problems)
    return res

def run(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root',type=Path,default=ROOT,help='trusted release checkout')
    cmd=parser.add_subparsers(dest='action',required=True)
    c=cmd.add_parser('check'); c.add_argument('file',type=Path)
    c=cmd.add_parser('review'); c.add_argument('file',type=Path); c.add_argument('submission',type=Path)
    c=cmd.add_parser('artifact'); c.add_argument('file',type=Path); c.add_argument('sha256')
    c=cmd.add_parser('project'); c.add_argument('--output',type=Path,required=True); c.add_argument('--date',required=True,type=date.fromisoformat)
    args=parser.parse_args(argv)
    root=args.root.resolve()
    if args.action=='artifact':
        return {'sha256':artifact_bytes(args.file,args.sha256)}
    if args.action=='project':
        events,statuses,subs,reviews=release(root,args.date.isoformat())
        for name,record in [('activity',events),('statuses',statuses),('submissions',subs),('reviews',reviews)]:
            write_json(args.output/(name+'.json'),record)
        return {'submissions':len(subs),'signed_reviews':len(reviews),'events':len(events),'output':str(args.output)}
    problems=catalog(root)
    if args.action=='check':
        return check_submission(read(args.file),problems,root)
    s=read(args.submission); r=read(args.file); res=assess(s,problems,root)
    check_review(r,s,res)
    return {'structure_and_binding':'valid','authenticated':False,'release_gate':'project verifies detached signatures in the trusted release checkout'}

if __name__=='__main__':
    try:
        print(json.dumps(run(),indent=2,ensure_ascii=False))
    except (ValueError,KeyError,TypeError,OSError,RecursionError,subprocess.SubprocessError) as e:
        sys.exit('rejected: '+str(e))
