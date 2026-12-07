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

一组向量 $\boldsymbol{q}_1,\dots,\boldsymbol{q}_n$ 称为标准正交，指

$$\boldsymbol{q}_i^{T}\boldsymbol{q}_j=\delta_{ij},$$

即同一个向量自己内积为 $1$、不同向量之间内积为 $0$。以这些向量为列的矩阵 $Q$ 满足 $Q^{T}Q=I$。方阵且列标准正交的矩阵称为正交矩阵，此时 $Q^{T}=Q^{-1}$。

Gram-Schmidt 过程把任意一组线性无关的向量 $\boldsymbol{a}_1,\dots,\boldsymbol{a}_n$ 变成标准正交的 $\boldsymbol{q}_1,\dots,\boldsymbol{q}_n$：先令 $\boldsymbol{q}_1=\boldsymbol{a}_1/\lVert\boldsymbol{a}_1\rVert$，再对每个 $\boldsymbol{a}_k$ 减去它在已有 $\boldsymbol{q}$ 上的投影，最后归一化。

## intuition

标准正交基让所有计算变简单。投影公式简化为 $P=QQ^{T}$，正规方程 $A^{T}A\boldsymbol{x}=A^{T}\boldsymbol{b}$ 里的 $A^{T}A$ 变成单位矩阵，直接得到 $\boldsymbol{x}=Q^{T}\boldsymbol{b}$。

Gram-Schmidt 的每一步只做一件事：把新向量中「已有的方向」减掉，剩下的部分必然与之前所有方向正交。减去的是投影，剩下的就是正交分量，这一步与最小二乘里的误差 $\boldsymbol{e}$ 是同一个东西。

## example

取 $\boldsymbol{a}_1=\begin{bmatrix}1\\1\\0\end{bmatrix}$、$\boldsymbol{a}_2=\begin{bmatrix}1\\0\\1\end{bmatrix}$。先归一化得

$$\boldsymbol{q}_1=\frac{1}{\sqrt{2}}\begin{bmatrix}1\\1\\0\end{bmatrix}.$$

再算 $\boldsymbol{a}_2$ 在 $\boldsymbol{q}_1$ 上的投影：$\boldsymbol{q}_1^{T}\boldsymbol{a}_2=\tfrac{1}{\sqrt{2}}$，所以投影向量是 $\tfrac{1}{\sqrt 2}\boldsymbol{q}_1=\begin{bmatrix}1/2\\1/2\\0\end{bmatrix}$。相减得

$$\begin{bmatrix}1\\0\\1\end{bmatrix}-\begin{bmatrix}1/2\\1/2\\0\end{bmatrix}=\begin{bmatrix}1/2\\-1/2\\1\end{bmatrix}.$$

它的长度为

$$\sqrt{\tfrac{1}{4}+\tfrac{1}{4}+1}=\sqrt{\tfrac{3}{2}},$$

归一化后得到 $\boldsymbol{q}_2$。

检验：$\boldsymbol{q}_1^{T}\boldsymbol{q}_2$ 中第一个分量乘起来是 $\tfrac{1}{2}-\tfrac{1}{2}=0$，正交成立。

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
