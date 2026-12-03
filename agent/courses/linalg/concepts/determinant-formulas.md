---
id: determinant-formulas
name: 行列式公式与余子式
name_en: Determinant Formulas and Cofactors
module: m2
prereq: [determinant-properties]
sources: [{kind: notes, resource: ocw1806, lecture: 20, page: 1}, {kind: video, resource: ocw1806, lecture: 20, start: "00:00"}]
difficulty: 4
review: approved
---

## definition

大公式把 $n$ 阶行列式写成 $n!$ 项之和。每一项从每一行取一个元素、从每一列取一个元素，即取 $n$ 个位置构成一个排列，项的符号由排列的奇偶性决定，偶排列取正、奇排列取负：

$$\det A=\sum_{\sigma\in S_n}\operatorname{sgn}(\sigma)\,a_{1\sigma(1)}a_{2\sigma(2)}\cdots a_{n\sigma(n)}.$$

余子式 $C_{ij}$ 是去掉第 $i$ 行与第 $j$ 列后剩下子矩阵的行列式，配上一个符号 $(-1)^{i+j}$ 得到代数余子式。沿任意一行展开：

$$\det A=a_{i1}C_{i1}+a_{i2}C_{i2}+\cdots+a_{in}C_{in}.$$

## intuition

大公式的每一项对应「每行每列各取一个」的选法。$n$ 阶矩阵共有 $n!$ 种选法，但大多数选法在三角矩阵或稀疏矩阵上取到零元素，所以实际只有少数项非零。

余子式展开是递归算法。每展开一次，阶数降一，直到二阶可以直接算。选展开行时应挑零最多的那一行，能省掉大量无用项。

## example

对

$$A=\begin{bmatrix}1&2&3\\0&4&5\\1&0&6\end{bmatrix},$$

沿第一行展开：

$$\det A=1\,(4\cdot 6-5\cdot 0)-2\,(0\cdot 6-5\cdot 1)+3\,(0\cdot 0-4\cdot 1)=24+10-12=22.$$

三个二阶行列式分别对应三个代数余子式，符号依次是正、负、正。

## counterexample

对上三角矩阵

$$A=\begin{bmatrix}2&1&3\\0&5&4\\0&0&7\end{bmatrix}$$

用大公式要算六项，其中五项含零元素为零，只剩对角元之积 $70$。对这类矩阵直接读对角线更快，说明公式的选择要依据矩阵结构。

反过来，如果矩阵处处非零，余子式展开要算 $n$ 个 $n-1$ 阶行列式，递归下去代价很高，此时消元法更快。

## misconception

常见错误是忽略余子式的符号。$C_{ij}$ 前面的符号是 $(-1)^{i+j}$，从左上角开始正负交替，漏掉符号会让三阶以上的展开出错。

另一个错误是认为大公式中每一项的符号都为正。符号由排列的逆序数决定，一半为正一半为负，这是行列式变号性质的直接后果。
