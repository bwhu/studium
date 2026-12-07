---
id: pseudoinverse
name: 左逆、右逆与伪逆
name_en: Left and Right Inverses, Pseudoinverse
module: m3
prereq: [change-of-basis]
sources: [{kind: notes, resource: ocw1806, lecture: 34, page: 1}, {kind: video, resource: ocw1806, lecture: 34, start: "00:00"}]
difficulty: 5
review: approved
---

## definition

方阵且满秩时 $A$ 有两侧逆 $A^{-1}$，满足 $AA^{-1}=A^{-1}A=I$。长方形矩阵不可能有两侧逆。

列满秩（$r=n$）时 $A^{T}A$ 可逆，左逆为

$$A_{\text{left}}^{-1}=(A^{T}A)^{-1}A^{T},$$

满足 $A_{\text{left}}^{-1}A=I$，但 $AA_{\text{left}}^{-1}$ 是投影矩阵而非单位矩阵。行满秩（$r=m$）时 $AA^{T}$ 可逆，右逆为 $A^{T}(AA^{T})^{-1}$，满足 $AA_{\text{right}}^{-1}=I$。

一般情形用伪逆

$$A^{+}=V\Sigma^{+}U^{T},$$

其中 $\Sigma^{+}$ 把非零奇异值取倒数、零保持为零，再转置。伪逆对任意矩阵都存在，秩亏时给出最小范数的最小二乘解。

## intuition

左逆与右逆是「尽可能接近逆」的产物。列满秩时 $A$ 的列独立，$A\boldsymbol{x}=\boldsymbol{b}$ 至多一个解，左逆把 $\boldsymbol{b}$ 映到那个解（若存在），映不到的部分被投影掉。

伪逆统一了所有情形。四条 Moore-Penrose 条件

$$AA^{+}A=A,\quad A^{+}AA^{+}=A^{+},\quad (AA^{+})^{T}=AA^{+},\quad (A^{+}A)^{T}=A^{+}A$$

唯一确定伪逆，满秩时它退化为左逆或右逆。

## example

取

$$A=\begin{bmatrix}1&0\\0&1\\1&1\end{bmatrix},$$

三行两列，列满秩。

$$A^{T}A=\begin{bmatrix}2&1\\1&2\end{bmatrix},\qquad (A^{T}A)^{-1}=\frac{1}{3}\begin{bmatrix}2&-1\\-1&2\end{bmatrix}.$$

于是左逆 $A_{\text{left}}^{-1}=(A^{T}A)^{-1}A^{T}$ 是 $2\times 3$ 矩阵，用它左乘 $A$ 得到 $2\times 2$ 单位矩阵。这个左逆正是最小二乘解 $\boldsymbol{x}=(A^{T}A)^{-1}A^{T}\boldsymbol{b}$ 的系数矩阵。

## counterexample

若 $A$ 的列不满秩，例如 $A=\begin{bmatrix}1&1\\1&1\end{bmatrix}$，则

$$A^{T}A=\begin{bmatrix}2&2\\2&2\end{bmatrix}$$

奇异，左逆公式失效。

这类矩阵既没有左逆也没有右逆。它对应的方程 $A\boldsymbol{x}=\boldsymbol{b}$ 要么无解要么有无穷多解，只能用伪逆取其中长度最小的解。

## misconception

常见错误是认为 $AA_{\text{left}}^{-1}=I$。左逆只保证在左边乘出单位矩阵，右边乘出的是到列空间的投影矩阵，两者只有在方阵满秩时才同时成立。

另一个错误是把伪逆理解成「取每个元素倒数」。伪逆通过奇异值分解定义，对零奇异值取零而不是取无穷，这才让它对秩亏矩阵也有定义。
