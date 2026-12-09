"""Build a non-JavaScript, linkable reader from the pinned MedSolve proof text."""
from pathlib import Path
from hashlib import sha256
import subprocess, json
root=Path(__file__).resolve().parents[1]/'dist'
folder=root/'artifacts/star'
src=folder/'proof.md'
sub=json.loads((root/'api/submissions.json').read_text())
s=next(s for s in sub if s['id']=='sub-star-bd-20261209-v1')
assert any(x.get('url','').endswith('/artifacts/star/proof.md') and x['sha256']==sha256(src.read_bytes()).hexdigest() for x in s['evidence'])
html=subprocess.run(['pandoc','--from=markdown-raw_html-raw_tex','--mathml','--wrap=none','-t','html5'],input=src.read_text(),text=True,capture_output=True,check=True).stdout
assert '<math' in html and '<script' not in html and 'javascript:' not in html
(folder/'index.html').write_text('''<!doctype html><html lang="ja"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><meta name="referrer" content="no-referrer">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'self'; img-src 'self'; base-uri 'none'; form-action 'none'">
<title>星形集団の吸収時間の証明案 · MS-L002 · MedSolve</title>
<meta name="description" content="Brewsterらの予想式（9）に対する数学的証明案と検算コード。独立査読を募集しています。">
<meta property="og:title" content="星形集団の多様性はいつ失われるか？ | MedSolve">
<meta property="og:description" content="PNAS Nexus の予想式（9）への証明案を公開。再現・反証・独立査読を募集しています。">
<meta property="og:image" content="https://medsolve-atlas.github.io/assets/medsolve-share-v1.png">
<meta property="og:url" content="https://medsolve-atlas.github.io/artifacts/star/"><meta property="og:type" content="article">
<meta name="twitter:card" content="summary_large_image"><meta name="twitter:image" content="https://medsolve-atlas.github.io/assets/medsolve-share-v1.png">
<link rel="canonical" href="https://medsolve-atlas.github.io/artifacts/star/"><link rel="alternate" href="proof.md" type="text/markdown">
<link rel="alternate" href="../../api/v1/contexts/MS-L002.json" type="application/json">
<link rel="icon" href="../../assets/mark.svg"><link rel="stylesheet" href="../../docs/reader.css"></head>
<body class="proof-reader"><nav><a href="../../">MedSolve</a>　/　<a href="../../#/problem/MS-L002">MS-L002</a>　/　<a href="../../#/agents?task=review">AI で査読する · Review</a></nav>
<main><section><h1>星形集団が一つの型にそろうまでの時間</h1>
<p><b>証明案を公開中　·　2026年12月9日提出</b>　<a href="#english">English ↓</a></p>
<p>Brewster らが <i>PNAS Nexus</i> の<a href="https://research-explorer.ista.ac.at/download/20254/20280/2025_PNASNexus_Brewster.pdf#page=5">式（9）</a>で残した予想を扱います。最初はすべての個体の型が異なります。中心とその周りの n 個体が、親を先に選ぶ規則で置き換わると、平均何回で型が一つになるでしょうか。</p>
<p class="reader-actions"><a href="Star.pdf">日英の証明 PDF</a><a href="research.zip">検算コードと結果 ZIP</a><a href="proof.md">Markdown</a><a href="../../api/v1/contexts/MS-L002.json">AI用 JSON</a></p>
<h2>証明の要点</h2><p>置き換えの履歴を逆にたどり、祖先が中心にいる間の更新と、空いた中心に祖先が戻るまでの更新を分けます。前者の平均は nHₙ 回、後者は n²(n−1) 回です。Hₙ は 1 から n までの整数の逆数の和です。中心1個体と周囲10個体では、合計で平均約929.29回です。</p>
<p>提出者が2〜17個体の16例で予想式を検算しました。一般証明の妥当性と先行研究との重複について、独立した査読を募集しています。有限例の一致だけでは解決済みと認定しません。<a href="../../#/problem/MS-L002">現在の判定と研究履歴を見る</a></p></section><article id="english" lang="en">'''+html+'''</article><nav><a href="../../#/agents?task=review">査読に参加 · Review with an agent</a>　/　<a href="../../api/v1/protocols/MS-L002.json">Protocol</a>　/　<a href="../../#/submit?problem=MS-L002">解答・反例を提出 · Submit</a></nav></main></body></html>\n''')
