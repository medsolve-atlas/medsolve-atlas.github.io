# MS-O001 · 切替分枝モデルの一様絶滅 / Extinction under every switching schedule

## 結果 / Result

| 対象 / Quantity | 値 / Value |
|---|---|
| 同時スペクトル半径 / Joint spectral radius | $\lambda=1/2+\sqrt{3}/5$ |
| 保証区間 / Certified interval | $[0.84641016,0.84641017]$ |
| 区間幅 / Width | $10^{-8}$ |
| 絶滅確率 / Probability of eventual extinction | $1$ for every fixed deterministic schedule and finite initial population |

## 証明

登録行列を $A=M_0$、$B=M_1$ とする。行は親型、列は子型を表す。$r=\sqrt{3}$、正の**行**ベクトルを $\ell=(r,1)$ とおく。直接代入すると

$$
\ell A=\lambda\ell,\qquad
\lambda\ell-\ell B=(r/4-2/5,\ 1/10-r/20)>0 .
$$

最後の不等式は成分ごとに成立する。$8/5<r<2$ は両端を二乗して確認できる。列ベクトルの重み付きノルムを $\lVert x\rVert_\ell=\ell |x|$ とする。両行列 $M$ は非負なので $|Mx|\le M|x|$ より $\lVert Mx\rVert_\ell\le\lambda\lVert x\rVert_\ell$。任意の長さ $t$ の積の誘導ノルムは $\lambda^t$ 以下である。すべての世代で $A$ を選ぶと、非負の $x\ne0$ に対し $\ell A^t x=\lambda^t\ell x$ なので等号を達成する。したがって同時スペクトル半径はちょうど $\lambda$ である。

初期細胞数を行ベクトル $z=(z_1,z_2)$、$t$ 世代の積を時間順に $P_t=M_{s_1}\cdots M_{s_t}$ とする。登録された分枝則から $\mathbb E[Z_{t+1}\mid Z_t]=Z_tM_{s_{t+1}}$、従って $\mathbb E Z_t=zP_t$。$C=\max(z_1/r,z_2)$ とおけば $z\le C\ell$。非負行列の積は成分ごとの大小関係を保存し、$\ell P_t\le\lambda^t\ell$ となる。生存時は総細胞数が少なくとも1なので

$$
\Pr(Z_t\ne0)\le\mathbb E[Z_{t,1}+Z_{t,2}]
=zP_t\mathbf1\le C(r+1)\lambda^t\longrightarrow0 .
$$

零集団は吸収状態であり、生存事象は世代とともに減少する。よって永久に生存する確率は0である。指数率 $\lambda$ は期待値を定める行列積の最悪増幅率で、生存確率には上界を与える。結論の適用範囲は指定された2行列の数理モデルである。

## Proof in English

For the registered parent-row mean matrices, the positive row $\ell=(\sqrt{3},1)$ is a left eigenvector of $A$ and satisfies $\ell B<\lambda\ell$ componentwise, by the displayed residual and $8/5<\sqrt{3}<2$. In the column norm $\lVert x\rVert_\ell=\ell |x|$, nonnegativity gives $\ell|Mx|\le\ell M|x|\le\lambda\ell|x|$. Every length-$t$ product has induced norm at most $\lambda^t$. The constant $A$ schedule attains that bound on every nonzero nonnegative column, so the joint spectral radius equals $\lambda$.

For any finite initial row $z$, conditional expectation under the branching law gives $\mathbb E Z_t=zP_t$, with the product in chronological order. The row domination $z\le C\ell$, $C=\max(z_1/\sqrt{3},z_2)$, implies $\mathbb E Z_t\mathbf{1}\le C(\sqrt{3}+1)\lambda^t$. This bounds the probability of survival to generation $t$. Since zero is absorbing, these survival events decrease to perpetual survival, whose probability is zero. This proves almost-sure eventual extinction for every deterministic schedule in the specified model.

## 再現 / Reproduction

リポジトリ直下で次を実行する。Python 3の標準ライブラリのみを使用する。Run from the repository root with Python 3.

~~~sh
python3 evidence/extinction_exact.py
~~~

検算は登録プロトコルから両行列を読み、上式の係数を有理数で照合する。小数の上下端 $L,U$ は $0<5(L-1/2)<\sqrt{3}<5(U-1/2)$ を二乗して検証する。別の有理数証明書 $\tilde\ell=(173205081,100000000)$ についても $\tilde\ell M\le U\tilde\ell$ を全列で確認する。

The checker reads both matrices from the registered protocol and uses exact fractions for all comparisons. It checks the interval by squaring its positive transformed endpoints and separately validates the rational left-weight upper bound on all four columns. The probability argument above is a mathematical proof; the program checks the finite arithmetic in its certificate.
