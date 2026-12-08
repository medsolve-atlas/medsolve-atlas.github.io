from pathlib import Path
import json

tr={'type':'object','required':['ja','en'],'additionalProperties':False,'properties':{k:{'type':'string','minLength':1} for k in ('ja','en')}}
localized='title disease field background definition assumptions known gap criteria metrics importance verification'.split()
meta={k:tr for k in localized}
https={'type':'string','format':'uri','pattern':'^https://'}
meta.update(id={'type':'string','pattern':'^MS-[A-Z][0-9]{3,}$'},type={'enum':['A','B','C']},origin={'enum':['literature','project','benchmark']},difficulty={'enum':['intermediate','advanced','expert']},status={'const':'OPEN'},formula={'type':'string','minLength':1},checked={'type':'string','format':'date'},history={'type':'array','maxItems':0},sources={'type':'array','minItems':1,'items':{'type':'object','required':['title','url'],'properties':{'title':{'type':'string'},'url':https,'doi':{'type':'string'}}}},datasets={'type':'array','items':{'type':'object','required':['name','url'],'properties':{'name':{'type':'string'},'url':https}}})
spec={'$schema':'https://json-schema.org/draft/2020-12/schema','title':'MedSolve candidate problem (prior to release projection)','type':'object','required':list(meta),'properties':meta}
(Path(__file__).resolve().parents[1]/'dist/api/problem.schema.json').write_text(json.dumps(spec,indent=2)+'\n')
