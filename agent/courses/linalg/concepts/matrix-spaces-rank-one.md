---
id: matrix-spaces-rank-one
name: 矩阵空间与秩一矩阵
name_en: Matrix Spaces, Rank 1, Small World Graphs
module: m1
prereq: [four-fundamental-subspaces]
sources: [{kind: notes, resource: ocw1806, lecture: 11, page: 1}, {kind: video, resource: ocw1806, lecture: 11, start: "00:00"}]
difficulty: 4
review: approved
---

## definition

同阶矩阵的集合在矩阵加法与数乘下构成向量空间，$3\times 3$ 实矩阵空间 $M$ 的维数为 $9$。对称 $3\times 3$ 矩阵构成子空间 $S$，维数为 $6$，因为对角线上 $3$ 个数与上三角 $3$ 个数可以自由选择，下三角被对称性唯一确定。上三角 $3\times 3$ 矩阵构成子空间 $U$，维数为 $6$。两者之交 $D$ 是对角矩阵空间，维数为 $3$。

秩一矩阵指秩等于 $1$ 的矩阵，每个秩一矩阵都能写成 $\boldsymbol{u}\boldsymbol{v}^{T}$ 的形式，$\boldsymbol{u}$ 是列向量、$\boldsymbol{v}$ 是行向量。秩为 $r$ 的矩阵可以写成 $r$ 个秩一矩阵之和。

## intuition

把矩阵当成「长条形的向量」，就能把向量空间的全部理论搬过来：子空间、基、维数、正交补都适用。维数的算法是数自由参数的个数。

秩一矩阵是最小的非零积木。$\boldsymbol{u}\boldsymbol{v}^{T}$ 的每一列都是 $\boldsymbol{u}$ 的倍数，每一行都是 $\boldsymbol{v}^{T}$ 的倍数，所以它的列空间是一维、行空间也是一维。任何矩阵都可以拆成若干这样的一块之和，块的个数就是秩。

## example

$3\times 3$ 矩阵空间的一组基是九个矩阵，每个只在某一个位置为 $1$、其余位置为 $0$。对称子空间 $S$ 的基取对角线三个单点矩阵，加上六对「关于对角线对称的两个 $1$」中每一对给出的一个矩阵，例如 $(1,2)$ 与 $(2,1)$ 同时为 $1$。这样共 $3+3=6$ 个基元素。

秩一矩阵的例子：$\boldsymbol{u}=\begin{bmatrix}1\\2\end{bmatrix}$、$\boldsymbol{v}=\begin{bmatrix}3\\4\end{bmatrix}$，则

$$\boldsymbol{u}\boldsymbol{v}^{T}=\begin{bmatrix}3&4\\6&8\end{bmatrix},$$

第二行是第一行的 $2$ 倍，秩为 $1$。

## counterexample

对称子空间与上三角子空间的维数都是 $6$，但两个子空间之和不是 $12$ 维。它们的和是整个 $9$ 维矩阵空间，因为任意矩阵都能写成一个对称矩阵与一个上三角矩阵之和。

维数公式给出

$$\dim(S+U)=\dim S+\dim U-\dim(S\cap U)=6+6-3=9,$$

与直觉一致。

## misconception

常见错误是认为秩一矩阵只有一行非零。秩一矩阵的每一行都可以非零，只要所有行彼此成比例。$\begin{bmatrix}1&2\\2&4\end{bmatrix}$ 的两行都非零，秩仍然是 $1$。

另一个错误是把子空间维数直接相加。两个子空间有交叠时，和的维数要减去交集的维数。
