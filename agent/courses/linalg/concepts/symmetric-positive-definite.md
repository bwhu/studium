---
id: symmetric-positive-definite
name: 对称矩阵与正定性
name_en: Symmetric Matrices and Positive Definiteness
module: m3
prereq: [markov-and-fourier]
sources: [{kind: notes, resource: ocw1806, lecture: 27, page: 1}, {kind: video, resource: ocw1806, lecture: 27, start: "00:00"}]
difficulty: 4
review: approved
---

## definition

实对称矩阵满足 $A=A^{T}$。它的特征值全是实数，并且可以选出一组完整的标准正交特征向量，因此可以写成

$$A=Q\Lambda Q^{T},$$

其中 $Q$ 是正交矩阵，$\Lambda$ 是对角矩阵。这个分解称为谱定理。

对称矩阵 $A$ 若对一切非零实向量 $\vec{x}$ 都有 $\vec{x}^{T}A\vec{x}>0$，则称为正定矩阵。等价判据有四条：所有特征值为正；所有顺序主子式为正；消元后所有主元为正；$\vec{x}^{T}A\vec{x}$ 对一切非零向量恒正。把条件放宽到 $\vec{x}^{T}A\vec{x}\ge 0$ 时，$A$ 称为半正定矩阵，它允许有零特征值。

## intuition

对称矩阵的特征向量互相垂直，这是它与一般矩阵最重要的区别。一般矩阵的特征向量可能斜交甚至不存在实特征向量，对称矩阵则总能给出一个正交的特征向量组，相当于找到了矩阵作用的主轴方向。

正定性刻画的是 $\vec{x}^{T}A\vec{x}$ 的碗形形状。$\vec{x}^{T}A\vec{x}$ 恒正意味着这个二次曲面像一个开口向上的碗，只有一个最低点。只要有一个方向让它变负，曲面就变成马鞍形。

## example

取 $A=\begin{bmatrix}2&6\\6&20\end{bmatrix}$。两个顺序主子式分别是 $2$ 与 $2\cdot 20-36=4$，都为正，所以 $A$ 正定。

它的特征值由 $\lambda^{2}-22\lambda+4=0$ 给出，两个根都为正。它的表达式

$$\vec{x}^{T}A\vec{x}=2x_1^{2}+12x_1x_2+20x_2^{2}$$

恒大于零，除原点外不会取零。

## counterexample

$A=\begin{bmatrix}2&6\\6&18\end{bmatrix}$ 不是正定，而是半正定。行列式 $2\cdot 18-36=0$，特征值为 $0$ 与 $20$。这个表达式可以配方成 $2(x_1+3x_2)^{2}$，在 $x_1=3$、$x_2=-1$ 时取零，而 $\vec{x}$ 非零，违反了严格正定的要求。

再看 $A=\begin{bmatrix}1&2\\2&1\end{bmatrix}$，特征值是 $3$ 与 $-1$，一个为正一个为负，这个表达式在某些方向上取负值，矩阵不定。

## misconception

常见错误是认为对称矩阵一定正定。对称只保证特征值为实数，正负要看具体值。$\begin{bmatrix}0&1\\1&0\end{bmatrix}$ 对称但特征值为 $1$ 与 $-1$，不定。

另一个错误是只检查对角线元素是否为正。$\begin{bmatrix}2&6\\6&18\end{bmatrix}$ 的对角线都是正的，但它只是半正定。必须检查行列式或主元。
