# MySQL 数据层与 DAO / Repository 分层设计

## 1. 现状定性

### 1.1 表已经初始化，缺的是变更能力

改造前的 `server/db.py` 在 `Database.__init__` 里执行 `SCHEMA` 常量，语句全部写成 `CREATE TABLE IF NOT EXISTS`。服务每次启动都执行一遍，缺失的表会被补上，已存在的表原样保留。表并非未初始化，第一次启动时就建好了。

真正的缺口有两处：没有结构版本记录，数据库不知道自己对应哪一版定义；`IF NOT EXISTS` 只能补新表，加列、改类型、加索引一律无效。

### 1.2 原 Database 类的职责混杂

原 `Database` 同时管理连接、拼 SQL、编解码 JSON、承载业务语义。任何一处变化都要改同一个文件，测试也只能整类替换。这一层拆成实体、DAO、Repository、门面四段。

## 2. 目标结构

```
server/db/
├── __init__.py          # Database 门面与对外导出
├── config.py            # DbConfig、环境变量覆盖
├── clock.py             # UTC 时间生成与 ISO 序列化
├── pool.py              # 连接池、借出连接、事务边界
├── schema.py            # DDL 生成、实体校验、结构同步
├── entity/
│   ├── base.py          # Column、Index、Entity 基类
│   ├── session.py       # SessionEntity
│   ├── message.py       # MessageEntity
│   ├── mastery.py       # MasteryEntity
│   ├── attempt.py       # AttemptEntity
│   ├── note.py          # StudyNoteEntity
│   ├── notebook.py      # NotebookEntryEntity
│   ├── llm_call.py      # LlmCallEntity
│   └── setting.py       # SettingEntity
├── dao/
│   ├── base.py          # BaseDao 泛型 CRUD
│   ├── session.py ... setting.py
└── repository/
    ├── session.py       # 接口 + MySQL 实现
    ├── transcript.py
    ├── progress.py
    ├── billing.py
    └── settings.py
```

依赖方向单向：`database → repository → dao → pool`。DAO 不导入 Repository，Repository 不导入 `Database`。应用层（`main.py`、`tools/registry.py`、`context.py`、`llm_proxy.py`、`settings.py`）只依赖 `Database`，不出现 SQL 字符串。

## 3. 实体层

### 3.1 实体是表定义的唯一来源

实体类同时承担两个角色：表结构声明与行对象。列配置写在类级 `__columns__` 上，字段注解与列名一一对应。

```python
@dataclass
class SessionEntity(Entity):
    __table__: ClassVar[str] = "sessions"
    __columns__: ClassVar[tuple[Column, ...]] = (
        Column("id", "VARCHAR(64)", primary_key=True),
        Column("course_id", "VARCHAR(64)"),
        Column("title", "VARCHAR(255)", nullable=True),
        Column("active_summary_message_id", "BIGINT", nullable=True),
        Column("started_at", "DATETIME(6)"),
    )
    __indexes__: ClassVar[tuple[Index, ...]] = (
        Index("idx_sessions_course", ("course_id", "started_at")),
    )

    id: str
    course_id: str
    title: str | None
    active_summary_message_id: int | None
    started_at: datetime
```

`Column` 的字段：`name`、`sql_type`、`nullable`、`primary_key`、`auto_increment`、`default`、`index`、`unique`、`references`、`on_delete`、`json_column`。

`Index` 的字段：`name`、`columns`、`unique`。

### 3.2 实体基类的能力

| 方法 | 作用 |
|---|---|
| `column_map()` | 列名到 `Column` 的映射 |
| `primary_key()` | 主键列元组 |
| `auto_increment_column()` | 自增列，没有则返回 `None` |
| `field_names()` | dataclass 字段名 |
| `from_row(row)` | 字典转实体，JSON 列自动反序列化 |
| `to_row()` | 实体转字典，JSON 列自动序列化 |
| `signature()` | 表名与列签名的拼接，用于 checksum |

### 3.3 导入时校验

`validate_all()` 在 `SchemaManager` 构造时执行，检查项固定六条：

1. `__table__` 非空。
2. `__columns__` 非空，列名不重复。
3. 存在主键。
4. dataclass 字段集合与列集合完全相等。
5. 自增列必须是主键。
6. 索引引用的列都存在，外键引用的表都已声明。

任一项失败抛 `SchemaError`，服务启动中止。

## 4. DDL 生成与结构同步

### 4.1 由实体生成 DDL

`create_table_sql(entity)` 按列元数据拼 `CREATE TABLE IF NOT EXISTS`，包含列定义、主键、唯一键、普通索引、外键与 `ON DELETE` 动作，尾部固定 `ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci`。

列定义规则：自增列写 `NOT NULL AUTO_INCREMENT`；可空列写 `NULL`；其余写 `NOT NULL`；`default` 非空时追加 `DEFAULT <字面量>`。

不存在手写的 `.sql` 文件。表结构只有实体这一个来源，改列就是改实体类。

### 4.2 结构版本表

```sql
CREATE TABLE IF NOT EXISTS schema_versions (
  id TINYINT NOT NULL,
  checksum CHAR(64) NOT NULL,
  entity_count INT NOT NULL,
  applied_at DATETIME(6) NOT NULL,
  PRIMARY KEY (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
```

单行表，`id` 固定为 1。`checksum` 是全部实体元数据拼串后的 SHA-256，`entity_count` 是实体数量。

### 4.3 同步流程

`SchemaManager.sync()` 的执行顺序：

1. 确保 `schema_versions` 表存在。
2. 读取当前记录的 checksum。
3. 计算实体元数据的 checksum。
4. 两者相同则返回 `changed=False`，不执行任何 DDL。
5. 不同则查 `information_schema.TABLES`，对缺失的表执行建表语句。
6. 查 `information_schema.COLUMNS`，对每张表追加缺失列。
7. 查 `information_schema.STATISTICS`，补建缺失索引。
8. 查 `information_schema.KEY_COLUMN_USAGE`，补建缺失外键约束。
9. 写入新 checksum 与时间戳。

返回的 `SchemaReport` 包含 `created_tables`、`added_columns`、`added_indexes`、`added_foreign_keys`、`manual` 五项与 `changed` 标记，由 `main.py` 写入启动日志。

### 4.4 自动同步的边界

删列、改列类型、改主键这三类变更不自动执行，因为它们需要处理存量数据。强制执行的场景由人工写 ALTER。

追加列时如果列声明为非空且没有默认值，实际按 `NULL` 追加，并在 `manual` 中记录，避免空表以外的场景直接失败。主键列与自增列无法在线追加，同样记入 `manual`。

补建外键前先清理存量孤儿行：`ON DELETE SET NULL` 的可空列把指向不存在父行的值置空，其余情况删除孤儿行，随后执行 `ALTER TABLE ADD CONSTRAINT`。

DDL 在 MySQL 中隐式提交，同步过程不是全有或全无。失败时已执行的建表语句保留，checksum 不写入，下次启动会重新比对并补齐。

### 4.5 表结构要点

| 表 | 主键 | 说明 |
|---|---|---|
| `sessions` | `id VARCHAR(64)` | 会话，含生效摘要指针 |
| `messages` | `id BIGINT AUTO_INCREMENT` | 消息，`payload JSON` |
| `mastery` | `(course_id, concept_id)` | 概念掌握状态 |
| `attempts` | `id BIGINT AUTO_INCREMENT` | 每次作答 |
| `study_notes` | `id BIGINT AUTO_INCREMENT` | 学习备注，教师写 |
| `notebook_entries` | `id BIGINT AUTO_INCREMENT` | 学生笔记与演算草稿 |
| `llm_calls` | `id BIGINT AUTO_INCREMENT` | 模型调用与计费 |
| `settings` | `` `key` `` | 运行时配置项 |

列类型选择：时间用 `DATETIME(6)`，JSON 用原生 `JSON`，布尔用 `TINYINT(1)`，自增主键用 `BIGINT`。字符串长度：会话与课程 id 64，概念与题号 128，角色 16，模型与工具名 64。`content` 用 `MEDIUMTEXT`。

外键有五条：`messages.session_id → sessions.id` 用 `ON DELETE CASCADE`，删除会话时连带删除消息；`attempts.session_id`、`study_notes.session_id`、`notebook_entries.session_id`、`llm_calls.session_id` 用 `ON DELETE SET NULL`，删除会话后作答、备注、学生笔记与计费记录保留，`session_id` 置空。

索引八条，见 3.1 与各实体定义：`messages(session_id, id)`、`attempts(course_id, problem_id, id)`、`attempts(session_id, course_id, id)`、`study_notes(course_id, id)`、`notebook_entries(course_id, concept_id, updated_at)`、`llm_calls(created_at)`、`llm_calls(session_id, id)`、`sessions(course_id, started_at)`。

## 5. 连接层

### 5.1 驱动与池

驱动用 `pymysql`，纯 Python，Windows 上无需编译。连接池自行实现，容量由 `pool_size` 决定，默认 5。

`ConnectionPool` 的方法：

| 方法 | 行为 |
|---|---|
| `acquire()` | 取连接。优先复用空闲连接，空闲不足且未达上限则新建，已达上限则阻塞等待，超时抛 `DbError` |
| `release(raw)` | 归还连接。池已关闭或空闲队列已满时直接关闭物理连接 |
| `connection()` | `acquire()` 的别名，配合 `with` 使用 |
| `close()` | 标记关闭并排空空闲连接 |

借出前用 `ping(reconnect=False)` 探活，失败就丢弃并重建，避免拿到被 `wait_timeout` 断开的连接。

### 5.2 借出连接的语义

```python
with pool.connection() as conn:
    conn.execute("UPDATE ...", params)
    row = conn.fetch_one("SELECT ...", params)
```

退出时按结果决定提交或回滚，再归还池。规则三条：

- 正常退出：`commit()` 后归还。
- 抛出异常：`rollback()` 后归还，异常继续向上抛。
- 提交失败：`rollback()` 后归还，抛出原异常。

`PooledConnection` 不提供 `close()`，防止调用方关掉池里的连接。方法集合限定为 `execute`、`executemany`、`fetch_all`、`fetch_one`、`fetch_value`、`last_row_id`、`commit`、`rollback`、`release`。占位符统一 `%s`，参数绑定由驱动完成。

### 5.3 会话参数

每条新连接建立时执行：

```sql
SET sql_mode='STRICT_ALL_TABLES,NO_ENGINE_SUBSTITUTION', time_zone='+00:00'
```

严格模式让超长字段、非法日期直接报错。时区固定 UTC，与应用层写入的时间一致。

### 5.4 错误类型

`DbError` 是数据层对外抛出的统一异常，继承 `RuntimeError`。连接失败、池耗尽、池已关闭都包成它，并带上目标端点。SQL 执行错误保留 `pymysql` 原始异常，含错误码与语句。

## 6. DAO 层

### 6.1 BaseDao

`BaseDao[T]` 用实体元数据生成 SQL，子类只声明 `entity`：

```python
class SessionDao(BaseDao[SessionEntity]):
    entity = SessionEntity
```

基类方法：

| 方法 | 说明 |
|---|---|
| `insert(conn, row)` | 按列生成 INSERT，跳过自增列的 `None`，返回自增 id |
| `update(conn, values, conditions)` | 按传入字典生成 SET，条件用等值表达 |
| `delete(conn, conditions)` | 按条件删除，返回影响行数 |
| `find_one(conn, conditions)` | 单条件查询，返回实体或 `None` |
| `find_all(conn, conditions, order_by, limit)` | 列表查询，支持等值与 `IN` |
| `count(conn, conditions)` | 计数 |
| `exists(conn, conditions)` | 存在性判断 |
| `insert_many(conn, rows)` | 逐行插入 |

条件构造集中在 `build_where`：`None` 转 `IS NULL`，列表转 `IN`，空列表转 `1 = 0`，其余转等值比较。列名必须存在于实体，否则抛 `KeyError`。排序字段与方向同样校验，方向只接受 `ASC` 与 `DESC`。

JSON 列由 `_serialize` 处理：值是 `dict` 或 `list` 时 `json.dumps`，已是字符串或 `None` 时原样传入。这样 `update` 可以直接接收字典，不需要调用方手动序列化。

### 6.2 各 DAO 的专用方法

| DAO | 专用方法 |
|---|---|
| `SessionDao` | `list_recent`、`set_active_summary`、`rename`、`delete_by_id` |
| `MessageDao` | `list_after`、`mark_summary`、`update_content` |
| `MasteryDao` | `list_by_course`、`upsert` |
| `AttemptDao` | `list_recent`、`list_by_problems`、`list_by_session`、`list_by_problem`、`distinct_problem_ids` |
| `NoteDao` | `list_recent` |
| `NotebookDao` | `list_recent` |
| `LlmCallDao` | `summary`、`list_by_session` |
| `SettingDao` | `get_many`、`list_all`、`upsert`、`remove` |

`MasteryDao.upsert` 与 `SettingDao.upsert` 的 `ON DUPLICATE KEY UPDATE` 子句由实体主键生成，新增非主键列时不需要改 SQL。

## 7. Repository 层

### 7.1 接口与实现

每个领域一个接口与一个 MySQL 实现，接口用 `Protocol` 声明，实现类以 `MySql` 前缀命名并只依赖 `ConnectionPool` 与 DAO：

```python
class SessionRepository(Protocol):
    def create(self, session_id: str, course_id: str, title: str | None = None) -> SessionEntity: ...
    def get(self, session_id: str) -> SessionEntity | None: ...
    def find_all(self, course_id: str | None = None, limit: int = 100) -> list[SessionEntity]: ...
    def rename(self, session_id: str, title: str) -> None: ...
    def delete(self, session_id: str) -> bool: ...
```

| 接口 | 实现 | 职责 |
|---|---|---|
| `SessionRepository` | `MySqlSessionRepository` | 会话创建、读取、列表、改名、删除 |
| `TranscriptRepository` | `MySqlTranscriptRepository` | 消息追加、更新、历史、摘要激活 |
| `ProgressRepository` | `MySqlProgressRepository` | 掌握状态、作答、备注 |
| `NotebookRepository` | `MySqlNotebookRepository` | 学生笔记的读取、新建、更新、删除 |
| `BillingRepository` | `MySqlBillingRepository` | 调用记录、费用汇总 |
| `SettingsRepository` | `MySqlSettingsRepository` | 配置项读写 |

### 7.2 事务点

跨表事务只有一处：`TranscriptRepository.activate_summary(session_id, message_id)`。它在同一个 `with pool.connection()` 内把 `messages.role` 改为 `summary`，并更新 `sessions.active_summary_message_id`。任一失败整体回滚，不会留下指针指向普通消息的状态。

其余写入都是单表单语句，由连接的提交语义覆盖。

### 7.3 返回值与序列化

Repository 返回实体对象，不返回字典。时间字段保持 `datetime`，由 HTTP 层调用 `iso()` 转成 `2026-11-30T15:46:35.696768Z` 形式。

`iso()` 的实现：去除时区信息，按微秒精度 `isoformat()`，追加 `Z`。全链路只出现 UTC，展示时区交给前端。

### 7.4 费用汇总

`BillingRepository.summary()` 用时间范围比较，不用字符串截取：

```sql
SELECT
  COALESCE(SUM(CASE WHEN `created_at` >= %s THEN `cost` END), 0) AS today,
  COALESCE(SUM(CASE WHEN `created_at` >= %s THEN `cost` END), 0) AS month,
  COALESCE(SUM(`cost`), 0) AS total,
  COUNT(*) AS calls
FROM `llm_calls`
```

两个参数是 UTC 今日零点与本月一日零点，由 `clock.py` 计算，不依赖数据库服务器时钟。

## 8. 门面 Database

```python
class Database:
    def __init__(self, config: DbConfig):
        self.config = config
        self.pool = ConnectionPool(config)
        self.schema = SchemaManager(self.pool)
        self.sessions: SessionRepository = MySqlSessionRepository(self.pool)
        self.transcript: TranscriptRepository = MySqlTranscriptRepository(self.pool)
        self.progress: ProgressRepository = MySqlProgressRepository(self.pool)
        self.billing: BillingRepository = MySqlBillingRepository(self.pool)
        self.settings: SettingsRepository = MySqlSettingsRepository(self.pool)
```

三个方法：`migrate()` 调 `schema.sync()` 返回 `SchemaReport`；`health()` 返回服务器版本、库名与池容量；`close()` 关闭连接池。

## 9. 配置

### 9.1 config.yaml

```yaml
database:
  host: 127.0.0.1
  port: 3306
  user: linalg
  password: ""          # 本地实例密码写在 config.local.yaml，或用 MYSQL_PASSWORD 覆盖
  database: learning_agent
  charset: utf8mb4
  pool_size: 5
  pool_timeout: 5.0
  connect_timeout: 5
```

`config.local.yaml` 与同目录的 `config.yaml` 做深层合并，前者列入 `.gitignore`。原有的 `db_path` 与 `data_dir/backups` 已删除，`data_dir` 保留用于日志。

### 9.2 环境变量覆盖

| 变量 | 覆盖字段 |
|---|---|
| `MYSQL_HOST` | `host` |
| `MYSQL_PORT` | `port` |
| `MYSQL_USER` | `user` |
| `MYSQL_PASSWORD` | `password` |
| `MYSQL_DATABASE` | `database` |
| `MYSQL_POOL_SIZE` | `pool_size` |
| `MYSQL_POOL_TIMEOUT` | `pool_timeout` |

环境变量非空时覆盖配置文件。生产部署只需在进程环境提供密码。

### 9.3 两类密钥的分工

模型 API 密钥存 `settings` 表，前端可改，属于运行时业务配置。MySQL 密码是进程启动依赖，存配置文件或环境变量，因为连不上数据库就读不到它。

### 9.4 建库脚本

`agent/scripts/init_mysql.sql`：

```sql
CREATE DATABASE IF NOT EXISTS learning_agent
  DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

CREATE USER IF NOT EXISTS 'linalg'@'localhost' IDENTIFIED BY 'linalg_dev_2026';
CREATE USER IF NOT EXISTS 'linalg'@'127.0.0.1' IDENTIFIED BY 'linalg_dev_2026';

GRANT SELECT, INSERT, UPDATE, DELETE, CREATE, ALTER, INDEX, REFERENCES
  ON learning_agent.* TO 'linalg'@'localhost';
GRANT SELECT, INSERT, UPDATE, DELETE, CREATE, ALTER, INDEX, REFERENCES
  ON learning_agent.* TO 'linalg'@'127.0.0.1';

FLUSH PRIVILEGES;
```

授权包含 DDL 权限，因为结构同步需要在启动时建表加列。不授予 `DROP`。

### 9.5 实例部署

仓库不带数据库引擎，连接参数在 `agent/config.yaml` 的 `database` 段，默认指向 `127.0.0.1:3306`。任何 MySQL 8.4 实例都能用，建库与账号交给 `agent/scripts/init_mysql.sql`：

```bash
mysql -u root -p < agent/scripts/init_mysql.sql
```

Windows 上免安装的官方 zip 包是一种省事的做法，把程序与数据目录放在仓库之外或放在已被忽略的目录里：

```powershell
.\mysqld.exe --initialize-insecure --basedir=<解压目录> --datadir=<数据目录>
.\mysqld.exe --console --basedir=<解压目录> --datadir=<数据目录> --port=3306 --bind-address=127.0.0.1 --mysqlx=0
.\mysql.exe -u root --skip-password -h 127.0.0.1 -P 3306 < agent\scripts\init_mysql.sql
```

`--initialize-insecure` 生成空密码的 root，仅用于本机开发。实例以控制台进程运行，关闭窗口即停止，数据保留。数据目录里存着会话记录与模型密钥，不要放进版本库。

## 10. 调用点

| 文件 | 调用 |
|---|---|
| `main.py` | `Database(config.database)`、`db.migrate()`、`db.sessions.*`、`db.transcript.*`、`db.progress.mastery_map`、`db.billing.summary`、`db.health()` |
| `context.py` | `db.sessions.get`、`db.transcript.history`、`db.transcript.get`、`db.transcript.append`、`db.transcript.activate_summary` |
| `llm_proxy.py` | `db.billing.record_call` |
| `settings.py` | `db.settings.load`、`db.settings.put`、`db.settings.remove` |
| `tools/registry.py` | `db.progress.*` 全部进度与作答方法 |
| `config.py` | `from_mapping(raw["database"])` |

`server/db.py` 已删除。`AppConfig` 的 `db_path` 换成 `database: DbConfig`。

## 11. 测试

测试连真实 MySQL，不使用替身。连接参数从 `TEST_MYSQL_*` 环境变量读取，默认 `127.0.0.1:3306` 的 root 空密码。

隔离方式：session 级 fixture 建临时库 `studium_test_<8位随机>`，函数级 fixture 遍历实体倒序 `TRUNCATE`（先关外键检查），测试会话结束后 `DROP DATABASE`。

覆盖项 24 条，分四个文件：

- `test_database.py`：迁移幂等、结构版本记录、会话读写与删除、消息追加与摘要激活、级联删除、掌握 upsert、作答与已见题号、费用区间、设置读写、备注、笔记读写与删除会话后保留、外键补建、池关闭后拒绝借出、实体字段校验。
- `test_agent.py`：种子课程载入、五种判分、工具箱作答与出题、API 生命周期与大纲、笔记接口往返、Core 循环工具回合。
- `test_settings.py`：密钥掩码、写入与解析、优先级与清除、输入校验、代理未配置、设置接口往返。
- `test_e2e.py`：假模型服务 + 真实 MySQL，走完整浏览器请求、宿主、独立 Core、工具执行、流式返回与消息落库。

实测结果 `24 passed`。

## 12. 运维变化

备份由 MySQL 承担，应用不再复制数据文件，`data/backups` 目录取消。

```powershell
.\mysqldump.exe -u root --single-transaction --databases learning_agent > backup-YYYYMMDD.sql
```

生产环境交给数据库或云服务的自动备份。`/health` 返回数据库连通状态：

```json
{"ok": true, "database": {"ok": true, "server_version": "8.4.3", "database": "learning_agent", "pool_size": 5}}
```

启动日志记录端点与本轮结构同步摘要，格式为 `database ready: 127.0.0.1:3306/learning_agent checksum=60c63c7d2f44 tables=...`。

## 13. 边界与已知限制

- 严格模式下 `VARCHAR` 超长直接报错。概念 id 上限 128，现有资产最长约 40 字符，留有余量。
- JSON 列不接受空字符串。DAO 在写入前把空字典转成合法 JSON，`None` 写成 `NULL`。
- 结构同步不处理删列、改类型、改主键，这三类需要人工 ALTER。外键与索引由同步流程自动补齐。
- 连接池按进程内共享。多进程部署时总连接数为进程数乘以 `pool_size`，需要按这个乘积控制 MySQL 的 `max_connections`。
- 临时库需要 CREATE 与 DROP 权限。CI 环境的账号没有建库权限时，改用固定测试库并保留 `TRUNCATE` 清表逻辑。
