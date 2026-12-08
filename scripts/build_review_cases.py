#!/usr/bin/env python3
"""Regenerate the curated screening rows and exact lexical reference results."""
import argparse
import csv
import json
from pathlib import Path
import re
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"dist"/"verification"))
from review_screening import FILES, bm25, metrics, read_reviews

def text(ja,en): return {"ja":ja,"en":en}

def tsv(name):
    with (ROOT/"provenance"/name).open(encoding="utf-8",newline="") as handle:
        rows=list(csv.reader(handle,delimiter="\t"))
    data={key:(a,b) for key,a,b in rows}
    if len(data)!=len(rows): raise ValueError(f"Duplicate key in {name}")
    return data

def write_case(num, doi, disease, title_j, record, split, reference):
    en=record["title"].strip()
    pos=reference["included"]
    n=reference["candidates"]
    neg=n-pos
    cutoff=reference["depth_at_95pct_recall"]
    ap=reference["average_precision"]
    archive='https://data.mendeley.com/datasets/7sgmg89zb6/1'
    return {
        "id":f"MS-Q{num}", "type":"B", "origin":"benchmark", "difficulty":"advanced",
        "status":"OPEN", "checked":"2026-12-09","history":[],
        "title":text(f"{title_j}の文献を順位付け",f"Rank eligible publications — {en}"),
        "disease":text(*disease),
        "field":text("系統的レビュー・文献検索","Systematic review and information retrieval"),
        "background":text(f"「{title_j}」のCochraneレビューには採択文献と全文審査後の除外文献がある。元レビューの適格基準に沿って、候補をどの順に読めば採択文献に早く到達できるかを調べる。",
                          f"The archived Cochrane review “{en}” supplies an eligibility question and citation decisions. The task concerns screening order for that historical review."),
        "definition":text(f"Chanらのバージョン1の {split} から {doi} のみを取り出す。論文タイトルと抄録、レビューのタイトル・目的・選択基準を用い、{n}件を順位付けする。正例は採択文献{pos}件、負例は全文審査後の除外文献{neg}件。",
                          f"In version 1, select {doi} from {split}. Rank its {n} distinct records using citation title and abstract, and the review title, objective and eligibility criteria. There are {pos} included references and {neg} excluded after full-text assessment."),
        "formula": r"\mathrm{AP}=\frac{1}{P}\sum_{r=1}^{N} y_r\frac{\sum_{i=1}^{r}y_i}{r},\quad k_{95}=\min\{r:\sum_{i=1}^{r}y_i\geq0.95P\}",
        "assumptions":text("ラベル1と0.5を使い、追加参考文献（0）を除外。正規化タイトルが12文字以上、抄録が空白区切りで20語以上の文献を対象とする。同じ正規化タイトルは1件とし、ラベルが矛盾する場合は除く。出版物を単位とし、試験数とは区別する。",
                           "Use source labels 1 and 0.5. Omit additional references labelled 0. Require ≥12 normalized title characters and ≥20 whitespace-delimited abstract tokens. Collapse identical normalized titles and discard conflicting labels. Each unit is a publication, and one trial may have multiple publications."),
        "known":text(f"公開データ上で基準のBM25を再計算した。平均適合率は{ap:.4f}。採択文献の95%に到達するには上位{cutoff}/{n}件の閲覧を要した。",
                     f"The supplied title-query BM25 implementation gives AP {ap:.4f} on this frozen case and reaches 95% recall after {cutoff} of {n} publications."),
        "gap":text("この公開ベンチマークの固定文献集合で、適格文献の抽出順位を基準手法より改善できるか。原レビューが扱った治療や診断の有効性は、この課題の判定対象に含まれない。",
                   "Can a frozen ranker improve the reference ordering on this archived collection? Search performance is the endpoint. The case does not establish clinical efficacy, safety, or diagnostic accuracy."),
        "criteria":text("モデルと前処理を事前固定し、試験対象のラベル・原レビュー本文・引用一覧・解答表を参照せず、全候補に一意な順位を提出する。未丸め平均適合率がBM25以上かつ95%到達順位がBM25以下で、少なくとも一方を厳密に改善。独立査読者がコード・入力ハッシュ・両指標を再現する。",
                        "Freeze the model and preprocessing before evaluation. Rank every ID exactly once without consulting target labels, review full text, its reference lists, or answer keys. Match or improve unrounded BM25 AP and depth at 95% recall, with at least one strict improvement. An independent reviewer reproduces order, hashes and both metrics."),
        "metrics":text("平均適合率（AP）、再現率95%に初めて到達する閲覧件数と割合。固定された有限集合での記述値を報告する。",
                       "Average precision (AP), first rank reaching 95% recall and fraction reviewed. These are descriptive metrics on the frozen pool."),
        "verification":text("検証スクリプトで指定CSVのSHA-256を照合し、prepareで入力を作る。評価はscore、比較はbaseline。独立評価者がラベルを分離し、学習中の同一レビュー・重複引用・同一試験報告の有無、モデルの既知の事前学習汚染を点検する。汚染を否定できない結果に外部一般化を認めない。",
                            "Use the verifier to check the CSV SHA-256, prepare blinded inputs, score the submitted ordering and rerun the baseline. An independent evaluator checks review, duplicate citation and trial-family overlap in training, and documents possible pretraining exposure. Public-label results cannot by themselves support prospective or clinical claims."),
        "importance":text(f"{disease[0]}に関するレビューで、採択文献を見落とさずに読む順序を工夫できるかを比較できる。候補集合は過去の全文審査対象から構成される。",
                          f"Measures how efficiently eligible publications can be located for a review in {disease[1]}. The pool comes from a historical full-text screening stage."),
        "sources":[{"title":en,"url":"https://doi.org/"+doi,"doi":doi},{"title":"Chan et al. (2025). A comprehensive systematic review dataset is a rich resource for training and evaluation of AI systems for title and abstract screening","url":"https://doi.org/10.1017/rsm.2025.1","doi":"10.1017/rsm.2025.1"}],
        "datasets":[{"name":f"Chan, He, Leung & Verspoor, v1 (CC BY 4.0) — {split}, {doi}","url":archive}],
        "verificationCode":"verification/review_screening.py",
    }

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("data_dir",type=Path)
    args=parser.parse_args()
    topics=tsv("topics-ja.tsv")
    domains=tsv("domains.tsv")
    all_cases={}
    for split in FILES:
        for doi,rec in read_reviews(args.data_dir/split).items():
            key=re.search(r"\.(CD[0-9]+|MR[0-9]+)(?:\.|$)",doi).group(1)
            if key not in topics: continue
            if key in all_cases: raise ValueError(f"Duplicate review series {key}")
            all_cases[key]=(doi,rec,split)
    if all_cases.keys()!=topics.keys(): raise ValueError("Curated review missing from source files")
    records=[]
    refs=[]
    # Preserve the order of the curated registry so that published IDs remain stable.
    for num,(key,(domain,ja)) in enumerate(topics.items(),1000):
        doi,rec,split=all_cases[key]
        items=rec["items"]
        ranked=bm25(rec["title"],items)
        ref=metrics({k:v[2] for k,v in items.items()},ranked)
        if min(ref["included"],len(items)-ref["included"])<10: raise ValueError(key)
        if not rec["objective"].strip() or not rec["criteria"].strip(): raise ValueError(key)
        case=write_case(num,doi,domains[domain],ja,rec,split,ref)
        records.append(case)
        refs.append({"id":case["id"],"review":doi,"split":split,**ref})
    for path,values in [(ROOT/"catalog/review_screening.json",records),(ROOT/"provenance/review_screening_reference.json",refs)]:
        path.write_text(json.dumps(values,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(f"{len(records)} distinct review series, {len({r['review'] for r in refs})} distinct DOIs")

if __name__=="__main__":
    main()
