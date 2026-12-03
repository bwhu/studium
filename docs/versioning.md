# 版本管理

项目采用语义化版本，版本号形如 `MAJOR.MINOR.PATCH`，标签形如 `v0.2.0`。

## 版本号的唯一来源

Agent 的版本写在 `agent/server/__init__.py` 的 `__version__`，`agent/pyproject.toml` 通过 `[tool.setuptools.dynamic]` 读取这个值，不在两处各写一份。资产工具的版本写在 `course-pack-builder/course_pack/__init__.py`，`pyproject.toml` 用同样方式读取。

两个包共用一条版本线，发布时同时打同一个标签。仓库的根 README、CHANGELOG 与标签三者保持一致。

程序里有三个出口可以读到当前版本：

- `/health` 返回 `version` 字段，前端启动时取它显示在设置面板标题旁。
- `course-pack --version` 在命令行打印资产工具的版本。
- `importlib.metadata.version("studium")` 返回安装后的包版本。

## 三个数字的含义

`MAJOR` 在有学生已经依赖的数据或文件格式被破坏时加一。对本项目来说，这三类变更属于此列：

- 课程包目录格式改动，旧课程包无法被新版本载入，需要手工迁移。
- Core 的 JSON Lines 协议字段不兼容，旧的替代 Core 无法直接使用。
- 数据库表结构发生删除列、修改列类型这类 `SchemaManager` 不自动处理的改动。

`MINOR` 在向后兼容的前提下增加能力时加一，例如新增一门课程、新增教学工具、新增前端面板、新增命令行子命令。

`PATCH` 用于向后兼容的修复，例如判分错误、布局缺陷、文案错误、依赖补丁版本升级。

0.x 阶段允许在任何一次发布中调整课程包格式与协议字段，但必须在 CHANGELOG 的 `Changed` 段写明，并在标签说明里指出需要迁移的对象。

## 发布流程

1. 修改 `agent/server/__init__.py` 与 `course-pack-builder/course_pack/__init__.py` 的 `__version__`，两个值保持相同。
2. 在 `CHANGELOG.md` 顶部新增一段 `## [x.y.z] - YYYY-MM-DD`，把 `Unreleased` 下的条目移到这一段。新增用 `Added`，变更用 `Changed`，修复用 `Fixed`，移除用 `Removed`，安全相关用 `Security`。
3. 运行 `agent` 与 `course-pack-builder` 两套测试，再运行 `python -m server.validate courses/linalg --strict`。
4. 按 `docs/licensing.md` 的发布检查过一遍：`LICENSE` 版权行、`NOTICE` 的范围划分、每个课程包的 `LICENSE` 与 `course.yaml` 的 `license` 字段是否一致。
5. 提交改动，提交信息写清版本范围，例如 `release: 0.2.0`。
6. 打附注标签 `git tag -a v0.2.0 -m "0.2.0"`，推送提交与标签。
7. 在 GitHub 上用标签创建 Release，正文直接取 CHANGELOG 对应段落。

发布之后不再修改已推送的标签。修复问题的做法是升 `PATCH` 再发一次。

## 预发布

需要先让别人试用但还不打算定为正式版本时，用 `0.2.0-rc.1` 这样的预发布版本号，标签写 `v0.2.0-rc.1`。GitHub 上勾选 pre-release，正式发布时把 `__version__` 改成 `0.2.0` 再打正式标签。

## 提交前缀

提交信息使用下面六个前缀之一，便于从历史里读出发版范围：

- `feat:` 新能力，对应 MINOR。
- `fix:` 修复缺陷，对应 PATCH。
- `docs:` 文档改动。
- `refactor:` 不改变行为的结构调整。
- `test:` 测试改动。
- `chore:` 依赖、构建、忽略规则这类杂项。

一次提交只做一件事。课程内容的大批量改写单独成提交，并在信息里写明课程 id 与概念数量。
