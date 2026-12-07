---
id: vectors-and-linear-equations
name: 向量与线性方程组
name_en: Vectors and Linear Equations
module: m1
prereq: []
sources:
  - {kind: notes, resource: ocw1806, lecture: 1, page: 1}
  - {kind: video, resource: ocw1806, lecture: 1, start: "00:00"}
difficulty: 1
review: approved
---

## definition

$\mathbb{R}^n$ 中的向量是 $n$ 个实数组成的有序数组。给定向量 $\boldsymbol{v}_1,\dots,\boldsymbol{v}_k$ 与实数 $c_1,\dots,c_k$，表达式

$$c_1\boldsymbol{v}_1+\cdots+c_k\boldsymbol{v}_k$$

称为这些向量的线性组合。

含 $n$ 个未知数的 $m$ 个线性方程可以写成 $A\boldsymbol{x}=\boldsymbol{b}$。矩阵 $A$ 的每一列是一个 $\mathbb{R}^m$ 中的向量，$A\boldsymbol{x}$ 是 $A$ 的各列以 $\boldsymbol{x}$ 的分量为系数的线性组合。

## intuition

两个未知数的两个方程对应平面上两条直线。方程组的解是两条直线的交点。三条或更多直线可以交于一点、交于一条线、互不相交，或者完全重合。

把 $A\boldsymbol{x}$ 看成列向量的组合以后，求解就是问：目标向量 $\boldsymbol{b}$ 能否由 $A$ 的列组合出来，组合系数是什么。

## example

解方程组

$$2x+y=5,\qquad x-y=1.$$

两式相加得 $3x=6$，所以 $x=2$。代回第二式得 $2-y=1$，所以 $y=1$。矩阵形式为

$$A=\begin{bmatrix}2&1\\1&-1\end{bmatrix},\qquad \boldsymbol{b}=\begin{bmatrix}5\\1\end{bmatrix},\qquad \boldsymbol{x}=\begin{bmatrix}2\\1\end{bmatrix}.$$

直接验算

$$A\boldsymbol{x}=\begin{bmatrix}2\cdot 2+1\cdot 1\\1\cdot 2+(-1)\cdot 1\end{bmatrix}=\begin{bmatrix}5\\1\end{bmatrix}.$$

## counterexample

方程组

$$x+y=2,\qquad 2x+2y=5$$

没有解。第二个方程左边是第一个方程左边的两倍，右边却是 $2$ 的两倍再加 $1$，两个方程要求同一个量同时等于两个不同的值。

## misconception

常见错误是把系数矩阵 $A$ 与增广矩阵 $[A\mid\boldsymbol{b}]$ 混为一谈。$A$ 只记录未知数的系数，$\boldsymbol{b}$ 记录等号右边的常数。判断方程组是否有解时，需要比较 $A$ 与 $[A\mid\boldsymbol{b}]$ 的秩，单看 $A$ 无法决定。
