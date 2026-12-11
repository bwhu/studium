---
id: solving-ax-0
name: 求解 Ax=0
name_en: Solving Ax = 0, Pivot Variables, Special Solutions
module: m1
prereq: [column-space-and-nullspace]
sources: [{kind: notes, resource: ocw1806, lecture: 7, page: 1}, {kind: video, resource: ocw1806, lecture: 7, start: "00:00"}]
difficulty: 3
review: approved
---

## definition

右端全是零的方程组 $A\vec{x}=\vec{0}$ 称为齐次方程组。对 $m\times n$ 矩阵 $A$ 做消元，把主元所在列称为主元列，其余列称为自由列。主元列的个数就是秩 $r$，主元列对应的未知数称为主变量，自由列对应的未知数称为自由变量，自由变量的个数为 $n-r$。

继续把主元上方也消成零，得到简化行阶梯形 $R$。$R$ 中每个自由变量取 $1$、其余自由变量取 $0$，回代解出主变量，得到零空间的一个解。让每个自由变量轮流取 $1$ 的这 $n-r$ 个解称为基础解系，零空间的每个向量都是它们的组合。

## intuition

主变量由自由变量决定，自由变量可以任意取值。这就是「自由」的含义：方程组对它们的取值不作约束，它们是可以自由拨动的参数。

消元过程中对 $A$ 施加的行变换不改变 $A\vec{x}=\vec{0}$ 的解，因为每一步行变换都等价于左乘一个可逆矩阵，等式两边同时乘同一个可逆矩阵不改变解集。这一点与列空间不同：行变换会改变列空间。

## example

取

$$A=\begin{bmatrix}1&2&2&2\\2&4&6&8\\3&6&8&10\end{bmatrix}.$$

第二行减去两倍第一行得到 $\begin{bmatrix}0&0&2&4\end{bmatrix}$，第三行减去三倍第一行也得到 $\begin{bmatrix}0&0&2&4\end{bmatrix}$，两行相消后第三行全为零。第二列的 $4$ 与主元列成比例，不含主元，成为自由列。继续把主元上方消干净得到

$$R=\begin{bmatrix}1&2&0&-2\\0&0&1&2\\0&0&0&0\end{bmatrix}.$$

秩为 $2$，自由变量为 $x_2$ 与 $x_4$。取 $x_2=1$、$x_4=0$ 得 $\begin{bmatrix}-2\\1\\0\\0\end{bmatrix}$；取 $x_2=0$、$x_4=1$ 得 $\begin{bmatrix}2\\0\\-2\\1\end{bmatrix}$。零空间是这两个向量的全部组合。

## counterexample

若把两个自由变量都取 $0$，回代得到的是零向量。这样只得到零空间里的一个元素，不能张成零空间。要让这些解组合出整个零空间，必须让每个自由变量轮流取 $1$，其余取 $0$。

另一个需要注意的情形是全零列。零列一定不含主元，它对应的未知数是自由变量，但取它为 $1$ 得到的那个解仍然有效。

## misconception

常见错误是认为消元破坏了原方程组的解。行变换每一步都能撤销，$A\vec{x}=\vec{0}$ 与 $R\vec{x}=\vec{0}$ 同解，所以零空间完全保持。

另一个错误是把自由变量的取值当成唯一确定的值。自由变量的每一种取值组合都给出零空间的一个向量，零空间包含所有这些向量。
