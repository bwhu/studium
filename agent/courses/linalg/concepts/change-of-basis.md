---
id: change-of-basis
name: 基变换与图像压缩
name_en: Change of Basis, Image Compression
module: m3
prereq: [linear-transformations]
sources: [{kind: notes, resource: ocw1806, lecture: 33, page: 1}, {kind: video, resource: ocw1806, lecture: 33, start: "00:00"}]
difficulty: 4
review: approved
---

## definition

设旧基为 $\boldsymbol{e}_1,\dots,\boldsymbol{e}_n$、新基为 $\boldsymbol{s}_1,\dots,\boldsymbol{s}_n$，把新基向量按列排成矩阵 $S$。向量在两组基下的坐标由 $\boldsymbol{x}=S\boldsymbol{x}'$ 联系，即 $\boldsymbol{x}'=S^{-1}\boldsymbol{x}$。同一个线性变换 $T$ 在新基下的矩阵为 $B=S^{-1}AS$，其中 $A$ 是它在旧基下的矩阵。

$A$ 与 $B$ 因此相似，具有相同的特征值、迹与行列式。若新基由 $A$ 的特征向量组成，则 $B$ 是对角矩阵。

图像压缩的原理是换基。一张 $512\times 512$ 的灰度图是 $262144$ 维空间里的一个向量，标准基是逐像素的表示，傅里叶基或小波基能让大部分系数接近零，只存少数大的系数就能重建图像。

## intuition

换基是换一套描述方式，被描述的对象没有变。坐标的数值变了，变换的矩阵变了，但特征值这类内在量不变。

压缩之所以可能，是因为自然图像的相邻像素高度相关，换成傅里叶基后能量集中到少数低频系数上。用标准基描述「整幅图全黑」需要传 $262144$ 个零，用一个常数基向量只需要传一个系数。

## example

取

$$A=\begin{bmatrix}0&1\\1&0\end{bmatrix},$$

新基选它的特征向量 $\begin{bmatrix}1\\1\end{bmatrix}$ 与 $\begin{bmatrix}1\\-1\end{bmatrix}$，组成

$$S=\begin{bmatrix}1&1\\1&-1\end{bmatrix}.$$

则

$$S^{-1}AS=\begin{bmatrix}1&0\\0&-1\end{bmatrix}.$$

在这个基下，变换的作用就是第一个分量不变、第二个分量变号，比原来的「交换两个分量」更直观。$\det S=-2$，$S$ 可逆，换基合法。

## counterexample

若选的新向量线性相关，例如把 $S$ 取成 $\begin{bmatrix}1&1\\1&1\end{bmatrix}$，则 $S$ 不可逆，$\boldsymbol{x}'=S^{-1}\boldsymbol{x}$ 无意义，换基失败。所以新基必须是线性无关的一组向量。

另一个失效情形是基虽然无关但严重病态，几乎共线。此时 $S^{-1}$ 的元素极大，数值计算中换基会放大误差。

## misconception

常见错误是认为换基会改变矩阵的特征值。相似变换保持特征多项式，特征值不变，这是换基最重要的不变性。

另一个错误是把 $S$ 与 $S^{-1}$ 的乘序弄反。变换在新基下的矩阵是 $S^{-1}AS$，先换到旧坐标、作用、再换回新坐标，顺序不能颠倒。
