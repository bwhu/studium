---
id: key-ideas-overview
name: 第一单元总览
name_en: An Overview of Key Ideas
module: m1
prereq: [graphs-and-incidence-matrices]
sources: [{kind: notes, resource: ocw1806, lecture: 13, page: 1}, {kind: video, resource: ocw1806, lecture: 13, start: "00:00"}]
difficulty: 3
review: approved
---

## definition

线性代数的推进路线是向量、矩阵、子空间三步。对向量做线性组合得到矩阵乘法的列视角：

$$A\boldsymbol{x}=x_1\boldsymbol{a}_1+x_2\boldsymbol{a}_2+\cdots+x_n\boldsymbol{a}_n,$$

其中 $\boldsymbol{a}_i$ 是 $A$ 的列。

把 $\boldsymbol{x}$ 的所有可能取值收集起来，$A\boldsymbol{x}$ 的像构成列空间，被映射到零的 $\boldsymbol{x}$ 构成零空间。四个基本子空间的维数表是这一单元的总纲：列空间与行空间维数都是 $r$，零空间维数 $n-r$，左零空间维数 $m-r$。

## intuition

同一个运算 $A\boldsymbol{x}$ 有两种读法。按列读，它是列的组合，输出落在列空间里；按行读，它是每一行与 $\boldsymbol{x}$ 的内积，约束 $\boldsymbol{x}$ 的取值。前者解释像，后者解释核。

差分矩阵是贯穿全课程的例子。$A\boldsymbol{x}$ 输出相邻分量之差，所以常向量在零空间里，而任何和为 $0$ 的向量都在列空间里。这一结构在后面讲微分方程与图论时反复出现。

## example

取差分矩阵

$$A=\begin{bmatrix}1&0&0\\-1&1&0\\0&-1&1\end{bmatrix}.$$

对 $\boldsymbol{x}=\begin{bmatrix}1\\4\\5\end{bmatrix}$，

$$A\boldsymbol{x}=\begin{bmatrix}1\\3\\1\end{bmatrix},$$

三个分量依次是 $1$、$4-1$、$5-4$。矩阵可逆，因为三个主元都是 $1$，行列式为 $1$。它的逆把差分还原成累加，正是求和的矩阵形式。

## counterexample

若把差分矩阵的最后一列改成与前面相关，例如

$$A=\begin{bmatrix}1&0&0\\-1&1&0\\0&-1&0\end{bmatrix},$$

第三列变成前两列的差，秩降为 $2$，零空间出现非零向量 $\begin{bmatrix}0\\0\\1\end{bmatrix}$。

此时 $A\boldsymbol{x}=\boldsymbol{b}$ 只对满足 $b_1+b_2+b_3=0$ 的 $\boldsymbol{b}$ 可解，可解性由列空间决定。

## misconception

常见错误是把这个单元当成一堆计算技巧。消元、求零空间、算秩都是同一件事的不同侧面：找出矩阵把哪些方向压成零、把哪些方向保留下来。

另一个错误是认为可逆矩阵的四个子空间维数都非零。可逆时零空间与左零空间维数都是 $0$，只剩两个满维的列空间与行空间。
