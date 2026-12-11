# Course Pack 制作 Skill 技术实现方案

本文定义一个可复用的 `course-pack-builder` Skill。它把开放课程、教材、讲义、习题和解答加工为课程学习 Agent 可载入的 Course Pack，适用于线性代数及后续其他课程。

## 1. Skill 的输入与产物

输入参数：

```yaml
course_id: linalg
title: 线性代数
domain: math
language: zh
sources:
  - type: mit_ocw
    url: https://ocw.mit.edu/courses/18-06sc-linear-algebra-fall-2011/
  - type: web_book
    url: http://immersivemath.com/ila/
target_dir: courses/linalg
```

产物：

- 一个通过结构校验的 `courses/<course-id>/` 目录。
- 一份保留原始下载信息、许可和定位信息的来源档案。
- 一份人工审核队列，记录待核对的概念、题目与答案。
- 一份校验报告；通过发布校验后课程状态改为 `ready`。

Skill 只负责资产生产，不实现 Agent 循环、教学工具或前端。

## 2. Skill 文件结构

```text
skills/course-pack-builder/
├── SKILL.md                    # 触发条件、操作顺序、禁止事项
├── references/
│   ├── schema.md               # Course Pack 完整格式
│   ├── source-recipes.md       # 各来源的下载与提取方法
│   └── review-rules.md         # 概念与题目的人工审核规则
├── templates/
│   ├── course.yaml
│   ├── curriculum.yaml
│   ├── sources.yaml
│   ├── concept.md
│   ├── problems.yaml
│   └── glossary.yaml
└── scripts/
    ├── intake.py               # 下载与来源登记
    ├── extract.py              # HTML/PDF/字幕提取
    ├── scaffold.py             # 生成课程目录与待填模板
    ├── check_compute.py        # 计算题自洽检查
    └── report.py               # 审核与完整度报告
```

`SKILL.md` 驱动流程，脚本只承担确定性工作。概念正文和证明题评分要点可以由模型起草，下载、格式转换、引用检查和计算题自洽检查必须由脚本执行。

## 3. Course Pack 目录与元信息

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

原始下载文件放在 `_sources/<course-id>/`，不混进运行时课程包。`_sources` 保存原始 HTML、PDF、字幕、提取文本和下载清单，便于重新提取和核查出处。

`course-id` 与 `concept-id` 使用小写字母、数字和连字符，长度 2 至 32。

```yaml
# course.yaml
schema_version: 1
id: linalg
title: 线性代数
title_en: Linear Algebra
domain: math
language: zh
status: draft                  # draft | ready
concept_sections: [definition, intuition, example, counterexample, misconception]
problem_types: [compute, choice, judge, proof, freeform]
verifiers: [sympy]
sources_required: true
min_problems_per_concept: 6
license: CC-BY-NC-SA-4.0
source_course: MIT 18.06SC
```

`domain` 是分类与模板选择依据。显式写出的 `concept_sections`、`problem_types` 和 `verifiers` 优先于领域模板；缺省时从模板补齐。

`glossary.yaml` 记录每个术语的讲法与首次出现的位置，是教师开课前交代词汇的依据。字段与写法见 `references/schema.md` 的「术语表」一节：`term`、`definition`，以及 `introduced_at`（第一次定义它的概念）与 `assumed`（课程之外应当具备的基础）二选一，可选 `aliases`、`en`、`forbidden`。跨课程共享术语可以同步到 `shared/glossary/<domain>.yaml`，课程内术语保留在课程包中。

写概念正文时，正文用到的每个术语都必须先在术语表里登记，再按登记的位置使用：首次定义它的概念必须在正文里提到它，更早的概念不许出现它。宿主的 `lesson_plan` 工具按这张表把本课用到的词分成新定义、需回顾、未学到、课程外基础与超前五组，超前那组在正常课程包里应当为空。

## 4. 概念文件格式

一个概念一个 Markdown 文件，YAML front matter 加声明式段落：

```markdown
---
id: four-fundamental-subspaces
name: 四个基本子空间
name_en: The Four Fundamental Subspaces
module: m2
prereq: [column-space, nullspace, row-space, left-nullspace]
sources:
  - {kind: notes, resource: ocw1806, lecture: 10, page: 3}
  - {kind: video, resource: ocw1806, lecture: 10, start: "00:00"}
difficulty: 3
review: pending                # pending | approved
---

## definition

...

## intuition

...

## example

...

## counterexample

...

## misconception

...
```

概念粒度以“有独立定义、能配置至少六道覆盖不同能力的题”为准。`prereq` 表示学习该概念前必须掌握的概念，不表示参考文献之间的引用关系。

正文段落与 `concept_sections` 完全对应。数学课程默认使用定义、直觉、例子、反例、常见误解五段；其他领域可以在课程元信息中声明自己的段落集合。

`sources[].resource` 必须引用 `sources.yaml` 中的资源 id，不能另写一套课程名称。来源至少能定位到讲次与页码、章节与小节、视频时间戳三者之一。

## 5. 课程顺序格式

```yaml
course: linalg
modules:
  - id: m1
    title: 消元与矩阵运算
    lectures: [1, 2, 3, 4]
    concepts: [vectors-and-linear-equations, elimination, matrix-multiplication, inverse-matrix, lu-factorization]
    entry_check: []
    exit_criteria:
      - "能手算 3×3 矩阵的消元过程并写出 L 与 U"
      - "能说明逆矩阵存在的判据"
  - id: m2
    title: 四个基本子空间
    lectures: [5, 6, 7, 8, 9, 10, 11]
    concepts: [column-space, nullspace, row-space, left-nullspace, four-fundamental-subspaces, rank-nullity]
    entry_check:
      - {concept: lu-factorization, state: solve}
    exit_criteria:
      - "能对给定 3×4 矩阵写出四个子空间的一组基"
      - "能推出秩与零空间维数的关系"
```

模块内 `concepts` 的顺序是教学顺序。结构校验保证前置概念已经出现在本模块更早位置或先前模块，避免课程规划与前置图互相矛盾。

`exit_criteria` 必须能映射到具体题目或 rubric，不能只写“理解”“熟悉”“掌握”。

## 6. 题目文件格式

一个概念的题目放在一个 YAML 数组中。所有题目都有 `id`、`concept`、`type`、`difficulty`、`stem`、`sources`、`transfer`、`review`。难度取 1 至 5，`transfer` 默认为 false。`sources` 指向原题或官方解答；模型新编题没有外部来源时，必须在审核记录中注明新编原因与参考解答位置。

### 6.1 计算题

```yaml
- id: fs-001
  concept: four-fundamental-subspaces
  type: compute
  difficulty: 2
  stem: "设 A = [[1,2],[2,4],[3,6]]，求 A 的秩。"
  answer_kind: scalar             # scalar | vector | matrix
  answer_expr: "1"
  answer: "1"
  verify:
    kind: sympy
    expr: "Matrix([[1,2],[2,4],[3,6]]).rank()"
    expect: "1"
  transfer: false
  sources:
    - {kind: problem_set, resource: ocw1806, lecture: 10, page: 4}
  review: pending
```

`answer_expr` 是学生判分时使用的标准答案表达式，`answer` 是给人看的展示文本，`answer_kind` 决定解析和比较方式。标量使用 sympy 表达式，向量与矩阵使用可以转换为 sympy Matrix 的嵌套列表或 Matrix 构造式。

`verify.expr` 是建库自洽检查：独立计算题目所问的量，再与 `answer_expr` 按相同 `answer_kind` 做符号等价或指定容差比较。它不参与学生作答判分。

多问题目拆成多个小题，每题只要求一个可比较的答案。确需结构化答案时使用显式分子题 id，避免 `answer` 与 `verify` 各检查一部分。

需要数值容差时写：

```yaml
answer_expr: "0.3333333333"
tolerance: {absolute: 0.000001}
```

### 6.2 选择、判断与证明题

```yaml
- id: fs-002
  concept: four-fundamental-subspaces
  type: choice
  difficulty: 1
  stem: "对 m×n 矩阵 A，dim C(A) + dim N(A^T) 等于："
  options: ["m", "n", "rank(A)", "min(m,n)"]
  answer: 0
  transfer: false
  sources:
    - {kind: problem_set, resource: ocw1806, lecture: 10, page: 4}
  review: pending

- id: fs-003
  concept: four-fundamental-subspaces
  type: proof
  difficulty: 4
  stem: "证明行空间与零空间在 R^n 中互为正交补。"
  transfer: false
  rubric:
    - "指出任意 x ∈ N(A) 满足 Ax = 0"
    - "把 Ax 按行展开为行向量的线性组合"
    - "由线性组合为零推出 x 与每个行向量正交"
    - "说明两空间维数之和为 n，从而互为正交补"
  sources:
    - {kind: solution, resource: ocw1806, lecture: 10, page: 8}
  review: pending
```

`proof` 与 `freeform` 至少三条 rubric，每条只检查一个可观察步骤。用于 `transfer` 升级的题目设置 `transfer: true`，其情境必须区别于概念正文例题。

## 7. 来源登记与下载

```yaml
course: linalg
resources:
  - id: ocw1806
    type: mit_ocw
    title: MIT 18.06SC Linear Algebra
    url: https://ocw.mit.edu/courses/18-06sc-linear-algebra-fall-2011/
    license: CC-BY-NC-SA-4.0
    retrieved_at: "2026-11-30"
  - id: immersive
    type: web_book
    title: Immersive Linear Algebra
    url: http://immersivemath.com/ila/
    license: see-source
    retrieved_at: "2026-11-30"
lectures:
  - resource: ocw1806
    n: 1
    title: The Geometry of Linear Equations
    section: '1.1'
    title_zh: 向量与线性方程组
    video_id: My5w4MXWBew
    summary: static_resources/6913aa2f..._MIT18_06SCF11_Ses1.1sum.pdf
    problem: static_resources/f511d209..._MIT18_06SCF11_Ses1.1prob.pdf
    solution: static_resources/290a5d85..._MIT18_06SCF11_Ses1.1sol.pdf
    transcript: static_resources/e8095a86..._My5w4MXWBew.vtt
```

`lectures` 每条的 `n` 是连续讲次序号，`section` 是原课程章节号，四类文件路径相对于解包目录。概念与题目只写 `lecture: n`，文件由宿主按这张表解析，`source_locate` 会把整条记录一并返回。

`intake.py` 对每个来源执行：读取 robots 与许可信息、下载开放许可文件、记录最终 URL、内容哈希、下载时间和本地路径、生成资源登记草稿。非开放许可或许可不明的资源只登记链接，不复制正文到课程包。

来源 URL 指向压缩包时，`intake` 解包到 `<resource-id>/unpacked/`，在 `manifest.json` 里同时记录包级 SHA-256 与逐文件清单（相对路径、哈希、字节数、后缀）。整包归档优先于逐页抓取：一次哈希覆盖全部内容，重建时可验证同一份快照，也不会出现同名文件互相覆盖。

`index` 命令把整包转成讲次索引：从 `static_resources` 的文件名解析 `Ses{单元}.{讲}{sum|prob|sol}`，从讲次页面提取 `ses{单元}-{讲}` 标记与标题，从 `resources/*/data.json` 取视频 id，三者在讲次上对齐，输出 `index.json` 与 `sources.yaml` 的 `lectures` 段。找不到唯一对应时直接报错，不做猜测。

下载使用 HTTP 客户端，HTML 用 BeautifulSoup 提取，PDF 用 pypdf 或 pdfplumber 提取，字幕优先使用来源提供的字幕文件。脚本不自行解析这些文件格式的底层字节结构。

视频不必下载到本地。课程包保存视频 id、URL 和时间戳，讲解需要引用的内容进入对应概念或题目。

## 8. 制作流程

### 8.1 来源建档

运行 intake，得到 `_sources/<course-id>/manifest.json` 与解包目录。接着运行 index，得到 `index.json` 与 `sources.yaml` 的 `lectures` 段。人工确认许可、版本和来源范围，未确认的资源不进入后续生成。

### 8.2 提取与课程骨架

运行 extract，把讲义、章节、习题和解答转成带定位信息的纯文本，PDF 保留 `## page N` 页码标记。随后写一份 `plans/<course-id>.yaml`，声明模块、概念 id、中英名称、讲次归属、前置关系与模块完成标准，运行 `scaffold --plan` 生成 `curriculum.yaml` 与概念空壳。概念 id 在此阶段固定，后续正文生成不改 id；已有正文用 `--keep-existing` 保护，避免增量补库时被模板覆盖。

抽取只保留字符，不保留字体。`pypdf` 的 `extract_text()` 把文字拆成字符流，原文用粗体排的向量（例如讲义里粗体的 `x`、`b`、`c`）到这一步就和普通斜体标量没有区别了，矩阵的括号与列也会打散成多行。因此向量与标量的区分不能在抽取环节恢复，只能靠起草时按记号规范重新写出来，规范见第 10 节与 `references/schema.md`。

### 8.3 概念起草

每次只处理一个概念，模型输入包括该概念的提取文本、直接前置概念、术语表和固定模板。输出必须完整填写声明段落和来源。

生成后执行自动检查：术语是否与 glossary 一致，数学符号是否能由 KaTeX 解析，来源引用是否能命中来源登记，例子是否与反例重复。未通过检查的内容留在 pending。

### 8.4 题目转换

优先级依次为原课程习题与官方解答、开放教材习题、模型新编题。原课程计算题从官方解答提取标准答案，再独立编写 `verify.expr`；新编计算题必须同时给出标准答案和独立验算式。

证明题把官方解答拆成原子 rubric，每条对应一个必要步骤。模型新编证明题必须附完整参考解答供人审核，参考解答放在 `_sources`，不暴露给 `problem_pick`。

### 8.5 计算题自洽检查

`check_compute.py` 先对表达式做长度检查和 AST 白名单检查，再在受限 sympy 环境执行 `verify.expr`，与 `expect` 比较，最后把 `expect` 与 `answer_expr` 按 `answer_kind` 做标量、向量或矩阵等价比较。符号化简设置超时。任何一步失败都标记题目为 invalid，并阻止课程发布。白名单包含 `@` 矩阵乘法运算符，列表字面量自动包装成 `Matrix(...)`；题目声明 `tolerance` 时按容差比较。宿主侧 `agent/server/tools/grading.py` 使用同一套规则，两侧对同一份课程包给出相同结论。

### 8.6 人工审核

`review` 命令汇总所有待审项，每项列出自动检查结果：

```yaml
concepts:
  - id: four-fundamental-subspaces
    file: concepts/four-fundamental-subspaces.md
    checks: [五段齐全, 来源 2 条]
    status: pending
problems:
  - id: ffs-005
    concept: four-fundamental-subspaces
    type: proof
    checks: [来源 1 条, 评分要点 4 条]
    status: pending
```

审核者逐条确认后运行 `review --approve --by <审核人>`，命令把概念与题目的 `review` 字段改为 approved，并在 `review.yaml` 里写入批准者、时间、依据与数量统计。`--by` 必须如实填写：人工确认写审核人，模型自检只能写 `model-self-check`，两者不能混同。结构校验通过不代表内容审核完成，课程发布要求所有概念与题目均为 approved。

### 8.7 发布

运行普通校验和 `--strict` 发布校验。全部通过后把 `course.yaml` 的 `status` 改为 `ready`，生成包含概念数、题目数、来源覆盖率、计算题自洽结果和审核时间的报告。

## 9. 校验规则

结构校验：

| 编号 | 检查 |
|---|---|
| V01 | 必需目录与文件存在 |
| V02 | YAML 与 front matter 符合 schema，schema_version 为 1，未知字段报错 |
| V03 | course.id 与目录名一致，概念与题目 id 唯一 |
| V04 | prereq 引用存在且图无环 |
| V05 | 模块引用存在，教学顺序满足前置关系 |
| V06 | 概念段落集合与顺序符合 concept_sections |
| V07 | sources 非空，resource 与 lecture 引用能命中 sources.yaml |
| V08 | 题目 concept、type、difficulty、transfer 合法，sources 或新编审核记录存在 |
| V09 | compute 有合法 answer_kind、answer_expr 与 verify，proof/freeform 有至少三条 rubric |
| V10 | entry_check 的状态合法，exit_criteria 可映射到题目 |
| V11 | 概念正文没有使用后面才定义的术语 |
| V12 | 术语表条目来源合法：`introduced_at` 指向存在的概念，或者标记 `assumed` |
| V13 | `introduced_at` 指向的概念在第一段里给出这个术语的定义，而不是只在标题或后文出现 |
| V14 | `introduced_at` 不为空的术语都带 `example`，即一个带具体数字的例子 |
| V15 | 题目 `stem` 没有使用本概念之后才定义的术语，含 `^T`、`^{-1}`、`\det` 这类符号；`preview: true` 的总览题豁免 |

发布校验额外执行：

| 编号 | 检查 |
|---|---|
| P01 | 每个概念至少 min_problems_per_concept 道题，且至少三道不同计算或判断题 |
| P02 | 每个 ready 概念至少一道 proof 或 freeform 题、至少一道 transfer 题；不适用时在课程元信息显式声明豁免 |
| P03 | 所有 compute 的 verify 与 answer_expr 自洽检查通过 |
| P04 | 所有概念与题目 review 均为 approved |
| P05 | 所有正文与题目都有可定位来源，或许可允许的新编内容审核记录 |

校验失败抛出 `ValidationError` 并以非零码退出，报告课程、文件、条目和规则编号。

## 10. 线性代数资产配置

主来源是 MIT 18.06SC 官方整包，许可证 CC-BY-NC-SA-4.0，48,252,886 字节，解包后 2542 个文件。整包提供 35 讲的讲义、31 套习题与解答、34 讲字幕，以及全部讲次页面与资源元数据。

35 讲按 OCW 自身的三个单元组织为三个模块：

| 模块 | 标题 | 讲次 | 概念数 |
|---|---|---|---|
| m1 | 消元与四个子空间 | 1.1–1.13 | 13 |
| m2 | 最小二乘、行列式与特征值 | 2.1–2.11 | 11 |
| m3 | 正定矩阵与应用 | 3.1–3.8 | 8 |

三个考试复习讲 1.14、2.12、3.9 不单独设概念，其覆盖范围并入对应模块的 `exit_criteria`。合计 32 个概念、206 道题，题型分布为计算题 112 道、判断题 62 道、证明题 32 道。

来源表只登记 OCW 一个资源。讲义页码、习题页码、解答页码与视频时间戳都能从这一来源精确取得，任何新增来源都必须同样能定位到具体页或时间点，否则不进入 `sources.yaml`。

概念正文以讲义 summary 的结构为骨架，用中文重写，例子中的矩阵由 sympy 独立验算后写入；题目优先取原课程习题的题型与知识点，计算题的数值与答案独立构造并双向验算，来源指回对应讲次的习题与解答页。全部 224 条资产在 `review.yaml` 里逐条记录了自动检查结果，批准者记为 `model-self-check`，未冒充人工审核。

正文的数学记号按对象类型区分：标量、分量与系数写普通斜体（`$c_1$`、`$x_2$`、`$\lambda$`），向量写带箭头的斜体（`$\vec{v}$`、`$\vec{x}_1$`），零向量写 `$\vec{0}$`，矩阵与算子保持斜体大写（`$A$`、`$A^{T}$`）。用箭头而不用粗体，是因为 `\boldsymbol` 在正文 15 像素字号下笔画过重，一段里出现多个向量就会把整页压黑；箭头只加一笔，行距不受影响。列矩阵形式的向量本身已经可辨，不再额外加箭头，但同一符号在行内出现时仍要加，全文口径统一。

## 11. 复用到其他课程

制作新课程时执行同一流程：登记来源、提取文本、建立概念与前置图、选择段落模板、转换题目、运行自洽检查、人工审核、发布。

数学类课程复用 sympy 校验与五段概念模板。编程课程需要新增代码运行校验器和对应题型。语言课程需要扩展前置关系类型与题目校验器。扩展只增加来源 recipe、资产 schema 字段和校验器，不改变 Skill 的建档、起草、审核、发布主流程。

Skill 的完成判据是产物通过校验并可被 Agent 载入，课程教学质量由人工审核记录和实际使用反馈继续修订。
