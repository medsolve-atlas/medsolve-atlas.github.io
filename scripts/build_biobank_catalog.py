"""Build each curated clinical endpoint once from a checked public metadata snapshot."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROV = ROOT / "provenance/biobank"
URL = "https://humandbs.dbcls.jp/files/hum0197/"
TERMS = "https://humandbs.dbcls.jp/en/guidelines/data-sharing-guidelines"
PAPER = "https://doi.org/10.1038/s41588-021-00931-x"
COHORTS = {"UKB": "UK Biobank", "UKB+FG": "UK Biobank + FinnGen"}
NOTES = {
    "CC": ("FinnGenのコードは結腸を指す。直腸を含む日本側の範囲との差を点検する。", "Compare the Finnish colon code with inclusion of rectal cancer in the Japanese endpoint."),
    "DN": ("欧州側コードは2型糖尿病の腎合併症を指す。糖尿病の型を揃えた層別結果の有無を確認する。","The European codes specify type 2 diabetes with renal complications. Check whether diabetes-type-specific estimates are available."),
    "Cat": ("フィンランドのコードは加齢性白内障に限る。日本側の選定年齢と病型を確認する。","The Finnish code specifies senile cataract. Compare its age and subtype restrictions with Japan’s endpoint."),
    "CHF": ("欧州の心不全コードが慢性を必須としているか点検する。","Check whether the European heart failure endpoint requires chronic disease."),
    "ILD": ("間質性肺疾患という集合に含む疾患を、双方のコードで突き合わせる。","Compare the component diseases covered by both interstitial lung disease definitions."),
    "PsV": ("欧州側の乾癬コードが尋常性乾癬に限定されるか点検する。","Check whether the European psoriasis codes restrict cases to plaque psoriasis."),
    "CD": ("フィンランドはアレルギー性接触皮膚炎を指定する。刺激性接触皮膚炎の扱いを確認する。", "The Finnish endpoint specifies allergic contact dermatitis. Check the treatment of irritant dermatitis."),
    "Urt": ("フィンランドはアレルギー性蕁麻疹を指定する。原因不明例の扱いを比較する。","The Finnish code specifies allergic urticaria. Compare how cases with an unknown trigger are classified."),
    "BP": ("欧州の腰痛と日本の背部痛の部位定義を照合する。","Compare the anatomical coverage of European low back pain and Japanese back pain."),
    "ChG": ("慢性糸球体腎炎と慢性腎症で対象がどの範囲まで重なるかを点検する。","Check the overlap between the chronic glomerulonephritis and chronic nephropathy definitions."),
    "CRF": ("欧州は慢性腎臓病を含む。腎不全の病期または透析で選別されたかを確認する。","The European coding includes chronic kidney disease. Check stage and dialysis restrictions."),
    "UP": ("フィンランドの女性性器脱に子宮脱以外が含まれるかを確認する。","Check whether the Finnish female genital prolapse endpoint includes sites other than the uterus."),
    "BT": ("脳腫瘍の良性・悪性の範囲を各集団の定義で点検する。","Check benign versus malignant brain tumour inclusion in each definition."),
    "Iri": ("欧州側は虹彩毛様体炎を含む。他のぶどう膜炎の部位への一般化を避ける。","The European coding includes iridocyclitis. Limit interpretation to the included sites of inflammation."),
    "HC": ("閉塞性・非閉塞性という心筋症の分類範囲を確認する。","Compare inclusion of obstructive and nonobstructive disease."),
    "HL": ("欧州の感音性・詳細不明の難聴と日本側の難聴の範囲を照合する。","Compare European sensorineural or unspecified hearing loss with the scope of the Japanese endpoint."),
    "SLE": ("コード化された全身性疾患と皮膚限局例の区別を確認する。","Check how the case definition distinguishes systemic and skin-limited disease."),
    "PrC": ("対照の性別と症例の診断・スクリーニングによる選択を明記する。","Document control sex and case ascertainment, including screening where recorded."),
    "UAP": ("安定狭心症または心筋梗塞を含む選定かを点検する。","Check whether stable angina or myocardial infarction are included in the endpoint."),
    "PE": ("妊娠可能な対照集団の定義と重症度分類を照合する。","Compare eligible pregnancy controls and severity definitions."),
}


def tr(ja, en):
    return {"ja":ja, "en":en}


def problem(r, m):
    b, e = r["discovery"], r["validation"]
    ja, en = r["ja"],r["en"]
    code, cohort = r["code"], COHORTS[e["cohort"]]
    codes = f"UKB {e['phecode']}" + (f" / FinnGen {e['finngen']}" if e['cohort']=="UKB+FG" else "")
    icd = r["bbj_icd10"]
    defn = f"BBJ ICD-10 {icd}" if icd else f"BBJ {b['label']}"
    bcase, ecase = f"{b['cases']:,}", f"{e['cases']:,}"
    caveat = NOTES.get(code, (
        f"日本側の定義（{defn}）と欧州側（{codes}）の症例および対照の選定を照合する。",
        f"Compare case and control ascertainment for the Japanese definition ({defn}) against {codes}."
    ))
    return dict(
        id=r["id"], type="B", origin="benchmark", difficulty="advanced", status="OPEN",
        checked=m["checked"],history=[], verificationCode="docs/check-biobank.py",
        title=tr(f"{ja}の遺伝的関連は日本と欧州で何本の染色体に再現するか",
                 f"For {en.lower()}, how many chromosome-level lead associations replicate from Japan to Europe?"),
        disease=tr(ja,en), field=tr("統計遺伝学","Statistical genetics"),
        background=tr(f"Sakaueらが発表した{ja}の集団別GWASを再解析する。日本側は{bcase}症例、欧州側（{cohort}）は{ecase}症例。各染色体で最も強い関連が別集団でも検出される割合を調べる。",
                      f"The atlas reports {bcase} Japanese cases and {ecase} European cases ({cohort}) for {en}. Determine how often each chromosome’s strongest eligible Japanese association transfers."),
        definition=tr(f"NHA000162の表現型{code}、v1のBBJとEURを固定する。BBJの各常染色体で適格な一塩基変異のp.valueが最小の1個を選ぶ。同率時は位置、REF、ALTの昇順。欧州で同じhg19位置・REF・ALTが照合でき、効果方向が一致し、両側p値のHolm補正値が0.05以下となる染色体数Rを求める。",
                      f"Fix phenotype {code}, v1 BBJ and EUR in NHA000162. Per autosome select the eligible BBJ SNP with lowest reported p.value, breaking ties by position, REF, ALT. Count chromosomes R with an exact hg19 position and allele match in Europe, agreeing effect sign, and a Holm-adjusted two-sided p-value ≤0.05."),
        formula=r"R=\sum_{c=1}^{22}\mathbf{1}\{M_c=1,\ \hat\beta_{J,c}\hat\beta_{E,c}>0,\ p^{\mathrm{Holm}}_{E,c}\le 0.05\}",
        assumptions=tr(f"GRCh37で非回文型の二アレルSNVを照合する。BBJでALT頻度0.01～0.99、補完精度0.8～1、有限かつ非ゼロの効果量と有効p値を要求。発見時に欧州データを参照しない。{caveat[0]}",
                       f"Use nonpalindromic biallelic SNVs on GRCh37, BBJ ALT frequency 0.01–0.99, imputation quality 0.8–1, finite nonzero effect and valid p. Select without consulting Europe. {caveat[1]}"),
        known=tr(f"対応する登録定義は{defn}と{codes}。BBJは対照{b['controls']:,}人、欧州は対照{e['controls']:,}人。原著は集団ごとの関連統計量を公開した。",
                 f"The release maps {defn} to {codes}, with {b['controls']:,} Japanese controls and {e['controls']:,} European controls. The paper provides cohort-specific association statistics."),
        gap=tr("MedSolve独自の事前固定手順に対する再現性監査。独立再実行済みの証明書は現時点で未登録。既報の関連の新規発見を意味しない。",
               "This project-defined retrospective replication benchmark awaits an independently reproduced certificate. It does not claim a novel disease association."),
        criteria=tr("22行の結果、両アーカイブのSHA-256、コードの版、採用・照合・再現の各件数を提出する。欠測はHolmの22検定族でp=1として残す。ゼロ件も有効。第三者が元データで完全一致を確認し、症例コード差を査読する。",
                    "Submit 22 chromosome rows, both archive digests, code revision and selection, coverage and replication counts. Retain missing values at p=1 in the 22-test Holm family. Zero replications is a valid outcome. Independent rerun and phenotype review are required."),
        metrics=tr("22本中のBBJ選択数、欧州照合数、方向一致かつHolm補正を通過した数R。各染色体の効果量とp値。", "BBJ leads, European matches and sign-concordant Holm discoveries R out of 22, plus per-chromosome effects and p-values."),
        verification=tr(f"参加者のPCで2個のZIPを取得し、Python 3.11以上で check-biobank.py {code} にBBJ、EURの順に元のファイル名を渡す。BBJを含むMETAは使用しない。公開済みの歴史的検証群のため盲検の予測試験ではない。",
                        f"On participant hardware run Python 3.11+ check-biobank.py {code} with the original BBJ then EUR ZIP paths. Reject the META file, which includes discovery participants. This is a historical, publicly observable holdout."),
        importance=tr(f"{ja}について、同一変異の関連が表現型定義や集団をまたいで再現する範囲を定量化する。照合欠落、検出力、連鎖不平衡の差を説明に含める。",f"Quantifies cross-cohort reproducibility for {en.lower()}. Interpret missing matches, limited power and linkage disequilibrium differences when explaining discordance."),
        sources=[
          {"title":"Sakaue, Kanai et al. A cross-population atlas of genetic associations for 220 human phenotypes (2021)","url":PAPER,"doi":m["doi"]},
          {"title":"PheWeb.jp phenotype and cohort crosswalk","url":m["atlas"]},
          {"title":"NBDC Human Database, unrestricted-access dataset NHA000162","url":m["dataset"]},
          {"title":"NBDC human data sharing guidelines, access and attribution","url":TERMS}],
        datasets=[{"name":f"BBJ discovery · {code} · {bcase} cases · v1 ZIP","url":b["url"]},
                  {"name":f"{cohort} validation · {code} · {ecase} cases · v1 ZIP","url":e["url"]},
                  {"name":"BBJ file and allele coding dictionary","url":URL+"Dictfile_BBJ.html"},
                  {"name":"European file and allele coding dictionary","url":URL+"Dictfile_EUR.html"}],
        benchmarkFamily="PheWeb.jp cross-cohort GWAS replication",
        inputAccess=tr("NHA000162の非制限公開ファイルを配布元から取得し、最新版か確認する。研究開発に利用し、個人特定・軍事利用・兵器開発を行わない。結果公開時は原著・NHA000162・提供元を明記する。MedSolveは集計ファイルを再配布しない。",
                       "Retrieve the current unrestricted NHA000162 archives at the source for research and development. Reidentification, military use and weapons development are prohibited. Credit the source group, paper, accession and NBDC when publishing results. MedSolve links the files without redistributing them."),
        endpointCode=code,
    )


def main():
    m = json.loads((PROV / "manifest.json").read_text())
    entries = [problem(r, m) for r in m["records"]]
    (ROOT / "catalog/biobank_replication.json").write_text(json.dumps(entries, ensure_ascii=False, indent=2)+"\n")
    print(len(entries), "project-defined benchmark problems")


if __name__ == "__main__":
    main()
