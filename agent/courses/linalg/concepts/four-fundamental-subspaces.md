---
id: four-fundamental-subspaces
name: 四个基本子空间
name_en: The Four Fundamental Subspaces
module: m1
prereq: [independence-basis-dimension]
sources: [{kind: notes, resource: ocw1806, lecture: 10, page: 1}, {kind: video, resource: ocw1806, lecture: 10, start: "00:00"}]
difficulty: 4
review: approved
---

## definition

$m\times n$ 矩阵 $A$ 确定四个子空间。列空间 $C(A)$ 在 $\mathbb{R}^m$ 中，由主元列张成，维数 $r$。零空间 $N(A)$ 在 $\mathbb{R}^n$ 中，由 $n-r$ 个特解张成，维数 $n-r$。行空间 $C(A^{T})$ 在 $\mathbb{R}^n$ 中，由 $R$ 的前 $r$ 行张成，维数 $r$。左零空间 $N(A^{T})$ 在 $\mathbb{R}^m$ 中，维数 $m-r$。

两个正交关系把四个空间配成对：$N(A)$ 是行空间在 $\mathbb{R}^n$ 中的正交补，$N(A^{T})$ 是列空间在 $\mathbb{R}^m$ 中的正交补。

## intuition

四个空间的维数只由 $r$、$m$、$n$ 三个数决定，这就是线性代数的大图景：输入空间 $\mathbb{R}^n$ 被劈成行空间与零空间两块，输出空间 $\mathbb{R}^m$ 被劈成列空间与左零空间两块，两块的大小互补。

行空间与零空间互为正交补，因为 $A\boldsymbol{x}=\boldsymbol{0}$ 的每一个方程都是在说 $\boldsymbol{x}$ 与 $A$ 的某一行正交。列空间与左零空间的关系同理，把 $A$ 换成 $A^{T}$ 就得到。

## example

取

$$A=\begin{bmatrix}1&2&3&1\\1&1&2&1\\1&1&2&1\end{bmatrix}.$$

消元后

$$R=\begin{bmatrix}1&0&1&1\\0&1&1&0\\0&0&0&0\end{bmatrix},$$

秩为 $2$。

于是 $\dim C(A)=2$，$\dim N(A)=4-2=2$，$\dim C(A^{T})=2$，$\dim N(A^{T})=3-2=1$。左右零空间的维数一般不相等，因为它们的维数分别由 $n$ 与 $m$ 减去同一个 $r$。

## counterexample

对 $A=\begin{bmatrix}1&2\\2&4\end{bmatrix}$，$m=n=2$，$r=1$。四个维数依次是 $1,1,1,1$，看起来对称。但把 $A$ 换成 $3\times 2$ 的

$$\begin{bmatrix}1&2\\2&4\\3&6\end{bmatrix},$$

四个维数变成 $1,1,1,2$，左零空间维数为 $2$ 而零空间维数为 $1$。

所以不能由「矩阵是方的」推断左右零空间维数相等。

## misconception

常见错误是认为列空间与行空间是同一个空间。两者维数都等于 $r$，但一个在 $\mathbb{R}^m$ 里、一个在 $\mathbb{R}^n$ 里，只有当 $m=n$ 时才可能比较，且即便 $m=n$ 也不一定相等。

另一个错误是把左零空间理解成「零空间转置一下」。左零空间是 $A^{T}$ 的零空间，其中的向量长度是 $m$，与原零空间的向量长度 $n$ 不同。
