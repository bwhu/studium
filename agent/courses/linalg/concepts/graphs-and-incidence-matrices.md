---
id: graphs-and-incidence-matrices
name: 图、网络与关联矩阵
name_en: Graphs, Networks, Incidence Matrices
module: m1
prereq: [matrix-spaces-rank-one]
sources: [{kind: notes, resource: ocw1806, lecture: 12, page: 1}, {kind: video, resource: ocw1806, lecture: 12, start: "00:00"}]
difficulty: 4
review: approved
---

## definition

有向图的关联矩阵每行对应一条边，每列对应一个节点。若第 $k$ 条边从节点 $a$ 指向节点 $b$，则第 $k$ 行在 $a$ 列取 $-1$、在 $b$ 列取 $1$，其余位置为 $0$。

对连通图，$n$ 个节点、$m$ 条边的关联矩阵 $A$ 是 $m\times n$ 矩阵，秩为 $n-1$。$A\boldsymbol{x}=\boldsymbol{0}$ 的解是各节点电位，$A^{T}\boldsymbol{y}=\boldsymbol{0}$ 的解是各边流量，后者就是基尔霍夫电流定律。

## intuition

$A\boldsymbol{x}$ 的每个分量是一条边两端电位之差，也就是这条边上的电压降。电位整体加一个常数不改变任何差值，所以全 $1$ 向量必定在零空间里，这解释了零空间至少一维。

$A^{T}\boldsymbol{y}=\boldsymbol{0}$ 要求每个节点流出与流入相等，正是电流守恒。图中有回路时存在非零的环流，这就是左零空间维数 $m-(n-1)$ 的来源：独立回路的个数。

## example

取四个节点、五条边的图，边依次为 $1\to 2$、$2\to 3$、$1\to 3$、$1\to 4$、$3\to 4$，关联矩阵为

$$A=\begin{bmatrix}-1&1&0&0\\0&-1&1&0\\-1&0&1&0\\-1&0&0&1\\0&0&-1&1\end{bmatrix}.$$

秩为 $3$，零空间由 $\begin{bmatrix}1\\1\\1\\1\end{bmatrix}$ 张成，对应「所有节点电位相同」。左零空间维数 $5-3=2$，对应两个独立回路。

## counterexample

若图不连通，比如四个节点分成两个互不相连的部分，关联矩阵的秩降为 $n-c$，$c$ 是连通分支个数。此时零空间维数为 $c$，每个分支贡献一个常数电位向量。

所以「秩等于 $n-1$」只对连通图成立，对一般图要减去分支数。

## misconception

常见错误是认为关联矩阵可逆。它的秩总比列数少至少 $1$，$n$ 列的矩阵秩只有 $n-1$，永远不可逆，零空间至少一维。

另一个错误是把 $A\boldsymbol{x}=\boldsymbol{0}$ 的解当成「无解」。电位向量有非零解恰恰说明零空间非平凡，物理含义是电位的零点可以任意选取。
