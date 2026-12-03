---
id: lu-factorization
name: LU 分解
name_en: Factorization into A = LU
module: m1
prereq: [matrix-multiplication]
sources: [{kind: notes, resource: ocw1806, lecture: 4, page: 1}, {kind: video, resource: ocw1806, lecture: 4, start: "00:00"}]
difficulty: 3
review: approved
---

## definition

LU 分解把一个方阵写成 $A=LU$，其中 $L$ 是对角线全为 $1$ 的下三角矩阵，$U$ 是上三角矩阵。$U$ 是消元的结果，$L$ 的严格下三角部分按位置存放每一步用过的乘数：用第 $i$ 行消去第 $j$ 行时用的乘数 $l_{ij}$ 放在 $L$ 的第 $i$ 行第 $j$ 列。

当消元需要交换行时，先对 $A$ 左乘置换矩阵 $P$ 把主元换到非零位置，分解写成 $PA=LU$。把 $U$ 的对角线主元单独提出来得到 $A=LDU$，$D$ 是以主元为对角线的对角矩阵，此时 $U$ 的对角线全为 $1$。

## intuition

消元的每一步都是左乘一个初等矩阵，三步消元写成 $E_{32}E_{21}A=U$。把它反过来就得到

$$A=E_{21}^{-1}E_{32}^{-1}U,$$

所以 $L$ 是两个逆矩阵的乘积。

逆矩阵恰好把乘数原样带回 $L$ 的对应对角线下方，这就是 $L$ 比 $E$ 好用的原因。$E_{32}E_{21}$ 的乘积会把乘数累积成错误的值。第二步消元用了 $5$ 倍的第二行，$E$ 的左下角出现 $10$，因为第二行本身已经被第一步改过；而 $L$ 的同一位置是 $5$，因为 $E_{32}^{-1}$ 记录的是从原始第二行出发的乘数。

## example

对 $A=\begin{bmatrix}2&1\\8&7\end{bmatrix}$ 消元。第一步用第一行消去第二行的 $8$，乘数 $8/2=4$，得到

$$U=\begin{bmatrix}2&1\\0&3\end{bmatrix},$$

其中 $3=7-4\cdot 1$。于是

$$L=\begin{bmatrix}1&0\\4&1\end{bmatrix},\qquad LU=\begin{bmatrix}2&1\\8&7\end{bmatrix}=A.$$

$U$ 的对角线元素 $2$ 与 $3$ 是两个主元，主元之积 $6$ 等于 $A$ 的行列式。三阶情形里 $L$ 的下三角按列存放各步乘数，主元在 $U$ 的对角线上依次出现。

## counterexample

矩阵 $A=\begin{bmatrix}0&1\\1&0\end{bmatrix}$ 无法写成 $A=LU$。第一列第一行是 $0$，消元必须先交换两行，而交换行不属于左乘单位下三角矩阵能表达的操作。对它只能写出 $PA=LU$，其中

$$P=\begin{bmatrix}0&1\\1&0\end{bmatrix},$$

此时 $PA$ 是单位矩阵，$L$ 与 $U$ 都是单位矩阵。

判断依据是各阶顺序主子式。某个顺序主子式为零时，不带置换的 LU 分解不存在。

## misconception

常见错误是把消元过程中 $E$ 矩阵的乘数直接抄到 $L$ 里。$E_{32}E_{21}$ 的乘积在左下角给出 $10$，而 $L$ 的同一位置应当是 $5$。差别来自乘数的参照行：$E$ 的乘数针对已经被前一步修改过的行，$L$ 的乘数针对原始的行。

另一个错误是认为 $L$ 的对角线存主元。主元在 $U$ 的对角线上，$L$ 的对角线固定为 $1$。
