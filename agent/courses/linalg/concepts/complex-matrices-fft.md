---
id: complex-matrices-fft
name: 复矩阵与快速傅里叶变换
name_en: Complex Matrices, Fast Fourier Transform
module: m3
prereq: [symmetric-positive-definite]
sources: [{kind: notes, resource: ocw1806, lecture: 28, page: 1}, {kind: video, resource: ocw1806, lecture: 28, start: "00:00"}]
difficulty: 5
review: approved
---

## definition

复向量 $\boldsymbol{z}$ 的长度平方定义为 $\boldsymbol{z}^{H}\boldsymbol{z}$，其中 $\boldsymbol{z}^{H}$ 是共轭转置。这个量等于各分量模的平方和，恒为非负实数。两个复向量的内积定义为 $\boldsymbol{y}^{H}\boldsymbol{x}$，共轭保证了自身内积为长度平方。

满足 $U^{H}U=I$ 的复方阵称为酉矩阵，它是正交矩阵在复数域的推广。酉矩阵保持长度与内积不变，特征值的模为 $1$。

$n$ 阶傅里叶矩阵 $F_n$ 的第 $j$ 行第 $k$ 列元素为 $w^{jk}$，其中

$$w=e^{2\pi i/n}$$

是本原 $n$ 次单位根。快速傅里叶变换把 $F_n$ 乘向量的代价从 $n^2$ 次乘法降到约 $n\log_2 n$ 次。

## intuition

复数的引入不是为了好看，而是不可避免。实矩阵也可能有复特征值，旋转矩阵就是例子。要让特征值理论完备，必须在复数域里工作。

共轭转置的作用是让「长度」这个概念保持为正。如果沿用 $\boldsymbol{z}^{T}\boldsymbol{z}$，向量 $\begin{bmatrix}1\\i\end{bmatrix}$ 的长度平方会算成 $1-1=0$，而它显然不是零向量。

傅里叶矩阵的列构成一组正交基，作用在向量上就是把这个向量分解成不同频率的分量。FFT 的加速来自把 $n$ 阶问题拆成两个 $n/2$ 阶问题，递归下去。

## example

取 $\boldsymbol{z}=\begin{bmatrix}1\\i\end{bmatrix}$。用共轭转置计算：$\boldsymbol{z}^{H}\boldsymbol{z}=1\cdot 1+(-i)\cdot i=1+1=2$，长度平方为 $2$，符合预期。若用 $\boldsymbol{z}^{T}\boldsymbol{z}$ 会得到 $1\cdot 1+i\cdot i=1-1=0$，显然错误。

四阶傅里叶矩阵用到 $w=e^{i\pi/2}=i$，元素是 $1,i,-1,-i$ 的幂次组合，四列互相正交，每列长度为 $2$。

## counterexample

对实对称矩阵，特征向量正交且特征值实。对一般复矩阵，特征值可以是复数，特征向量也未必正交。只有埃尔米特矩阵（满足 $A^{H}=A$）才保持「特征值实、特征向量正交」这套性质。

所以不能把对称矩阵的结论直接搬到复矩阵上，必须换成埃尔米特矩阵。

## misconception

常见错误是继续用转置而不是共轭转置定义复向量的长度与内积。这会导致非零向量长度为 $0$，内积失去正定性，整个正交性理论崩塌。

另一个错误是认为 FFT 是近似算法。FFT 与直接乘 $F_n$ 给出完全相同的结果，区别只在于计算步骤的组织方式，它是精确的。
