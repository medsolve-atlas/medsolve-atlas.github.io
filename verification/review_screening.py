#!/usr/bin/env python3
"""Reproduce an aggregate literature-screening case from Chan et al. v1 (CC BY 4.0).

prepare writes a blinded local ranking input and a separate answer key.
score checks a complete CSV ranking and computes finite-corpus performance.
Use only public bibliographic inputs. No network, model execution, or patient data.
"""
import argparse
import csv
import hashlib
import json
import math
from collections import Counter
from pathlib import Path
import re
import unicodedata

FILES = {
    "20240827_heart_test_set.csv": "754ebfd720007cbfadbd076f0f10a7faa0d28baa7ef9d6e93ff9bf457e991669",
    "20240827_random_test_set.csv": "44b85385342ede2a56779514b97519b36e3dbc7eecee37db4ff50def34dfa40c",
}

def normalized(text):
    return " ".join(re.findall(r"[^\W_]+", unicodedata.normalize("NFKC", text).casefold()))

def read_reviews(path):
    if path.name not in FILES or hashlib.sha256(path.read_bytes()).hexdigest() != FILES[path.name]:
        raise ValueError("Use an unmodified heart or random test CSV from the version 1 archive.")
    reviews = {}
    with path.open(encoding="utf-8-sig", newline="") as data:
        for row in csv.DictReader(data):
            match = re.search(r"/doi/(10\.1002/[^/]+)/full", row["Review_URL"], re.I)
            if not match or row["label"] not in {"1.0","0.5"}:
                continue
            doi = match.group(1)
            title, abstract = row["Title"].strip(), row["Abstract_clean"].strip()
            if len(normalized(title)) < 12 or len(abstract.split()) < 20:
                continue
            key = hashlib.sha256(normalized(title).encode()).hexdigest()
            if doi not in reviews:
                reviews[doi] = {"title":row["Review_Title"], "criteria":row["Selection_criteria"], "objective":row["Objective"], "items":{}}
            items = reviews[doi]["items"]
            if key not in items:
                items[key] = [title, abstract, set()]
            items[key][2].add(int(row["label"] == "1.0"))
    for review in reviews.values():
        review["items"] = {k:(a,b,next(iter(c))) for k,(a,b,c) in review["items"].items() if len(c)==1}
    return reviews

def metrics(gold, ordered):
    if len(ordered)!=len(gold) or set(ordered)!=set(gold):
        raise ValueError("The ranking must contain every unique candidate ID exactly once.")
    positives = sum(gold.values())
    if not 0 < positives < len(gold):
        raise ValueError("A case requires both classes.")
    cutoff = (19*positives+19)//20
    hits, precision_sum, depth = 0, 0.0, None
    for rank, key in enumerate(ordered, 1):
        if gold[key]:
            hits += 1
            precision_sum += hits/rank
            if hits == cutoff:
                depth = rank
    return {"candidates":len(gold),"included":positives,"average_precision":precision_sum/positives,
            "depth_at_95pct_recall":depth, "fraction_at_95pct_recall":depth/len(gold)}

def bm25(query, items):
    docs = {k:Counter(normalized(v[0]+" "+v[1]).split()) for k,v in items.items()}
    lengths = {k:sum(v.values()) for k,v in docs.items()}
    words = set(normalized(query).split())
    avg_length = sum(lengths.values()) / len(docs)
    frequencies = {word:sum(word in doc for doc in docs.values()) for word in words}
    scores = {}
    for k, doc in docs.items():
        scores[k] = sum(math.log1p((len(docs)-frequencies[w]+0.5)/(frequencies[w]+0.5))*
                        2.2*doc[w]/(doc[w]+1.2*(0.25+0.75*lengths[k]/avg_length))
                        for w in sorted(words) if w in doc)
    return sorted(scores,key=lambda key:(-scores[key],key))

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action",choices=["prepare","baseline","score"])
    parser.add_argument("source_csv",type=Path)
    parser.add_argument("review_doi")
    parser.add_argument("path",type=Path,nargs="?",help="Input ranking CSV (score) or new output directory (prepare)")
    args=parser.parse_args()
    review=read_reviews(args.source_csv)[args.review_doi]
    items=review["items"]
    if not items:
        parser.error("No eligible publications.")
    gold={k:v[2] for k,v in items.items()}
    if args.action=="baseline":
        ranked=bm25(review["title"],items)
    elif args.action=="score":
        if args.path is None: parser.error("Specify the submitted CSV with a single id column ordered from best to worst.")
        with args.path.open(encoding="utf-8",newline="") as handle:
            reader=csv.DictReader(handle)
            if reader.fieldnames != ["id"]: raise ValueError("Expected column id.")
            ranked=[r["id"] for r in reader]
    else:
        if args.path is None: parser.error("Specify a new directory.")
        args.path.mkdir(parents=True,exist_ok=False)
        for filename,header,rows in [
            ("input.csv",["id","title","abstract"],((k,*items[k][:2]) for k in sorted(items))),
            ("labels.csv",["id","included"],((k,gold[k]) for k in sorted(items)))]:
            with (args.path/filename).open("w",encoding="utf-8",newline="") as handle:
                writer=csv.writer(handle)
                writer.writerow(header)
                writer.writerows(rows)
        (args.path/"query.json").write_text(json.dumps({k:v for k,v in review.items() if k!="items"},ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
        return
    print(json.dumps(metrics(gold,ranked),indent=2))

if __name__=="__main__":
    main()
