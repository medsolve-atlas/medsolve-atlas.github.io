#!/usr/bin/env python3
"""Import a moderator-approved submission from the project's authenticated issue queue.
No action runs on GitHub events. Unknown authors and review decisions require separate curation.
"""
import argparse
import json
import os
import subprocess
import sys
import tempfile
from verify import ROOT, assess, catalog, load_proposals, object_pairs, read, require, write_json, digest

REPO='medsolve-atlas/medsolve-atlas.github.io'

def import_issue(number, login, handle):
    require(number>0,'positive issue number required')
    result=subprocess.run(['gh','issue','view',str(number),'--repo',REPO,'--json','author,url,body'],check=True,capture_output=True,timeout=30,text=True)
    issue=json.loads(result.stdout,object_pairs_hook=object_pairs); url=f'https://github.com/{REPO}/issues/{number}'
    require(issue['url']==url and issue['author']['login'].casefold()==login.casefold(),'GitHub receipt or authenticated account mismatch')
    body=issue['body'].strip()
    if body.startswith('```json\n') and body.endswith('\n```'): body=body[8:-4]
    require(len(body.encode())<=2_000_000,'issue too large')
    sub=json.loads(body,object_pairs_hook=object_pairs);problems=catalog(ROOT);assess(sub,problems,ROOT)
    require(sub['author']==handle,'declared author mismatch')
    actors=read(ROOT/'trust/actors.json'); require(actors.get(handle,{}).get('intake_account','').casefold()==login.casefold(),'curator must bind handle to GitHub account first')
    known,_=load_proposals(ROOT,problems);sid=sub['id'];old=sub.get('supersedes')
    if old: require(old in known and known[old]['author']==handle and known[old]['problem_id']==sub['problem_id'],'invalid revision')
    directory=ROOT/'submissions';directory.mkdir(exist_ok=True)
    receipt_path=ROOT/'trust/intake.json'; receipts=read(receipt_path) if receipt_path.exists() else {}
    require(receipts.get(sid,url)==url,'this ID has a different public receipt')
    # Publish complete records with an exclusive link. Retrying completes the receipt map.
    dest=directory/(sid+'.json')
    with tempfile.NamedTemporaryFile(mode='w',dir=directory,encoding='utf-8') as staging:
        json.dump(sub,staging,ensure_ascii=False,indent=2);staging.write('\n');staging.flush()
        try: os.link(staging.name,dest)
        except FileExistsError: require(digest(read(dest))==digest(sub),'immutable submission id conflict')
    receipts[sid]=url;write_json(receipt_path,receipts);return {'id':sid,'source':url,'status':'SUBMITTED'}

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('number',type=int);p.add_argument('--login',required=True);p.add_argument('--handle',required=True);args=p.parse_args()
    try:
        # One trusted worktree writer at a time. No lock files are published.
        import fcntl
        lock=os.open(ROOT/'trust',os.O_RDONLY)
        try:
            fcntl.flock(lock,fcntl.LOCK_EX); print(json.dumps(import_issue(args.number,args.login,args.handle)))
        finally:os.close(lock)
    except (KeyError,ValueError,OSError,subprocess.SubprocessError) as exc: sys.exit('intake rejected: '+str(exc))
