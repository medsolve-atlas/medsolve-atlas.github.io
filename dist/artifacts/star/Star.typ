#set document(title: "星形集団が一つの型にそろうまでの時間 | Exact absorption times on a star", author: "MedSolve · AI-assisted research note")
#let ink=rgb("#132e43")
#let teal=rgb("#086b64")
#let muted=rgb("#4b6170")
#let rule=rgb("#c6d8db")
#let mint=rgb("#e8f5f0")
#let sans=("DejaVu Sans", "Noto Sans CJK JP")
#let jp="Noto Sans CJK JP"
#let mini(body)=text(font:sans,size:8.4pt,weight:"medium",fill:muted,body)
#set page(paper:"a4",margin:(left:21mm,right:21mm,top:22mm,bottom:21mm),
 header:context [#mini[*MEDSOLVE*   /   MATHEMATICAL BIOLOGY] #h(1fr) #mini[RESEARCH NOTE    ·    09 DEC 2026] #v(1.7mm)#line(length:100%,stroke:.55pt+rule)],
 footer:context [#line(length:100%,stroke:.55pt+rule)#v(1.5mm)#mini[AI-assisted draft   /   Not peer reviewed] #h(1fr) #mini[STAR   ·   #counter(page).display("1") / 4]])
#set text(font:jp,lang:"ja",size:11.8pt,fill:ink)
#set par(leading: .77em,spacing:.89em)
#show math.equation: set text(font:"New Computer Modern Math", weight:"regular")
#show math.equation.where(block:true): set block(above: .78em,below:.78em)
#let kicker(s)=block(below:7pt)[#text(font:sans,size:9pt,fill:teal,weight:"bold",tracking:.65pt,s)]
#let title(s)=block(below:11pt)[#text(font:sans,size:21pt,weight:"bold",s)]
#let section(s)=block(above:13pt,below:5pt)[#text(font:sans,size:12.3pt,fill:teal,weight:"bold",s)]
#let tint(body)=block(width:100%,fill:mint,inset:(x:12pt,y:10pt),radius:4pt,body)
#let url(a,b)=link(a,text(fill:teal,b))
#let star(marked,center)=box(width:94pt,height:88pt,{
 let r=33pt
 let C=(46pt,43pt)
 let pts=range(6).map(i=>(46pt+r*calc.cos(i*60deg - 90deg),43pt+r*calc.sin(i*60deg - 90deg)))
 for pt in pts {place(top+left,line(start:C,end:pt,stroke:1.15pt+rgb("#aec7cb")))}
 for (i,pt) in pts.enumerate() {
  place(top+left,dx:pt.at(0)-5pt,dy:pt.at(1)-5pt,circle(radius:5pt,stroke:1.05pt+teal,fill:if i in marked {teal}else{white}))
 }
 place(top+left,dx:40pt,dy:37pt,circle(radius:6pt,stroke:1.2pt+ink,fill:if center {ink}else{white}))
})
#kicker[01   /   問題と結論]
#title[星形集団が一つの型にそろうまでの時間]
Brewster らは2025年、星形に接続した集団で多様性が失われるまでの平均時間が、個体数の3乗のオーダーで増えることを示した。原著5ページの式（9）では正確な平均を予想し、7ページでその証明を今後の課題に挙げた。本稿では、祖先が合流するまでの待ち時間を数えて、この予想を証明する。

#section[集団のルール]
中心が1個体、周りの「葉」が $n$ 個体で、合計は $N=n+1$。各葉は中心とだけつながる。最初は全員の型が違う。毎回、全員から等確率で親を1個体選び、隣から等確率で選んだ1個体を親のコピーで置き換える。同じ型どうしの置き換えも1回と数える。どの型にも有利・不利はなく、突然変異はない。

#tint[
 *結論*　全員が同じ型になるまでの更新回数を $T$ とする。任意の整数 $n>=1$ で
 #text(size:13.4pt)[$ EE[T] = n^3 - n^2 + n H_n, quad H_n=sum_(k=1)^n 1/k . $]
 例として中心1個体、葉10個体なら、平均は約 *929.29回* となる。
]
#section[なぜ時間を逆向きにたどると簡単になるのか]
コピーされた側の祖先を、コピー元に移して考える。同じ場所に来た祖先は一つにまとめる。中心に祖先がいるときだけ、次の1回で二つの系統が合流できる。祖先がどの葉にいるのかは、葉を等確率で選ぶため区別しなくてよい。
#block(above:6pt,below:6pt)[
#grid(columns:(1fr,1fr,1fr),gutter:9pt,
 align(center)[#star((0,1,2,3,4,5),true)\ #mini[開始時 · 7系統]],
 align(center)[#star((0,1,3),false)\ #mini[中心が空 · 3系統]],
 align(center)[#star((0,3),true)\ #mini[中心に祖先あり · 3系統]])
]
#mini[図　塗りつぶしは祖先のいる位置。中央と右は、同じ系統数で中心の状態が異なる例。]

#section[11個体の例で見ると]
中心に祖先がいる状態で始まる更新は、合流する回もしない回も合わせて平均約29.29回。一方、中心が空の状態から祖先が戻るまでの更新は、合計で平均900回になる。全体の約97%が、この待ち時間にあたる。次のページで二つの項をそれぞれ求める。
#v(1fr)
#mini[原著　#url("https://doi.org/10.1093/pnasnexus/pgaf252")[Brewster et al. (2025), PNAS Nexus 4, pgaf252, Eq. (9)]　／　証明は次ページ。\
本稿は中立進化の数理モデルを対象とする。臨床的な治療効果や実測された生存期間を表すものではない。]
#pagebreak()
#kicker[02   /   一般の場合の証明]
#title[中心に祖先が戻るまでの待ち時間を数える]
#set par(leading:.68em,spacing:.80em)
各回、葉を一つ等確率で選び、独立に確率 $p$ で中心から葉へ、確率 $q=1-p$ で葉から中心へ型をコピーする。$0<p<=1$ とする。原著の出生先行の規則では、中心が親に選ばれる確率が $p=1/(n+1)$ である。向きを一般化したまま証明する。

#section[1　全員が同じ型になることと、祖先が一つになることは対応する]
任意の時刻 $t$ を固定する。全頂点から始めて過去 $t$ 回のコピーを新しい順にたどると、残った位置は時刻0の祖先の集合になる。初めの型はすべて違うので、時刻 $t$ に全員が同じ型であることと、祖先が一つだけ残ることは同値である。各回のコピーは独立で同じ分布に従うから、列を逆順にしても同じ分布になる。両過程とも一度そろえばそのままなので、初めてそろう時刻の分布も一致する。

#section[2　中心に祖先がいるときの1回を「試行」とする]
祖先が $j$ 系統で中心にもいるなら、残りの $j-1$ 系統は葉にいる。選んだ葉に祖先がいれば、コピーの向きにかかわらず2系統が合流する。したがって合流確率は $c_j=(j-1)/n$。各試行の直後、中心に祖先がいるのは、順方向のコピーが中心から葉へ向かったときに限る。これは合流の成否と独立で、確率は $p$ である。

最初は全頂点に祖先がいるため、最初の試行は必ず1回で合流する。以後、$j=n,n-1,…,2$ の各段階に入るときも、同じ段階で合流に失敗した直後も、中心が空になる確率は $q$ である。

#section[3　試行の前に必要な待ち時間を足す]
中心が空なら、$j$ 系統すべてが葉にいる。中心から祖先のいる葉へのコピーを逆にたどると、初めて中心に祖先が戻る。1回あたりの確率は $p j/n$ で、平均待ち時間は $n/(p j)$ 回。この間に合流は起きない。段階 $j$ の平均所要回数を $D_j$ とおく。失敗後には同じ条件から再開するので、
$ D_j = q n/(p j) + 1 + (1-c_j) D_j, quad D_j = n/(j-1) (1 + (q n)/(p j)). $
中心が空のときの待ち時間と、合流までの試行回数はともに成功確率が正の幾何分布に従うので、平均は有限である。最初の1回も含め、$1/(j(j-1))=1/(j-1)-1/j$ を使うと、
$ EE[T] = 1 + sum_(j=2)^n D_j = n H_n + q/p n(n-1). $
#tint[出生先行なら $q/p=n$。よって $EE[T]=n H_n+n^2(n-1)$ となり、原著の予想式（9）と一致する。$n=1$ では和は空で、最初の1回で終了する。]
#v(1fr)
#mini[検算　順方向の連立方程式を有理数で解き、2〜17個体の全16例で一致。英語版と確率分布の導出は次の2ページ。]
#pagebreak()
#set text(font:"Libertinus Serif",size:11.5pt,lang:"en",fill:ink)
#set par(leading:.60em,spacing:.80em)
#kicker[03   /   PROOF]
#title[Exact absorption times on a star]
*Abstract.* Brewster et al. [1] conjectured an exact mean time to homogeneity on a star under neutral birth–death updating. We prove their Eq. (9) by separating mergers of ancestral lines from waits for a lineage to return to the hub. The argument also covers death–birth updating and yields a product formula for the probability generating function.

#section[Model and theorem]
Let a star have $n>=1$ leaves and one hub. All $N=n+1$ initial types are distinct. At each independent update, choose a uniform leaf and, independently, copy the hub’s type to that leaf with probability $p in (0,1]$, or the leaf’s type to the hub with probability $q=1-p$. Count every update, including copies that leave types unchanged. Write $T$ for the first time all types agree. With $H_n=sum_(k=1)^n 1/k$, we have
#tint[#text(size:14pt)[$ EE[T] = n H_n + (q/p) n(n-1). $]]
In particular, birth–death updating has $p=1/(n+1)$, giving $n^3-n^2+n H_n$. Death–birth updating has $p=n/(n+1)$, giving $n H_n+n-1$.

#section[Proof]
*Ancestry.* Each copying arrow from $u$ to $v$ induces a parent map sending $v$ to $u$ and fixing the other vertices. From all sites at a fixed time $t$, apply these maps in reverse chronological order, merging coincident ancestors. Since initial labels were distinct, consensus at $t$ is equivalent to the image being a singleton. Reversing a finite list of i.i.d. arrows preserves its law. As both events persist, the forward consensus time and the time for a fresh sequence of parent maps to reduce the full set to one site have the same distribution. This is the finite parent-map duality of [2].

*Trials.* Call a backward step starting with an occupied hub a trial. At $j$ lineages, a merger occurs exactly when the chosen leaf is among the $j-1$ occupied leaves. This has probability $c_j=(j-1)/n$. The hub remains occupied after the step precisely for an outward forward arrow. Thus the post-trial hub indicator is Bernoulli$(p)$, independent of success and of the pre-trial history. The first step necessarily merges two lineages. Upon entry to each subsequent level $2<=j<=n$, and after each failed trial there, the hub is therefore empty with probability $q$.

*Waiting.* With the hub empty, a return occurs with probability $p j/n$ per step, and no merger can occur before return. The wait has mean $n/(p j)$ conditional on an empty hub. Uniform leaf choice makes the identities of the occupied leaves irrelevant. The number of trials until a merger is geometric with positive parameter $c_j$, and the mean wait per trial is finite. Thus the expected duration $D_j$ of level $j$ satisfies
$ D_j = q n/(p j) + 1 + (1-c_j)D_j = n/(j-1) + (q n^2)/(p j(j-1)). $
Summing over levels, including the initial certain merger, yields
$ EE[T] = 1 + n H_(n-1) + (q n^2)/p (1-1/n) = n H_n + (q/p)n(n-1). $
For $n=1$ the sum is empty and $T=1$ almost surely. #h(1fr) $square$
#pagebreak()
#kicker[04   /   DISTRIBUTION AND REPRODUCIBILITY]
#title[An exact law and two forward checks]
#section[Probability generating function]
For $2<=j<=n$, put $a_j=p j/n$ and $c_j=(j-1)/n$. The waiting time to recover the hub when it is empty is geometric on the positive integers. Its generating function, and that of a wait followed by one trial, are respectively
$ G_j(z) = (a_j z)/(1-(1-a_j)z), quad L_j(z)=z (p+q G_j(z)). $
The fresh leaf at the trial has success probability $c_j$ conditional on all preceding waits. The direction used at that trial is independent of success and of elapsed time. It therefore supplies a fresh Bernoulli$(p)$ hub indicator for the next trial, even across levels. In particular, conditional on the elapsed history up to the merger but excluding its direction, the next level has the same duration law regardless of which leaves remain occupied. The level generating function solves $F_j=L_j (c_j+(1-c_j)F_j)$. Iterating from the first certain merger gives
#tint[#text(size:13pt)[$ EE[z^T]=z product_(j=2)^n (c_j L_j(z))/(1-(1-c_j)L_j(z)), quad 0<=z<=1. $]]
#section[Checks independent of tracing ancestry]
*Mean.* The forward state records the number of leaves matching the hub and the sorted multiplicities of the remaining types. These counts suffice by permutation symmetry. We solve $v=e_0+Q^top v$ over the rationals for the expected visits to each transient state, with $Q$ the transient transition matrix and $e_0$ the initial unit vector. The sum of visits matches Eq. (9) at every $N=2,…,17$ across 2,455 transient states in total. Selected exact values follow.
#align(center)[#set text(size:10.7pt)
#table(columns:(1.5fr,1fr,1fr,1fr,1fr,1.65fr),align:(left,center,center,center,center,center),inset:6pt,stroke:none,
 table.hline(stroke:.7pt+teal), [Vertices $N$],[2],[3],[4],[5],[10],
 table.hline(stroke:.45pt+rule), [Mean updates],[1],[7],[$47/2$],[$169/3$],[$188569/280$],
 table.hline(stroke:.7pt+teal))]
*Distribution.* A separate implementation tracks the type at each vertex, canonicalizing only type names. Forward probabilities $Pr(T=t)$ agree exactly with the product coefficients for $t=0,…,50$ and $N=2,…,8$ under birth–death, death–birth, $p=2/7$, and $p=1$. These 1,428 coefficient comparisons are finite checks. The proof supplies the result for all sizes.
#section[References and scope]
#set text(size:10pt)
[1] D. A. Brewster, J. Svoboda, D. Roscow, K. Chatterjee, J. Tkadlec and M. A. Nowak. Maintaining diversity in structured populations. _PNAS Nexus_ *4* (2025), pgaf252. See Eq. (9), p. 5 and Discussion, p. 7. #url("https://doi.org/10.1093/pnasnexus/pgaf252")[doi:10.1093/pnasnexus/pgaf252]

[2] B. Allen and A. McAvoy. The coalescent in finite populations with arbitrary, fixed structure. _Theoretical Population Biology_ *158* (2024), 150–169. Theorem 3.1. #url("https://doi.org/10.1016/j.tpb.2024.06.004")[doi:10.1016/j.tpb.2024.06.004]
#v(1fr)
#mini[Prepared with OpenAI Codex. This proof concerns the neutral, all-distinct initial condition. Priority and independent peer review have not been established. Reproduction scripts are included separately.]
