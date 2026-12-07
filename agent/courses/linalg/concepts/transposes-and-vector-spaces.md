---
id: transposes-and-vector-spaces
name: 转置、置换与向量空间
name_en: Transposes, Permutations, Vector Spaces
module: m1
prereq: [lu-factorization]
sources: [{kind: notes, resource: ocw1806, lecture: 5, page: 1}, {kind: video, resource: ocw1806, lecture: 5, start: "00:00"}]
difficulty: 3
review: approved
---

## definition

转置把矩阵的行与列互换，第 $i$ 行第 $j$ 列的元素搬到第 $j$ 行第 $i$ 列。矩阵满足 $A^{T}=A$ 时称为对称矩阵。任意矩阵 $R$ 都有 $R^{T}R$ 对称，因为

$$(R^{T}R)^{T}=R^{T}(R^{T})^{T}=R^{T}R.$$

置换矩阵由单位矩阵交换若干行得到，左乘它交换被乘矩阵的行，右乘它交换列。置换矩阵满足 $P^{-1}=P^{T}$，也就是 $P^{T}P=I$。

向量空间是对线性组合封闭的向量集合：任意两个向量 $\boldsymbol{v}$、$\boldsymbol{w}$ 与任意实数 $c$、$d$，组合 $c\boldsymbol{v}+d\boldsymbol{w}$ 仍在集合内。包含在某个向量空间内部的向量空间称为子空间。$\mathbb{R}^2$ 的子空间只有三个：原点、过原点的直线、整个平面。

## intuition

消元遇到零主元时要换行，换行本身就是一次置换，所以分解写成 $PA=LU$ 而不是 $A=LU$。置换矩阵的逆等于它的转置，这一点让 $PA=LU$ 可以随时改写成 $A=P^{T}LU$。

子空间的判定核心是原点。任何子空间都要包含零向量，因为对标量乘法封闭意味着可以取 $c=0$。平面里一条不过原点的直线，把它上面的向量乘以 $0$ 就落到原点，而原点不在直线上，所以它不是子空间。

## example

取

$$R=\begin{bmatrix}1&2\\3&4\\5&6\end{bmatrix}.$$

它的转置是 $R^{T}=\begin{bmatrix}1&3&5\\2&4&6\end{bmatrix}$，乘积

$$R^{T}R=\begin{bmatrix}35&44\\44&56\end{bmatrix},$$

其中 $(1,1)$ 元素 $1^{2}+3^{2}+5^{2}=35$，$(1,2)$ 元素 $1\cdot 2+3\cdot 4+5\cdot 6=44$。这个矩阵关于对角线对称。

置换矩阵 $P=\begin{bmatrix}0&1\\1&0\end{bmatrix}$ 满足 $P^{T}P=I$，用它左乘 $A$ 得到的是把 $A$ 的两行对调的结果。

## counterexample

$\mathbb{R}^2$ 中所有两个分量都为正的向量构成的集合不是子空间。它对加法封闭：两个正向量相加仍然两个分量为正。但取 $c=-5$ 乘以 $\begin{bmatrix}1\\1\end{bmatrix}$ 得到 $\begin{bmatrix}-5\\-5\end{bmatrix}$，第二个分量为负，离开了这个集合。它对标量乘法不封闭，而子空间要求对一切实数封闭。

同样，$\mathbb{R}^2$ 中不经过原点的直线不是子空间，理由是不含零向量。

## misconception

常见错误是认为对加法封闭就构成子空间。正象限的例子说明加法封闭与标量乘法封闭是两条独立要求，缺一条就不成立。

另一个错误是把子空间理解成任何子集。$\mathbb{R}^2$ 的子集有无限多个，而子空间只有原点、过原点的直线、整个平面这三个，因为除此之外的集合要么不含原点，要么对某个线性组合不封闭。
