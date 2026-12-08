#!/usr/bin/env python3
"""Build a discovery index from SBU open data. Never changes the adjudicated problem catalog.

Optional import dependencies: openpyxl and lxml. With --download, refresh source snapshots
into a local cache. The published manifest records checksums of every input.
"""
import argparse
from collections import Counter, defaultdict
from datetime import date
import hashlib
import json
from pathlib import Path
import re
import unicodedata
from urllib.parse import urljoin
from urllib.request import urlopen
from lxml import html
from openpyxl import load_workbook

ARCHIVE = 'https://www.sbu.se/duets'
BASE = 'https://www.sbu.se'
INPUTS = {
    'DUETs.data': BASE + '/contentassets/9bd31e4b91354fdb98310db330cb9e7b/duets-databas_sbu-version1.xlsx',
    'older-en.xlsx': BASE + '/en/search-evidence-gaps/?outd=true&format=fullexcel&page=all',
    'older-sv.xlsx': BASE + '/sv/kunskapsluckor-sok/?outd=true&format=fullexcel&page=all',
    'older-en.html': BASE + '/en/search-evidence-gaps/?outd=true&page=all',
    'older-sv.html': BASE + '/sv/kunskapsluckor-sok/?outd=true&page=all',
}
# This batch focuses on noninfectious, population-level clinical questions.
EXCLUDE = re.compile(r'infect|infekt|smitt|vaccin|antibio|antimikrob|antimicro|bacter|bakter|virus|viral|virala|virolog|pathogen|patogen|fungal|parasiti|malaria|hiv\b|aids\b|mrsa|tuberc|tuberk|covid|sars|influenza|influensa|hepatit|sepsis|borrel|lyme disease|meningit|helicobacter|pneumonia|pneumoni|rabies|botuli|toxin|bioweapon|biologisk krig|genome edit|genetically modif|gain.of.function|virulen|dna synthes|crispr|gene drive|weapon|explosiv|suicide method|självmordsmetod', re.I)
PERSONAL = re.compile(r"\b(?:i|i'm|i've|i’ll|my|mine|ours|we|our|ourselves|your|you|he|she|his|her|mr|mrs|ms)\b|@|https?://|\b\d{1,2}[-/]\d{1,2}[-/]\d{2,4}\b|\b(?:aged?\s+\d+|\d+[- ]year[- ]old)\s+(?:man|woman|boy|girl|patient)\b", re.I)
DOI = re.compile(r'\b10\.\d{4,9}/[-._;()/:a-z0-9]+', re.I)

def clean(v): return ' '.join(str(v or '').split())
def key(v): return ' '.join(re.findall(r'[^\W_]+', unicodedata.normalize('NFKC', v).casefold()))
def rows(path):
    with path.open('rb') as f:
        ws=load_workbook(f,read_only=True,data_only=True).active
        it=ws.values
        next(it)
        yield from it

def source_number(value):
    # Legacy SBU exports use UTV register numbers. Parentheses carry secondary references.
    match=re.fullmatch(r'(SBU|UTV)\s*(\d{4})[/-](\d+)(?:\s*\([^()]+\))?',value)
    if match:return '-'.join(match.groups())
    return None

def direct_links(path):
    result={}
    for a in html.parse(str(path)).xpath('//a[contains(@class,"searchResult__link")]'):
        href=a.get('href','')
        if href.startswith(('/en/publications/','/sv/publikationer/')):
            result[key(clean(a.text_content()))]=urljoin(BASE,href)
    return result

def write(path, value):
    path.write_text(json.dumps(value,ensure_ascii=False,separators=(',',':'))+'\n',encoding='utf-8')

def run(cache,out,stamp):
    out.mkdir(parents=True,exist_ok=True)
    seen_ids=set(); seen_titles=set(); kept=[]; profiles={}; skipped=Counter(); totals={}
    def accept(row):
        title=row['title']; ident=row['id']; normalized=key(title)
        if len(title)<12 or len(title)>650:
            skipped['title_length']+=1
        elif re.search(r'(?<=\w)\?(?=\w)|\\|Cochrane Database of Systematic Reviews', title, re.I):
            skipped['source_title_needs_manual_review']+=1
        elif normalized in seen_titles or ident in seen_ids:
            skipped['same_title_or_source_id']+=1
        else:
            seen_ids.add(ident); seen_titles.add(normalized); kept.append(row)
    by_number=defaultdict(list)
    for lang,filename in [('en','older-en.html'),('sv','older-sv.html')]:
        links=direct_links(cache/filename)
        data=list(rows(cache/f'older-{lang}.xlsx'))
        totals['sbu_'+lang]=len(data)
        for r in data:
            title,reg,day=map(clean,r[:3]); normalized=key(title)
            link=links.get(normalized)
            number=source_number(reg)
            if not link or not number or clean(r[-1]) not in ('No','Nej','Yes','Ja'):
                skipped['unmatched_sbu_title_or_number']+=1;continue
            by_number[number].append((lang,r,link))
    for reg,editions in sorted(by_number.items(),key=lambda item: any(clean(r[-1]) in ('Yes','Ja') for _,r,_ in item[1])):
        if len({r[0] for r in editions})!=len(editions):
            skipped['ambiguous_sbu_registration']+=1; continue
        if any(EXCLUDE.search(' '.join(clean(v) for v in r[:11])) for _,r,_ in editions):
            skipped['out_of_scope_sbu']+=1;continue
        language,r,link=editions[0]
        title,_,published,updated,need=map(clean,r[:5])
        if '@' in title or not published or published>stamp:continue
        kind='primary' if ('prim' in need.lower()) else 'update' if re.search(r'update|uppdater',need,re.I) else 'review' if re.search(r'review|översikt',need,re.I) else None
        if not kind: skipped['unspecified_evidence_type']+=1;continue
        entry={'id':reg,'source':'SBU','lang':language,'title':title,'date':date.fromisoformat(published).isoformat(),'topic':clean(r[13]),'need':kind,'url':link}
        profile={name:clean(r[col]) for name,col in [('population',5),('exposure',6),('index_test',7),('intervention',8),('comparison',9),('outcomes',10)] if clean(r[col])}
        if any(clean(edition[-1]) in ('Yes','Ja') for _,edition,_ in editions):
            entry['source']='SBU archive'
        if profile:
            profiles[entry['id']]=profile
        if updated:entry['revised']=date.fromisoformat(updated).isoformat()
        accept(entry)
    data=list(rows(cache/'DUETs.data'))
    totals['duets']=sum(bool(r[2]) for r in data)
    for r in data:
        dt,title,topic,origin,reference,ident=r[1],clean(r[2]),clean(r[3]),clean(r[7]),clean(r[8]),r[9]
        if not (title and hasattr(dt,'date') and isinstance(ident,int) and topic and origin):
            if title:skipped['missing_archive_provenance']+=1
            continue
        if EXCLUDE.search(' '.join([title,topic,origin])) or PERSONAL.search(title):
            skipped['out_of_scope_or_personal_archive']+=1;continue
        doi=DOI.search(reference)
        entry={'id':f'DUETS-{ident}','source':'DUETs','lang':'en','title':title,'topic':topic.strip(' ,'),'date':dt.date().isoformat(),'need':'archive','origin':origin}
        if doi: entry['doi']=doi.group().rstrip('.,;)')
        accept(entry)
    kept.sort(key=lambda a:(a['date'],a['id']),reverse=True)
    stats=dict(Counter(r['source'] for r in kept))
    if min(stats.get(v,0) for v in ('SBU','DUETs'))<=0:
        raise ValueError('Both source inputs must be populated')
    write(out/'records.json',kept)
    write(out/'pico.json',{k:v for k,v in profiles.items() if k in seen_ids})
    manifest={'as_of':stamp,'records':len(kept),'sources':stats,'source_rows':totals,'skipped':skipped,
              'scope':'Source-listed evidence gaps. Historical DUETs records require a new literature review. No admission or scientific status is implied.',
              'license':'https://creativecommons.org/licenses/by/4.0/','attribution':'NHS Evidence / UK DUETs, archived by SBU; SBU, Swedish Agency for Health Technology Assessment and Assessment of Social Services. MedSolve selected, deduplicated and indexed metadata.',
              'rights':BASE+'/sv/datasets/','archive':ARCHIVE,'inputs':{k:{'url':url,'sha256':hashlib.sha256((cache/k).read_bytes()).hexdigest()} for k,url in INPUTS.items()}}
    write(out/'manifest.json',manifest)
    print(json.dumps({k:manifest[k] for k in ('records','sources','source_rows','skipped')}))

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('cache',type=Path);parser.add_argument('--download',action='store_true')
    parser.add_argument('--out',type=Path,default=Path(__file__).resolve().parents[1]/'dist/api/v1/evidence-gaps')
    parser.add_argument('--date',type=date.fromisoformat,default=date.today())
    args=parser.parse_args()
    if args.download:
        args.cache.mkdir(parents=True,exist_ok=True)
        for name,url in INPUTS.items():
            with urlopen(url,timeout=90) as response:
                data=response.read(30_000_001)
            if len(data)>30_000_000: raise ValueError('Oversized source snapshot')
            (args.cache/name).write_bytes(data)
    run(args.cache,args.out,args.date.isoformat())
