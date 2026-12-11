# 来源与改编说明

本课程包改编自 MIT OpenCourseWare 的 18.06SC 线性代数课程，按 CC BY-NC-SA 4.0 分发。本文件记录原始出处、改动范围与追溯方式，再分发时应当随包保留。

## 原始作品

| 项 | 内容 |
| --- | --- |
| 课程 | Linear Algebra，18.06SC，Fall 2011 |
| 发布方 | MIT OpenCourseWare，Massachusetts Institute of Technology |
| 讲授 | Prof. Gilbert Strang |
| 地址 | https://ocw.mit.edu/courses/18-06sc-linear-algebra-fall-2011/ |
| 许可 | CC BY-NC-SA 4.0，https://creativecommons.org/licenses/by-nc-sa/4.0/ |
| 获取方式 | 课程整站快照 `18.06sc-fall-2011.zip`，2026-11-30 下载 |

## 覆盖范围

课程共 35 个讲次，其中 14、26、35 为 Exam Review。本包整理剩余 32 个讲授讲次，分入三个模块：

| 模块 | 标题 | 讲次 | 概念数 |
| --- | --- | --- | --- |
| m1 | 消元与四个子空间 | 1–13 | 13 |
| m2 | 最小二乘、行列式与特征值 | 15–25 | 11 |
| m3 | 正定矩阵与应用 | 27–34 | 8 |

三场 Exam Review 未纳入。原始视频、讲义 PDF、字幕与整站快照保存在 `agent/_sources/linalg/`，体积约 220MB，不进版本库。

## 改动内容

1. 正文重写。每个概念按定义、直觉、算例、反例、常见误解五段重新组织，用中文撰写。讲义的句式与段落未被逐句复制。
2. 数学排版。原文公式在 PDF 中为二维排版，本包统一改写为 LaTeX，行内用 `$...$`，独立公式用 `$$...$$`，矩阵写成 `\begin{bmatrix}`。
3. 题目重组。206 道题按概念重排，其中 20 道由 MIT 18.06SC 习题改写，186 道自拟，数值自行构造，答案与 `verify.expr` 用 SymPy 双向验算。题型为计算 112 道、判断 62 道、证明 32 道。改写的原题编号记在 `review.yaml` 对应条目的 `checks` 里。
4. 术语统一。专业术语以课程讲义的英文原词为基准，中文译名写入 `glossary.yaml`。

## 追溯方式

每条内容都能回到具体讲次：

- 概念文件的 frontmatter 有 `sources` 字段，登记讲义页码与视频时间点，例如 `{kind: notes, resource: ocw1806, lecture: 2, page: 1}`。
- 题目条目的 `sources` 字段登记对应的习题集页码，例如 `{kind: problem_set, resource: ocw1806, lecture: 2, page: 2}`。
- `sources.yaml` 记录 35 个讲次的英文标题、视频 id、summary / problem / solution 三类 PDF 的文件名与字幕文件名。

## 再分发要求

1. 保留本文件的署名块，链接到许可协议，说明是否做过修改。
2. 不得用于商业目的。转售、按次收费、作为付费产品的一部分提供，均不在许可范围内。
3. 修改后的版本须以 CC BY-NC-SA 4.0 或兼容许可发布。

## 商标

MIT、Massachusetts Institute of Technology 及校徽是麻省理工学院的商标。本包使用该名称仅为履行署名义务，不表示 MIT 对本项目有任何赞助、认可或关联。
