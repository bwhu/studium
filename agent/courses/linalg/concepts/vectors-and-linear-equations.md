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

$\mathbb{R}^n$ 中的向量是 $n$ 个实数组成的有序数组。给定向量 $\vec{v}_1,\dots,\vec{v}_k$ 与实数 $c_1,\dots,c_k$，表达式

$$c_1\vec{v}_1+\cdots+c_k\vec{v}_k$$

称为这些向量的线性组合。

含 $n$ 个未知数的 $m$ 个线性方程联立起来称为线性方程组，可以写成 $A\vec{x}=\vec{b}$。矩阵 $A$ 称为这个方程组的系数矩阵，等号右边的常数按方程顺序排成的向量 $\vec{b}$ 称为右端向量。矩阵 $A$ 的每一列是一个 $\mathbb{R}^m$ 中的向量，$A\vec{x}$ 是 $A$ 的各列以 $\vec{x}$ 的分量为系数的线性组合。

## intuition

两个未知数的两个方程对应平面上两条直线。方程组的解是两条直线的交点。三条或更多直线可以交于一点、交于一条线、互不相交，或者完全重合。

把 $A\vec{x}$ 看成列向量的组合以后，求解就是问：目标向量 $\vec{b}$ 能否由 $A$ 的列组合出来，组合系数是什么。

## example

解方程组

$$2x+y=5,\qquad x-y=1.$$

两式相加得 $3x=6$，所以 $x=2$。代回第二式得 $2-y=1$，所以 $y=1$。把系数、右端项与解分别排成列：

$$A=\begin{bmatrix}2&1\\1&-1\end{bmatrix},\qquad \vec{b}=\begin{bmatrix}5\\1\end{bmatrix},\qquad \vec{x}=\begin{bmatrix}2\\1\end{bmatrix}.$$

按定义验算，$A\vec{x}$ 是 $A$ 的两列以 $\vec{x}$ 的分量为系数相加：

$$A\vec{x}=2\begin{bmatrix}2\\1\end{bmatrix}+1\begin{bmatrix}1\\-1\end{bmatrix}=\begin{bmatrix}4\\2\end{bmatrix}+\begin{bmatrix}1\\-1\end{bmatrix}=\begin{bmatrix}5\\1\end{bmatrix},$$

与 $\vec{b}$ 一致。

## counterexample

方程组

$$x+y=2,\qquad 2x+2y=5$$

没有解。第二个方程左边是第一个方程左边的两倍，右边却是 $2$ 的两倍再加 $1$，两个方程要求同一个量同时等于两个不同的值。

## misconception

常见错误是把系数矩阵 $A$ 与右端向量 $\vec{b}$ 塞进同一个符号里，写成「方程组 $A$」，然后忘了 $\vec{b}$ 也是数据的一部分。正确的写法是每写出一个 $A$，就把对应的 $\vec{b}$ 单独写出来，例如 $A=\begin{bmatrix}2&1\\1&-1\end{bmatrix}$ 配 $\vec{b}=\begin{bmatrix}5\\1\end{bmatrix}$，两个数组决定同一个方程组。

判断这类方程组有没有解，要看 $\vec{b}$ 落在 $A$ 的列组合能到达的范围里；把范围算出来的方法在下一讲。
