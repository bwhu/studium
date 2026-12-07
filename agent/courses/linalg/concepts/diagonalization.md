---
id: diagonalization
name: 对角化与矩阵幂
name_en: Diagonalization and Powers of A
module: m2
prereq: [eigenvalues-and-eigenvectors]
sources: [{kind: notes, resource: ocw1806, lecture: 23, page: 1}, {kind: video, resource: ocw1806, lecture: 23, start: "00:00"}]
difficulty: 4
review: approved
---

## definition

若 $n$ 阶矩阵 $A$ 有 $n$ 个线性无关的特征向量，把它们按列排成矩阵 $S$，则 $AS=S\Lambda$，其中 $\Lambda$ 是以对应特征值为对角线的对角矩阵。两边左乘 $S^{-1}$ 得

$$S^{-1}AS=\Lambda,$$

等价地 $A=S\Lambda S^{-1}$，称 $A$ 可对角化。

由此 $A^{k}=S\Lambda^{k}S^{-1}$，矩阵的幂化为特征值的幂。若所有特征值的绝对值都小于 $1$，则 $k$ 趋于无穷时 $A^{k}$ 趋于零矩阵。

## intuition

对角化的意义是把矩阵作用翻译成「在特征向量坐标系下的纯缩放」。在标准坐标系里，$A$ 同时做旋转与缩放，很难迭代；换到特征向量坐标系后，每一步只是各方向分别乘以 $\lambda_i$，迭代 $k$ 次就是乘以 $\lambda_i^{k}$。

可对角化的条件是特征向量足够多。特征值互不相同必然可对角化；出现重根时，重根对应的特征向量个数可能不足，这时矩阵不可对角化。

## example

取

$$A=\begin{bmatrix}0&1\\1&0\end{bmatrix}.$$

特征值为 $1$ 与 $-1$，对应特征向量 $\begin{bmatrix}1\\1\end{bmatrix}$ 与 $\begin{bmatrix}1\\-1\end{bmatrix}$。令 $S=\begin{bmatrix}1&1\\1&-1\end{bmatrix}$，则

$$S^{-1}AS=\begin{bmatrix}1&0\\0&-1\end{bmatrix}=\Lambda.$$

于是 $A^{2}=S\Lambda^{2}S^{-1}=SIS^{-1}=I$，与直接计算一致。$A^{3}=A$，$A^{4}=I$，幂次以 $2$ 为周期循环。

## counterexample

$$A=\begin{bmatrix}1&1\\0&1\end{bmatrix}$$

不可对角化。特征方程是 $(1-\lambda)^{2}=0$，只有一个特征值 $1$，重数为 $2$。解 $(A-I)\boldsymbol{x}=\boldsymbol{0}$ 得到 $x_2=0$，特征向量只有一个方向 $\begin{bmatrix}1\\0\end{bmatrix}$，凑不出两个无关向量，$S$ 不可逆。

这类矩阵称为亏损矩阵，只能化成若尔当形，不能对角化。

## misconception

常见错误是认为特征值有重根就一定不可对角化。单位矩阵的特征值 $1$ 重数为 $n$，但每个向量都是特征向量，取标准基就能对角化，而且它本身就是对角矩阵。

判断依据是特征向量的个数，不是特征值的重数。
