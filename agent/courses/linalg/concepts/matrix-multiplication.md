---
id: matrix-multiplication
name: 矩阵乘法
name_en: Matrix Multiplication
module: m1
prereq: [elimination]
sources:
  - {kind: notes, resource: ocw1806, lecture: 3, page: 1}
  - {kind: video, resource: ocw1806, lecture: 3, start: "00:00"}
difficulty: 2
review: approved
---

## definition

设 $A$ 是 $m\times n$ 矩阵，$B$ 是 $n\times p$ 矩阵。乘积 $AB$ 是 $m\times p$ 矩阵，其第 $i$ 行第 $j$ 列元素等于 $A$ 的第 $i$ 行与 $B$ 的第 $j$ 列对应分量乘积之和：

$$(AB)_{ij}=\sum_{k=1}^{n}A_{ik}B_{kj}.$$

矩阵乘法要求左矩阵的列数等于右矩阵的行数。对角线上全是 $1$、其余位置全是 $0$ 的方阵叫单位矩阵，记作 $I$，任何矩阵乘上它都不改变。

用若干条横线与竖线把矩阵切成几块，每一块是分块矩阵。尺寸对得上的分块矩阵可以按块的乘法相乘：把 $A$ 切成 $\begin{bmatrix}A_1&A_2\end{bmatrix}$，把 $B$ 切成 $\begin{bmatrix}B_1\\B_2\end{bmatrix}$，则 $AB=A_1B_1+A_2B_2$。

方阵 $A$ 如果存在同阶方阵 $B$ 使 $BA=I$ 且 $AB=I$，称 $A$ 可逆，$B$ 是 $A$ 的逆矩阵，记作 $A^{-1}$。逆矩阵存在时唯一：若 $B$ 与 $C$ 都满足，则 $B=BI=B(AC)=(BA)C=IC=C$。

求逆可以直接用消元。把 $A$ 与单位矩阵并排写成 $[A\mid I]$，对这一整块做行变换，把左边的 $A$ 化成 $I$。右边随之变成什么，它就是 $A^{-1}$。

## intuition

把 $B$ 的每一列看成 $\mathbb{R}^n$ 中的向量，$AB$ 的第 $j$ 列就是 $A$ 作用在 $B$ 第 $j$ 列上的结果。矩阵乘法因此表示两个映射的复合：先做 $B$ 表示的映射，再做 $A$ 表示的映射。

从行的角度看，$AB$ 的第 $i$ 行是 $A$ 的第 $i$ 行对 $B$ 的各行做线性组合。

## example

$$A=\begin{bmatrix}1&2&3\\4&5&6\end{bmatrix}$$

是 $2\times 3$ 矩阵，

$$B=\begin{bmatrix}1&2\\0&1\\1&0\end{bmatrix}$$

是 $3\times 2$ 矩阵。乘积是 $2\times 2$ 矩阵。

第一行第一列：$1\cdot 1+2\cdot 0+3\cdot 1=4$。
第一行第二列：$1\cdot 2+2\cdot 1+3\cdot 0=4$。
第二行第一列：$4\cdot 1+5\cdot 0+6\cdot 1=10$。
第二行第二列：$4\cdot 2+5\cdot 1+6\cdot 0=13$。

所以

$$AB=\begin{bmatrix}4&4\\10&13\end{bmatrix}.$$

同一套行变换可以用来求逆。取

$$A=\begin{bmatrix}2&1\\1&1\end{bmatrix},$$

先拼成 $[A\mid I]$：

$$\left[\begin{array}{cc|cc}2&1&1&0\\1&1&0&1\end{array}\right].$$

第一行乘以 $\frac{1}{2}$，得 $\left[\begin{array}{cc|cc}1&\frac{1}{2}&\frac{1}{2}&0\\1&1&0&1\end{array}\right]$。第二行减去第一行，得 $\left[\begin{array}{cc|cc}1&\frac{1}{2}&\frac{1}{2}&0\\0&\frac{1}{2}&-\frac{1}{2}&1\end{array}\right]$。第二行乘以 $2$，得 $\left[\begin{array}{cc|cc}1&\frac{1}{2}&\frac{1}{2}&0\\0&1&-1&2\end{array}\right]$。第一行减去第二行的一半，得 $\left[\begin{array}{cc|cc}1&0&1&-1\\0&1&-1&2\end{array}\right]$。

左边已经是 $I$，右边就是

$$A^{-1}=\begin{bmatrix}1&-1\\-1&2\end{bmatrix}.$$

验算第一行第一列：$2\cdot 1+1\cdot(-1)=1$。

## counterexample

$\begin{bmatrix}1&2\end{bmatrix}$ 与 $\begin{bmatrix}3&4\end{bmatrix}$ 都是 $1\times 2$ 矩阵。把这两个矩阵按顺序相乘没有定义，因为左矩阵有 $2$ 列，右矩阵只有 $1$ 行。矩阵乘法要求左矩阵的列数等于右矩阵的行数，这两个维度不匹配。

还有一类方阵根本没有逆矩阵。$A=\begin{bmatrix}1&2\\2&4\end{bmatrix}$ 的第二行是第一行的 $2$ 倍，用第一行消去第二行时，第二行整行变成零。左边出现全零行，再做行变换也化不成 $I$，所以这个 $A$ 不存在逆矩阵。

## misconception

常见错误是假设 $AB=BA$。矩阵乘法一般不交换。即使两个乘积都有定义，$AB$ 与 $BA$ 的维度也可能不同；维度相同时，元素也通常不相等。例如

$$\begin{bmatrix}0&1\\0&0\end{bmatrix}\begin{bmatrix}0&0\\1&0\end{bmatrix}=\begin{bmatrix}1&0\\0&0\end{bmatrix},\qquad \begin{bmatrix}0&0\\1&0\end{bmatrix}\begin{bmatrix}0&1\\0&0\end{bmatrix}=\begin{bmatrix}0&0\\0&1\end{bmatrix}.$$

另一个错误是以为所有方阵都有逆矩阵，或者以为长方形矩阵也能求逆。逆矩阵只对方阵定义，而且要把左边化成 $I$ 才存在；行变换做到一半出现全零行，就说明逆矩阵不存在。
