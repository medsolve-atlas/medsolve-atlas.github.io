"""Generate the public JSON Schemas using the same limits as the release verifier."""
import json
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / 'dist' / 'api'
HANDLE = r'^[A-Za-z0-9][A-Za-z0-9_.-]{0,63}$'
SUB_ID = r'^sub-[a-z0-9][a-z0-9-]{7,47}$'
REVIEW_ID = r'^rev-[a-z0-9][a-z0-9-]{7,47}$'
PROBLEM = r'^[A-Za-z0-9][A-Za-z0-9_.-]{0,79}$'
HASH = r'^[0-9a-f]{64}$'
GROUP = r'^[A-Za-z0-9][A-Za-z0-9_.-]{0,99}$'
DATE = r'^[0-9]{4}-[0-9]{2}-[0-9]{2}$'
RATIONAL = r'^-?(0|[1-9][0-9]{0,11})(/[1-9][0-9]{0,11})?$'
DECISIONS = ['under_review','partial','verified','solved','experiment_required','refuted']
CHECKS = ['independent','provenance','prior_art','reproduced','scope','split','statistics','external_data']
def string(n, pattern=None):
    v = dict(type='string', minLength=1, maxLength=n)
    if pattern:
        v['pattern'] = pattern
    return v
def obj(props, optional=()):
    return dict(type='object', properties=props, required=[k for k in props if k not in optional], additionalProperties=False)
def arr(items, lo, hi):
    return dict(type='array', items=items, minItems=lo, maxItems=hi)
def unique(items, lo, hi):
    return dict(**arr(items,lo,hi), uniqueItems=True)
def enum(values):
    return {'enum':values}
URL = string(1500,r'^https://[^\s]+$')
ARTIFACT = obj({'type':{'const':'artifact'}, 'url':URL, 'sha256':string(64,HASH), 'release':string(128), 'role':enum(['code','data','report','proof'])})
PROOF = obj({'type':{'const':'weighted_contraction'},'weights':arr(string(26,RATIONAL),1,64)})
JSR_INTERVAL = obj({'type':{'const':'dual_jsr_interval'},'left_weights':arr(string(26,RATIONAL),2,2),
                    'lower':string(26,RATIONAL),'upper':string(26,RATIONAL)})
PRED = obj({'type':{'const':'paired_binary'},'predictions': {'type':'object','minProperties':2,'maxProperties':16,'propertyNames':string(100,GROUP),'additionalProperties':{'type':'object','minProperties':1,'maxProperties':2048,'propertyNames':string(100,GROUP),'additionalProperties':enum([0,1])}},'training_groups':unique(string(100,GROUP),0,16000)})
COUNT={'type':'integer','minimum':0,'maximum':100_000}
MARGINS=obj({k:COUNT for k in ['both','cystatin_only','bun_only','neither_reported']})
LOCI={'type':'object','minProperties':1,'maxProperties':2048,'propertyNames':string(100,r'^[A-Za-z0-9][A-Za-z0-9_.:-]{0,99}$'),'additionalProperties':arr(enum(['supported','unsupported','unmeasured']),2,2)}
AUDIT=obj({'type':{'const':'locus_marker_audit'},'published_categories':MARGINS,'loci':{'anyOf':[{'type':'null'},LOCI]}})
COVER=obj({'type':{'const':'finite_erasure_cover'},'table_sha256':string(64,HASH),
           'witness_hz':unique({'type':'integer','minimum':1,'maximum':30_000},1,10),
           'minimum':{'type':'integer','minimum':1,'maximum':10},'feasible_counts':arr({'type':'integer','minimum':0,'maximum':1024},11,11)})
SUB = obj({'version':{'const':1},'id':string(52,SUB_ID),'problem_id':string(80,PROBLEM),'author':string(64,HANDLE),'kind':enum(['hypothesis','proof','analysis','counterexample']),'title':string(200),'claim':string(4000),'limitations':string(4000),'sources':unique(URL,1,32),'evidence':arr({'oneOf':[ARTIFACT,PROOF,JSR_INTERVAL,PRED,AUDIT,COVER]},0,32),'supersedes':{'anyOf':[string(52,SUB_ID),{'type':'null'}]},'date':string(10,DATE)},['date'])
REVIEW = obj({'version':{'const':1},'id':string(52,REVIEW_ID),'submission_id':string(52,SUB_ID),'submission_sha256':string(64,HASH),'protocol_sha256':{'anyOf':[string(64,HASH),{'type':'null'}]},'reviewer':string(64,HANDLE),'date':string(10,DATE),'decision':enum(DECISIONS),'rationale':string(4000),'sources':unique(URL,1,32),'checks':obj({k:{'type':'boolean'} for k in CHECKS})})
if __name__ == '__main__':
    for name, schema in [('submission', SUB), ('review', REVIEW)]:
        (OUT / (name+'.schema.json')).write_text(json.dumps({'$schema':'https://json-schema.org/draft/2020-12/schema', 'title':'MedSolve '+name, **schema},indent=2)+'\n')
