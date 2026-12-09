#!/usr/bin/env python3
"""Build public read endpoints, without networking or running submission code."""
import argparse
from collections import Counter
from datetime import date
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET

from admit_literature import verify_existing
from verify import ROOT, assess, read, release, write_json

WEB = ROOT / 'dist'
BILINGUAL = 'title disease field background definition assumptions known gap criteria metrics importance verification'.split()


def load_catalog():
    rows = []
    for path in sorted((ROOT / 'catalog').glob('*.json')):
        for p in read(path):
            for key in BILINGUAL:
                assert all(isinstance(p[key][language], str) and p[key][language].strip() for language in ('en','ja')), (p['id'],key)
            assert re.fullmatch(r'MS-[A-Z][0-9]{3,}',p['id']) and p['type'] in ['A','B','C']
            assert p['origin'] in ['project','benchmark','literature'] and date.fromisoformat(p['checked'])
            assert p['difficulty'] in ['intermediate','advanced','expert'] and p['status']=='OPEN'
            assert p['sources'] and p['formula'] and isinstance(p['history'],list)
            for item in p['sources']+p['datasets']:
                assert item['url'].startswith('https://'), (p['id'],item)
            if p.get('referenceCode') and not p.get('verificationCode'):
                p['verificationCode'] = p['referenceCode']
            rows.append(p)
    ids=[p['id'] for p in rows]
    assert len(ids)==len(set(ids)), 'duplicate problem id'
    return sorted(rows,key=lambda p:p['id'])


def render(rows):
    # A single Pandoc process, one native MathML element per input formula.
    def normalize(tex):
        return re.sub(r'\\rm\s+([A-Za-z]+)', r'\\mathrm{\1}', tex).replace(r'{\bf1}', r'\mathbf{1}')
    tex = '\n\n'.join('$$'+normalize(p['formula'])+'$$' for p in rows)
    proc = subprocess.run(['pandoc','--from=markdown','--to=html5','--mathml','--wrap=none'],input=tex,text=True,capture_output=True,check=True)
    math=re.findall(r'<math\b.*?</math>',proc.stdout,re.DOTALL)
    if len(math)!=len(rows):
        raise ValueError('MathML conversion failed. '+proc.stderr[:1500])
    for i,element in enumerate(math):
        if ET.fromstring(element).tag != '{http://www.w3.org/1998/Math/MathML}math':
            raise ValueError(rows[i]['id'])
    return dict(zip((p['id'] for p in rows),math))


def project_curation(rows, as_of):
    """Only verified registration receipts can supply the public AI screening label."""
    count = verify_existing(ROOT, date.fromisoformat(as_of))
    target = WEB / 'api/v1/curation'
    if target.is_symlink() or any('curationUrl' in p for p in rows):
        raise ValueError('Unsafe curation output or unverified curation URL')
    by_id = {p['id']: p for p in rows}
    emitted = set()
    for source in sorted((ROOT / 'provenance/ai-curation').glob('*.json')):
        pid = source.stem
        if pid not in by_id:
            raise ValueError('Missing registered question for literature receipt')
        by_id[pid]['curationUrl'] = 'api/v1/curation/' + source.name
        write_json(target / source.name, read(source))
        emitted.add(source.name)
    if len(emitted) != count:
        raise ValueError('Inconsistent literature receipt count')
    for stale in target.glob('*.json'):
        if stale.name not in emitted:
            stale.unlink()


def build(as_of):
    if sys.flags.optimize:
        raise RuntimeError("Run the validation build without -O")
    rows=load_catalog()
    project_curation(rows, as_of)
    formulas=render(rows)
    data_path=WEB/'data/problems.json'
    write_json(data_path,rows)
    events,states,submissions,reviews=release(ROOT,as_of)
    receipts=read(ROOT/'trust/intake.json') if (ROOT/'trust/intake.json').exists() else {}
    outcomes=read(ROOT/'trust/outcomes.json') if (ROOT/'trust/outcomes.json').exists() else {}
    assert set(outcomes) <= {s['id'] for s in submissions}
    archives=read(ROOT/'trust/archive.json')
    assert set(archives) <= {s['id'] for s in submissions}
    assert not (set(archives) & set(receipts))
    for s in submissions:
        if s['id'] in archives:
            record=archives[s['id']]
            assert record['submission_id']==s['id'] and record['new_issue_created'] is False
            write_json(WEB/'api/v1/archive'/(s['id']+'.json'),{'provenance':record,'submission':s})
    write_json(WEB/'api/v1/archive.json',list(archives.values()))
    for event in events:
        if event['id'] in archives:
            event['archive_url']=archives[event['id']]['record_url']
        if event['id'] in outcomes:
            event['reported_outcome']=outcomes[event['id']]
        if event['id'] in receipts:
            event['intake_url']=receipts[event['id']]
    for p in rows:
        protocol=ROOT/'protocols'/(p['id']+'.json')
        if protocol.is_file():
            p['protocolUrl']='api/v1/protocols/'+protocol.name
            write_json(WEB/p['protocolUrl'],read(protocol))
        if p['id']=='MS-O001':
            exact_protocol=ROOT/'protocols/MS-O001.exact.json'
            url='api/v1/protocols/'+exact_protocol.name
            p['additionalProtocolUrls']=[url]
            write_json(WEB/url,read(exact_protocol))
        p['status']=states[p['id']]
        p['history']=[{'event_id':ev['id'],'date':ev['date'],'kind':ev['kind'],'title':ev['title']} for ev in events if ev['problem_id']==p['id']]
        if not p.get('verificationCode'):
            p['verificationCode']= 'api/verification.md'
    write_json(WEB/'api/v1/index.json',[{k:p[k] for k in ('id','title','type','origin','status','difficulty','disease','field')} for p in rows])
    browse_fields=('id','title','type','origin','status','difficulty','disease','field','definition')
    write_json(WEB/'data/browse.json',[{k:p[k] for k in browse_fields} for p in rows])
    gap_links={p['intakeSourceId']:p['id'] for p in rows if p.get('intakeSourceId')}
    if gap_links:
        known={r['id'] for r in read(WEB/'api/v1/evidence-gaps/records.json', 32_000_000)}
        assert set(gap_links)<=known, 'formalization references a missing discovery record'
    write_json(WEB/'api/v1/evidence-gaps/formulations.json',gap_links)
    id_map={p['id']:p for p in rows}
    checks={s['id']:assess(s,id_map,ROOT) for s in submissions}
    for name,data in [('data/problems',rows),('data/formulas',formulas),('data/activity',events),('data/statuses',states),('api/submissions',submissions),('api/reviews',reviews),('api/checks',checks)]:
        write_json(WEB/(name+'.json'),data)
    # Versioned per-problem endpoints keep large agent reads optional.
    for p in rows:
        write_json(WEB/'api/v1/problems'/(p['id']+'.json'),p)
    for stale in (WEB/'api/v1/problems').glob('*.json'):
        if stale.stem not in id_map:
            stale.unlink()
    summary={'as_of':as_of,'problems':len(rows),'type':dict(Counter(p['type'] for p in rows)),'origin':dict(Counter(p['origin'] for p in rows)),'statuses':dict(Counter(states.values())),'submissions':len(submissions),'signed_reviews':len(reviews)}
    write_json(WEB/'api/v1/manifest.json',summary)
    for name in ('AGENTS.md','SKILL.md'):
        if (ROOT/name).is_file():
            shutil.copyfile(ROOT/name,WEB/name)
    from agent_feed import build as build_agent_feed
    build_agent_feed(WEB)
    print(json.dumps(summary))

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__); ap.add_argument('--date',type=date.fromisoformat,default=date.today()); build(ap.parse_args().date.isoformat())
