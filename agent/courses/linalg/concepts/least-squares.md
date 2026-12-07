---
id: least-squares
name: 最小二乘
name_en: Projection Matrices and Least Squares
module: m2
prereq: [projections-onto-subspaces]
sources: [{kind: notes, resource: ocw1806, lecture: 17, page: 1}, {kind: video, resource: ocw1806, lecture: 17, start: "00:00"}]
difficulty: 4
review: approved
---

## definition

$A\boldsymbol{x}=\boldsymbol{b}$ 无解时，改求使误差长度 $\lVert\boldsymbol{b}-A\boldsymbol{x}\rVert$ 最小的 $\hat{\boldsymbol{x}}$，这个 $\hat{\boldsymbol{x}}$ 称为最小二乘解。它满足正规方程

$$A^{T}A\hat{\boldsymbol{x}}=A^{T}\boldsymbol{b},$$

也就是 $\boldsymbol{b}$ 在列空间上的投影等于 $A\hat{\boldsymbol{x}}$。

投影矩阵

$$P=A(A^{T}A)^{-1}A^{T}$$

把 $\boldsymbol{b}$ 投到列空间，残差 $\boldsymbol{e}=(I-P)\boldsymbol{b}$ 落在左零空间 $N(A^{T})$ 中。$A$ 的列线性无关时 $A^{T}A$ 可逆，$\hat{\boldsymbol{x}}$ 唯一；列相关时有无穷多组最小二乘解。

## intuition

无解意味着 $\boldsymbol{b}$ 不在列空间里。既然到不了，就退一步：找一个列空间里离 $\boldsymbol{b}$ 最近的点。最近的点就是投影点，垂直距离小于任何斜距离。

正规方程的推导只用到一句话：误差 $\boldsymbol{e}$ 与列空间的每一列都正交。$A^{T}\boldsymbol{e}=\boldsymbol{0}$ 展开就是 $A^{T}\boldsymbol{b}-A^{T}A\hat{\boldsymbol{x}}=\boldsymbol{0}$。这个方程把 $m$ 个矛盾的方程压缩成 $n$ 个相容的方程。

## example

用直线 $C+Dt$ 拟合三个点 $(1,1)$、$(2,2)$、$(3,2)$。代入得三个方程 $C+D=1$、$C+2D=2$、$C+3D=2$，无解。

写成矩阵形式

$$A=\begin{bmatrix}1&1\\1&2\\1&3\end{bmatrix},\qquad \boldsymbol{b}=\begin{bmatrix}1\\2\\2\end{bmatrix}.$$

计算

$$A^{T}A=\begin{bmatrix}3&6\\6&14\end{bmatrix},\qquad A^{T}\boldsymbol{b}=\begin{bmatrix}5\\11\end{bmatrix}.$$

解

$$3C+6D=5,\qquad 6C+14D=11,$$

得 $C=\tfrac{2}{3}$、$D=\tfrac{1}{2}$，拟合直线是

$$y=\frac{2}{3}+\frac{t}{2}.$$

## counterexample

若 $A$ 的两列相关，例如把上例的 $A$ 改成 $\begin{bmatrix}1&1\\1&1\\1&1\end{bmatrix}$，则 $A^{T}A=\begin{bmatrix}3&3\\3&3\end{bmatrix}$ 奇异，正规方程有无穷多解。

这时最小二乘解不唯一，所有解给出的投影 $\boldsymbol{p}=A\hat{\boldsymbol{x}}$ 相同，因为投影到列空间的结果与如何选取列空间的基无关。

## misconception

常见错误是把最小二乘解当成原方程的解。原方程无解，最小二乘解代回去残差不为零，它只是让残差最小。

另一个错误是认为最小二乘解唯一。唯一性只保证在列满秩时成立，列相关时必须附加条件，例如取长度最小的那个解，那正是伪逆给出的解。
