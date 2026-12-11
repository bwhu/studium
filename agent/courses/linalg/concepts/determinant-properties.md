---
id: determinant-properties
name: 行列式的性质
name_en: Properties of Determinants
module: m2
prereq: [gram-schmidt]
sources: [{kind: notes, resource: ocw1806, lecture: 19, page: 1}, {kind: video, resource: ocw1806, lecture: 19, start: "00:00"}]
difficulty: 3
review: approved
---

## definition

行列式是与方阵关联的一个数，记作 $\det A$。矩阵可逆当且仅当行列式不为零。行列式为零的方阵称为奇异矩阵，它的列线性相关，$A\vec{x}=\vec{0}$ 有非零解。三条基本性质确定了行列式的全部行为：单位矩阵的行列式为 $1$；交换两行使行列式变号；行列式对每一行分别是线性的。

由这三条推出若干常用性质：两行相同则行列式为零；把一行的倍数加到另一行不改变行列式；某行全零则行列式为零；三角矩阵的行列式等于对角元素之积；$\det(AB)=\det A\cdot\det B$；$\det(A^{T})=\det A$。

## intuition

行列式的几何含义是矩阵对体积的缩放倍数。单位矩阵对应体积不变，系数 $1$；交换两行相当于镜像，体积不变但定向反转，所以变号；某一行乘 $t$ 让整个平行体的一个方向拉长 $t$ 倍，体积也乘 $t$。

行列式为零意味着变换把空间压扁到更低维，体积变成零，这正好对应矩阵不可逆、列向量线性相关，这样的方阵称为奇异矩阵。

## example

对

$$A=\begin{bmatrix}2&1\\8&7\end{bmatrix},\qquad \det A=2\cdot 7-1\cdot 8=6.$$

用消元验证：第一步消元后得到 $\begin{bmatrix}2&1\\0&3\end{bmatrix}$，三角矩阵的行列式等于对角元之积 $2\cdot 3=6$，与直接计算一致。

对三阶三角矩阵 $\begin{bmatrix}2&1&3\\0&5&4\\0&0&7\end{bmatrix}$，行列式直接等于 $2\cdot 5\cdot 7=70$，不需要展开。

## counterexample

$\det(A+B)$ 一般不等于 $\det A+\det B$。取 $A=I$、$B=I$，两者行列式都是 $1$，但 $A+B=2I$ 的行列式是 $4$，而 $1+1=2$。

这个反例说明行列式不是矩阵元素整体的线性函数，它只对单独一行线性。

## misconception

常见错误是把 $\det(A+B)$ 拆成 $\det A+\det B$。线性性质只作用于单独一行，同时改动两行会同时引入两个因子。

另一个错误是认为 $\det(AB)=\det A+\det B$。正确的法则是乘法，$\det(AB)=\det A\cdot\det B$，这一点从体积缩放的复合可以直接看出。
