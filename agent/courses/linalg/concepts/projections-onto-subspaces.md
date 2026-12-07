---
id: projections-onto-subspaces
name: 向子空间的投影
name_en: Projections onto Subspaces
module: m2
prereq: [orthogonality]
sources: [{kind: notes, resource: ocw1806, lecture: 16, page: 1}, {kind: video, resource: ocw1806, lecture: 16, start: "00:00"}]
difficulty: 4
review: approved
---

## definition

把向量 $\boldsymbol{b}$ 投影到由 $\boldsymbol{a}$ 张成的直线上，投影点为

$$\boldsymbol{p}=\boldsymbol{a}\frac{\boldsymbol{a}^{T}\boldsymbol{b}}{\boldsymbol{a}^{T}\boldsymbol{a}},$$

误差 $\boldsymbol{e}=\boldsymbol{b}-\boldsymbol{p}$ 与 $\boldsymbol{a}$ 正交。写成矩阵形式 $\boldsymbol{p}=P\boldsymbol{b}$，其中

$$P=\frac{\boldsymbol{a}\boldsymbol{a}^{T}}{\boldsymbol{a}^{T}\boldsymbol{a}},$$

这是一个秩一对称矩阵。

把 $\boldsymbol{b}$ 投影到 $A$ 的列空间，投影为 $\boldsymbol{p}=A\hat{\boldsymbol{x}}$，其中 $\hat{\boldsymbol{x}}$ 满足

$$A^{T}(\boldsymbol{b}-A\hat{\boldsymbol{x}})=\boldsymbol{0},$$

即 $A^{T}A\hat{\boldsymbol{x}}=A^{T}\boldsymbol{b}$。投影矩阵为 $P=A(A^{T}A)^{-1}A^{T}$，残差投影矩阵为 $I-P$。

## intuition

投影要满足两个条件：$\boldsymbol{p}$ 落在目标子空间里，$\boldsymbol{b}-\boldsymbol{p}$ 与目标子空间正交。这两个条件合起来唯一确定 $\boldsymbol{p}$，不需要微积分。

投影矩阵刻画的是「把任何向量压到某个子空间上」这个动作本身。它必然幂等，因为投影一次之后已经在子空间里，再投影一次不变；它必然对称，因为正交性是对称关系。只有满维投影才可逆，其余情形都会丢失信息。

## example

取 $\boldsymbol{a}=\begin{bmatrix}1\\1\end{bmatrix}$、$\boldsymbol{b}=\begin{bmatrix}2\\0\end{bmatrix}$。$\boldsymbol{a}^{T}\boldsymbol{b}=2$，$\boldsymbol{a}^{T}\boldsymbol{a}=2$，所以 $\boldsymbol{p}=\boldsymbol{a}\cdot 1=\begin{bmatrix}1\\1\end{bmatrix}$。误差 $\boldsymbol{e}=\begin{bmatrix}1\\-1\end{bmatrix}$，与 $\boldsymbol{a}$ 的内积 $1-1=0$，确实正交。

投影矩阵为

$$P=\frac{1}{2}\begin{bmatrix}1&1\\1&1\end{bmatrix},$$

它作用在任意向量 $\begin{bmatrix}x\\y\end{bmatrix}$ 上得到 $\begin{bmatrix}(x+y)/2\\(x+y)/2\end{bmatrix}$，落在对角线方向上。

## counterexample

若 $\boldsymbol{a}$ 是零向量，投影公式的分母 $\boldsymbol{a}^{T}\boldsymbol{a}=0$，投影无定义。「投影到零向量张成的子空间」只有零这一个点，任何 $\boldsymbol{b}$ 的投影都是零，但公式无法表达。

另一个失效情形是 $A$ 的列相关。此时 $A^{T}A$ 奇异，无法求逆，投影矩阵的表达式不成立，必须先去掉冗余列得到一组基。

## misconception

常见错误是认为投影矩阵可逆。$P$ 把整个空间压到一个低维子空间，必然有非零向量被映到零，所以 $P$ 奇异，除非子空间就是整个空间。

另一个错误是把 $P^{2}=P$ 当成所有矩阵都有的性质。幂等是投影矩阵的特征性质，一般矩阵不满足。
