---
id: cramers-rule
name: 克拉默法则与体积
name_en: Cramer's Rule, Inverse Matrix and Volume
module: m2
prereq: [determinant-formulas]
sources: [{kind: notes, resource: ocw1806, lecture: 21, page: 1}, {kind: video, resource: ocw1806, lecture: 21, start: "00:00"}]
difficulty: 4
review: approved
---

## definition

设 $C$ 是 $A$ 的代数余子式矩阵，则

$$A^{-1}=\frac{C^{T}}{\det A}.$$

注意转置：$A$ 的第一行余子式放进 $A^{-1}$ 的第一列。验证方式是检查 $AC^{T}=(\det A)I$。

克拉默法则给出 $A\boldsymbol{x}=\boldsymbol{b}$ 的分量公式：

$$x_j=\frac{\det A_j}{\det A},$$

其中 $A_j$ 是把 $A$ 的第 $j$ 列换成 $\boldsymbol{b}$ 得到的矩阵。行列式的几何含义是线性变换对体积的缩放倍数，$|\det A|$ 等于 $A$ 的列向量张成的平行体的体积。

## intuition

克拉默法则把解方程变成算行列式。它的价值不在于计算效率，而在于揭示解对数据的依赖关系：每个分量都是 $\boldsymbol{b}$ 的线性函数，分母是 $\det A$。

体积解释让行列式的许多性质变得显然。列向量线性相关时平行体被压扁，体积为零，行列式为零；交换两列相当于改变定向，体积不变但符号翻转。

## example

对

$$A=\begin{bmatrix}1&2\\3&4\end{bmatrix},\qquad \det A=-2.$$

代数余子式矩阵为 $\begin{bmatrix}4&-3\\-2&1\end{bmatrix}$，转置后除以行列式得

$$A^{-1}=\frac{1}{-2}\begin{bmatrix}4&-2\\-3&1\end{bmatrix}=\begin{bmatrix}-2&1\\ \tfrac{3}{2}&-\tfrac{1}{2}\end{bmatrix}.$$

检验第一行第一列：$1\cdot(-2)+2\cdot\tfrac{3}{2}=1$，确实是单位矩阵的对应元素。

## counterexample

$\det A=0$ 时克拉默法则失效。此时分母为零，$A\boldsymbol{x}=\boldsymbol{b}$ 要么无解要么有无穷多解，不存在唯一解。例如

$$A=\begin{bmatrix}1&2\\2&4\end{bmatrix},\qquad \boldsymbol{b}=\begin{bmatrix}1\\3\end{bmatrix},$$

$\det A=0$，两个方程矛盾。

体积解释也失效：列向量共线，平行体退化为线段，体积为零，无法用来做除法。

## misconception

常见错误是忘记对余子式矩阵转置，直接写成 $A^{-1}=C/\det A$。余子式按行排列后必须转置才能对应到逆矩阵的列。

另一个错误是认为克拉默法则适合编程求解。它需要计算 $n+1$ 个 $n$ 阶行列式，每个行列式按定义是 $n!$ 项，代价远超消元法，实际计算中只在 $n$ 很小时手工使用。
