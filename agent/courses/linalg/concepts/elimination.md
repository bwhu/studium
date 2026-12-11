---
id: elimination
name: 消元
name_en: Elimination with Matrices
module: m1
prereq: [vectors-and-linear-equations]
sources:
  - {kind: notes, resource: ocw1806, lecture: 2, page: 1}
  - {kind: video, resource: ocw1806, lecture: 2, start: "00:00"}
difficulty: 2
review: approved
---

## definition

消元是对增广矩阵反复施加初等行变换，把系数部分化成上三角形式的过程。增广矩阵是把系数矩阵 $A$ 与右端向量 $\vec{b}$ 并排写成一个数组，用竖线隔开，例如 $[A\mid\vec{b}]$，这样每一行同时记录一个方程的左边与右边。三种初等行变换是交换两行、用非零数乘一行、把一行的倍数加到另一行。

主元是消元后每一行最左边的非零元素。用第 $i$ 行的主元消去第 $j$ 行同一列的元素时，乘数等于被消去元素除以主元。

消元结束后主对角线下方全是零的方阵称为上三角矩阵。从最后一个方程解出最后一个未知数、再逐个往上代入的过程称为回代。满足方程组的全部取值构成的集合称为这个方程组的解集；两个方程组的解集完全相同时，称它们同解。

## intuition

每个方程是一个约束。把一行的倍数减到另一行，相当于用两个约束构造一个新约束，新约束与原来的两个约束同时成立。这个操作消掉一个未知数，方程个数不变，解集也不变。

消元的目标是把方程组变成容易回代的形式：最后一个方程只含一个未知数，倒数第二个方程含两个，依此类推。

## example

对矩阵

$$A=\begin{bmatrix}2&4\\1&3\end{bmatrix}$$

用第一行消去第二行第一列。乘数为 $1/2$。第二行减去第一行的 $1/2$：

$$\begin{bmatrix}1-\tfrac{1}{2}\cdot 2,& 3-\tfrac{1}{2}\cdot 4\end{bmatrix}=\begin{bmatrix}0&1\end{bmatrix}.$$

得到上三角矩阵 $\begin{bmatrix}2&4\\0&1\end{bmatrix}$。主元是 $2$ 与 $1$。

## counterexample

矩阵

$$A=\begin{bmatrix}0&2\\1&3\end{bmatrix}$$

的第一行第一列是 $0$，无法直接用它消去第二行。此时必须先交换两行，得到 $\begin{bmatrix}1&3\\0&2\end{bmatrix}$，再继续消元。忽略零主元会导致除法无定义。

## misconception

常见错误是认为行变换会改变方程组的解集。三种初等行变换每一步都能反向撤销，撤销之后回到原来的方程组，所以变换前后的方程组同解。改变的是矩阵的写法，解集保持不变。
