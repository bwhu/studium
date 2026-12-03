---
id: gram-schmidt
name: 正交矩阵与 Gram-Schmidt
name_en: Orthogonal Matrices and Gram-Schmidt
module: m2
prereq: [least-squares]
sources: [{kind: notes, resource: ocw1806, lecture: 18, page: 1}, {kind: video, resource: ocw1806, lecture: 18, start: "00:00"}]
difficulty: 4
review: approved
---

## definition

一组向量 $q_1,\dots,q_n$ 称为标准正交，指

$$q_i^{T}q_j=\delta_{ij},$$

即同一个向量自己内积为 $1$、不同向量之间内积为 $0$。以这些向量为列的矩阵 $Q$ 满足 $Q^{T}Q=I$。方阵且列标准正交的矩阵称为正交矩阵，此时 $Q^{T}=Q^{-1}$。

Gram-Schmidt 过程把任意一组线性无关的向量 $a_1,\dots,a_n$ 变成标准正交的 $q_1,\dots,q_n$：先令 $q_1=a_1/\lVert a_1\rVert$，再对每个 $a_k$ 减去它在已有 $q$ 上的投影，最后归一化。

## intuition

标准正交基让所有计算变简单。投影公式简化为 $P=QQ^{T}$，正规方程 $A^{T}Ax=A^{T}b$ 里的 $A^{T}A$ 变成单位矩阵，直接得到 $x=Q^{T}b$。

Gram-Schmidt 的每一步只做一件事：把新向量中「已有的方向」减掉，剩下的部分必然与之前所有方向正交。减去的是投影，剩下的就是正交分量，这一步与最小二乘里的误差 $e$ 是同一个东西。

## example

取 $a_1=\begin{bmatrix}1\\1\\0\end{bmatrix}$、$a_2=\begin{bmatrix}1\\0\\1\end{bmatrix}$。先归一化得

$$q_1=\frac{1}{\sqrt{2}}\begin{bmatrix}1\\1\\0\end{bmatrix}.$$

再算 $a_2$ 在 $q_1$ 上的投影：$q_1^{T}a_2=\tfrac{1}{\sqrt{2}}$，所以投影向量是 $\tfrac{1}{\sqrt 2}q_1=\begin{bmatrix}1/2\\1/2\\0\end{bmatrix}$。相减得

$$\begin{bmatrix}1\\0\\1\end{bmatrix}-\begin{bmatrix}1/2\\1/2\\0\end{bmatrix}=\begin{bmatrix}1/2\\-1/2\\1\end{bmatrix}.$$

它的长度为

$$\sqrt{\tfrac{1}{4}+\tfrac{1}{4}+1}=\sqrt{\tfrac{3}{2}},$$

归一化后得到 $q_2$。

检验：$q_1^{T}q_2$ 中第一个分量乘起来是 $\tfrac{1}{2}-\tfrac{1}{2}=0$，正交成立。

## counterexample

对二维矩阵

$$Q=\frac{1}{\sqrt{2}}\begin{bmatrix}1&1\\1&-1\end{bmatrix},$$

$Q^{T}Q=I$ 成立，$QQ^{T}$ 也等于 $I$，因为它是方阵。但对长方形矩阵

$$Q=\frac{1}{3}\begin{bmatrix}2&1\\2&-1\\1&2\end{bmatrix},$$

三行两列，$Q^{T}Q=I$ 是 $2\times 2$ 单位矩阵，而 $QQ^{T}$ 是 $3\times 3$ 的秩二矩阵，不等于单位矩阵。

所以 $Q^{T}Q=I$ 只在方阵时才能推出 $QQ^{T}=I$。

## misconception

常见错误是认为列标准正交的矩阵一定可逆。只有方阵才可逆，长方形矩阵的列数少于行数时不可逆，但它仍然满足 $Q^{T}Q=I$。

另一个错误是在 Gram-Schmidt 中把先减投影、再归一化的顺序颠倒。先归一化会让后续投影的系数计算变得繁琐，正确顺序是每步先正交化、最后统一归一化，或者每个向量处理完立即归一化。
