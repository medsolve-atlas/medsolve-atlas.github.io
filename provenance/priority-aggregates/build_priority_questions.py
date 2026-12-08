"""Build a bilingual, scoped MedSolve catalog from manually reviewed priority targets."""
import json
from pathlib import Path
from urllib.parse import urlencode
import sys

ROOT = Path(__file__).resolve().parent
CHECKED = "2026-12-09"
def pair(en, ja):
    return {"en": en, "ja": ja}

def load(name):
    return json.loads((ROOT / name).read_text(encoding="utf-8"))

# Triplets: expression, description in English, description in Japanese.
METHOD = {
    "md": (r"D_s=\bar y_{1s}-\bar y_{0s}", "Use the first group minus the comparator in identical units. Separate endpoint means from changes, unadjusted from adjusted contrasts, and parallel from crossover designs.", "同一単位で第1群から対照群を引く。最終値と変化量、未調整値と調整値、並行群とクロスオーバー試験を分ける。"),
    "paired": (r"D_s=\bar y_{A,s}-\bar y_{B,s}", "Use paired measurements on the same people, in the order named. Give the complete-pair denominator. A contrast of marginal means from different responders is ineligible.", "記載した順に同じ参加者の対応する2時点の平均を引き、完全なペアの人数を示す。回答者の異なる2群の平均差は除く。"),
    "rd": (r"D_s=e_{1s}/n_{1s}-e_{0s}/n_{0s}", "Subtract the comparator event proportion from that in the first group. Keep event definition, follow-up, direction and denominator policy fixed. Report losses separately.", "同じイベント定義、追跡時点、符号、分母の方針を使い、第1群の発生割合から対照群の値を引く。追跡不能を別記する。"),
    "rate": (r"p_s=e_s/n_s", "Count units meeting the endpoint once and identify all eligible units in the denominator. Record loss to follow-up and separate complete observations from censored estimates.", "評価項目を満たした単位を一度だけ数え、適格分母を特定する。追跡不能を記録し、完全観測の割合と打ち切りを含む推定値を区別する。"),
    "corr": (r"z_s=\operatorname{arctanh}(r_s)", "Extract the Pearson correlation and paired sample count. Separate Spearman, adjusted and repeated-observation coefficients. Compare correlations on the Fisher scale when finite.", "Pearson相関とペア数を抽出する。順位相関、調整済み推定、反復測定の相関を分け、有限ならFisher変換上でも比較する。"),
    "accuracy": (r"(S_e,S_p)_s=(TP/(TP+FN),TN/(TN+FP))", "Reconstruct the reference-positive and reference-negative strata at one matching cutoff. Separate uninterpretable results, thresholds and verification methods.", "共通の閾値で参照基準陽性・陰性の各層を再構成する。判定不能例、閾値の違い、参照判定法の違いを区別する。"),
    "device": (r"(S_e,F)_s=(TP/(TP+FN),FP/t_{days})", "Count adjudicated events and false alarms over the published recording duration in days. Match event type, detector settings and validation design across reports.", "独立判定された発作数、誤報数、総記録日数を抽出する。比較では発作型、検出器設定、検証デザインをそろえる。"),
}

def make(row, panel):
    t = pair(row['english'],row['japanese'])
    paper = {"title":panel["title"],"url":panel["url"]}
    label, year, rank = panel["label"], panel["year"], row["rank"]
    formula, how_en, how_ja = METHOD[row['measure']]
    # Search is a discovery aid. The fixed seed set is retained even if terminology changes.
    disease_terms = " OR ".join('('+term+')' for term in panel['query'].split(';'))
    terms = " OR ".join('('+term+')' for term in row['search_terms'])
    search = "("+disease_terms+") AND ("+terms+') AND ("1900/01/01"[dp] : "2026/12/08"[dp])'
    search_url = "https://pubmed.ncbi.nlm.nih.gov/?"+urlencode({"term":search})
    src = [paper]
    if panel.get("doi"):
        src.append({"title":"Peer-reviewed priority-setting report","url":"https://doi.org/"+panel["doi"],"doi":panel["doi"]})
    src += row["readings"]
    return {
        "id":row["id"],"type":"B","origin":"project","difficulty":"advanced","status":"OPEN","checked":CHECKED,"history":[],
        "title":t,"disease":pair(panel['en'],panel['ja']),"field":pair("Clinical evidence synthesis","臨床エビデンス統合"),
        "background":pair(f"{label} placed the parent topic at rank {rank} in {year}. The measurement and comparison here are defined by MedSolve.",f"{year}年に「{label}」が親課題を第{rank}位に選んだ。ここで対象とする集計値と比較方法はMedSolveが定めた。"),
        "definition":pair(f"Reconstruct this endpoint from public aggregate reports: {t['en']}. Use the linked source pool and PubMed search through 8 December 2026. Screen study populations, extract comparable estimates and quantify the observed spread across separately recruited cohorts.",f"公開集計から「{t['ja']}」を再構成する。指定文献と2026年12月8日までのPubMed検索で対象集団を照合し、独立に募集された研究間の推定値の幅を求める。"),
        "formula":formula+r",\quad R_j=\max_s x_{sj}-\min_s x_{sj}",
        "assumptions":pair(how_en+" Do not combine distinct scales, horizons or overlapping samples.",how_ja+" 尺度、追跡時点が異なる場合や標本が重なる場合は統合しない。"),
        "known":pair("The priority list documents the historical ranking. The linked studies or reviews provide a starting pool of public reports for checking the specified endpoint. Trace review data back to the original study.","優先課題の原表で当時の順位を確認できる。関連研究・レビューを抽出候補とし、レビューの数値は元研究までたどる。"),
        "gap":pair("The cross-cohort reconstruction under the stated rules awaits an independently reviewed submission. The original clinical priority has not been reclassified on the basis of its historical rank.","この条件での研究間比較は独立査読待ちの公募課題である。親課題について現在の医学的な未解決性は未判定。"),
        "criteria":pair("Prespecify the exact matching rule, study unit, time and scale before extraction. Archive the search date, PMID list, inclusion decisions and recruitment links. Reconstruct each value from public aggregate inputs for at least two independent eligible cohorts and report within-stratum ranges. Otherwise file a partial result listing the missing fields or independent cohorts.","抽出前に照合規則・解析単位・時点・尺度を固定する。検索日、PMID一覧、採否、募集集団の対応を記録する。適合する独立2集団以上で公開集計から個別の値を再構成し、条件別の幅を示す。満たせない場合は不足項目または独立集団を記した部分成果とする。"),
        "metrics":pair("Report the number of independent cohorts, each reconstructed endpoint and the componentwise maximum minus minimum across matched cohorts. Preserve published precision and uncertainty; the range measures descriptive variation.","独立集団数、各集団の再構成値、条件がそろう集団間での各成分の最大値と最小値の差を示す。原報の精度と不確実性を記録する。幅は記述的なばらつきである。"),
        "importance":pair("Shows how consistently published evidence measures this patient- or clinician-prioritised outcome and identifies which comparisons can actually be reproduced.","当事者や臨床家が重視した問いについて、既存の集計値でどの比較を再現できるか明らかにする。"),
        "verification":pair("An independent reader checks denominators, scale, time, recruitment, losses, table or figure locators and stated uncertainty against the reports. Replay the arithmetic with verification/priority_aggregate.py. The result pertains to evidence consistency; it cannot determine treatment effectiveness.","独立者が原表・図の位置、分母、尺度、時点、募集元、欠測、不確実性を突合し、verification/priority_aggregate.pyで再計算する。判定対象は集計の再現性であり、個人に対する治療効果は判定しない。"),
        "sources":src,"datasets":[{"name":v["title"],"url":v["url"]} for v in row["readings"]]+[{"name":"PubMed · dated, topic-specific search","url":search_url}],
        "verificationCode":"verification/priority_aggregate.py",
        "prioritySource":{"panel":label,"rank":rank,"year":year,"rankScope":"panel-specific","clinicalOpenStatus":"not reassessed","sourceChecked":CHECKED,"measure":row['measure']}
    }

def main():
    inputs, panels = load("priority_targets.json"), load("panels.json")
    rows = [make(row,panels[row['panel']]) for row in inputs]
    assert len({v['id'] for v in rows}) == len(rows) == len({(v['panel'],v['rank']) for v in inputs})
    out = Path(sys.argv[1]) if len(sys.argv)>1 else ROOT/'priority_questions.json'
    out.write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')

if __name__ == "__main__":
    main()
