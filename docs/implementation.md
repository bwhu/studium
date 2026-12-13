# Studium 技术实现方案

本文规定 Agent 核心、教学资产交互接口、工具、存储、上下文管理、前后端与替换 Core 的契约。教学资产的目录格式、下载、生成、审核与发布流程见 `docs/course-pack-skill.md`。

## 1. 进程与模块边界

系统由三个进程职责组成：浏览器前端、FastAPI 宿主、独立 Agent Core。宿主另外在本机提供 OpenAI 兼容的模型代理端点。

```
web/       单页前端
   ↕ HTTP + 流式响应
server/    宿主：资产接口、工具、存储、模型代理、会话管理
   ↕ JSON Lines over stdio
core/      Agent Core：模型调用与工具循环
   ↕ OpenAI 兼容 HTTP
server/llm_proxy.py → DeepSeek
```

Core 不导入宿主模块，不读取课程文件，不访问数据库，不直接连接模型供应商。宿主不依赖 Core 内部的上下文表示，双方只交换本文定义的事件。

项目结构：

```
agent/
├── courses/                 # 外部资产输入，格式由资产 Skill 定义
├── core/
│   ├── main.py
│   ├── loop.py
│   ├── protocol.py
│   └── CONTRACT.md
├── server/
│   ├── main.py
│   ├── core_client.py
│   ├── llm_proxy.py
│   ├── loader.py
│   ├── context.py
│   ├── models.py
│   ├── db.py
│   ├── validate.py
│   ├── tools/
│   │   ├── registry.py
│   │   ├── knowledge.py
│   │   ├── grading.py
│   │   ├── progress.py
│   │   └── verify.py
│   └── prompts/
│       ├── role.md
│       ├── teaching.md
│       ├── grading.md
│       ├── guards.md
│       ├── language.md
│       └── rubric.md
├── web/
├── data/
├── tests/
└── pyproject.toml
```

## 2. 教学资产交互接口层

### 2.1 只读运行时模型

`server/loader.py` 把外部 Course Pack 转成宿主内部的只读索引。Agent 与工具只依赖以下模型，不依赖资产的生产方式。

```python
@dataclass(frozen=True)
class CourseIndex:
    meta: CourseMeta
    modules: tuple[Module, ...]
    concepts: Mapping[str, Concept]
    problems: Mapping[str, Problem]
    prereq_edges: Mapping[str, tuple[str, ...]]
    search_corpus: tuple[SearchDocument, ...]
    lectures: Mapping[tuple[str, int], Lecture]
    glossary: tuple[GlossaryTerm, ...]
```

运行时模型必须提供这些字段：

- `CourseMeta`：`schema_version`、`id`、`title`、`title_en`、`domain`、`language`、`status`、`problem_types`、`verifiers`、`source_course`。
- `Module`：`id`、`title`、`concepts`、`entry_check`、`exit_criteria`。
- `EntryCheck`：`concept_id`、`required_state`。
- `Concept`：`id`、中英名称、`module`、`prereq`、`sources`、`difficulty`、按声明顺序排列的正文段落。
- `Problem`：`id`、`concept_id`、`type`、`difficulty`、`stem`、`options`、`answer`、`answer_kind`、`answer_expr`、`tolerance`、`verify`、`rubric`、`transfer`、`sources`。
- `SourceRef`：来源类型、资源标识与可定位到讲次、页码或时间戳的信息。
- `GlossaryTerm`：`term`、`definition`、`introduced_at`、`assumed`、`aliases`。课程没有 `glossary.yaml` 时为空元组。
- `Lecture`：讲次序号、OCW 章节号、中英标题、讲义 PDF、习题 PDF、解答 PDF、字幕文件、字幕 PDF 与视频 id。讲次索引以 `(resource, n)` 为键，同一资源内讲次编号唯一，不同资源的编号互不覆盖；载入时发现重复的 `(resource, n)` 直接报 `V03`。`source_locate` 按来源自身的 `resource` 与 `lecture` 取回对应的 `Lecture` 一起返回，模型据此能说出"哪一讲的哪份文件第几页"，不再只有抽象的讲次编号。

载入器只支持 `schema_version: 1`，遇到缺失或更高版本直接拒绝载入并报告需要的迁移。

`CourseMeta.status` 取 `draft | ready`。draft 课程可以浏览、讲解并记录 `heard`，不能升级到 `solve`、`prove`、`transfer`；发布检查由资产 Skill 执行。

### 2.2 载入与校验分工

宿主启动时执行结构校验，任一课程失败则拒绝启动并报告课程名和规则编号。结构校验保证引用完整、前置图无环、段落符合声明、题型与必填字段合法。

课程包在启动时一次性读进内存，之后所有工具与接口都读这份只读索引，不监听文件变化。改完 `courses/` 下的概念正文或题目，必须重启宿主才生效；不重启只会看到旧内容，改动看起来像没生效。重启命令见 `agent/README.md`。

题库数量、计算题答案自洽、人工审核完成度属于发布校验，通过独立命令执行：

```bash
python -m server.validate courses/linalg
python -m server.validate courses/linalg --strict
```

普通命令执行结构校验，`--strict` 执行发布校验。这样可以在资产持续补充期间运行服务，同时不允许未通过发布校验的课程标记为 ready。

### 2.3 术语表与用语次序

课程包根目录的 `glossary.yaml` 声明这门课的术语表，格式是 `course` 加 `terms` 列表。每个术语有 `term`、`definition`，以及来源二选一：`introduced_at` 指向第一次定义它的概念，或者 `assumed: true` 表示课程之外应当具备的基础。`aliases` 用来登记同一术语的其他写法，`en` 记英文名。

术语表在载入时承担四条规则，宿主与资产工具两侧都执行：

- V12：术语既没有 `introduced_at` 又没有 `assumed`，或者指向不存在的概念，按结构错误处理。
- V13：`introduced_at` 指向的概念必须在**第一段**里给出这个术语的定义。早期版本只检查「概念名加正文里出现过这个词」，于是「线性方程组」靠概念名通过、「逆矩阵」靠第 20 讲正文里的一句「对应到逆矩阵的列」通过，两个词在整门课里都没有定义。现在要求第一段出现，术语表的指向必须落在真正下定义的地方。
- V11：更早的概念不许使用这个术语。判断时只遮掉包含当前术语的更长术语（「基」被「基础解系」遮掉，「半正定」不会被「正定矩阵」误伤）。
- V14：`introduced_at` 不为空的术语必须带 `example`，即一个带具体数字的例子。教师交代词汇时照这个例子演一遍，不临场编例子。

`lesson_plan` 按这五组给教师发术语：本课新定义（`new`）、学生已学过需要回顾（`recap`）、课程里讲过但学生还没学到（`gap`）、课程之外的基础（`background`）、正文用到而后面才定义（`ahead`）。每一条都带 `definition` 与 `example`，`new` 组的例子在课堂上是必讲内容。`ahead` 不为空说明正文有超前引用，课程包在载入阶段就会被 V11 拦下，正常情况下为空。

术语的次序同样约束题目。载入时逐题扫描 `stem`，凡是提到本概念之后才定义的术语，就把这道题记进 `CourseIndex.problem_blockers`，值为超前的术语名。符号写法单独补一张表：`^T` 对转置、`^{-1}` 对逆矩阵、`\det` 对行列式，因为题干里这些符号不会出现中文字。`problem_pick` 只从没被挡的题里选，返回里带 `blocked` 与 `blocked_count`，教师可以说清「这几道要等后面那一讲」；`_latest_objective` 计算难度门槛时也只算可出的题，否则学生会撞上一道永远出不来的最难题。只提到名字、不要求学生运用的总览题（例如第一单元复习课）在题目里写 `preview: true` 豁免。

`validate --strict` 的 P06 把这些被挡的题列成发布前必须清掉的项：改题干换成当前讲次的说法，或者把整道题移到后面那个概念。

### 2.4 工具结果约束

所有工具返回值都经过宿主序列化，单个结果默认不超过 12000 个字符。`concept_get` 超出时按段落截断并返回 `truncated: true` 与未返回的段落名；`problem_pick` 的 `n` 最大为 5；检索结果默认 5 条，最大 10 条。

错误返回值统一为：

```json
{"error":{"code":"CONCEPT_NOT_FOUND","message":"...","retryable":false}}
```

参数错误、资产不存在和权限拒绝直接返回结构化错误，不把异常栈发给模型。异常栈写入应用日志。

## 3. 工具契约

工具是普通 Python 函数，签名带类型注解，由注册表生成 JSON Schema。所有课程数据工具都带 `course_id`。

### 3.1 课程结构

| 名称 | 签名 | 行为 |
|---|---|---|
| `course_list` | `() -> list[CourseBrief]` | 返回课程及 draft/ready 状态 |
| `course_outline` | `(course_id) -> CourseOutline` | 返回模块、概念与当前掌握状态 |
| `concept_get` | `(course_id, concept_id) -> ConceptPayload` | 返回正文、前置、来源与截断标记 |
| `concept_prereq_chain` | `(course_id, concept_id) -> list[str]` | 返回前置闭包的拓扑序 |
| `lesson_plan` | `(course_id, concept_id) -> LessonPlan` | 开课前的备课清单：前置与掌握状态、术语分组、正文段落顺序 |
| `lesson_round` | `(course_id, concept_id, round, stuck_points=None) -> RoundHandoff` | 一轮讲完时取结尾的交接问句，返回 `due` 与 `handoff` |
| `concept_search` | `(course_id, query, limit=5) -> list[SearchHit]` | 子串匹配，标题命中优先，返回命中片段 |
| `source_locate` | `(course_id, concept_id) -> list[SourceRef]` | 返回原始资料位置 |

`lesson_round` 是交接问句的唯一来源，教师不自己写结尾问句。工具按会话记录判断这一轮该不该交还，三种情况返回 `due: false`：学生这一条是提问，这一条消息只回答问题；这一轮在本会话里已经交还过；前面的轮次还没有交还。第三轮必须带两个具体卡点，`stuck_points` 不足两个时抛 `STUCK_POINTS_REQUIRED`。`due` 为真时返回 `handoff`，教师原样作为这条消息的最后一句发出。

轮次状态不落新表，直接从 `messages` 里读：本会话中 `tool_name` 为 `lesson_round`、参数命中同一课程与概念、返回体 `due` 为真的行，构成已交还的轮次集合。

### 3.2 练习、作答与验算

| 名称 | 签名 | 行为 |
|---|---|---|
| `problem_pick` | `(course_id, concept_id, type=None, difficulty=None, n=3, exclude_seen=true) -> list[ProblemBrief]` | 优先返回该概念里没做过的题，不返回答案与评分要点；「做过」只算回退时间点之后的作答 |
| `problem_grade` | `(course_id, problem_id, answer) -> GradeResult` | 记录作答并按题型判分 |
| `verify_compute` | `(course_id, expr, expect, kind=scalar) -> VerifyResult` | 验证讲解中的算例，仅声明 sympy 的课程可用；返回 `equal`、`detail`，并回传 `expr`、`expect`、`kind`，教师照着把这一步的算式写给学生 |

学生提交结构按题型固定：

```json
{"type":"choice","index":0}
{"type":"judge","value":true}
{"type":"compute","expr":"sqrt(2)"}
{"type":"proof","text":"..."}
{"type":"freeform","text":"..."}
```

`problem_grade` 按 `problem.type` 校验提交结构，多余字段报错。各分支行为：

- `compute`、`choice`、`judge`：把题干、标准答案、学生提交的原文与 `hint_level` 交给改卷模型，按 `server/prompts/grader.md` 判定等价。`grader.md` 写明只看数学内容不看书写格式：`[[4,4],[10,13]]`、`4,4;10,13`、`Matrix([[4,4],[10,13]])` 是同一个答案，分数与小数、展开式与因式、`sqrt(2)` 与 `2**0.5` 同样等价；选择题比选项内容，判断题比真假，题目给了容差的按容差比较。题目的 `verify.expr` 只在资产发布校验时执行，不参与学生判分。
- `proof`、`freeform`：调用 `rubric_check`，逐条判定评分要点为 `covered`、`partial` 或 `missing`，附一句依据，不给整体分数。

每次调用先写入 `attempts`，再返回结果。判分调用使用 `server/prompts/grader.md` 或 `rubric.md`，经模型代理计费；当前 `session_id` 通过 `contextvars.ContextVar` 传递，不出现在工具参数里。`passed` 只装 `covered` 的要点，`partial` 与 `missing` 都进 `failed` 存进作答记录；`correct` 按覆盖条数达到三分之二计算。客观题没有要点清单，`passed` 与 `failed` 都为空。

客观题与证明题的返回都是成品判断：`verdict`（`pass` 或 `fail`）、`summary`（对整份答案的一句话判断）、`next_step`（学生接下来要做的那一个动作）与 `hint_level`，客观题另带 `detail` 说明判定依据。教师没有清单可以逐条转述，也没有对错可以自行改判。

`hint_level` 按这道题在回退时间点之后的作答次数确定：第一次是 1，只给方向；第二次是 2，给出下一步可照写的式子；第三次及以后是 3，给完整步骤。这个档位由工具计算并传给评分器，教师不参与决定。

同一份答案重复提交时，若属于同一会话、文本完全相同，且那条记录晚于该概念的回退时间点，只返回 `repeated` 与一句说明，不写新记录、不调用模型、不带任何评语或缺口内容；传 `regrade: true` 强制重判。跨会话重做与回退之后的重做都会生成新记录，保证重新攒证据的路径不被堵住。

```python
class GradeResult(TypedDict):
    attempt_id: int
    correct: bool | None
    verdict: str
    summary: str
    next_step: str
    hint_level: int
    detail: str
```

`verify_compute` 只验证 Agent 自己给出的算例，避免把判题与教学验算混成一条路径。学生答案、标准答案和验算式共用同一个受限解析器：先检查输入长度与 Python AST，只允许数字、算术运算、白名单符号、白名单函数和 Matrix 构造器，禁止属性访问、导入、lambda、下划线名称与任意函数调用；通过后再交给 `sympy.parsing.sympy_parser.parse_expr` 和受控命名空间。所有题型都由改卷模型判定，提交的原文原样交给它，书写格式不影响结论。符号化简与矩阵比较设置独立超时，超时返回 `COMPUTE_TIMEOUT`，不占用后续教学回合。

资产生产侧 `course-pack-builder/course_pack/compute.py` 与宿主侧 `server/tools/grading.py` 保持同一套规则：AST 白名单同样包含 `ast.MatMult`，列表字面量同样包装成 `Matrix(...)`，矩阵容差同样按「绝对容差加相对容差乘以标准值」逐元素比较。发布校验 `python -m server.validate --strict` 比较 `verify.expr` 与 `answer_expr` 时传入题目声明的 `tolerance`，与运行时判分口径一致。

核验通过不等于讲解完成。工具返回里带着 `expr` 与 `expect`，教师要把这一步的参与对象、中间结果与最终矩阵完整写进消息，再用下一句继续。只写「先算 $AB$：」就去调工具，学生看到的就是一句没有下文的引导语；`teaching.md` 与 `guards.md` 都把这条写成硬要求。

### 3.3 进度与学习记录

| 名称 | 签名 | 行为 |
|---|---|---|
| `progress_get` | `(course_id) -> dict[str, MasteryRecord]` | 返回概念掌握记录，`attempts_summary` 里按概念给出每题最近一次的结果、难度、回退作废条数与重做条数 |
| `progress_update` | `(course_id, concept_id, state, evidence) -> MasteryRecord` | 校验升级条件后前进或保持 |
| `session_note` | `(course_id, note) -> None` | 写入 `study_notes` |
| `study_notes_get` | `(course_id, limit=20) -> list[StudyNote]` | 读取最近的学习备注 |
| `attempts_recent` | `(course_id, concept_id, limit=20) -> list[AttemptRecord]` | 读取概念下的最近作答与错误，回退之前的记录带 `stale: true` |

掌握状态单向递进：

```
untouched → heard → solve → prove → transfer
```

`heard` 是模型申报的教学记录，宿主只校验概念与来源存在，不把它作为已经理解的证据。其余状态由宿主根据 `attempts` 严格核验，核验范围是整个课程里属于该概念的题目作答，不限会话：

- `heard`：记录一次概念讲解及其来源。
- `solve`：该概念至少三道不同计算或判断题连续正确，作答记录可查证。
- `prove`：至少一道证明题的 rubric 覆盖率达到三分之二。
- `transfer`：至少一道 `transfer: true` 的题目通过 rubric 或计算判分。

draft 课程允许 `heard`，拒绝 `solve`、`prove`、`transfer`。`progress_update` 不直接信任模型给出的 evidence，而是从 `attempts` 重查相关作答。

回退由学生本人在界面上发起，接口是 `POST /api/courses/{id}/concepts/{cid}/mastery/reset`，只能把状态改到比当前更低的一档，不注册为模型工具。回退时把 `reset_at` 写进 `mastery.evidence`，并追加一条学习备注说明从哪一档退到哪一档、学生给的理由是什么。

回退同时重置这个概念的作业进度：`problem_pick` 判断一道题「做过」只认 `reset_at` 之后的作答，回退之后这个概念里原先做过的题重新算作没做过，可以重新出、重新判，用来重建证据。作答记录不删除，`attempts_recent` 仍然返回全部历史，回退之前的那几条带 `stale: true`，教师能看出它们已失效。`progress_get` 的 `attempts_summary` 按概念给出 `attempts_total`、`attempts_stale` 与 `valid_after_reset`，`latest` 只列仍然算数的题，教师据此能分清「回退作废了几条」与「回退之后重做了几条」。升级核验只认 `reset_at` 之后的作答：`_latest_objective` 与 `prove`、`transfer` 的核验都按这个时间点过滤。`progress_update` 写新状态时保留原有的 `reset_at`，避免一次 `heard` 升级把回退记录冲掉。

## 4. Agent Core 协议

### 4.1 进程与回合生命周期

一个回合对应一个 Core 进程。宿主在每条 `user` 之前创建进程并发送一次 `start`，`start.messages` 带上宿主重建的历史；回合结束后宿主结束该进程。历史与裁剪始终由宿主掌握，Core 不跨回合保留状态。

### 4.2 宿主到 Core

每行一个 JSON 对象。

```jsonl
{"type":"start","protocol_version":1,"session_id":"s-001","system":"...","messages":[{"role":"user","content":"..."}],"tools":[{"name":"concept_get","description":"...","parameters":{}}],"model":"deepseek-chat","base_url":"http://127.0.0.1:8765/v1","api_key":"local","max_steps":40}
{"type":"user","content":"从四个基本子空间开始讲"}
{"type":"tool_result","id":"t1","content":"{}","is_error":false}
{"type":"shutdown"}
```

`start.messages` 是恢复后的历史上下文，不包含随后通过 `user` 事件发送的本次提问。Core 只接受 `protocol_version: 1`。协议里没有中止事件：中止一个回合由宿主直接结束 Core 进程，`shutdown` 用于正常收尾。

### 4.3 Core 到宿主

```jsonl
{"type":"text_delta","content":"四个基本子空间"}
{"type":"reasoning_delta","content":"..."}
{"type":"tool_call","id":"t1","name":"concept_get","args":{"course_id":"linalg","concept_id":"four-fundamental-subspaces"}}
{"type":"step","index":3}
{"type":"done","reason":"stop","usage":{"prompt":12000,"completion":800}}
{"type":"error","message":"..."}
```

`reason` 取 `stop | max_steps | error`。一轮模型响应包含多个工具调用时，宿主可以并行执行，按 `id` 匹配并允许乱序返回；全部结果到齐后 Core 才能进行下一次模型调用。

宿主转发给前端的 SSE 在 Core 事件上补两处内容：`reasoning_delta` 的文本同时累积进本轮的 `payload.reasoning`，与 `tool_calls` 一起落库；`tool_call` 的 `phase: end` 事件带上 `result` 与 `result_truncated`，即工具返回值的前 4000 个字符。会话消息接口把这些还原成 `segments`：`reasoning`、`text`、`tool` 三种，`tool` 段带 `args`、`status`、`result`。前端的「过程」弹窗就是按这份时间线渲染的，历史消息与正在流式输出的回合用同一套结构。

宿主处理三类协议异常：Core 退出或输出非法 JSON 时结束本轮并向前端报错；请求未注册工具时合成 `is_error: true` 的 `tool_result`，让模型修正；工具超时返回 `TOOL_TIMEOUT`，不终止整个会话。

中止回合时宿主杀死 Core 进程，向 SSE 流补发 `done`，并为已经落库却没有工具结果的 `tool_calls` 补写内容为 `{"error":{"code":"ABORTED"}}` 的 tool 行，保证历史在下一回合仍然满足工具配对要求。

`timeout_s` 定义为进程空闲超时，从最后一次收到有效事件起计算，不限制一次长流式响应的总时长。Core 的 stdout 只允许协议 JSON，异常栈写 stderr。

### 4.4 Core 循环

```
读取 start，初始化历史消息与工具
会话循环：
    等待 user 或 shutdown
    若收到 shutdown：结束进程
    回合循环：
        调用模型
        转发文本与推理增量
        若存在工具调用：发送事件、收集结果、追加消息、增加步数
        若不存在工具调用：发送 done(stop)，返回会话循环
        达到 max_steps：发送 done(max_steps)，返回会话循环
```

Core 实现控制在三个文件内。协议测试使用假模型 HTTP 服务，不依赖真实模型。

## 5. 上下文管理

宿主拥有消息历史和裁剪策略，Core 只处理宿主传入的当前上下文。

### 5.1 三层预算

- 单次工具结果：默认 12000 字符，超限截断。
- 单次模型请求：按模型上下文窗口预留输出空间，剩余预算用于 system、工具 schema、消息与工具结果。
- 单个学习会话：设置软上限，达到上限后生成结构化摘要，再继续对话。

### 5.2 摘要流程

达到软上限时，宿主暂停新回合，调用模型生成摘要，内容固定为四段：已讲概念与来源、学生已完成的作答与常见错误、当前学习卡点、尚未完成的学生请求。摘要作为一条 `role: summary` 的内部记录写入数据库，并在同一事务里把 `sessions.active_summary_message_id` 指向它。新上下文由 system、摘要、该摘要之后的原始消息组成。

`summary` 只是数据库内部角色。构造 `start.messages` 时，宿主把摘要转换成一条带固定标记的 system 消息，不把 `role: summary` 直接交给模型接口。

摘要前先把可结构化的事实外置：作答写 `attempts`，掌握变化写 `mastery`，教师与学生确认的学习备注写 `study_notes`。模型可以通过 `attempts_recent`、`study_notes_get` 和 `progress_get` 重新查询这些事实，不把数据库事实只保留在对话里。

### 5.3 会话恢复

打开历史会话时，宿主根据 `sessions.active_summary_message_id` 读取生效摘要，再读取 id 大于该摘要的消息，构造 `start.messages`。若没有生效摘要，则读取完整历史；超过预算时先执行摘要再启动 Core。服务重启与会话切换使用同一条恢复路径。

## 6. 教学提示词

`server/prompts/` 下七个文件，其中五个按固定顺序拼成 system prompt。

- `role.md`：教师身份、回答范围、资产工具的使用边界，写明课程正文是素材而不是讲稿。
- `teaching.md`：一节课分三轮——铺垫（`lesson_plan` 取前置状态与术语分组，先交代词汇，再只讲定义）、展开（直觉、算例、反例）、收束（常见误解、来源、交还提问）——三轮走完才出题。每一轮讲完调用 `lesson_round` 取交接问句，工具是问句的唯一来源。
- `grading.md`：出题、收集学生答案、调用判分、解释错误、申请状态升级的流程。
- `guards.md`：概念从 `concept_get` 获取；具体算例过 `verify_compute`；“显然”“容易看出”“类似可得”“略去细节”“读者自证”必须展开；先给提示，学生卡住两轮后给步骤；讲解必须给来源；结尾问句只来自 `lesson_round` 的 `handoff`，工具没给就不写。
- `language.md`：语言与输出规范，来自桌面的回答规范项目。禁止电报体，第一句给出答案，禁止虚拟对比句式与行业黑话，只写最终状态，区分教学提问与结尾钩子，公式使用 LaTeX 并统一向量记号（向量写 `\vec{v}`、零向量 `\vec{0}`、矩阵斜体大写、标量普通斜体，不用 `\boldsymbol` 与 `\mathbf`）。放在拼接顺序末尾，约束前四个文件产出的表达形式。
- `rubric.md`：仅供 rubric 判分调用使用。一次调用同时完成两件事：逐条判定 `covered`、`partial`、`missing`，并写出 `summary`（对整份答案的一句话判断）与 `next_step`（学生接下来要做的那一个动作）。判定按论证是否成立，等价写法与另一种证明路线算覆盖，只复述结论算部分覆盖；`next_step` 的详细程度由工具传入的 `hint_level` 决定。理解判断留在工具内部完成，教师只转述结果。
- `grader.md`：供客观题判分调用使用。给定题干、标准答案、学生提交的原文与 `hint_level`，只判两者是否等价，写出 `correct`、`verdict`、`summary`、`next_step` 与 `detail`。判分原则写在提示词里：只看数学内容，书写格式不影响结论。

切换 Core 时，前五个文件导出为新 Core 可读取的系统指令；rubric 提示词留在宿主内部。

`language.md` 里两处条款按教学场景改写。规范原文禁止一切收尾提问，教学场景里出题与请学生复述本身就是提问，因此条款改成分界判定：删掉最后一句后教学动作仍完整就删除，教学动作没完成就保留。规范原文禁止总结，这里改成允许知识收束但必须列出具体内容，只有标题没有内容的小结仍然禁止。判分标准、授课流程与越界约束不受影响。

## 7. 模型代理与计费

宿主提供：

```text
POST http://127.0.0.1:8765/v1/chat/completions
```

代理转发到 DeepSeek，透传流式响应，记录模型、token、单价、费用、延迟和用途。`purpose` 取 `chat | rubric | summary | other`。

代理每次请求开始时从 `SettingsService` 解析当前生效的模型参数，不在进程启动时缓存。解析顺序为数据库 `settings` 表、环境变量 `DEEPSEEK_API_KEY`、程序内注入值，前者非空即生效。前端改了密钥或单价，下一轮对话就使用新值，不需要重启。

`SettingsService` 同时负责参数校验：密钥长度不少于 8 个字符且不含空白，接口地址必须以 `http://` 或 `https://` 开头，模型名非空且不含空白，单价为非负有限数。校验失败返回 400 与纯文本说明，不写库。

对外只返回掩码后的密钥，格式为前四个字符、六个星号、后四个字符。原始密钥不出现在任何 HTTP 响应里，也不写入日志。

实现前用探针脚本确认三项行为并写入 `llm_proxy.py` 注释：流式响应如何返回 usage，非法工具参数以 HTTP 错误还是 `finish_reason` 表现，`reasoning_content` 是否及如何回传。无法获得精确 usage 时按字符数估算并设置 `estimated = 1`：输入按请求消息的字符数折算，输出按模型实际产出的文本与工具调用参数折算，两项分开计算。

DeepSeek 没有账单查询接口，金额只能本地按用量估算：`cost = prompt_tokens / 1e6 * price_in + completion_tokens / 1e6 * price_out`。各家服务商的计费口径、缓存命中折扣与阶梯价都不一样，统一成单一金额容易失真，所以当前版本先不展示金额，前端只展示用量。`GET /api/costs` 在原有金额字段之外增加 `tokens_in`、`tokens_out` 与 `estimated_calls`；金额仍照常写入 `llm_calls`，接口保持可用，后续要做账单页可以直接取用。右侧的「用量」面板只列调用次数、输入 token 与输出 token，没有拿到 usage 的调用另附一条说明。

## 8. 存储与日志

存储使用 MySQL 8.4，InnoDB，`utf8mb4` / `utf8mb4_unicode_ci`。数据层按实体、DAO、Repository、门面四层组织，完整设计见 `docs/mysql-data-layer.md`。

实体位于 `server/db/entity/`，每张表一个类，列配置写在类的 `__columns__` 上。建表语句由实体元数据生成，不存在手写的 DDL 文件。七张实体：

- `SessionEntity` → `sessions(id, course_id, title, active_summary_message_id, started_at)`。
- `MessageEntity` → `messages(id, session_id, role, content, tool_name, tool_args, tool_call_id, payload, created_at)`，`tool_args` 与 `payload` 为 JSON 列，`session_id` 外键指向 `sessions` 并级联删除，`role` 额外允许内部角色 `summary`。
- `MasteryEntity` → `mastery(course_id, concept_id, state, evidence, updated_at)`，主键 `(course_id, concept_id)`。
- `AttemptEntity` → `attempts(id, session_id, course_id, problem_id, submission, correct, passed, failed, created_at)`。
- `StudyNoteEntity` → `study_notes(id, session_id, course_id, note, created_at)`。
- `LlmCallEntity` → `llm_calls(id, session_id, request_id, purpose, model, prompt_tokens, completion_tokens, cached_tokens, unit_in, unit_out, cost, estimated, latency_ms, created_at)`。
- `SettingEntity` → `settings(key, value, updated_at)`，主键为 `key`。

`SchemaManager.sync()` 在启动时比较实体元数据的 SHA-256 与 `schema_versions` 表中记录的 checksum。两者不同时创建缺失表、追加缺失列、补建缺失索引，再写入新 checksum；相同则直接返回。自动同步只做加法，不删列、不改列类型、不新增外键约束，这三类变更需要人工执行迁移。

`settings` 的键为 `llm.api_key`、`llm.model`、`llm.base_url`、`llm.price_in`、`llm.price_out`。模型密钥只存这里，`config.yaml` 不含该项。MySQL 密码走 `config.local.yaml`（已列入 `.gitignore`）或 `MYSQL_PASSWORD` 环境变量。

时间列统一 `DATETIME(6)`，连接建立时执行 `SET time_zone='+00:00'`，全链路只出现 UTC，写入用去除时区的 UTC 时间，输出前端时补 `Z` 后缀。索引覆盖 `messages(session_id, id)`、`attempts(course_id, problem_id, id)`、`attempts(session_id, course_id, id)`、`study_notes(course_id, id)`、`llm_calls(created_at)`、`llm_calls(session_id, id)`、`sessions(course_id, started_at)`。`messages.payload` 保存规范化后的完整消息 JSON，包括 assistant 的 `tool_calls` 与工具结果的 `tool_call_id`；恢复上下文以 `payload` 为准。单价以每百万 token 写入每次调用，调价不重算历史。

日志写 `data/logs/app-YYYY-MM-DD.jsonl` 与 `core-YYYY-MM-DD.jsonl`，按 `session_id` 合并两条时间线即可回放。日志保留三十天，每次打开当日文件时检查清理。

数据库备份由 MySQL 承担，应用不再复制数据文件，`data/backups` 目录与 `tutor.db` 均已取消。本机开发实例用 `mysqldump --single-transaction --databases learning_agent` 导出。

## 9. HTTP 与前端

提交消息使用 POST，正文放在 JSON 中：

```http
POST /api/chat/stream
Content-Type: application/json

{"session_id":"s-001","text":"..."}
```

响应使用 `text/event-stream`，前端用 `fetch` 与 `ReadableStream` 读取，事件类型对应 Core 协议。其他接口包括课程树、历史会话、会话改名、会话消息、删除会话、掌握状态、费用汇总、学生笔记和停止当前回合。`PATCH /api/sessions/{id}` 只接收标题，去掉首尾空白后写库，空标题返回 400，超过 80 字截断；标题一旦由学生改写，列表接口就不再拿首条消息去自动生成标题。删除会话先终止该会话仍在运行的 Core 进程，再在会话锁内删除 `sessions` 行；`messages` 随之级联删除，`attempts`、`study_notes`、`notebook_entries` 与 `llm_calls` 的 `session_id` 置空，学习进度、学生笔记与计费记录保留。

笔记载体是 `notebook_entries`，与教师写的 `study_notes` 分表存放：前者属于学生，可编辑可删除，含标题、正文与所属概念；后者是教学过程产生的记录，只增不改。接口五个：

| 方法 | 路径 | 行为 |
|---|---|---|
| GET | `/api/notebook?course_id=&concept_id=&limit=` | 列笔记，按更新时间倒序；只给摘要、字数与时间，不带正文 |
| GET | `/api/notebook/{id}` | 单条笔记，含正文 |
| POST | `/api/notebook` | 新建，`concept_id` 可空表示课程级草稿，`session_id` 存在时校验会话 |
| PATCH | `/api/notebook/{id}` | 局部更新标题或正文，缺省字段保持原值 |
| DELETE | `/api/notebook/{id}` | 删除单条 |

正文用 `MEDIUMTEXT` 存储，长度不限，接口按 60 条返回列表。概念不在课程包里时返回 400，避免建出挂不到任何概念的笔记。

设置接口：

| 方法 | 路径 | 行为 |
|---|---|---|
| GET | `/api/settings` | 返回 `configured`、`source`、掩码密钥、模型、接口地址与两个单价 |
| PUT | `/api/settings` | 局部更新，字段缺省表示不修改；`clear_api_key: true` 删除数据库中的密钥 |
| GET | `/health` | 同时返回 `llm_configured` 与密钥来源 |

设置入口在左侧栏底部，与终端工具的习惯一致：固定在页面最左下角，打开后填写密钥、模型与接口地址。密钥输入框清空提交表示保持原值，卡片里只显示掩码。

模型页第一项是「服务商」下拉，表在 `web/providers.js` 里，覆盖 DeepSeek、OpenAI、Kimi、智谱 GLM、通义千问、硅基流动、OpenRouter、Google Gemini、Anthropic Claude、xAI、Groq、Ollama 与自定义中转。选中一家就把接口地址与推荐模型填好，同时显示这家的注意事项与取密钥的链接，模型名仍可手改，输入框带 `datalist` 给出推荐值。所有服务商都按 OpenAI 兼容的 `chat/completions` 调用，宿主侧只认 `base_url` 与 `model` 两个值，换服务商不需要改代码。打开设置时用当前 `base_url` 反查服务商，匹配时忽略结尾斜杠与 `/v1`，查不到就落到「自定义」。单价输入已从界面移除，`settings` 表里的单价值仍然保留并可继续用 API 写入。

前端保持单页 HTML、原生 JavaScript、无构建步骤，KaTeX 与 markdown-it 都以本地文件形式放在 `web/` 下。三栏分别是会话与课程树、对话区、概念详情与笔记、用量，栏与栏之间各有一条 6 像素宽的分隔条；拖动分隔条改变左右两栏宽度，结果写入 `localStorage` 的 `learning-agent.layout`，双击分隔条恢复默认宽度，聚焦后方向键每次微调 12 像素。宽度上限保证对话区至少留 380 像素，窗口缩小时按同一规则重新收敛。折叠右栏时 `.app` 加上 `detail-hidden` 类，栅格从五列切到三列，不保留空列。

左侧栏的「历史会话」与「课程结构」各自包在 `.side-block` 里：区块底色用 `--active`，会话与概念的悬停态用 `--hover`，标题行加粗并带 `--line-strong` 下边线，标题条不再单独铺一层底色。当前会话只用两个不占位置的记号标注：会话名前加一个 5 像素的 `--accent` 圆点，会话名改成强调色并加粗到 600。这一行不设底色、边框、描边与投影，因为一旦在已铺底的区块里再叠一层亮色或描边，就会被读成一块外来方框。悬停用 `--hover` 而非 `--panel`：`--panel` 在浅色皮肤里接近纸白，落在已铺底的区块上会读成一块突兀的白框，`--hover` 只是把底色向正文色混入不到 5%，带得动反馈又不抢层级。`--active` 由主底色与正文色按比例混合得到，色相始终跟随当前皮肤，七套皮肤的浅色与深色两端与侧栏底色的最小色差为 14，悬停与区块底色的最小色差为 19。`scripts/sidebar_blocks_check.cjs` 从 `style.css` 里读出这两处实际引用的变量名，再逐套皮肤计算色差，`tests/test_palette.py` 对应断言低于阈值即失败，防止换成色差更小的档位后某一端看不出区别。区块在纵向用弹性布局分配高度：会话区块 `flex: 0 0 auto`，只按内容高度占位，列表最高 30 视口高度后自行滚动，不会被压缩到比内容还矮而把条目挤到区块外面；课程结构区块 `flex: 1 1 0%` 并带 140 像素下限，占满剩余高度。每个会话行右侧常驻一个 22 像素宽的「×」删除按钮，按钮带 `aria-label`，悬停时转为危险色；点击后先弹出确认框，确认才发 `DELETE`，避免常驻按钮被误触。会话标题双击进入原位编辑：标题换成同宽输入框，Enter 提交、Escape 取消、失焦也提交，空值或与原名相同都不发请求；提交成功后列表会话名与对话区标题同步更新。单击与双击用 200 毫秒计时区分，因为单击会重载会话并重建整个列表，不延后就会把刚出现的输入框随列表一起销毁。

纵向布局由 `.app` 的单行栅格约束：`height: 100vh` 配 `grid-template-rows: minmax(0, 1fr)`，`html` 与 `body` 都是 `overflow: hidden`，对话区与消息列表各自带 `min-height: 0`。这组约束缺一不可，栅格行写成 `auto` 时对话列会被消息内容撑到数千像素高，输入区被顶出视口，页面只剩一条可滚动的主文档；聚焦输入框时浏览器为了露出光标滚动整页，底部就会出现一块没有内容的黑条。修好之后消息列表在固定高度内自己滚动，输入区始终贴在窗口底部。

正文与对话共用 `renderRich()`，分两种模式。教师消息与概念正文走完整模式：先按固定顺序摘出需要原样保留的片段，依次是围栏代码块、行内代码、`$$...$$`、`\[...\]`、`$...$`、`\(...\)`，公式交给 KaTeX 渲染成 HTML，其余文本交给 markdown-it 解析标题、段落、列表与强调，最后把占位符换回 HTML。学生消息走纯文本模式：只摘公式，其余按原字符转义，换行转 `<br>`，不进入 markdown-it。学生打的 `1*2*5` 因此原样显示，不会因为两个星号构成强调对而渲染成斜体的 `2`、读起来像 `125`；`<b>` 这类尖括号也按文本显示，不会被当成标签。两种模式共用同一套公式摘取与占位符回填。占位符用 Unicode 私用区字符包裹编号，既不与正文冲突，也不会被 markdown-it 的行内规则吞掉；占位符独占一段时按 `<p>占位符</p>` 替换，避免 `<pre>` 嵌进段落。`markdown-it` 的 `html` 选项关闭，模型输出里的原始 HTML 标签按文本显示；代码块与行内代码在进入 markdown 之前已被摘出，其中的 `$` 不会被当成公式定界符。

成对的 `**` 在交给 markdown-it 之前先摘成 `<strong>` 占位片段。CommonMark 对闭合定界符有位置要求：后面是空白或标点、或者前面不是标点，才算闭合。中文里「**定义。**消元」这种写法是句号接汉字，两条都不满足，markdown-it 会原样输出星号。自己摘出来绕开这条判定，加粗内容按纯文本转义，内部的行内公式仍由占位符还原。占位符替换改成循环到不再变化，因为加粗片段里可能嵌着先摘出来的公式占位符。

复制由 `copySelection()` 接管，只作用于 `#messages` 与 `#concept-panel` 两个区域。KaTeX 每处公式同时输出一份 MathML 与一份 HTML，直接选中复制会把两条文本流叠在一起，字符成对重复。处理办法是在 `copy` 事件里克隆选区，把每个 `.katex` 节点换回它的 LaTeX 原文（从 `annotation[encoding="application/x-tex"]` 取），行内写成 `$...$`、独立成行写成 `$$...$$`，再把清洗后的结果同时写进剪贴板的 `text/plain` 与 `text/html`。纯文本一侧按块级元素补换行并去掉行首缩进，粘到编辑器里可以直接读；数学部分保持 LaTeX，粘回本应用或 markdown 编辑器能重新渲染。

课程正文用 LaTeX 书写数学，行内用 `$...$`，独立成行的矩阵与推导用 `$$...$$`，矩阵写成 `\begin{bmatrix}...\end{bmatrix}`。`.content .katex-display` 设有横向滚动与上下留白，窄栏下列宽不足时公式自身滚动，不撑破面板。

输入框的键盘约定与常见对话界面一致：Enter 发送，Shift+Enter 与 Ctrl+Enter 都在光标处插入换行，插入后光标停在换行之后。换行由脚本显式写入并把 `preventDefault()`，两条路径的插入结果相同。输入法组字期间按下的 Enter 用于确认候选词，`isComposing` 为真或 `keyCode` 为 229 时直接返回，不触发发送。教师回合进行中，Enter 与「发送」按钮一样不生效，草稿留在输入框里，不因提交动作被清空。

输入区是一个整体边框的 `.composer-box`，正文与按钮都在框内：textarea 无边框透明底，右下角是一行动作按钮，回合进行中才出现「停止」，「发送」按钮同时置灰。输入框下方的 `#stream-state` 默认隐藏，只在出错、停止、删除、保存设置这类一次性结果时显示一行灰字，修好版面后不再常驻「就绪」这类状态文案；流式进度由回合卡片里的活动行承担。删除会话的二次确认用站内弹窗 `#confirm-modal`，不使用浏览器 `confirm`：弹窗带标题、说明与「取消／删除」两个按钮，删除按钮用危险色，`Escape`、点遮罩与「取消」都走同一条关闭路径，关闭后焦点回到触发按钮。

流式阶段以 `textContent` 逐段追加纯文本与工具状态，`done` 到达后对完整文本调用一次 `renderRich()`，避免公式定界符被切在两个 chunk 之间。流式期间 `.content` 临时带 `streaming` 类，`white-space: pre-wrap` 保留模型输出的换行；`done` 之前移除此类再交给渲染器。正文为空时 `:empty` 规则隐藏容器，气泡里不会出现一个只有边框的方块。

回合开始时 `createTurn()` 在气泡内、正文之前插入一块 `.trace`：标题行显示「工具调用 N 次」、已用秒数与一个「过程」按钮，下面是步骤列表与一行活动指示。活动文字随事件推进，`reasoning_delta` 显示「正在推理」，`tool_call` 的开始与结束分别显示「调用 xxx」「xxx 完成」，`step` 显示「继续思考」，正文段落流式输出时活动指示仍然保留。计时器每秒刷新一次，`done`、`error` 与请求中断都在 `finally` 里调用 `finish()`，清掉计时器、移除活动指示，并把仍在「执行中」的步骤改写成「已中断」，历史消息里不会残留状态行。工具条目里依次是序号、工具中文名、工具原名、首个参数的截断值与「执行中／完成／失败／已中断」，参数值超过 22 个字符时以省略号收尾。`trace` 偏好为 `folded` 时整块默认收起，点击标题行展开；为 `hidden` 时整块不显示。

「过程」按钮打开 `#trace-modal`，按时间顺序把一轮拆成三种条目：`reasoning` 是模型的思考原文，`text` 是已经发给学生的回复，`tool` 是一次调用。`tool` 条目内部再分三层：标题行给出序号、工具中文名、工具原名与状态，下面依次是「参数」与「返回」两个代码块，参数与 JSON 结果都格式化缩进，单个块最高 220 像素、超出自行滚动。左侧是一条竖线与圆形节点，节点里写序号，思考与回复分别写「思」「答」，整轮的时间线读下来就是「思考 → 调用 → 返回 → 思考 → 回复」。流式回合打开时按事件推进重绘，节流 300 毫秒；关闭后不再刷新。

前端并发请求各自带序号令牌：切换会话、刷新会话列表、载入概念详情都在响应返回后比对令牌，过期响应直接丢弃，慢响应不会覆盖后发起的请求。点击概念会先把右侧面板切到「概念」标签，再载入正文，学生在用量标签下点概念也能立刻看到内容。`sendMessage` 在函数入口同步置位 `state.streaming` 并禁用发送按钮，会话创建、消息追加与回合建立全部在同一个 `try` 内完成，回合卡片尚未建立时抛错也能在 `finally` 里复位。`localStorage` 的读写全部包在 `try` 里，隐私模式或存储被禁用时只丢失记忆，布局、配色与偏好当次会话照常生效。

概念面板顶部有一行 `.concept-head`：左边是当前掌握状态的圆点与中文名，右边在状态不是「未开始」时显示「回退」按钮。左侧课程结构与这里的圆点共用一套语义：未开始是 `--line-strong` 的浅灰，已讲解是 `--warn` 的琥珀，能解题、能证明、能迁移三档统一用 `--mastery-done` 的温和绿，读过并做对的概念在列表里一眼可辨。`--mastery-done` 在浅色端是 `add` 向 `s0` 混入 10% 的灰绿，深色端沿用 `add` 的浅薄荷绿，default 皮肤保持正文灰阶以免破坏纯黑白定位；逐套皮肤的对比度与绿度由 `scripts/mastery_colors_check.cjs` 核对。点开后弹出 `.state-menu`，列出所有比当前低的状态，选中一项先进站内确认框，写明回退前的作答不再作为升级证据，确认后才发 `POST`。回合进行中不允许回退，状态栏提示先停止。回退成功后重新载入课程结构与概念面板，左侧圆点同步变色。点击面板外部或按 `Escape` 关闭菜单。

详情栏的第二个标签是「笔记」，给学生记推导、草稿与错题。面板内单栏两态，不做通用富文本：列表态按当前概念筛选，顶部标出范围（概念名或「全部笔记」），下面是按更新时间倒序的卡片，每张显示标题、两行摘要、更新时间与字数；「新建」立刻建一条空白条目并进入编辑，条目绑定当前概念与当前会话，未选概念时建的是课程级草稿。编辑态有返回、保存状态与删除三个动作，标题是带下划线的输入框，正文是等宽的 `textarea`，`Tab` 插入两个空格而不是切换焦点，下方「预览」把正文交给同一套 `renderRich()` 渲染，公式与正文的概念面板完全一致。保存是自动的：停止输入 900 毫秒写库，切标签、点返回、页面隐藏都会先强制保存；保存期间又改动的内容不会被覆盖，保存完成后 400 毫秒再补一次。删除走站内确认框，笔记是学生的东西，删除后不保留副本。右侧面板最小宽度 260 像素时仍可书写，需要更宽就拖分隔条。

## 10. 配置、依赖与测试

依赖为 FastAPI、uvicorn、pydantic、PyYAML、python-frontmatter、openai、sympy、httpx；测试使用 pytest。

`config.yaml` 配置宿主端口、代理端口、Core 命令、模型默认值、价格默认值、最大步数、空闲超时、上下文预算和工具结果上限。模型密钥不进入配置文件，运行时从数据库 `settings` 表读取，其次读环境变量 `DEEPSEEK_API_KEY`。`config.yaml` 里的 `llm.base_url`、`llm.model`、`llm.price` 只作为数据库没有对应键时的默认值。

测试分四层：

1. 资产接口：用最小测试课程覆盖 schema 版本、结构校验、拓扑排序、检索与来源定位。
2. 工具：覆盖五种提交结构、标量/向量/矩阵等价、AST 拒绝用例、计算超时、容差、attempts 写入、状态升级与 draft 限制。
3. Core 协议：用假模型覆盖同一进程的多个回合、多工具调用、乱序结果、非法 JSON、未注册工具、中止后补齐工具配对、shutdown、max_steps、摘要角色转换与历史恢复。
4. 端到端：用真实模型跑一轮讲解和一轮作答，重启服务后继续同一会话，核对数据库、费用、摘要与前端事件。

## 11. 实施顺序

1. 建立宿主运行时模型、结构校验和最小测试课程。
2. 实现工具、attempts、状态机与符号判分，完成单元测试。
3. 实现模型代理与计费，用探针确认 DeepSeek 行为。
4. 实现 Core 协议、循环和假模型协议测试。
5. 实现会话恢复、上下文预算、摘要与事实外置。
6. 串联 FastAPI、工具执行、SSE、存储和停止回合。
7. 实现前端与完整公式渲染。
8. 用真实学习对话调整六份提示词，并跑端到端测试。
9. 使用资产 Skill 制作并发布完整线性代数课程包：OCW 整包归档、35 讲索引、799 万字符文本抽取、32 概念 206 题整编、发布校验通过。

第 9 步已经完成。归档产物在 `agent/_sources/linalg/`：48,252,886 字节的 `18.06sc-fall-2011.zip`、解包后的 2542 个文件、`manifest.json` 与 `index.json`。抽取产物在 `_sources/linalg/extracted/`，共 422 份纯文本、7,988,447 个字符，其中 265 份来自 PDF、157 份来自字幕。课程包在 `agent/courses/linalg/`，32 个概念分布在三个模块，206 道题按 compute 112、judge 62、proof 32 分布，`review.yaml` 逐条记录了审核依据与批准来源。

## 12. 替换 Core

宿主通过统一的 `CoreAdapter` 接口使用 Core：

```python
class CoreAdapter(Protocol):
    async def start(self, request: StartRequest) -> AsyncIterator[CoreEvent]: ...
    async def send_user(self, text: str) -> None: ...
    async def terminate(self) -> None: ...
    async def shutdown(self) -> None: ...
```

初始实现为 `JsonLinesAdapter`，放在 `server/core_client.py`。切换到支持 MCP 的 Core 时，新增 `McpCoreAdapter` 和工具注册表的 stdio MCP server 适配层，并转换会话与事件模型；切换到其他 JSON Lines Core 时只修改现有 client 和启动配置。配置决定实例化哪个 Adapter，其他模块只依赖 `CoreAdapter`。

新 Core 若自带文件和 shell 工具，必须通过白名单或禁用开关关闭，避免绕过教学工具。资产接口、工具、数据库、上下文管理、计费和前端留在宿主侧。Pi 与 opencode 的编码倾向需要重新调整教学提示词，这部分属于行为迁移，不改变数据与接口。

## 13. 扩展点

新增课程只需载入符合接口的 Course Pack。新增题型需要同时增加提交结构、判分分支、单元测试和资产校验规则。新增校验器在 `server/tools/verify.py` 注册，并由课程能力声明启用。

新增领域不改变 Core 协议。若某领域的前置关系需要带权图或多种关系类型，只扩展资产接口和前置查询工具，教学循环保持不变。
