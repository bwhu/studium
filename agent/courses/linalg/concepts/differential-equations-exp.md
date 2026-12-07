---
id: differential-equations-exp
name: 微分方程与矩阵指数
name_en: Differential Equations and exp(At)
module: m2
prereq: [diagonalization]
sources: [{kind: notes, resource: ocw1806, lecture: 24, page: 1}, {kind: video, resource: ocw1806, lecture: 24, start: "00:00"}]
difficulty: 5
review: approved
---

## definition

线性常系数微分方程组记作

$$\frac{d\boldsymbol{u}}{dt}=A\boldsymbol{u},$$

$\boldsymbol{u}$ 是随时间变化的向量。若 $A$ 有 $n$ 个线性无关的特征向量 $\boldsymbol{x}_i$ 与特征值 $\lambda_i$，通解为

$$\boldsymbol{u}(t)=c_1e^{\lambda_1 t}\boldsymbol{x}_1+\cdots+c_ne^{\lambda_n t}\boldsymbol{x}_n,$$

系数由初始条件 $\boldsymbol{u}(0)$ 确定。

矩阵指数给出另一种写法 $\boldsymbol{u}(t)=e^{At}\boldsymbol{u}(0)$，其中

$$e^{At}=S\operatorname{diag}(e^{\lambda_1 t},\dots,e^{\lambda_n t})S^{-1}.$$

特征值为零对应的项 $e^{0t}=1$ 不随时间变化，是稳态解。

## intuition

差分方程 $\boldsymbol{u}_{k+1}=A\boldsymbol{u}_k$ 的解是 $\lambda^{k}$，微分方程的解是 $e^{\lambda t}$，两者结构相同，只是把离散幂换成连续指数。特征值决定时间行为：$\lambda$ 为负则衰减，为零则保持，为正则发散。

矩阵指数把「连续迭代无穷多次」压缩成一个矩阵。它与普通指数共享许多性质，例如 $e^{At}$ 对任意 $A$ 都可逆，逆为 $e^{-At}$。

## example

取

$$A=\begin{bmatrix}-1&2\\1&-2\end{bmatrix},$$

迹为 $-3$，行列式为 $0$，所以特征值为 $0$ 与 $-3$。对应 $\lambda=0$ 的特征向量解 $(A-0I)\boldsymbol{x}=\boldsymbol{0}$ 得 $\begin{bmatrix}2\\1\end{bmatrix}$；对应 $\lambda=-3$ 的特征向量得 $\begin{bmatrix}1\\-1\end{bmatrix}$。

通解为

$$\boldsymbol{u}(t)=c_1\begin{bmatrix}2\\1\end{bmatrix}+c_2e^{-3t}\begin{bmatrix}1\\-1\end{bmatrix}.$$

$t$ 增大时第二项消失，解趋向 $c_1\begin{bmatrix}2\\1\end{bmatrix}$，这就是稳态，与特征值 $0$ 对应。

## counterexample

若把 $A$ 换成 $\begin{bmatrix}1&2\\1&2\end{bmatrix}$，迹为 $3$、行列式为 $0$，特征值为 $0$ 与 $3$。此时 $e^{3t}$ 项随时间发散，解不稳定，任意小的初始扰动都会被放大。

这说明特征值的符号决定系统是否收敛，只有全部特征值实部为负时才趋于零。

## misconception

常见错误是认为 $e^{At}$ 等于逐元素取指数。矩阵指数由级数定义，一般不等于把每个元素换成其指数。

另一个错误是认为 $A$ 奇异时微分方程没有解。$A$ 奇异只说明 $0$ 是特征值，对应的是稳态分量，方程组仍然有解，只是存在不随时间衰减的方向。
