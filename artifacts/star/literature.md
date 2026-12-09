# 原著と先行研究の確認記録

調査日　2026年12月9日

## 原著が残した問い

D. A. Brewster, J. Svoboda, D. Roscow, K. Chatterjee, J. Tkadlec and M. A. Nowak (2025). [Maintaining diversity in structured populations](https://doi.org/10.1093/pnasnexus/pgaf252). PNAS Nexus 4(8), pgaf252.

- [掲載版1〜2ページ](https://research-explorer.ista.ac.at/download/20254/20280/2025_PNASNexus_Brewster.pdf#page=2) で、全個体の初期の型が異なること、中立性、親を先に選ぶ更新規則、吸収時間の定義を確認しました。
- [5ページの式（9）](https://research-explorer.ista.ac.at/download/20254/20280/2025_PNASNexus_Brewster.pdf#page=5) は星形グラフの出生先行過程の予想です。原著の n は外側の頂点数です。総頂点数は N = n + 1 です。
- [7ページの考察](https://research-explorer.ista.ac.at/download/20254/20280/2025_PNASNexus_Brewster.pdf#page=7) で著者は、3乗オーダーの結果と、証明が残る厳密式を区別しています。補足資料の第5.1節も照合しました。
- 原著にすでにあるのは予想式です。本ノートの検討対象はその一般証明、向きの確率を変えた場合の平均、吸収時刻の確率母関数です。

## 用いた理論と近い研究

- B. Allen and A. McAvoy (2024). [The coalescent in finite populations with arbitrary, fixed structure](https://doi.org/10.1016/j.tpb.2024.06.004). Theoretical Population Biology 158, 150–169. 定理3.1の祖先写像による双対性は既知です。本ノートでは今回必要な有限時間の議論を直接示し、星形に特有の合流と待ち時間を計算しました。
- I. Ben-Ari et al. (2021). [完全二部グラフ上の投票者モデルの準定常分布に関する研究](https://alea.impa.br/articles/v18/18-19.pdf). ALEA 18, 421–437. 星形も扱う先行研究です。条件付きの準定常分布と、今回の全頂点が別々の型で始まる場合の平均は別の量です。
- [Mixed updating in structured populations](https://doi.org/10.1371/journal.pcbi.1014829) は複数の更新規則を扱います。単一変異個体からの固定に関する結果と、全員が異なる型で始まる集団の吸収時間とを区別しました。
- [Emergent Mind の問題ページ](https://www.emergentmind.com/open-problems/exact-absorption-time-star-bd-conjecture) は探索の手掛かりです。予想の根拠には上記の原著を用いました。

## 後続研究の探索範囲

原著名と exact absorption time、star graph、birth-death、Moran process、consensus time、invasion process、coalescing random walks などを組み合わせて検索しました。下記は [OpenAlex の被引用検索](https://api.openalex.org/works?filter=cites:W4413186912) で取得した7件の題名と要旨を確認した記録です。[Europe PMC](https://www.ebi.ac.uk/europepmc/webservices/rest/MED/40838023/citations?format=json) の被引用情報も照合しました。プレプリントを含みます。

1. [The effect of the fitness gradient on fixation probability](https://doi.org/10.1038/s41467-026-71777-2) (2026)
2. [A voter-model representation of the multi-allelic Moran process: Exact stationary distributions and diversity thresholds from well-mixed populations to complex networks](https://doi.org/10.1016/j.jtbi.2026.112517) (2026)
3. [Mixed updating in structured populations](https://doi.org/10.1371/journal.pcbi.1014829) (2026)
4. [Population structure amplifies mutation load](https://doi.org/10.1101/2025.09.04.674237) (2025)
5. [Fixation location in structured populations](https://doi.org/10.48550/arxiv.2605.26411) (2026)
6. [Replacers and their evolutionary stability in the Moran process on graphs](https://doi.org/10.48550/arxiv.2608.06552) (2026)
7. [Fixation probability on metapopulations with asymmetric migration](https://doi.org/10.64898/2026.12.01.770485) (2026)

この範囲では式（9）の一般証明を既に公表した文献を特定できませんでした。全件の全文調査は行っていません。引用のない別分野の論文、未収録の文献、未公開の研究は漏れ得ます。世界初との主張はしません。
