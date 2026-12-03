# 许可与第三方资产

本仓库的代码按 MIT 发布，课程内容按 CC BY-NC-SA 4.0 发布。两个许可覆盖不同范围，不能合并成一个。本文件记录这套划分的依据、文件布局，以及新增内容时的处理方式。

## 代码用 MIT，内容不能跟着用 MIT

MIT 允许任何人把代码用于商业目的，允许闭源再分发，不要求衍生作品沿用同一许可。CC BY-NC-SA 4.0 的两条限制与它直接冲突：

- **NonCommercial**：不得将材料用于商业目的。MIT 授予的商业使用权在这里被禁止。
- **ShareAlike**：改编作品必须以相同许可分发。MIT 允许下游改用任何许可，包括专有许可。

两个许可无法同时对同一份作品生效。把 18.06SC 改编出的课程包放进一个整体声明 MIT 的仓库，等于对这部分内容额外授予了商业使用权，超出 MIT OCW 的授权范围；同时也让下游可以绕过 ShareAlike。因此课程包必须单独持有 CC BY-NC-SA 4.0，仓库的 MIT 声明必须明确排除它。

代码与内容切开之后，MIT 这一半是干净的。`agent/`（除 `courses/`）、`course-pack-builder/`、`docs/` 全部是原创代码与文档，按 MIT 发布不涉及第三方权利。

## 范围划分

| 路径 | 内容 | 许可 | 声明位置 |
| --- | --- | --- | --- |
| `agent/server/`、`agent/core/`、`agent/web/`（除 `katex/`、`vendor/`） | 宿主、Core 子进程、前端页面 | MIT | `LICENSE` |
| `course-pack-builder/` | 课程资产工具与 Skill | MIT | `LICENSE` |
| `docs/`、两份 README、`CHANGELOG.md` | 文档 | MIT | `LICENSE` |
| `agent/courses/linalg/` | 32 个概念、192 道题、来源登记 | CC BY-NC-SA 4.0 | `agent/courses/linalg/LICENSE`、`ATTRIBUTION.md` |
| `agent/web/katex/` | KaTeX 0.16.11 与字体 | MIT，Khan Academy | `agent/web/katex/LICENSE.txt` |
| `agent/web/vendor/` | markdown-it 14.1.0 | MIT，Puzrin 与 Kocharin | `agent/web/vendor/LICENSE-markdown-it.txt` |
| `agent/_sources/` | OCW 整站快照与抽取文本 | CC BY-NC-SA 4.0 | 不进版本库 |
| `.mysql/`、`agent/data/` | 本机数据库与运行时会话 | 不随仓库发布 | 不进版本库 |

`_sources/` 里是 160MB 的整站 zip 与 9.8MB 抽取文本，两份都是 OCW 原始材料的副本，许可与课程包相同。它们不提交，`manifest.json` 记录每个文件的 SHA-256 与下载地址，需要时按哈希重建。

## 文件各自的作用

`LICENSE` 是标准 MIT 全文，放在仓库根目录，版权行写作 `Copyright (c) 2026 bwhu`。这一行可以换成个人姓名或组织名，其余文字不需要改动。GitHub 的许可识别读取这个文件，保持标准全文能让仓库页面显示 MIT；因此范围说明没有写进 `LICENSE`，写进了 `NOTICE`。往 MIT 全文后面追加条款会让识别结果落到 Other，反而丢失可见的许可标识。

`NOTICE` 分四节说明各部分的许可与出处，并单独声明 MIT 名称的商标限制。MIT、Massachusetts Institute of Technology 与校徽属于麻省理工学院的商标，除 CC 许可要求的署名外不得用于推广，也不得暗示 MIT 与本项目存在关联。仓库描述、README 标语、Release 说明里都不要写「MIT 官方课程」这类表述。

`agent/courses/linalg/LICENSE` 是随课程包走的许可声明，按 CC 推荐的 TASL 格式给出标题、作者、来源、许可四项，再列出三项义务。CC 官方不建议复制 legalcode 全文，声明里给出官方法律文本链接即可。

`agent/courses/linalg/ATTRIBUTION.md` 记录覆盖讲次、改动内容与追溯方式。CC BY 要求标明是否修改，这份文件承担该义务，同时让下游能核对每个概念的来源讲次。

`agent/web/katex/LICENSE.txt` 与 `agent/web/vendor/LICENSE-markdown-it.txt` 是两个前端库的许可原文。MIT 要求在所有副本中保留版权声明与许可声明，vendored 的压缩文件不能只在 `NOTICE` 里提一句，原文必须随目录存在。

## 对项目的实际约束

部署了 `linalg` 课程包的实例不能商业化。MIT OCW 对「非商业」的解释是看用途而非使用者身份：企业内部培训可以使用，向学员收费、把课程包作为付费产品的一部分、用课程内容引流到收费服务，都不在许可范围内。

课程内容进入模型上下文同样受这条约束。OCW 的服务条款有专门一段讲 AI 训练：允许用 OCW 内容训练与改进模型，条件是保留署名、模型仅用于非商业目的、衍生模型以 CC BY-NC-SA 4.0 或兼容许可分发。Studium 把概念正文与题目送进模型生成讲解，属于使用 OCW 内容，因此这条限制覆盖整个运行链路，不只覆盖文件分发。

要做一个可以商业化的版本，路径是替换课程包：用自有版权的课程包放到 `agent/courses/` 下，`course.yaml` 的 `license` 字段改成对应许可，代码部分不用动。工具层与课程内容是解耦的，`course-pack` 的命令不假设 `linalg` 存在。

## 新增课程包时的处理

每个课程包在自己的目录里带三样东西：

1. `course.yaml` 的 `license` 字段写 SPDX 标识符，例如 `CC-BY-NC-SA-4.0`。
2. 目录内放 `LICENSE`，写清适用范围与许可链接。
3. 改编自他人材料时放 `ATTRIBUTION.md`，写明原作者、来源、许可、改动内容；原创课程包则写明「原创，无第三方来源」。

同时在根 `NOTICE` 的第 2 节追加一行，指向新课程包。第三方来源不止一处时，按来源分小节列出，不要合并成一句。

## 发布检查

发布前逐项确认：

1. `LICENSE` 是未经改动的 MIT 全文，版权行已填。
2. `NOTICE` 的第一节与仓库实际目录一致，没有把 `courses/` 算进 MIT 范围。
3. 每个课程包目录有 `LICENSE`，`course.yaml` 的 `license` 字段与之一致。
4. 改编课程包有 `ATTRIBUTION.md`，署名块四项齐全，包含「已做修改」的说明。
5. vendored 目录各有一份许可原文。
6. `git status` 里没有 `.mysql/`、`agent/data/`、`agent/_sources/`，也没有 `config.local.yaml`。
7. 数据库里没有真实模型密钥。`agent/data/` 已被忽略，但首次提交前用 `git diff --cached --name-only` 再核一遍。
8. README 首屏的许可段落同时写明代码与课程内容两个许可。GitHub 只会显示 MIT 徽标，读者看徽标不会知道课程内容另有约束。
