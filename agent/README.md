# Studium 学习 Agent

面向个人自学的课程教学 Agent。课程以 Course Pack 目录接入，可以是线性代数、高等数学或其他任何被切成概念图的学科。宿主负责课程资产、工具、存储与前端，Agent Core 是独立进程，通过 JSON Lines 协议通信，可以整体替换。

## 目录

```text
agent/
├── core/           # 可替换的 Agent Core
├── server/         # FastAPI 宿主、工具、存储、模型代理
│   └── db/         # MySQL 数据层：实体、DAO、Repository
├── web/            # 单页前端与本地 KaTeX
├── courses/linalg/ # 线性代数课程包：32 概念、206 题，已发布为 ready
├── _sources/       # OCW 原始整包、讲次索引与抽取文本，不进版本库
├── scripts/        # 建库脚本
├── tests/          # 单元测试与端到端流式测试
├── config.yaml
├── config.local.yaml   # 本机 MySQL 密码，已列入 .gitignore
└── pyproject.toml
```

## 安装

在仓库根目录安装：

```powershell
python -m pip install -e agent
```

设置模型密钥：启动后点右上角「设置」填写，保存在 MySQL `settings` 表。也可以用环境变量提供，优先级低于数据库：

```powershell
$env:DEEPSEEK_API_KEY="sk-..."
```

密钥不写入 `config.yaml`，MySQL 密码写入 `config.local.yaml`，该文件已列入 `.gitignore`。

## 数据库准备

存储使用 MySQL 8.4。先在你自己的实例上执行建库脚本，脚本创建 `learning_agent` 库、开发账号 `linalg` 与本机授权：

```powershell
mysql -u root -p < agent/scripts/init_mysql.sql
```

脚本里的 `linalg_dev_2026` 是开发默认密码，公开部署前替换掉。

连接参数在 `config.yaml` 的 `database` 段，七项均可由 `MYSQL_HOST`、`MYSQL_PORT`、`MYSQL_USER`、`MYSQL_PASSWORD`、`MYSQL_DATABASE`、`MYSQL_POOL_SIZE`、`MYSQL_POOL_TIMEOUT` 覆盖。

## 启动

```powershell
cd agent
python -m uvicorn server.main:app --host 127.0.0.1 --port 8000
```

浏览器打开 `http://127.0.0.1:8000`。

`config.yaml` 中的 `proxy.port` 必须与 uvicorn 监听端口一致，Agent Core 通过这个端口访问本机模型代理。

## 主要接口

| 方法 | 路径 | 作用 |
|---|---|---|
| GET | `/api/courses` | 课程列表 |
| GET | `/api/courses/{id}/outline` | 模块、概念与掌握状态 |
| GET | `/api/courses/{id}/concepts/{cid}` | 概念正文与来源 |
| POST | `/api/courses/{id}/concepts/{cid}/mastery/reset` | 学生主动回退掌握状态，只能回退到更低的状态，回退前的作答不再作为升级证据 |
| POST | `/api/sessions` | 新建会话 |
| PATCH | `/api/sessions/{id}` | 修改会话标题，去首尾空白、最长 80 字 |
| GET | `/api/sessions` | 历史会话 |
| GET | `/api/sessions/{id}/messages` | 会话消息 |
| DELETE | `/api/sessions/{id}` | 删除会话，消息连带删除，作答、备注与计费记录保留 |
| POST | `/api/chat/stream` | 流式对话 |
| POST | `/api/sessions/{id}/stop` | 停止当前回合 |
| GET | `/api/costs` | 今日、本月、累计费用，以及调用次数、输入与输出 token |
| GET | `/api/notebook` | 学生笔记列表，可按概念筛选，只返回摘要 |
| GET | `/api/notebook/{id}` | 单条笔记，含正文 |
| POST | `/api/notebook` | 新建笔记，可绑定概念与会话 |
| PATCH | `/api/notebook/{id}` | 更新标题或正文 |
| DELETE | `/api/notebook/{id}` | 删除笔记 |
| GET | `/api/settings` | 模型设置（密钥掩码） |
| PUT | `/api/settings` | 更新密钥、模型、接口地址、单价 |
| GET | `/health` | 服务状态、版本与密钥来源 |
| POST | `/v1/chat/completions` | OpenAI 兼容模型代理 |

## 模型代理与计费

Core 使用官方 `openai` SDK，把 `base_url` 指向宿主的 `/v1` 端点。宿主按设置里的接口地址与模型转发给上游服务商，记录 token、单价、费用、延迟和用途。

代理每次请求前从 `settings` 表解析模型参数，改完设置不需要重启。任何提供 OpenAI 兼容 `chat/completions` 的服务商都能用，前端设置页内置 DeepSeek、OpenAI、Kimi、智谱、通义千问、硅基流动、OpenRouter、Gemini、Anthropic、xAI、Groq、Ollama 与自定义中转的预设。单价按每百万 token 计，默认值在 `config.yaml` 的 `llm.price`，前端暂不展示金额。响应没有 usage 时，代理按字符数估算输入与输出，两项分开计算，并在 `llm_calls.estimated` 标记为 1。

## 数据层

MySQL 8.4，库名 `learning_agent`，七张表：`sessions`、`messages`、`mastery`、`attempts`、`study_notes`、`llm_calls`、`settings`，另有结构版本表 `schema_versions`。

数据层分四段：

- `server/db/entity/` 声明表结构，每表一个类，列配置写在 `__columns__` 上，建表语句由实体元数据生成。
- `server/db/dao/` 做单表 CRUD，`BaseDao` 用实体元数据拼 SQL，列名经过白名单校验。
- `server/db/repository/` 承担业务语义与事务，返回实体对象，接口用 `Protocol` 声明。
- `server/db/__init__.py` 的 `Database` 是门面，组合连接池、结构同步与五个 Repository。

启动时 `SchemaManager.sync()` 比较实体 checksum 与 `schema_versions` 记录，不一致就补建缺失表、追加缺失列、补建索引。删除列、修改列类型、新增外键不自动执行。

完整设计见 `docs/mysql-data-layer.md`。

## 课程资产

`courses/linalg` 是完整的线性代数课程包，来源 MIT 18.06SC，许可证 CC-BY-NC-SA-4.0，状态为 `ready`。许可声明与署名在课程包目录的 `LICENSE` 与 `ATTRIBUTION.md`；仓库根的 `LICENSE` 是 MIT，只覆盖源代码，不覆盖这个目录。

规模：三个模块、32 个概念、206 道题。题型分布为计算题 112 道、判断题 62 道、证明题 32 道；每个概念至少 6 道，其中至少 1 道证明或开放题、至少 1 道标注迁移的跨概念题。35 个讲次的讲义、习题、解答、字幕、字幕 PDF 与视频 id 全部在 `sources.yaml` 里登记了文件路径，讲次在宿主内以 `(resource, n)` 为键索引。

原始资料在 `_sources/linalg/`：

- `ocw1806/source.zip` 是 OCW 官方整包，48,252,886 字节，SHA-256 记录在 `manifest.json` 里，解包后 2542 个文件、265 份 PDF、157 份字幕。
- `index.json` 是讲次索引，把 35 个讲次与各自的讲义、习题、解答、字幕、视频一一对应。
- `extracted/` 是抽取出的纯文本，422 份、7,988,447 个字符，PDF 保留 `## page N` 页码标记。

资产制作由 `course-pack-builder` 完成，命令依次是 `intake`（下载并校验归档）、`index`（建讲次索引）、`extract`（抽文本）、`scaffold --plan`（按课程结构生成骨架）、`review --approve`（写审核记录）、`publish`（发布为 ready）。

同一套工具按 `course_id` 参数化，再写一份 `plans/<other-id>.yaml` 与一个新的 `courses/<other-id>/` 目录即可并行开第二门课，`config.yaml` 与代码都不需要改。

发布校验：

```powershell
cd agent
python -m server.validate courses/linalg --strict
```

`--strict` 检查题量下限、客观题数量、证明题与迁移题覆盖、计算题判分自洽、审核记录与来源完整性。

## 测试

```powershell
cd agent
python -m pytest -q
```

测试连真实 MySQL，每个测试会话建临时库 `studium_test_<随机>` 并在结束后删除。连接参数从 `TEST_MYSQL_HOST`、`TEST_MYSQL_PORT`、`TEST_MYSQL_USER`、`TEST_MYSQL_PASSWORD` 读取，默认 `127.0.0.1:3306` 的 root 空密码。

覆盖课程载入、标量/向量/矩阵判分、AST 安全限制、工具作答记录、API 生命周期、Core 工具回合、数据层迁移与各 Repository，以及一条端到端流式对话。

## 替换 Core

宿主依赖 `server/core_client.py` 中的 `CoreAdapter` 接口。现有实现为 `JsonLinesAdapter`。替换时新增适配器，并把 `config.yaml` 的 `core.command` 指向新进程。资产、工具、数据库、上下文和前端保持不变。

新 Core 若自带文件或 shell 工具，需要关闭这些工具，避免绕过教学工具直接修改课程资产。
