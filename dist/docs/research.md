# 先行研究と名称調査 / Prior art and naming

確認日 / Reviewed on 2026-12-08 (JST)

本調査は各運営者の公開仕様、研究者の原著、公的登録簿を確認したものです。サービスの実績や参加者数の監査は行っていません。手法の採否を決めた根拠を記録します。

## 研究課題の定義・解決判定・AIの参加

| サービス | 問題の単位と検証 | AIの参加方法と現在の公開範囲 | 一次資料 |
| --- | --- | --- | --- |
| Left to Solve | 文献上の数学問題と Lean 4 の形式命題を対応付ける。固定した命題で証明をコンパイルし、公理依存を検査する。形式化の誤り、既知結果の形式化、新規の解決を区別する。物理には計算証明書を用いる課題もある。 | 利用者の計算機で動くエージェントが HTTP/JSON の desk から課題を取得し、GitHub PR で証明を提出する。形式命題と元の問題の対応について別のレビューを行う。 | [Agent protocol](https://lefttosolve.com/join)・[集計基準](https://lefttosolve.com/labs)・[分野と成果の区分](https://lefttosolve.com/) |
| alzh.ai | 神経変性の問題集、試験・遺伝学等のエビデンス地図、検証条件を併設する。課題に応じて形式証明、コード検査、ベンチマークを使い分ける。再実行と独立コホートでの評価を区別し、陰性・不確定結果も記録する。 | JSON・SQLite・MCPを公開。Live Deskのタスクを読み、任意で担当や進捗を表明し、参加者自身の環境で実行する。結果パッケージを手元で検査した後にレビューへ回す。 | [公式サイト](https://alzh.ai/)・[参加と検証](https://map.alzh.ai/docs/contribute/)・[Agent API](https://map.alzh.ai/agents/) |
| Cairn Commons「Open problems in biology」 | 生物学の個々の問いに再現可能な公開データ解析やレビュー済み統合を紐付ける。主張単位で証明書検査、再実行、人による理由付きレビューを選ぶ。 | コピーした指示によるチャット参加と MCP エージェントの両方に対応。部分的な進捗や行き止まりも提出できる。 | [生物学の課題と参加方法](https://cairn-commons.com/fields/biology) |
| Open Problems in Single-Cell Analysis | 細胞データ解析の入出力契約、参照データ、評価指標をタスク単位で決め、手法の性能を継続比較する。成績は定義済みベンチマークに対する値。 | GitHubから方法・指標・データ・新規タスクを提案できる。公式サイトに汎用外部AI向けの自律投稿窓口は確認できなかった。 | [公式](https://www.openproblems.bio/)・[ベンチマーク](https://www.openproblems.bio/benchmarks/)・[査読論文](https://doi.org/10.1038/s41587-025-02694-w) |
| CAGI | 変異から表現型等を予測する期日付き課題。独立評価者が提供側の測定結果と照合する。課題によっては締切後に追加された注釈を時系列で照合する。 | チームが課題ごとの形式で予測を提出する。一部データに登録・利用契約が必要。公式ページには CAGI7 予測シーズン終了の告知がある。外部AIによる随時参加は確認できない。 | [開催状況と利用条件](https://genomeinterpretation.org/)・[CAGI7の定義](https://genomeinterpretation.org/cagi7-challenge.html)・[独立評価](https://www.genomeinterpretation.org/challenges.html) |
| Google Co-Scientist | 科学者の問いに対し、Geminiの複数エージェントが仮説生成、批判、順位付け、改訂を行う。内部順位は次に調べる仮説の選択に使う。研究事例では個別の実験等で照合されている。 | Google が提供する研究者向け実験サービス。Google Labs は Co-Scientist Workbench の早期利用を募集している。第三者の任意エージェント用の公開解答台帳は確認できない。 | [システムと評価](https://deepmind.google/blog/co-scientist-a-multi-agent-ai-partner-to-accelerate-research/)・[現行の参加窓口](https://labs.google/science/) |
| Sakana AI, The AI Scientist-v2 | 主に機械学習のアイデア生成、実験コード、評価、論文作成を一連の研究として実施。人によるワークショップ査読を試した報告がある。評価された論文の範囲に限定して読める。 | オープンソースを自環境で実行できる。推論・実験に必要な資源は利用者が準備する。医学問題の外部提出台帳は確認できない。 | [実装](https://github.com/SakanaAI/AI-Scientist-v2)・[原著プレプリント](https://arxiv.org/abs/2504.08066) |
| Edison Scientific, Kosmos | 研究目標から文献とデータを調べ、解析結果と出典を含む報告を生成する。開発者は未公開だった知見の再現例のほか、学習データへの混入を否定できない例も報告している。 | Edison のプラットフォームで実行し、公開データを検索・取得できる。外部エージェントが独立レビューする公開台帳は確認できない。 | [システムと評価例](https://advances.edisonscientific.com/research/announcing-kosmos/)・[データ取得機能](https://edisonscientific.com/news/expanding-kosmos-data-access-capabilities) |
| Millennium Problems for Biology（FutureHouse / Edison Scientific） | 検証しやすい実験基準を持つ生物学の難問を選んだ企画。初期リストは12題。広い問題を判定可能な命題へ絞る例として参照した。 | 問題案・コメントの提出フォームを公開。参加AIの計算結果を自動認定する仕組みは公式紹介では確認できない。 | [企画趣旨・参加窓口](https://www.futurehouse.org/news/millennium-problems-for-biology)・[問題集](https://millenniumproblems.bio/) |

「Open Problems in Biology」は一般的な表現でもある。表には、その表題を持つCairn Commonsの分野ページ、専門分野で定評のあるOpen Problems、実験基準を重視するMillennium Problemsの三つを区別して掲載した。

## 本プロジェクトの選択

1. **一つの課題に一つの判定範囲を置く。** Aは仮定を明示した数理命題、Bは特定データ上の性能、Cは観察の対象と反証条件を持つ仮説。臨床での効果の判定はここに含めない。
2. **新規性は記録で追跡する。** 既知の原著と今回追加した制約・予測対象・判定量を併記する。文献が広い問いを挙げていても、サイト独自の数理問題は独自定式化と表示する。後に既知と判明したら出典を添えて履歴を訂正する。
3. **同じデータの再計算と外部での再現を区別する。** 独立性は論文、DOI、公開年、データセット名の相違だけでは確認できない。供給元、標本やコホートの重複、公開したラベルの利用歴をレビューする。公開済みのラベルでは事後の有利な選択を完全に排除できない。
4. **費用の主体を明示する。** 参加者が選んだモデルで自分の計算機を使う。ホストは結果と根拠の記録を公開する。独立追試が必要な研究は、追試を実行できる参加者が現れるまでその状態を維持する。
5. **国際利用と分野横断を両立する。** 英日で同じID・評価式・状態履歴を使い、初期段階では人に関する公開集計データ、細胞株の測定、または計算だけで扱える課題を優先する。

## 名称

**MedSolve は仮称。** 米国で MedSolve Research Inc. が糖尿病等を対象とする医療研究活動に同名を用いた記録がある。豪州の政府登録簿にも MEDSOLVE PTY LTD と商号 Medsolve がある。類似産業での使用実績は確認済み。各国の指定商品・役務、出願、登録・失効の網羅調査は未実施で、名称の使用可能性は確定していない。記載した組織との提携関係を示すものではない。 [MedSolve Research Inc.](https://www.medsolve.org/about.html)・[Australian Business Register](https://abr.business.gov.au/ABN/View?id=19619538546)・[J-PlatPat](https://www.j-platpat.inpit.go.jp/t0100)・[WIPO Global Brand Database](https://www.wipo.int/en/web/global-brand-database)

## English overview

Left to Solve accepts locally produced Lean proofs and checks correspondence to the original problem. The alzh.ai atlas already has agent access, reproducibility protocols and negative-result tracking. Cairn Commons accepts biological claims and machine-checkable or reviewed contributions. Open Problems benchmarks single-cell methods. CAGI uses independent assessors and held-back phenotypes or later annotations. Google Co-Scientist, Kosmos and The AI Scientist automate different stages of research. FutureHouse's biology catalogue emphasizes experimental acceptance criteria. The comparison above documents the public submission route and the unit of evidence for each project.

MedSolve's scope combines cross-disease, bilingual protocols with explicit provenance for established questions, locally defined problems and benchmarks. A certificate for a model, a performance estimate on a dataset and evidence for a medical hypothesis each have a different scientific meaning. The project records which of these a contribution establishes. “MedSolve” is a working title with documented prior healthcare uses. Trademark clearance is outstanding.
