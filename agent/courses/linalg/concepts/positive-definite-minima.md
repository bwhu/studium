---
id: positive-definite-minima
name: 正定矩阵与极小值
name_en: Positive Definite Matrices and Minima
module: m3
prereq: [complex-matrices-fft]
sources: [{kind: notes, resource: ocw1806, lecture: 29, page: 1}, {kind: video, resource: ocw1806, lecture: 29, start: "00:00"}]
difficulty: 4
review: approved
---

## definition

二次型

$$f(\boldsymbol{x})=\boldsymbol{x}^{T}A\boldsymbol{x}-2\boldsymbol{b}^{T}\boldsymbol{x}+c$$

的极小值问题由 $A$ 的正定性决定。若 $A$ 正定，$f$ 有唯一极小点，满足 $A\boldsymbol{x}=\boldsymbol{b}$，即 $\boldsymbol{x}=A^{-1}\boldsymbol{b}$，极小值为 $c-\boldsymbol{b}^{T}A^{-1}\boldsymbol{b}$。

若 $A$ 半正定但不正定，$f$ 在某条直线上取值不变，极小点不唯一或不存在。若 $A$ 不定，$f$ 在某些方向上无下界，没有极小点。

正定性可以用四个等价判据检验：所有特征值为正、所有顺序主子式为正、所有主元为正、二次型对非零向量恒正。

## intuition

把 $f$ 看成一片地形，$A$ 正定意味着地形是一个向上的碗，碗底唯一。求解 $A\boldsymbol{x}=\boldsymbol{b}$ 就是找碗底的位置，这也是最小二乘与许多优化问题的几何来源。

正定矩阵同时把整门课的几个概念串起来：主元为正对应消元顺利，行列式为正对应体积不翻转，特征值为正对应各主轴方向都向上弯。

## example

取

$$A=\begin{bmatrix}2&6\\6&20\end{bmatrix},\qquad \boldsymbol{b}=\begin{bmatrix}2\\8\end{bmatrix}.$$

极小点满足

$$2x_1+6x_2=2,\qquad 6x_1+20x_2=8.$$

把第一式乘 $3$ 得 $6x_1+18x_2=6$，与第二式相减得 $2x_2=2$，所以 $x_2=1$，代回得 $x_1=-2$。

极小点处的函数值是 $f$ 的最小值，任意偏离都会让 $\boldsymbol{x}^{T}A\boldsymbol{x}$ 这一项增大。

## counterexample

$$A=\begin{bmatrix}2&6\\6&18\end{bmatrix}$$

半正定，行列式为零。此时方程组 $A\boldsymbol{x}=\boldsymbol{b}$ 要么无解要么有无穷多解，对应 $f$ 的等高线是一条条平行直线，最小值在一条直线上取到，极小点不唯一。

若 $\boldsymbol{b}$ 不在 $A$ 的列空间里，方程无解，$f$ 沿某个方向持续下降，没有极小点。

## misconception

常见错误是把「极小点存在」与「矩阵可逆」当成两件事。对二次型而言两者等价：$A$ 正定必可逆，且只有正定才有唯一极小点。

另一个错误是认为极小值一定为零。极小值是 $c-\boldsymbol{b}^{T}A^{-1}\boldsymbol{b}$，只有当 $\boldsymbol{b}=\boldsymbol{0}$ 且 $c=0$ 时才为零。
