<img src="agent/web/icon.svg" width="56" height="56" alt="Studium 图标">

# Studium

Studium 是一个跑在本机的课程学习台。它把一门课程拆成概念图与题库，由一位教学 Agent 带你逐个概念推进：讲定义、讲直觉、给算例、给反例、出题、判分，并把掌握程度写进本地数据库。

课程包、教学 Agent、浏览器界面三部分都在你自己的机器上运行，模型调用走你配置的接口。

名称取自拉丁语 studium，意为钻研、研读，中文学界旧译「研读」。

**其他语言**：[English](README.md)

## 设计取向

通用聊天机器人能把一个定义讲清楚，但它讲过的话和课程材料对不上，也无法判断你是否真的会做。Studium 把这两件事交给宿主程序：

- 教学 Agent 只能通过工具读取课程正文与原始资料，回答里的来源指回具体讲次与页码。
- 客观题由 SymPy 做符号等价比较，判分结果不依赖模型的主观判断。
- 概念掌握状态分五档，每次升级都要宿主按作答记录核验，Agent 只能提交申请。

## 主要功能

- 概念图导航：课程按模块与概念组织，前置关系显式声明，前置未达标时教师会要求先补最关键的一个。
- 五段式讲解：定义、直觉、算例、反例、常见误解，正文用 LaTeX 书写，前端用本地 KaTeX 渲染。
- 出题与判分：计算题、判断题、证明题各有判分路径，证明题按评分要点逐条核对覆盖情况。
- 掌握状态追踪：untouched、heard、solve、prove、transfer 五档，升级条件可量化复现。
- 来源定位：每个概念登记讲义、习题、解答、字幕与视频 id，可以回到 MIT OCW 的原始讲次。
- 会话与费用：历史会话可以回看，每次模型调用记录 token、单价、费用与延迟。
- 护眼配色与设置：七套低饱和皮肤，每套带深浅两端，外观可跟随系统。第一套是纯黑白灰的默认皮肤，第二套纸白是主打配色，首次打开与恢复默认都落在它上面，并叠一层纸纹；配色对比度由测试自动校验。设置面板分通用、模型、关于三页，通用页还带正文字号、工具调用记录、发送键与动效四项，只存在浏览器里。
- 可替换 Core：Agent Core 是独立进程，通过 JSON Lines 协议与宿主通信，换实现不影响资产、工具、存储与前端。

## 架构

```mermaid
flowchart LR
  W["浏览器 web/"] <-->|"HTTP / SSE"| S["FastAPI 宿主 server/"]
  S <-->|"JSON Lines, stdio"| C["Agent Core core/"]
  S -->|"OpenAI 兼容"| P["模型代理"]
  P --> M["DeepSeek 或兼容接口"]
  S <--> DB[("MySQL 8.4")]
```

宿主进程负责课程资产、教学工具、会话存储、模型代理与前端静态文件。Agent Core 只负责模型调用与工具循环，它不读课程文件、不连数据库、不直接访问模型供应商。

## 目录结构

```text
studium/
├── agent/                 # 学习 Agent：宿主、Core、前端、课程包
│   ├── core/              # 可替换的 Agent Core
│   ├── server/            # FastAPI 宿主、工具、数据层、模型代理
│   ├── web/               # 单页前端与本地 KaTeX
│   ├── courses/linalg/    # 线性代数课程包
│   └── tests/             # 单元测试与端到端流式测试
├── course-pack-builder/   # 课程资产制作与校验，附带可复用 Skill
├── docs/                  # 实现、数据层、课程包、外观、设置、许可六份设计文档
├── LICENSE                # MIT，仅覆盖源代码
└── NOTICE                 # 第三方组件与课程内容的许可
```

## 快速开始

环境要求：Python 3.11 或更高版本，另有一台可连接的 MySQL 8.4。仓库不带数据库引擎，`agent/config.yaml` 默认连 `127.0.0.1:3306`，把这一段改成自己的实例即可。

建立虚拟环境并安装两个包：

```bash
python -m venv .venv
source .venv/bin/activate          # Windows 用 .venv\Scripts\Activate.ps1
python -m pip install -e course-pack-builder
python -m pip install -e agent
```

建库。脚本会创建 `learning_agent` 库、开发账号 `linalg` 与相关授权。脚本里的密码是开发用的默认值，公开部署前请改掉：

```bash
mysql -u root -p < agent/scripts/init_mysql.sql
```

把数据库密码写进 `agent/config.local.yaml`，该文件已被忽略：

```yaml
database:
  password: your-password
```

启动服务：

```bash
cd agent
python -m uvicorn server.main:app --host 127.0.0.1 --port 8000
```

浏览器打开 `http://127.0.0.1:8000`。首次使用点右上角「设置」填写模型密钥。密钥保存在你自己数据库的 `settings` 表，既不写入配置文件，也不进版本库。

## 怎么用

1. 在左栏展开课程树，点一个概念，右栏显示正文与来源。
2. 在中间输入框说「开始」，教师按五段式讲这个概念。
3. 说「出题」，教师一次只发一道题，由易到难。
4. 把答案写进输入框。计算题写 SymPy 表达式，例如 `3/2`、`sqrt(10)`、`[[1,2],[2,4]]`；判断题写「对」或「错」；证明题写完整推理。
5. 教师判分并指出第一处错误。同一概念下连续三道客观题的最近一次作答都正确，概念升到 solve；通过一道证明题升到 prove；通过一道迁移题升到 transfer。

输入框按 Enter 发送，Shift+Enter 或 Ctrl+Enter 换行，输入法组字时按 Enter 只确认候选词。

## 课程包

一门课程是一个目录，Agent 通过 `course.yaml`、`curriculum.yaml`、`concepts/`、`problems/`、`sources.yaml` 五个入口载入内容，不读目录之外的任何文件。

```text
courses/linalg/
├── course.yaml        # 标题、状态、正文分段、题型、题量下限、许可证
├── curriculum.yaml    # 模块与概念的排列顺序
├── concepts/*.md      # 概念正文，frontmatter 声明前置、来源、难度与审核状态
├── problems/*.yaml    # 题干、答案表达式、评分要点、是否迁移题
├── sources.yaml       # 讲次与讲义、习题、解答、字幕、视频的对应
├── glossary.yaml      # 术语表
└── review.yaml        # 审核记录
```

线性代数课程包来自 MIT 18.06SC，包含三个模块、32 个概念、192 道题，其中计算题 101 道、判断题 59 道、证明题 32 道，状态为 `ready`，许可证为 CC BY-NC-SA 4.0。

资产制作由 `course-pack-builder` 完成，命令依次为 `intake`（下载并校验整包）、`index`（建讲次索引）、`extract`（抽文本）、`scaffold --plan`（按结构生成骨架）、`review --approve`（写审核记录）、`publish`（发布为 ready）。完整流程见 `docs/course-pack-skill.md`。

发布校验：

```bash
cd agent
python -m server.validate courses/linalg --strict
```

`--strict` 检查题量下限、客观题数量、证明题与迁移题覆盖、计算题判分自洽、审核记录与来源完整性。

## 教学工具

教师能调用的工具共 14 个，全部由宿主执行，读写范围限定在课程目录与数据库之内。

| 工具 | 作用 |
|---|---|
| `course_list` | 列出可用课程 |
| `course_outline` | 返回模块、概念与掌握状态 |
| `concept_get` | 读取概念五段正文 |
| `concept_prereq_chain` | 展开前置概念闭包 |
| `concept_search` | 按关键词检索概念 |
| `source_locate` | 定位概念的讲次、页码与四类文件 |
| `problem_pick` | 按概念、题型、难度取题 |
| `problem_grade` | 判分并写入作答记录 |
| `verify_compute` | 用 SymPy 验算表达式 |
| `progress_get` | 读取全部概念的掌握状态 |
| `progress_update` | 申请修改掌握状态，由宿主核验 |
| `session_note` | 记录本次学习的笔记 |
| `study_notes_get` | 读取历史笔记 |
| `attempts_recent` | 读取最近作答记录 |

## 数据层

MySQL 8.4，库名 `learning_agent`，七张业务表：`sessions`、`messages`、`mastery`、`attempts`、`study_notes`、`llm_calls`、`settings`，另有结构版本表 `schema_versions`。

表结构由实体元数据生成，启动时 `SchemaManager.sync()` 比较实体 checksum 与版本记录，补建缺失的表、列与索引。删除列、修改列类型、新增外键不自动执行。完整设计见 `docs/mysql-data-layer.md`。

## 测试

```bash
cd course-pack-builder
python -m pytest -q

cd ../agent
python -m pytest -q
```

Agent 侧 44 项，资产工具 7 项。Agent 测试连接真实 MySQL，每个测试会话建立临时库 `studium_test_<随机>` 并在结束后删除；端到端流式测试使用本地假模型服务，覆盖 Core 工具调用与结果回灌。配色五项与偏好五项要有 `node` 在 `PATH` 上。

## 替换 Core

宿主依赖 `server/core_client.py` 中的 `CoreAdapter` 接口，现有实现为 `JsonLinesAdapter`。替换时新增一个适配器，并把 `config.yaml` 的 `core.command` 指向新进程，资产、工具、数据库、上下文与前端保持不变。

新 Core 如果自带文件或 shell 工具，需要关闭这些工具，避免绕过教学工具直接修改课程资产。

## 版本

项目采用语义化版本。Agent 的版本写在 `agent/server/__init__.py`，`pyproject.toml` 从该文件读取，安装后的包、运行中的进程与 `/health` 返回同一个数字。设置面板标题会显示当前版本，`course-pack --version` 打印资产工具的版本。

每次改动都记入 [CHANGELOG.md](CHANGELOG.md)。标签格式、预发布规则与发布清单见 [docs/versioning.md](docs/versioning.md)。当前版本为 0.1.0。

## 许可与来源

代码按 MIT 发布，版权归 bwhu，全文见 [LICENSE](LICENSE)。

课程内容单独许可。`agent/courses/linalg/` 从 MIT OpenCourseWare 18.06SC 改编而来，按 CC BY-NC-SA 4.0 分发：不得用于商业目的，衍生作品须沿用同一许可。许可声明与署名随课程包一同分发，见 `agent/courses/linalg/LICENSE` 与 `agent/courses/linalg/ATTRIBUTION.md`。

两个许可无法合并。MIT 允许商业使用与任意再许可，NonCommercial 禁止商业使用，ShareAlike 要求衍生作品沿用同一许可。对整个仓库声明 MIT，等于对改编后的课程正文额外授予了 MIT OCW 从未给出的权利。

前端两个库各自保留许可。KaTeX 0.16.11 与 markdown-it 14.1.0 均为 MIT，原文放在文件所在目录。第三方组件清单见 [NOTICE](NOTICE)，划分依据与发布前检查项见 [docs/licensing.md](docs/licensing.md)。

MIT、Massachusetts Institute of Technology 及校徽是麻省理工学院的商标。本仓库使用该名称仅为标注课程来源，不表示 MIT 的赞助或认可。

原始整包、讲次索引与抽取文本保存在 `agent/_sources/`，不进版本库。

设计文档：[实现方案](docs/implementation.md) · [数据层](docs/mysql-data-layer.md) · [课程包工具](docs/course-pack-skill.md) · [外观配色](docs/appearance.md) · [设置面板](docs/settings.md) · [许可说明](docs/licensing.md)
