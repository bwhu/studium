---
id: linear-transformations
name: 线性变换与变换矩阵
name_en: Linear Transformations and their Matrices
module: m3
prereq: [svd]
sources: [{kind: notes, resource: ocw1806, lecture: 32, page: 1}, {kind: video, resource: ocw1806, lecture: 32, start: "00:00"}]
difficulty: 4
review: approved
---

## definition

映射 $T$ 从 $\mathbb{R}^n$ 到 $\mathbb{R}^m$ 称为线性变换，指对一切向量 $\boldsymbol{v}$、$\boldsymbol{w}$ 与标量 $c$、$d$ 都有

$$T(c\boldsymbol{v}+d\boldsymbol{w})=cT(\boldsymbol{v})+dT(\boldsymbol{w}).$$

由此立即推出 $T(\boldsymbol{0})=\boldsymbol{0}$。

线性变换在标准基下的矩阵由各基向量的像组成：$A$ 的第 $i$ 列就是 $T(\boldsymbol{e}_i)$。一旦选定输入空间与输出空间的基，线性变换与矩阵一一对应。换一组基，矩阵变成 $M^{-1}AM$ 的形式。

## intuition

线性变换是「没有坐标的矩阵」。投影、旋转、反射、求导都是线性变换，它们可以先被理解成几何动作，再被翻译成矩阵。

要求 $T(c\boldsymbol{v}+d\boldsymbol{w})=cT(\boldsymbol{v})+dT(\boldsymbol{w})$ 是一件很强的事。它意味着整个变换由它在基上的取值完全决定：知道了 $T(\boldsymbol{e}_1)$、$T(\boldsymbol{e}_2)$，任意向量的像都能算出来，因为任意向量都是基的组合。

## example

旋转 $90$ 度的变换把 $\begin{bmatrix}1\\0\end{bmatrix}$ 送到 $\begin{bmatrix}0\\1\end{bmatrix}$，把 $\begin{bmatrix}0\\1\end{bmatrix}$ 送到 $\begin{bmatrix}-1\\0\end{bmatrix}$，所以它的矩阵是

$$\begin{bmatrix}0&-1\\1&0\end{bmatrix}.$$

投影到 $x$ 轴的变换把 $\begin{bmatrix}x\\y\end{bmatrix}$ 送到 $\begin{bmatrix}x\\0\end{bmatrix}$，矩阵是 $\begin{bmatrix}1&0\\0&0\end{bmatrix}$，迹为 $1$，行列式为 $0$，与「把平面压成一条线」的几何图像一致。

## counterexample

平移 $T(\boldsymbol{v})=\boldsymbol{v}+\boldsymbol{v}_0$ 不是线性变换，其中 $\boldsymbol{v}_0$ 非零。检验 $T(2\boldsymbol{v})=2\boldsymbol{v}+\boldsymbol{v}_0$，而 $2T(\boldsymbol{v})=2\boldsymbol{v}+2\boldsymbol{v}_0$，两者不相等。几何上它没有把原点固定住。

取长度 $T(\boldsymbol{v})=\lVert\boldsymbol{v}\rVert$ 也不是线性的。对负的标量 $c$，$T(c\boldsymbol{v})=|c|\lVert\boldsymbol{v}\rVert$，而 $cT(\boldsymbol{v})=c\lVert\boldsymbol{v}\rVert$，符号不同。

## misconception

常见错误是认为「图像是一条直线」的变换就是线性变换。线性要求过原点且满足叠加原理，平移的图像也是直线，但它不是线性的。

另一个错误是把矩阵与变换混为一谈。矩阵是变换在某组基下的表示，同一变换换一组基就是另一个矩阵，变换本身不变。
