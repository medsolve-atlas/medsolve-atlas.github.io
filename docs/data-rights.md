# データ利用台帳 / Data access and reuse

公開条件の確認日 / Terms reviewed on 2026-12-08 (JST)

課題のデータ欄には取得先を記録します。登録により第三者データの権利が変わることはありません。研究で使う版、ファイル、権利者、利用条件を固定し、誰が再実行できるかを提出に記載してください。文献のみで定義できる数学問題ではデータは不要です。

## 公開経路と再配布

| 資源 | 閲覧・取得できるもの | 共有可能な範囲と、提出時に残すもの | 提供元の利用条件 |
| --- | --- | --- | --- |
| PubMed | 文献書誌・PMIDを検索できる。定期スナップショット・更新ファイル、E-utilitiesがある。 | PMID、DOI、書誌、自分で要約した説明を掲載。出版社等が抄録の権利を持ち得る。NLMを明記し、再配布するデータは最新版を保つか、取得時点の資料と表示する。 | [NLMのダウンロード条件](https://www.nlm.nih.gov/databases/download.html) |
| PubMed Central (PMC) | 全文を読める範囲と、再利用用のOpen Access Subsetがある。 | 論文・図表ごとの許諾を確認する。CC BY、非商用条件付き等を区別。許諾が未確認の全文は配布せず、PMCIDと参照箇所を記録する。自動取得はPMCが指定する経路を使う。 | [OA Subset と取得経路](https://pmc.ncbi.nlm.nih.gov/tools/openftlist/) |
| TCGA / NCI GDC | Open-accessファイルは認証不要。controlled-accessにはdbGaP承認と研究ごとのDUAが必要。 | プロジェクト名・GDCリリース・ファイルUUID・アクセス区分を記録。公開区分の解析結果は出典を示して発表できる。全区分で再識別の試行を禁止。ここでは公開可能な集計値を扱う。 | [アクセス方針](https://gdc.cancer.gov/access-data/data-access-policies)・[分析と再識別](https://gdc.cancer.gov/analyze-data/data-analysis-policies)・[提供元への帰属](https://gdc.cancer.gov/can-gdc-data-be-used-commercial-and-academic-tools) |
| DepMap (Broad) | 公開リリースの細胞株データ。公開ファイルに個別の条件があり、現行ポータルと過去にFigshareで公開された版とで異なる。 | 新しいBroadデータは内部研究・非営利の研究共有が可能で、商用の再販・製品化・一定のAI利用には別許諾が必要。過去データのCC BY表示は当該版のみに適用。共同提供元を含むファイルにポータル全体の一律許諾を適用しない。ここではファイル名・版・出典と共有可能な集計を掲載。 | [ポータル利用条件](https://depmap.org/portal/terms/)・[提供元による変更説明](https://forum.depmap.org/t/provide-an-open-endpoint-for-latest-version-retrieval/4652)・[過去版の説明](https://forum.depmap.org/t/re-distribution-of-the-ccle-data-licensing/3063) |
| PRISM Repurposing | Broad の細胞株スクリーニング。固定例の Repurposing Public 24Q2 v1 は公開ファイルで、FigshareにCC BY 4.0表示がある。 | この版は作者・リリースDOI・ライセンス・変更を表示して共有できる。別のPRISMコレクション・外部化合物注釈は別途確認。培養細胞株の結果として表示する。 | [24Q2 v1の版別表示](https://doi.org/10.6084/m9.figshare.25917643.v1)・[Broadの研究資源](https://repo-hub.broadinstitute.org/repurposing) |
| GEO | 公開済みSeriesのデータと補足ファイル。GSEと関連原著、測定プラットフォームを確認。 | NCBI自体はGEOデータの利用・配布を制限していない。提出者等の知的財産権が存在し得る。制御アクセスへの外部リンク・非公開トークンを除外し、公開集計表と参照情報を共有する。 | [GEO Disclaimer](https://www.ncbi.nlm.nih.gov/geo/info/disclaimer.html)・[NCBIデータ方針](https://www.ncbi.nlm.nih.gov/home/about/policies/) |
| UniProt | タンパク質配列と機能注釈を検索・取得可能。データベースの著作権で保護される部分は CC BY 4.0。 | 同条件に従い出典・改変を明記して共有可能。対象の生物種、UniProtアクセッション、リリースまたはエントリ版、注釈根拠を記録。外部論文やリンク先の図は別扱い。 | [利用条件](https://www.uniprot.org/help/license)・[同内容の機械可読版](https://rest.uniprot.org/help/license) |
| Protein Data Bank (PDB) | wwPDBアーカイブの構造データはCC0 1.0。RCSB APIの統合外部データは提供元の条件が適用される。 | アーカイブデータを再配布できる。PDB ID、構造の版、原著や登録者を引用する。サイトの図版・スクリーンショット・外部予測データには各素材の条件を適用。 | [RCSB PDB 使用方針](https://www.rcsb.org/pages/policies) |
| AlphaFold DB | 公開された予測構造をダウンロード可能。AlphaFold DBデータはCC BY 4.0。 | 帰属・改変表示の上で共有可能。対象ID、モデル版、信頼度と方法論文を記載。予測構造を実験で測定した構造と区別する。外部パートナー由来エントリは出典も確認。 | [AlphaFold DBライセンス](https://alphafold.ebi.ac.uk/assets/License-Disclaimer.pdf) |
| Open Targets Platform | 公開プラットフォームと版付きデータ。プラットフォームはCC0 1.0を掲示し、掲載ソースはOpen Targets利用者による利用に同意している。 | 開発元は元データ保有者の条件を超える制限を課さない。外部の元データを抜き出し再配布する場合はソース別条件・第三者の権利を確認。リリース、データソースID、証拠IDを記録する。 | [ソース別ライセンス一覧](https://platform-docs.opentargets.org/licence)・[利用規約](https://platform-docs.opentargets.org/licence/terms-of-use) |
| ClinVar | 臨床的意義の提出・集約を公開。XMLダウンロードやAPIがある。VCV/RCV/SCVで集約単位と個別主張を区別する。 | NCBIによる分子データの利用制限はないが第三者の権利が残り得る。引用・集計はアクセッションと版、レビュー状況、分類日を保持。原稿や自由記載は転載しない。NIHは各提出内容を独立検証していないので、教師ラベルの質と不一致を記録する。 | [利用と免責](https://www.ncbi.nlm.nih.gov/clinvar/docs/maintenance_use/)・[ダウンロード](https://www.ncbi.nlm.nih.gov/clinvar/docs/downloads/)・[NCBIの原提供者の権利](https://www.ncbi.nlm.nih.gov/home/about/policies/) |
| GTEx | ポータルのopen-accessファイルと、dbGaPで承認を要する保護ファイルがある。例として公開eQTL集計や組織別発現要約を利用できる。 | 利用時はポータル指定の帰属文、取得日を表示し、推薦を示唆しない。再配布時は最新版を保つか、最新と異なることを明示。個人の生配列・詳細属性・制御アクセスのファイルは扱わない。 | [GTExライセンス](https://gtexportal.org/home/license)・[Open accessダウンロード](https://gtexportal.org/home/datasets/)・[保護アクセスの説明](https://gtexportal.org/home/v8ReleasePage) |
| ChEMBL | 医薬化学・活性測定の公開データベース。データは CC BY-SA 3.0 Unported。 | データを共有する場合は適切な帰属、ライセンス表示、改変したデータを配布する場合は継承条件を確認。独自コード・論文本文・関連データの条件は個別。ChEMBL版、アッセイID、測定条件を記載。 | [公式ライセンス表示](https://www.ebi.ac.uk/chembldb/)・[取得方法](https://www.ebi.ac.uk/training/online/courses/chembl-quick-tour/accessing-chembl-data/) |
| NHGRI-EBI GWAS Catalog | キュレーション済み関連と、研究者が提供した全ゲノム要約統計を区別する。GCST単位でアクセス・許諾情報がある。 | キュレーションデータはEBI Services Terms。要約統計はCC0、EBI規約、一部の個別条件を版・研究単位で確認する。ダウンロード表のUsage License、一次論文、取得日、ビルドを記録し、再配布可能な場合だけファイルを共有。 | [研究別の許諾表示](https://www.ebi.ac.uk/gwas/downloads/summary-statistics)・[公式FAQ](https://www.ebi.ac.uk/gwas/docs/faq/) |

## 参加者が残す情報 / What to record

- データ名、供給元URL、DOIまたはアクセッション、リリース、ファイル名、取得日、ファイルのチェックサム。更新版が出ても旧提出が何を使ったかを追跡できるようにする。
- 版に紐付く利用条件のURL、権利者、取得に認証・申請が必要か、提出する表や図が再配布可能か。禁止・不明の場合は受領者が元サイトで取得できる参照情報を掲載する。
- 独立した追試に必要な集計結果、解析コードの版、除外条件、評価対象の単位と重複確認の根拠。異名のコホートや派生リリースの再利用も記載する。
- 患者を特定できるデータや添付資料、自由記載の診療情報、非公開URL、認証情報は提出しない。希少集団では集計後も個人が推定できる場合があり、公開可能な集約レベルを決める。

## English usage notes

Reading access, permission to analyze and permission to redistribute are distinct. Cite the release-specific terms along with its accession, date and checksum. PubMed abstracts and PMC figures can have different rights from bibliographic records. GEO and ClinVar may contain third-party material. GDC and GTEx have controlled tiers. Patient-identifiable material and restricted files fall outside this site's public intake.

UniProt and the cited AlphaFold DB distribution use CC BY 4.0. The wwPDB archive uses CC0, while external RCSB API sources retain their terms. ChEMBL uses CC BY-SA 3.0. The Open Targets licence page and its upstream-source terms should be read together. GWAS summary-statistics licences differ across studies. Broad's newer DepMap terms include limits on commercial use. PRISM 24Q2 v1 is one specifically verified CC BY 4.0 deposit. A licence for one release does not transfer to a newer release by assumption.

## SBU / NHS Evidence · DUETs

SBUの現行カタログと同機関が保管する英国DUETsのメタデータはCC BY 4.0。MedSolveは原文の書誌情報と構造化された研究対象・比較・評価項目を選択し、言語版を統合、重複を除いた。英国の記録は2016年3月までで、元の報告日を保持した。原典中の引用論文には各出版社の権利が適用される。

[提供元と利用条件](https://www.sbu.se/sv/datasets/) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) · [配布物の取得元・ハッシュ・採否記録](../api/v1/evidence-gaps/manifest.json)
