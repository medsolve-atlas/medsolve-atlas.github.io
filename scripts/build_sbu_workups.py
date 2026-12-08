#!/usr/bin/env python3
"""Build original bilingual evidence-availability protocols from SBU registry PICOs."""
import csv
import json
from pathlib import Path
from urllib.parse import quote
ROOT=Path(__file__).resolve().parents[1]
SRC=ROOT/'dist/api/v1/evidence-gaps'
def b(ja,en):return {"ja":ja,"en":en}
def build(source=SRC):
    raws={x["id"]:x for x in json.loads((source/"records.json").read_text())}
    picos=json.loads((source/"pico.json").read_text())
    tasks=[]
    with (ROOT/"provenance/sbu-endpoints.tsv").open(encoding="utf-8") as f:
        for num,row in enumerate(csv.reader(f,delimiter="\t"),2000):
            sid,dja,den,jt,et,jdef,edef,q=row
            raw=raws[sid];p=picos[sid]
            assert raw["source"]=="SBU" and raw["lang"]=="en" and raw["need"] in ("review","update") and p["outcomes"]
            pubq=f'({q}) AND ("1900/01/01"[dp] : "2026/12/09"[dp])'
            epq=f"({q}) AND FIRST_PDATE:[1900-01-01 TO 2026-12-09]"
            req="更新" if raw["need"]=="update" else "実施"
            ev="an updated review" if raw["need"]=="update" else "a review"
            tasks.append({"id":f"MS-S{num}","type":"B","origin":"project","difficulty":"advanced","status":"OPEN","checked":"2026-12-09","history":[],
                "title":b(f"{jt}を報告する独立標本はいくつあるか",f"{et}: how many independent samples report the specified aggregate endpoint?"),
                "disease":b(dja,den),"field":b("臨床疫学・エビデンス統合","Clinical epidemiology and evidence synthesis"),
                "background":b(f"スウェーデン保健医療技術評価・社会サービス評価庁（SBU）は{raw['date']}の登録で系統的レビューの{req}を求めた。この課題は、登録内容のうち指定した転帰に絞った公開文献の調査である。",
                                f"Sweden’s SBU registry listed the parent question as needing {ev} on {raw['date']}. This protocol audits availability of published aggregate evidence for one prespecified endpoint."),
                "definition":b(jdef+" 2026年12月9日までに公表された研究で、規定の転帰を数値として抽出できる独立標本数を求める。",edef+" In research published through 9 December 2026, count independent study samples that provide extractable aggregate values for this endpoint."),
                "formula":r"K=\left|\{g:\exists r\in g,\;E_r=1\}\right|,\qquad A=\frac{1}{N}\sum_{r=1}^{N}\mathbf{1}[a_r=b_r]",
                "assumptions":b("原著・補遺の公開集計値のみを使用。年齢・比較・尺度・期間が異なる場合は対象外として根拠を記録する。同じ施設・期間・登録番号から重なる標本を1単位にまとめる。標本の独立性が不明な報告は別に感度分析する。",
                                "Use public aggregate results in primary reports and supplements. Match the specified population, reference or comparator, scale and window. Link reports by trial registration, site and dates. Show sensitivity to uncertain cohort overlap."),
                "known":b(f"SBUの英語登録 {sid} と出典ページで、対象集団と登録転帰を確認できる。登録時点では、この課題独自の文献採否一覧と標本数は未検証。",
                         f"The source entry {sid} records its population and outcome domain. At registration the project-specific screening ledger and sample count remained unverified."),
                "gap":b("元のレビュー要請について、上記の評価時点・測定方法を満たす公開集計値が何件あるか。条件はMedSolveが定めたもので、現時点の臨床的有効性を判定するものではない。",
                        "How many independent sources supply this specific endpoint under the MedSolve window and measurement rule? The registry's request dates and the narrower protocol have distinct roles."),
                "criteria":b("PubMedとEurope PMCの検索式・実施日・エクスポートを固定。下記は開始用検索式で、同義語・表記揺れと引用追跡の手順を検索前に明記する。2人が独立に採否と数値を採取し、不一致を解決する。全文の表・図・ページ、分母または不確実性、標本対応表を含む台帳を第三者が再現。K=0なら「特定できず」、K=1なら「単一」、K≥2なら「複数」とし、アクセス不能と報告不足を明示する。",
                             "Freeze and archive PubMed and Europe PMC searches and execution dates. The links are starting queries; prespecify synonym expansion and citation tracing. Two reviewers independently screen and extract values and adjudicate discrepancies. A third reviewer reproduces a source-located ledger, denominators or uncertainty, and cohort linkage. Classify K=0 as none located, K=1 as single and K≥2 as multiple. Account for inaccessible reports and missing values."),
                "metrics":b("検索結果の重複除去後件数N、査読者の採否一致率A、評価可能な独立標本数K、不足理由ごとの件数。Kだけでエビデンス確実性を認定しない。",
                            "Deduplicated reports N, raw screener agreement A, independently extractable samples K, and counts by reason for missing evidence. K measures availability and does not grade certainty."),
                "verification":b("公開検証コードに検索結果ID一覧と抽出台帳を渡し、採否網羅性・数値・標本数を再計算。査読者は2人の独立抽出原票、全文位置、診療施設と標本の重複、検索漏れを点検。値が得られない場合も記録する。",
                                  "Run the published verifier on the deduplicated search IDs and extraction ledger. Review the original independent worksheets, public table locations, cohort overlap and completeness of retrieval. Record unextractable evidence explicitly."),
                "importance":b(f"{dja}に関して、既存研究のどの集計値が比較に使え、どこに報告の不足があるかを確認できる。",
                              f"Documents which aggregate measurements can support a review in {den} and which reporting gaps remain."),
                "sources":[{"title":f"{sid} — {raw['title']}","url":raw["url"]},{"title":"SBU open datasets and reuse terms (CC BY 4.0)","url":"https://www.sbu.se/sv/datasets/"}],
                "datasets":[{"name":"PubMed — protocol starting search through 2026-12-09","url":"https://pubmed.ncbi.nlm.nih.gov/?term="+quote(pubq,safe="")},{"name":"Europe PMC — protocol starting search through 2026-12-09","url":"https://europepmc.org/search?query="+quote(epq,safe="")}],
                "verificationCode":"verification/sbu_evidence_accounting.py","intakeSourceId":sid})
    assert len(tasks)==len({x["intakeSourceId"] for x in tasks})
    (ROOT/"catalog/sbu_aggregate_evidence.json").write_text(json.dumps(tasks,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(len(tasks),"protocols")
if __name__=="__main__":
    import sys
    build(Path(sys.argv[1]) if len(sys.argv)>1 else SRC)
