---
id: solving-ax-b
name: 求解 Ax=b
name_en: Solving Ax = b, Row Reduced Form R
module: m1
prereq: [solving-ax-0]
sources: [{kind: notes, resource: ocw1806, lecture: 8, page: 1}, {kind: video, resource: ocw1806, lecture: 8, start: "00:00"}]
difficulty: 3
review: approved
---

## definition

把 $A$ 与 $\boldsymbol{b}$ 拼成增广矩阵 $[A\mid\boldsymbol{b}]$ 一起消元。可解的充要条件有两条等价说法：$\boldsymbol{b}$ 落在 $A$ 的列空间里；$A$ 的行之间的每个线性关系都被 $\boldsymbol{b}$ 的对应分量满足。具体判据是消元后 $\boldsymbol{b}$ 一侧不出现「零行对应非零值」的行。

有解时，先把所有自由变量取 $0$，回代解出主变量，得到一个特解 $\boldsymbol{x}_p$。通解写成

$$\boldsymbol{x}=\boldsymbol{x}_p+\boldsymbol{x}_n,$$

其中 $\boldsymbol{x}_n$ 取遍零空间的所有向量。

## intuition

特解负责「命中目标」，零空间负责「在命中目标的前提下自由移动」。$A\boldsymbol{x}=\boldsymbol{b}$ 的解集不是一个点而是一个平移过的零空间，形状与零空间完全相同，只是整体挪到了 $\boldsymbol{x}_p$ 的位置。

可解性的判定可以只看增广矩阵的最后几行。若 $A$ 的某几行组合成零行，$\boldsymbol{b}$ 的同样组合必须恰好为零，否则方程互相矛盾。

## example

仍取

$$A=\begin{bmatrix}1&2&2&2\\2&4&6&8\\3&6&8&10\end{bmatrix},\qquad \boldsymbol{b}=\begin{bmatrix}1\\5\\6\end{bmatrix}.$$

第三行等于前两行之和，$6=1+5$，满足相容条件。消元后增广矩阵变为

$$\begin{bmatrix}1&2&2&2&1\\0&0&2&4&3\\0&0&0&0&0\end{bmatrix}.$$

取自由变量 $x_2=x_4=0$，由第二行得 $2x_3=3$，即 $x_3=\tfrac{3}{2}$；代回第一行得 $x_1+2\cdot\tfrac{3}{2}=1$，即 $x_1=-2$。

特解为 $\begin{bmatrix}-2\\0\\3/2\\0\end{bmatrix}$，通解是它与零空间 $\begin{bmatrix}-2\\1\\0\\0\end{bmatrix}$ 与 $\begin{bmatrix}2\\0\\-2\\1\end{bmatrix}$ 的全部组合之和。

## counterexample

把 $\boldsymbol{b}$ 换成立 $\begin{bmatrix}1\\5\\7\end{bmatrix}$。此时 $b_3-b_1-b_2=1\neq 0$，而 $A$ 的第三行减第一行再减第二行恰好为零行，矛盾出现，方程组无解。消元会把 $\begin{bmatrix}0&0&0&0&1\end{bmatrix}$ 这样的行暴露出来。

这说明列空间是 $\mathbb{R}^3$ 中一个二维子空间，$\begin{bmatrix}1\\5\\7\end{bmatrix}$ 不在其中。

## misconception

常见错误是把存在解当成解唯一。只有零空间仅含零向量时解才唯一，否则通解是一个无穷集合。

另一个错误是认为行数多于列数就一定可解。可解性由列空间是否覆盖 $\boldsymbol{b}$ 决定，与方程个数多于未知数无关；方程过多时反而更容易互相矛盾。
