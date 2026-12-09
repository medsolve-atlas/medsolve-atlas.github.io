# 星形集団が一つの型にそろうまでの時間
## Exact absorption times on a star

2026-12-09　MedSolve 研究ノート。AIによる証明案。外部査読と先取性の確認は未了です。

Brewster らが PNAS Nexus で予想した式（9）を、任意の正整数 n について導きます。n は中心以外の個体数で、合計は N = n + 1 です。すべて異なる型から始め、親を一様に選んでその隣の一つを一様に置き換えます。型が変わらない更新も数えます。中立・突然変異なしの離散時間モデルです。患者データは使いません。

- Star.pdf の1〜2ページは日本語の図解と証明、3〜4ページは英語の証明、確率母関数、検算、文献です。
- Star.typ は編集用の原稿です。literature.md に原著と関連研究の照合範囲を記録しました。
- forward.py は型の個数ごとに順方向の状態をまとめ、吸収までの平均を分数で解きます。forward.json で各個体数の誤差と吸収確率を確認できます。
- distribution.py は各頂点の型を追って、初めてそろう時刻の確率と母関数の係数を分数で比較します。distribution.json は各条件の一致数、最短時刻の確率、50回を超える確率などの要約です。formula_mean は予想式からの値です。
- SHA256SUMS は上記ファイルのハッシュです。

## 検算の再現方法

展開先の star フォルダで以下を実行します。検算には Python 3.9 以降の標準ライブラリだけを使います。Python 3.12.16 で確認しました。通常モードで実行してください。最適化オプション -O は一部の検査を省略します。各スクリプトは同名の JSON を再生成します。

```sh
python3 forward.py
python3 distribution.py
```

平均は N = 2〜17 の16件、合計2,455の一時状態で調べ、各行で difference=0 となります。分布は N = 2〜8 の7通り、4種類の規則、時刻0〜50の51通りで、計1,428件が一致します。この数は比較回数です。N = 2 では一部の規則が重なり、到達不能な時刻の確率も検算に含めます。有限例の一致は補助的な検査です。任意の n についての根拠は本文の証明にあります。

## Reproducing the checks

Run the two commands above in this folder with standard, unoptimized Python. Each script rewrites its own JSON file and exits unsuccessfully on a discrepancy. Neither script needs network access or third-party packages. On systems with GNU coreutils, use `sha256sum -c SHA256SUMS` before and after running the scripts to compare bytes with the original files. Line endings may differ across platforms.

The mean check solves for expected transient visits from the forward process before evaluating the conjecture. All transition balances, absorption flux and comparisons are exact. The second check records the type at each named vertex, identifying states only up to relabeling of types. It compares first-hit probabilities to a truncated series from the derived generating function. Both tests are deterministic. They are computational checks of a mathematical argument, with no external referee or formal proof assistant involved.

For optional typesetting, use the Typst source with Python package typst 0.15.2, Noto Sans CJK JP, DejaVu Sans, Libertinus Serif and New Computer Modern Math. Compiling may change PDF metadata and its checksum.

```sh
python3 -c "import typst; typst.compile('Star.typ', output='recompiled.pdf')"
```
