---
id: markov-and-fourier
name: 马尔可夫矩阵与傅里叶级数
name_en: Markov Matrices, Fourier Series
module: m2
prereq: [differential-equations-exp]
sources: [{kind: notes, resource: ocw1806, lecture: 25, page: 1}, {kind: video, resource: ocw1806, lecture: 25, start: "00:00"}]
difficulty: 5
review: approved
---

## definition

所有元素非负、且每一列元素之和等于 $1$ 的方阵称为马尔可夫矩阵。这类矩阵必然以 $1$ 为一个特征值，其余特征值的绝对值不超过 $1$。它的幂次 $A^{k}$ 在 $k$ 趋于无穷时趋向一个稳态矩阵，每一列都等于同一个概率向量。

傅里叶级数把函数展开成三角函数之和，展开系数通过内积求得，几何上就是把函数投影到一组正交基上。这组基由 $\sin$ 与 $\cos$ 构成，在平方可积函数空间里互相正交。

## intuition

马尔可夫矩阵描述概率转移：列是「从某个状态出发，下一步落到各状态的概率」。列和为 $1$ 是概率守恒。反复作用就是反复转移，长期看分布会稳定下来，稳定分布正是特征值 $1$ 对应的特征向量。

傅里叶展开与最小二乘是同一件事：在无穷维空间里，用一组正交函数去逼近给定函数，系数就是投影系数，误差与基正交。

## example

取马尔可夫矩阵

$$A=\begin{bmatrix}0.5&0.2\\0.5&0.8\end{bmatrix}.$$

两列之和都是 $1$。迹为 $1.3$，一个特征值是 $1$，另一个由迹减 $1$ 得 $0.3$。对应特征值 $1$ 的特征向量解 $(A-I)\boldsymbol{x}=\boldsymbol{0}$，得 $2x_1=4x_2$，即 $\boldsymbol{x}$ 在 $\begin{bmatrix}2\\5\end{bmatrix}$ 方向，归一化后成为稳态分布。

由于 $0.3<1$，$A^{k}$ 随 $k$ 增大趋于稳态。

## counterexample

若把第二列改成 $\begin{bmatrix}0.3\\0.8\end{bmatrix}$，列和为 $1.1$，矩阵不再是马尔可夫矩阵。此时 $1$ 不再是特征值，幂次不再收敛到稳态分布，长期行为会一直增长。

这说明「列和为 $1$」是稳态存在的根源。

## misconception

常见错误是认为马尔可夫矩阵只有一个特征值为 $1$。重根情形可能出现多个，但只要不可约且非周期，稳态唯一。

另一个错误是把马尔可夫矩阵的元素理解成行和为 $1$。本课程采用列和为 $1$ 的约定，对应左乘列向量，与行和为 $1$ 的约定互为转置，要看清楚教材的约定。
