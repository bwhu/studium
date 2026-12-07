---
id: similar-matrices-jordan
name: 相似矩阵与若尔当形
name_en: Similar Matrices and Jordan Form
module: m3
prereq: [positive-definite-minima]
sources: [{kind: notes, resource: ocw1806, lecture: 30, page: 1}, {kind: video, resource: ocw1806, lecture: 30, start: "00:00"}]
difficulty: 5
review: approved
---

## definition

两个同阶方阵 $A$ 与 $B$ 称为相似，指存在可逆矩阵 $M$ 使

$$B=M^{-1}AM.$$

相似关系把矩阵分成族，同一族内的矩阵表示同一个线性变换在不同基下的矩阵。

相似矩阵有相同的特征多项式、相同的特征值、相同的迹与行列式。可对角化的矩阵相似于对角矩阵 $\Lambda$。特征向量不足时无法对角化，但总可以化成若尔当形：分块对角矩阵，每块是主对角线为 $\lambda$、上对角线为 $1$ 的若尔当块。

对任意矩阵 $A$，若其列线性无关，则 $A^{T}A$ 是对称正定矩阵，因为

$$\boldsymbol{x}^{T}A^{T}A\boldsymbol{x}=\lVert A\boldsymbol{x}\rVert^{2},$$

列满秩时只有 $\boldsymbol{x}=\boldsymbol{0}$ 才使它为零。

## intuition

相似的本质是换坐标系。同一个变换，在不同的基下写出不同的矩阵，但这些矩阵描述的是同一件事，所以它们的一切与坐标无关的量都相同，特征值就是最重要的一个。

若尔当形是「最接近对角」的形式。特征值重复且特征向量不够时，无法把矩阵拆成纯缩放，只能在某个方向上再叠加一个剪切，剪切就体现为若尔当块上对角线上的 $1$。

## example

$A=\begin{bmatrix}0&1\\1&0\end{bmatrix}$ 与 $\Lambda=\begin{bmatrix}1&0\\0&-1\end{bmatrix}$ 相似，取 $M=\begin{bmatrix}1&1\\1&-1\end{bmatrix}$ 即得 $M^{-1}AM=\Lambda$。两者特征值都是 $1$ 与 $-1$。

$A=\begin{bmatrix}1&1\\0&1\end{bmatrix}$ 不可对角化，它本身就是一个若尔当块，特征值 $1$ 重复两次，只有一个特征向量方向。

## counterexample

特征值相同不代表相似。$\begin{bmatrix}1&0\\0&1\end{bmatrix}$ 与 $\begin{bmatrix}1&1\\0&1\end{bmatrix}$ 的特征值都是 $1,1$，但前者是单位矩阵，与任何矩阵相似都只能是它自己，后者不是单位矩阵，两者不相似。

完整的判据是若尔当形：两个复方阵相似，当且仅当它们在不计块排列的意义下有相同的若尔当形。单位矩阵的若尔当形是两个一阶块，而 $\begin{bmatrix}1&1\\0&1\end{bmatrix}$ 是一个二阶块，形状不同。

## misconception

常见错误是认为相似矩阵就是「看起来差不多」的矩阵。相似有严格定义 $B=M^{-1}AM$，特征值相同只是必要条件。

另一个错误是认为不可对角化就无法分析。若尔当形给出了完整的替代形式，任何复方阵都相似于某个若尔当形。
