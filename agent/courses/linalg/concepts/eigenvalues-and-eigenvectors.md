---
id: eigenvalues-and-eigenvectors
name: 特征值与特征向量
name_en: Eigenvalues and Eigenvectors
module: m2
prereq: [cramers-rule]
sources: [{kind: notes, resource: ocw1806, lecture: 22, page: 1}, {kind: video, resource: ocw1806, lecture: 22, start: "00:00"}]
difficulty: 4
review: approved
---

## definition

对方阵 $A$，若存在非零向量 $\boldsymbol{x}$ 与数 $\lambda$ 使

$$A\boldsymbol{x}=\lambda\boldsymbol{x},$$

则称 $\boldsymbol{x}$ 是 $A$ 的特征向量，$\lambda$ 是对应的特征值。$A\boldsymbol{x}$ 与 $\boldsymbol{x}$ 平行，长度按 $\lambda$ 缩放，方向保持或反向。

把等式改写为 $(A-\lambdaI)\boldsymbol{x}=\boldsymbol{0}$。要有非零解，$A-\lambdaI$ 必须奇异，即

$$\det(A-\lambdaI)=0,$$

这个方程称为特征方程。$n$ 阶矩阵的特征方程是 $n$ 次多项式，有 $n$ 个根（含重根与复根）。

特征值之和等于矩阵的迹，即对角线元素之和；特征值之积等于行列式。

## intuition

特征向量是矩阵作用的「不动方向」。大多数向量被矩阵旋转、拉伸、扭曲，只有特征向量方向不变，只改变长度。找到这些方向，就等于找到了矩阵行为的骨架。

$\lambda=0$ 是一个特殊情形。特征值为零意味着 $A$ 把某个非零方向压成零，这正是奇异矩阵的标志，对应的特征向量构成零空间。

## example

取

$$B=\begin{bmatrix}0&1\\1&0\end{bmatrix}.$$

特征方程为

$$\det\begin{bmatrix}-\lambda&1\\1&-\lambda\end{bmatrix}=\lambda^{2}-1=0,$$

根为 $1$ 与 $-1$。

对应 $\lambda=1$ 的特征向量是 $\begin{bmatrix}1\\1\end{bmatrix}$，因为 $B$ 交换两个分量，两分量相等时向量不变；对应 $\lambda=-1$ 的特征向量是 $\begin{bmatrix}1\\-1\end{bmatrix}$，交换后变号。两个特征向量互相垂直，这是因为 $B$ 是对称矩阵。

## counterexample

旋转 $90$ 度的矩阵

$$R=\begin{bmatrix}0&-1\\1&0\end{bmatrix}$$

没有实特征值。对它而言每个非零向量都被转了 $90$ 度，没有任何方向保持不变。特征方程为 $\lambda^{2}+1=0$，根是虚数 $\pm i$。

这个例子说明实矩阵未必有实特征值，特征值可能存在复数域中。

## misconception

常见错误是认为 $n$ 阶矩阵一定有 $n$ 个互不相同的实特征值。重根很常见，复根也可能出现，旋转矩阵就是只有复特征值的例子。

另一个错误是把特征向量当成唯一的。每个特征值对应的特征向量构成一个子空间，重根情形下这个子空间可能不止一维。
