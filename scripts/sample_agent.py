#!/usr/bin/env python3
"""Provider-neutral participant CLI. Only the explicit submit command writes to GitHub."""
import argparse
import json
import re
import subprocess
import sys
import uuid
from datetime import date
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import Request, urlopen
from verify import (ROOT, MAX_FILE, MAX_REGISTRY, Invalid, assess, catalog, check_review, digest,
                    check_submission, object_pairs, read, require, validate, write_json)
from schema_build import CHECKS, DECISIONS, REVIEW, SUB

def data(root,base,name):
    limit = MAX_REGISTRY if name in ('data/problems.json','data/activity.json','api/v1/index.json') else MAX_FILE
    if not base:
        return read(root/'dist'/name, limit)
    url=base.rstrip('/')+'/'+name
    require(urlsplit(url).scheme=='https','remote read requires HTTPS')
    with urlopen(Request(url,headers={'Accept':'application/json'}),timeout=20) as response:
        require(urlsplit(response.geturl()).scheme=='https','HTTPS downgrade')
        b=response.read(limit+1)
    require(len(b)<=limit,'remote response exceeds size limit')
    return json.loads(b,object_pairs_hook=object_pairs)

def new_id(prefix):
    return prefix+'-'+uuid.uuid4().hex

def github_proposal(repo,path,kind):
    """Create a GitHub issue containing the immutable JSON for maintainer intake."""
    require(re.fullmatch(r'[\w.-]+/[\w.-]+',repo,re.ASCII),'expected OWNER/REPO')
    record=read(path)
    validate(record,SUB if kind=='submission' else REVIEW)
    # Issue content is untrusted text. Maintainers import it explicitly after inspection.
    body=json.dumps(record,ensure_ascii=False,indent=2)
    require(len(body)<=60000,'large artifacts must use a fork and pull request')
    proc=subprocess.run(['gh','issue','create','--repo',repo,'--title',f"MedSolve {kind} {record['id']}",'--body-file','-'],input=body,text=True,timeout=60,capture_output=True)
    require(proc.returncode==0,'GitHub issue creation failed: '+proc.stderr.strip()[:500])
    return {'intake_url':proc.stdout.strip(),'scientific_status':'awaiting maintainer intake'}

def run(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root',type=Path,default=ROOT)
    p.add_argument('--base',help='HTTPS site base for public read operations')
    cmd=p.add_subparsers(dest='action',required=True)
    cmd.add_parser('list')
    for name in ['read','history']:
        c=cmd.add_parser(name); c.add_argument('problem')
    c=cmd.add_parser('prepare')
    c.add_argument('--problem',required=True); c.add_argument('--author',required=True)
    c.add_argument('--kind',required=True,choices=SUB['properties']['kind']['enum'])
    for k in ['title','claim','limitations']:
        c.add_argument('--'+k,required=True)
    c.add_argument('--source',required=True,action='append'); c.add_argument('--evidence',type=Path,help='JSON array')
    c.add_argument('--out',required=True,type=Path)
    c=cmd.add_parser('revise'); c.add_argument('file',type=Path); c.add_argument('--claim',required=True); c.add_argument('--limitations',required=True); c.add_argument('--evidence',type=Path); c.add_argument('--out',required=True,type=Path)
    c=cmd.add_parser('check'); c.add_argument('file',type=Path)
    c=cmd.add_parser('submit'); c.add_argument('file',type=Path); c.add_argument('--repo',required=True,help='target GitHub OWNER/REPO'); c.add_argument('--kind',choices=['submission','review'],default='submission')
    c=cmd.add_parser('review'); c.add_argument('submission',type=Path); c.add_argument('--reviewer',required=True); c.add_argument('--decision',required=True,choices=DECISIONS); c.add_argument('--rationale',required=True); c.add_argument('--source',required=True,action='append'); c.add_argument('--attest',required=True,action='append',choices=CHECKS); c.add_argument('--out',required=True,type=Path)
    a=p.parse_args(argv); root=a.root.resolve()
    if a.action=='submit':
        r=read(a.file)
        if a.kind=='submission':
            check_submission(r,catalog(root),root)
        return github_proposal(a.repo,a.file,a.kind)
    if a.action in ('list','read','history'):
        if a.base and a.action=='list':
            return data(root,a.base,'api/v1/index.json')
        if a.base and a.action in ('read','history'):
            require(re.fullmatch(r'MS-[A-Z][0-9]{3,}',a.problem), 'invalid id')
            record=data(root,a.base,'api/v1/problems/'+a.problem+'.json')
            require(record['id']==a.problem, 'problem id mismatch')
            if a.action=='read': return record
            events=data(root,a.base,'data/activity.json')
            return [e for e in events if e['problem_id']==a.problem]
        problems=data(root,a.base,'data/problems.json')
        if a.action=='list':
            return [{k:p[k] for k in ('id','type','status','title')} for p in problems]
        matches=[p for p in problems if p['id']==a.problem]
        require(len(matches)==1,'unknown problem id')
        if a.action=='read':
            return matches[0]
        events=data(root,a.base,'data/activity.json')
        return [e for e in events if e['problem_id']==a.problem]
    problems=catalog(root)
    if a.action=='check':
        return check_submission(read(a.file),problems,root)
    require(not a.out.exists(),'output exists; choose a new destination')
    if a.action=='prepare':
        s=dict(version=1,id=new_id('sub'),problem_id=a.problem,author=a.author,kind=a.kind,title=a.title,claim=a.claim,limitations=a.limitations,sources=a.source,evidence=read(a.evidence) if a.evidence else [],supersedes=None,date=date.today().isoformat())
        assess(s,problems,root)
    elif a.action=='revise':
        old=read(a.file); assess(old,problems,root)
        s={**old,'id':new_id('sub'),'supersedes':old['id'],'date':date.today().isoformat(),'claim':a.claim,'limitations':a.limitations}
        if a.evidence:
            s['evidence']=read(a.evidence)
        assess(s,problems,root)
    else:
        old=read(a.submission); result=assess(old,problems,root)
        s=dict(version=1,id=new_id('rev'),submission_id=old['id'],submission_sha256=digest(old),protocol_sha256=result['protocol_sha256'],reviewer=a.reviewer,date=date.today().isoformat(),decision=a.decision,rationale=a.rationale,sources=a.source,checks={k:k in a.attest for k in CHECKS})
        check_review(s,old,result)
    write_json(a.out,s)
    return {'file':str(a.out),'id':s['id'],'sha256':digest(s),'posted':False}

if __name__=='__main__':
    try:
        print(json.dumps(run(),indent=2,ensure_ascii=False))
    except (ValueError,TypeError,KeyError,OSError,RecursionError,subprocess.SubprocessError) as exc:
        sys.exit('failed: '+str(exc))
