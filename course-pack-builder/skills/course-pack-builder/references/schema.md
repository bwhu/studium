# Course Pack Schema

## 目录

```text
courses/<course-id>/
├── course.yaml
├── curriculum.yaml
├── sources.yaml
├── concepts/<concept-id>.md
├── problems/<concept-id>.yaml
├── review.yaml
├── glossary.yaml
└── assets/
```

`course-id` 与 `concept-id` 使用小写字母、数字和连字符，长度 2 至 32。

## course.yaml

必填字段：

| 字段 | 类型 | 说明 |
|---|---|---|
| `schema_version` | 整数 | 当前只能为 1 |
| `id` | 字符串 | 必须等于目录名 |
| `title` | 字符串 | 课程标题 |
| `domain` | 枚举 | math、language、cs、other |
| `language` | 字符串 | 正文语言 |
| `status` | 枚举 | draft、ready |
| `concept_sections` | 字符串数组 | 概念正文段落及顺序 |
| `problem_types` | 枚举数组 | 本课程允许的题型 |
| `verifiers` | 字符串数组 | 可用校验器，数学课程包含 sympy |
| `sources_required` | 布尔 | 是否强制来源 |
| `min_problems_per_concept` | 整数 | 发布阶段题量下限，至少 3 |
| `license` | 字符串 | 课程资产许可 |

`strict_exempt` 可以列出允许缺少证明题或迁移题的概念，用于纯计算型课程。

## 来源索引

`sources.yaml` 分 `resources` 与 `lectures` 两段。`resources` 每条登记资源 id、类型、标题、URL、许可证与取得日期。`lectures` 每条登记讲次序号 `n`、资源 id、OCW 章节号 `section`、中英标题，以及该讲四类文件的相对路径：

```yaml
lectures:
- resource: ocw1806
  n: 2
  title: Elimination with Matrices
  section: '1.2'
  title_zh: 消元
  video_id: QVKj3LADCnA
  summary: static_resources/0903b4b4..._MIT18_06SCF11_Ses1.2sum.pdf
  problem: static_resources/2a96d025..._MIT18_06SCF11_Ses1.2prob.pdf
  solution: static_resources/43e6b5f1..._MIT18_06SCF11_Ses1.2sol.pdf
  transcript: static_resources/ea557f2f..._QVKj3LADCnA.vtt
```

概念与题目里的 `source.lecture` 填 `n`，宿主据此把来源定位到具体文件，`source_locate` 会把这张表原样带出。路径是解包目录的相对路径，基准目录为 `_sources/<course>/<resource-id>/unpacked/`。

`index` 命令自动生成此段，不需要手写。

## 概念文件

```markdown
---
id: elimination
name: 消元
name_en: Elimination
module: m1
prereq: []
sources:
  - {kind: notes, resource: ocw1806, lecture: 2, page: 1}
difficulty: 3
review: pending
---

## definition
...
```

正文二级标题必须与 `concept_sections` 完全一致，顺序相同，不得为空。

正文里的数学记号必须区分对象类型，读的人才能一眼分出标量与向量：

| 对象 | 写法 | 渲染 |
| --- | --- | --- |
| 标量、分量、系数、下标 | `$c_1$`、`$x_2$`、`$n$`、`$\lambda$` | 斜体 |
| 向量 | `$\vec{v}$`、`$\vec{x}_1$` | 斜体带箭头 |
| 零向量 | `$\vec{0}$` | 带箭头 |
| 矩阵、算子 | `$A$`、`$A^{-1}$`、`$A^{T}$` | 斜体大写 |

向量用箭头而不用粗体：KaTeX 的 `\boldsymbol` 在这套正文字号下笔画过重，同一段里出现三四个向量就显得整页压黑；`\mathbf` 是直立粗体，与斜体标量混排时字重反差太大。箭头只加一笔，行内行距不受影响，与国内教材的写法也一致。向量写成列矩阵时（`$\begin{bmatrix}1\\2\end{bmatrix}$`）已经能看出来，不需要再加箭头，但同一符号在别处的行内写法仍要加，保持全文一致。同一符号不能在一处当标量、另一处当向量而不改写法。

## 题目

公共字段：`id`、`concept`、`type`、`difficulty`、`stem`、`sources`、`transfer`、`review`。

- `compute`：`answer_kind`、`answer_expr`、`answer`、`verify`，可选 `tolerance`。
- `choice`：至少两个 `options`，`answer` 是正确选项索引。
- `judge`：`answer` 是布尔值。
- `proof`、`freeform`：至少三条 `rubric`。

`answer_kind` 取 scalar、vector、matrix。`verify.expr` 只用于建库自洽检查；学生判分使用 `answer_expr`。`verify.expr`、`verify.expect` 与 `answer_expr` 三者必须两两化简相等。

`verify.expr` 经 Python AST 白名单解析后交给 sympy，写法受两条限制：指数用 `**`，不能用 `^`（AST 把 `^` 解析为 BitXor，直接拒绝）；数值一律写分数，如 `3/10`，不写 `0.3`，否则浮点误差会让化简比较失败。

白名单允许 `@` 矩阵乘法运算符，列表字面量在校验通过后自动包装成 `Matrix(...)`，因此 `[[1,2],[3,4]] @ [[5],[6]]`、`Matrix([[1,2]]) @ Matrix([[3],[4]])` 与 `[[1,2],[3,4]] * [[5],[6]]` 都能算出矩阵乘积。声明 `tolerance` 的题目按「绝对容差加相对容差乘以标准值」逐元素比较，与宿主侧运行时判分口径一致。

## 校验

结构校验 V01–V10 覆盖目录、schema、id 一致性、前置图、段落、来源、题型与必填字段。

发布校验 P01–P05 覆盖题量、证明与迁移题、计算题自洽、人工审核、来源与新编说明。
