#!/usr/bin/env python3
"""Search public prior art from a participant's machine. Sends only the explicit search terms."""
import argparse
import json
import sys
from datetime import datetime, timezone
from urllib.error import URLError
from urllib.parse import urlencode, quote
from urllib.request import Request, urlopen

MAX=700_000
def fetch(url):
    with urlopen(Request(url,headers={'User-Agent':'MedSolve-Research/1.0','Accept':'application/json'}),timeout=15) as response:
        data=response.read(MAX+1)
    if len(data)>MAX:
        raise ValueError('remote response exceeds limit')
    return json.loads(data)

def search(query, get=fetch):
    if not 2<=len(query.strip())<=300:
        raise ValueError('provide 2 to 300 characters of public research keywords')
    pm='https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi?'+urlencode(dict(db='pubmed',term=query,retmode='json',retmax=10,sort='relevance',tool='medsolve'))
    cr='https://api.crossref.org/works?'+urlencode({'query.bibliographic':query,'rows':10,'select':'DOI,title'})
    results={}
    for provider,url in [('pubmed',pm),('crossref',cr)]:
        try:
            src=get(url)
            if provider=='pubmed':
                if 'error' in src:
                    raise ValueError(str(src['error'])[:200])
                rows=[{'pmid':p,'url':'https://pubmed.ncbi.nlm.nih.gov/'+p+'/'} for p in src['esearchresult']['idlist'] if p.isascii() and p.isdecimal()]
            else:
                rows=[{'doi':r['DOI'],'title':next(iter(r.get('title',[])),''),'url':'https://doi.org/'+quote(r['DOI'],safe='/')} for r in src['message']['items'] if r.get('DOI','').lower().startswith('10.')]
            results[provider]={'status':'ok','results':rows}
        except (URLError,ValueError,KeyError,TypeError,OSError) as e:
            results[provider]={'status':'unavailable','reason':str(e)[:220]}
    return {'query':query,'fetched_utc':datetime.now(timezone.utc).isoformat(),'sources':results,'reviewer_comparison_required':True}
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('terms')
    args=p.parse_args()
    try:
        result=search(args.terms)
    except ValueError as e:
        sys.exit(str(e))
    print(json.dumps(result,ensure_ascii=False,indent=2))
    sys.exit(0 if all(s['status']=='ok' for s in result['sources'].values()) else 2)
