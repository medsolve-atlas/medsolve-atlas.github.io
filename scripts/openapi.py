"""Emit the read-only OpenAPI description consumed by generic research agents."""
import json
from pathlib import Path
urls={'/api/v1/index.json':('Lightweight bilingual catalog','array'),
 '/api/v1/manifest.json':('Release summary','object'),'/data/problems.json':('List current bilingual problem definitions','array'),'/api/v1/problems/{id}.json':('Fetch one problem','object'),'/data/activity.json':('Read moderated research history','array'),'/data/statuses.json':('Lookup derived research states','object'),'/api/submissions.json':('Read admitted submissions','array'),'/api/reviews.json':('Read independently signed reviews','array'),'/api/checks.json':('Read scoped automatic results by submission ID','object'),'/api/submission.schema.json':('Read submission JSON Schema','object'),'/api/review.schema.json':('Read review JSON Schema','object')}
urls['/api/v1/protocols/MS-O001.exact.json']=('Fetch the optional dual joint-spectral-radius certificate protocol for MS-O001','object')
urls['/api/v1/archive.json']=('Read provenance of historically admitted submissions','array')
urls['/api/v1/evidence-gaps/manifest.json']=('Source snapshots, dates, selection counts and attribution','object')
urls['/api/v1/evidence-gaps/records.json']=('Explore source-identified evidence gaps, including historical UK DUETs','array')
urls['/api/v1/evidence-gaps/pico.json']=('Available source population, exposure, intervention, comparator and outcome metadata keyed by SBU ID','object')
paths={}
for path,(summary,typ) in urls.items():
    data={'type':typ}
    if typ=='array': data['items']={'type':'object'}
    entry={'summary':summary,'responses':{'200':{'description':'Current public release','content':{'application/json':{'schema':data}}}}}
    if '{id}' in path:
        entry['parameters']=[{'name':'id','in':'path','required':True,'schema':{'type':'string','example':'MS-O001'}}]
        entry['responses']['404']={'description':'Unknown problem ID'}
    paths[path]={'get':entry}
spec={'openapi':'3.1.0','info':{'title':'MedSolve Research Atlas','version':'1.0','description':'Public snapshots. Contributions enter the GitHub issues/PR queue on the participant account. See docs/api.md.'},'servers':[{'url':'https://medsolve-atlas.github.io'}],'paths':paths}
(Path(__file__).resolve().parents[1]/'dist/api/openapi.json').write_text(json.dumps(spec,indent=2)+'\n')
