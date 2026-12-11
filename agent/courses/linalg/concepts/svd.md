---
id: svd
name: 奇异值分解
name_en: Singular Value Decomposition
module: m3
prereq: [similar-matrices-jordan]
sources: [{kind: notes, resource: ocw1806, lecture: 31, page: 1}, {kind: video, resource: ocw1806, lecture: 31, start: "00:00"}]
difficulty: 5
review: approved
---

## definition

任意 $m\times n$ 矩阵 $A$ 都可以分解为

$$A=U\Sigma V^{T},$$

这个分解称为奇异值分解，简称 SVD。其中 $U$ 是 $m$ 阶正交矩阵，$V$ 是 $n$ 阶正交矩阵，$\Sigma$ 是 $m\times n$ 的对角矩阵，对角元素

$$\sigma_1\geq\sigma_2\geq\cdots\geq 0$$

称为奇异值。

奇异值是 $A^{T}A$ 特征值的平方根。$V$ 的列是 $A^{T}A$ 的单位特征向量，称为右奇异向量；$U$ 的前 $r$ 列由 $A\vec{v}_i/\sigma_i$ 给出，称为左奇异向量。对称正定矩阵的谱分解 $A=Q\Lambda Q^{T}$ 是 SVD 在 $U=V$ 时的特例。

## intuition

SVD 把任何矩阵的作用拆成三步：先用 $V^{T}$ 旋转输入空间，再用 $\Sigma$ 沿坐标轴拉伸或压缩，最后用 $U$ 旋转输出空间。任何矩阵，不管是不是方阵、可不可逆，都能这样拆。

奇异值度量各方向的伸缩倍数，按从大到小排列。最大的奇异值决定矩阵能把向量拉多长，为零的奇异值个数给出秩的缺口。这解释了为什么 $A^{T}A$ 的特征值非负：它是 $\lVert A\vec{x}\rVert^{2}$ 在单位球上的极值。

## example

取 $A=\begin{bmatrix}4&0\\3&-5\end{bmatrix}$。计算

$$A^{T}A=\begin{bmatrix}25&-15\\-15&25\end{bmatrix},$$

它的特征值为 $40$ 与 $10$，所以奇异值是 $\sqrt{40}$ 与 $\sqrt{10}$。

$A^{T}A$ 的迹为 $50$，等于两个特征值之和 $40+10$，也等于 $A$ 的四个元素平方和 $16+0+9+25$。这个恒等式说明奇异值的平方和等于矩阵的 Frobenius 范数平方。

## counterexample

若 $A$ 的秩小于列数，必然有奇异值为零。例如 $A=\begin{bmatrix}1&2\\2&4\end{bmatrix}$，

$$A^{T}A=\begin{bmatrix}5&10\\10&20\end{bmatrix},$$

特征值为 $25$ 与 $0$，奇异值为 $5$ 与 $0$。

奇异值为零对应被矩阵压成零的方向，这些方向构成零空间，与 SVD 中 $V$ 的后几列对应。

## misconception

常见错误是认为 SVD 只对方阵存在。SVD 对任意 $m\times n$ 矩阵都存在，$\Sigma$ 的形状随 $A$ 的形状变化，非对角位置补零。

另一个错误是把奇异值当成特征值。只有对称正定矩阵两者才相同，一般矩阵的奇异值是非负数，而特征值可能为负或为复数。
