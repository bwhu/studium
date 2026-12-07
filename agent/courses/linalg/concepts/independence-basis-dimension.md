---
id: independence-basis-dimension
name: 线性无关、基与维数
name_en: Independence, Basis and Dimension
module: m1
prereq: [solving-ax-b]
sources: [{kind: notes, resource: ocw1806, lecture: 9, page: 1}, {kind: video, resource: ocw1806, lecture: 9, start: "00:00"}]
difficulty: 3
review: approved
---

## definition

一组向量 $\boldsymbol{x}_1,\dots,\boldsymbol{x}_n$ 线性无关，指的是

$$c_1\boldsymbol{x}_1+\cdots+c_n\boldsymbol{x}_n=\boldsymbol{0}$$

只有全零系数解。以这些向量为列组成矩阵 $A$，无关等价于 $N(A)=\{\boldsymbol{0}\}$，等价于秩等于列数，等价于没有自由变量。

一组向量张成空间 $S$，指的是 $S$ 由它们的所有线性组合构成。既是无关组又张成 $S$ 的向量序列称为 $S$ 的一组基。基的向量个数称为 $S$ 的维数，这个数不依赖基的选择。

## intuition

无关意味着每一列都提供新的方向，没有一列能被其余列组合出来。张成意味着这个空间里的每个向量都能由这组向量拼出来。基同时满足两条，所以它既没有冗余、也没有遗漏。

从几何上看，两个向量无关当且仅当它们不在同一条过原点的直线上，三个向量无关当且仅当它们不在同一个过原点的平面上。

## example

$\mathbb{R}^3$ 的标准基是

$$\begin{bmatrix}1\\0\\0\end{bmatrix},\quad \begin{bmatrix}0\\1\\0\end{bmatrix},\quad \begin{bmatrix}0\\0\\1\end{bmatrix}.$$

它们无关，因为 $c_1=c_2=c_3=0$ 是唯一解；它们张成 $\mathbb{R}^3$，因为任意 $\begin{bmatrix}a\\b\\c\end{bmatrix}$ 都等于 $a$ 倍第一个加 $b$ 倍第二个加 $c$ 倍第三个。

再看

$$A=\begin{bmatrix}1&1&2\\2&2&5\\3&3&8\end{bmatrix}.$$

第一列与第二列完全相同，第三列等于第一列加一个由消元算出的组合，秩为 $2$，因此三列相关，不构成 $\mathbb{R}^3$ 的基。

## counterexample

上面这个 $A$ 的三列不能作为 $\mathbb{R}^3$ 的基。它们张成的只是 $\mathbb{R}^3$ 中的一个二维平面，平面外的向量无法表示。

反过来，只取 $A$ 的第一列与第二列也不能作为基，因为它们相同，彼此相关，张成的是一维直线。

## misconception

常见错误是认为张成空间的一组向量必须线性无关。张成集的向量个数可以多于维数，多出来的向量是冗余的，去掉冗余后仍是张成集。

另一个错误是认为基唯一。同一个空间有无穷多组基，$\mathbb{R}^2$ 里任意两个不共线的向量都是基。维数才是不变量。
