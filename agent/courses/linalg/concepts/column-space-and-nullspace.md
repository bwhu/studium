---
id: column-space-and-nullspace
name: 列空间与零空间
name_en: Column Space and Nullspace
module: m1
prereq: [transposes-and-vector-spaces]
sources: [{kind: notes, resource: ocw1806, lecture: 6, page: 1}, {kind: video, resource: ocw1806, lecture: 6, start: "00:00"}]
difficulty: 3
review: approved
---

## definition

矩阵 $A$ 的列空间 $C(A)$ 由 $A$ 的全部列向量的线性组合构成，是 $\mathbb{R}^m$ 的子空间，$m$ 是 $A$ 的行数。零空间 $N(A)$ 由所有满足 $A\boldsymbol{x}=\boldsymbol{0}$ 的向量 $\boldsymbol{x}$ 构成，是 $\mathbb{R}^n$ 的子空间，$n$ 是 $A$ 的列数。

方程 $A\boldsymbol{x}=\boldsymbol{b}$ 有解的充要条件是 $\boldsymbol{b}$ 落在 $C(A)$ 里。$A$ 的列空间维数等于 $A$ 的秩 $r$，零空间的维数等于 $n-r$。

## intuition

矩阵乘向量可以按列读：$A\boldsymbol{x}$ 是 $A$ 的各列以 $\boldsymbol{x}$ 的分量为权重的组合。所以 $A\boldsymbol{x}=\boldsymbol{b}$ 就是在问 $\boldsymbol{b}$ 能否写成列的组合，能写就落在列空间里。

按行读则给出另一幅图景：$A\boldsymbol{x}=\boldsymbol{0}$ 要求 $\boldsymbol{x}$ 与 $A$ 的每一行都正交，零空间因此是这些行向量的公共正交补。两个视角合起来说明同一件事：列空间的维数加零空间的维数等于列数。

## example

取

$$A=\begin{bmatrix}1&2\\2&4\end{bmatrix}.$$

第二列是第一列的 $2$ 倍，所以列空间只是 $\mathbb{R}^2$ 里过原点的直线，由 $\begin{bmatrix}1\\2\end{bmatrix}$ 张成。

解 $A\boldsymbol{x}=\boldsymbol{0}$ 得到 $x_1+2x_2=0$，即 $x_1=-2x_2$。取 $x_2=1$ 得 $\begin{bmatrix}-2\\1\end{bmatrix}$，零空间是由它张成的直线。秩为 $1$，零空间维数 $2-1=1$，与观察一致。

## counterexample

考虑 $4\times 3$ 矩阵

$$A=\begin{bmatrix}1&1&2\\2&1&3\\3&1&4\\4&1&5\end{bmatrix}.$$

它的列空间最多三维，装不满四维空间 $\mathbb{R}^4$，所以存在向量 $\boldsymbol{b}$ 使 $A\boldsymbol{x}=\boldsymbol{b}$ 无解。判断依据是行数大于列数时秩不超过列数。

第三列等于前两列之和，所以三列实际上只贡献两个独立方向，列空间是 $\mathbb{R}^4$ 中的二维子空间。

## misconception

常见错误是把列空间与行空间混同。$C(A)$ 是 $\mathbb{R}^m$ 的子空间，行空间是 $\mathbb{R}^n$ 的子空间，两者只在特殊情形下相同，一般情形维数相同但所在空间不同。

另一个错误是认为零空间只含零向量。只有列向量线性无关时才有 $N(A)=\{\boldsymbol{0}\}$，列相关时零空间包含非零向量。
