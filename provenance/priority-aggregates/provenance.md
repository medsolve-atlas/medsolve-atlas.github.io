# Historical patient and clinician priorities

On 9 December 2026 (Japan), MedSolve checked ten original ranked lists. They cover nine areas, with separate acute and recovery rankings for stroke. One Australian workshop convened in 2014 has its own method and overall top 20. The other nine lists used the James Lind Alliance partnership approach. The area, original rank, year, source URL, and exact dated PubMed search are supplied with every record.

The sample is purposive. Among 93 potential quantitative targets written for these lists, 68 have been included. Each has a distinct parent rank within its panel, a prespecified endpoint, a study population, a reconstruction rule and at least two relevant public bibliographic records. The 140 links to research records in the inputs point to PubMed or PubMed Central. A reference may be a review or another publication for the same cohort. At registration, compatibility of the exact estimand in two independently recruited cohorts is an open question.

We omitted 25 targets with weaker evidence for a closely relevant source, a difficult-to-establish comparator or denominator, or extensive additional eligibility work. We withheld other priorities outside the project's public aggregate scope. Counts cover the reviewed inputs and do not imply exhaustive coverage of the literature. Topics, papers, patient groups and clinical endpoints were selected and described individually. The publications do not attest that the proposed numerical problem is globally open today.

The structured data contain original bilingual research formulations, bibliographic references and links. The source tables, full papers, figures, abstracts and individual records are not redistributed. The sponsor's or publisher's terms apply to linked works. Readers should check access and reuse rights for each source they consult. A PubMed entry supplies public bibliographic information and may link to open full text. Treat a gated table as unavailable unless a permitted public copy exists.

The dated search is a reproducible discovery aid. At submission, archive the search date and returned identifier list, identify duplicate publications and recruitment cohorts, report study selection and preserve sufficient public locators for independent extraction. A single longitudinal paper, follow-up analysis or pooled analysis cannot be assumed to supply independent cohorts. Statistical significance, population-wide inference, treatment efficacy and clinical decisions are outside the arithmetic check.

## Rebuilding and checking

Keep `build_priority_questions.py`, `priority_targets.json` and `panels.json` in the same directory. Run `python3 build_priority_questions.py OUTPUT.json` to rebuild the catalog. Place the resulting JSON in the repository's catalog and `priority_aggregate.py` in dist/verification. Run `python3 priority_aggregate.py --self-test` to check all seven numerical modes. For a real submission, download the per-ID problem record and run `python3 priority_aggregate.py PROBLEM.json EXTRACTIONS.json`. Required extraction keys are described in the script. Distinct study-group keys do not certify independence. An independent reader must check recruitment overlap and each source table.

## 出典と判定範囲

順位は各調査を行った当時、その調査内で与えられたものです。2026年12月9日は順位と関連資料の確認日です。異なる順位表をまたいで順位を比較することはできません。MedSolveの68件は、臨床的な問いから公開集計で検証できる部分を選び、新たに定義した課題です。条件に合う独立した集団が見つからなかった場合は、確認できた範囲を部分成果として記録します。
