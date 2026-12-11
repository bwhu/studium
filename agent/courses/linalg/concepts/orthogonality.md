---
id: orthogonality
name: 正交向量与子空间
name_en: Orthogonal Vectors and Subspaces
module: m2
prereq: [key-ideas-overview]
sources: [{kind: notes, resource: ocw1806, lecture: 15, page: 1}, {kind: video, resource: ocw1806, lecture: 15, start: "00:00"}]
difficulty: 3
review: approved
---

## definition

两个同维向量对应分量相乘再相加得到的数称为它们的内积，记作 $\vec{x}^{T}\vec{y}$。两个向量正交指它们的内积为零，几何上夹角为直角。零向量与任何向量正交，因为内积恒为零。

向量各分量平方求和再开方称为它的长度，记作 $\lVert\vec{x}\rVert$。

子空间 $S$ 与子空间 $T$ 称为正交子空间，指 $S$ 中每个向量都与 $T$ 中每个向量正交。若 $S$ 中每个向量都与 $T$ 正交且两者维数之和等于所在空间的维数，称 $S$ 与 $T$ 互为正交补，记作 $T=S^{\perp}$。

矩阵的行空间与零空间在 $\mathbb{R}^n$ 中互为正交补，列空间与左零空间在 $\mathbb{R}^m$ 中互为正交补。

## intuition

$A\vec{x}=\vec{0}$ 的每一行方程都在说 $\vec{x}$ 与 $A$ 的某个行向量内积为零。既然 $\vec{x}$ 与每一行都正交，也就与行的任意组合正交，于是 $\vec{x}$ 与整个行空间正交。这是「零空间垂直于行空间」的全部内容。

两个子空间正交有一个必要条件：它们的交集只能是零向量。交集中的向量与自身正交，内积为自身长度的平方，只能为零。

## example

取

$$A=\begin{bmatrix}1&2&5\\2&4&10\end{bmatrix}.$$

第二行是第一行的 $2$ 倍，行空间是一维，由 $\begin{bmatrix}1\\2\\5\end{bmatrix}$ 张成。零空间由两个特解张成，构成 $\mathbb{R}^3$ 中过原点且垂直于 $\begin{bmatrix}1\\2\\5\end{bmatrix}$ 的平面。

维数核对：行空间 $1$ 维，零空间 $3-1=2$ 维，两者之和为 $3$，正好是 $\mathbb{R}^3$ 的维数，所以互为正交补。

## counterexample

黑板与地面不是正交子空间。两个平面相交于一条直线，这条直线上的任意两个向量都在两个平面之内，而它们显然不互相垂直。子空间正交要求「所有向量对」都正交，只要有一对不正交就不成立。

另一个反例：$\mathbb{R}^2$ 中两条不同方向的过原点直线，交集只有零向量，但夹角不是 $90$ 度，所以不正交。交集为零只是必要条件。

## misconception

常见错误是把「交集为零」当成「正交」。$\mathbb{R}^2$ 中斜交的两条直线交集也是零，但它们不正交。判定正交要直接检验内积。

另一个错误是认为任何子空间都有正交补且正交补唯一。正交补确实唯一，但前提是在同一个向量空间内讨论，跨空间的子空间谈不上正交补。
