---
name: course-pack-builder
description: 将开放课程、教材、讲义与习题制作成课程学习 Agent 可载入的 Course Pack，适用于线性代数及后续高数、概率、编程等课程。
---

# Course Pack Builder

## 使用条件

用户要求新增课程、替换教材、补充题库、修复课程资产校验错误，或者要求把某门开放课程加工成可教学资产时使用本 Skill。

## 必须遵守

- 只下载开放许可或明确允许本地使用的资料；许可不明时只登记链接，不复制正文。
- 概念正文、题目与评分要点可以由模型起草，但必须逐条进入 `review.yaml`。人工确认后用 `course-pack review --approve --by <审核人>` 写入批准记录；模型自检只能在 `--by` 写 `model-self-check`，不得把模型自检记成人工审核。
- 来源、页码、讲次或时间戳必须能回到原始资料。没有来源的新编内容必须写 `review_note` 说明依据。
- 计算题的标准答案与验算式必须分别给出，并经过 `course-pack validate --strict` 的自洽检查。
- 不把 `TODO`、占位符或未经审核的模型内容发布成 `ready`。

## 操作顺序

1. 确认课程 id、标题、语言、许可和主要来源。
2. 运行 `course-pack intake` 下载开放资料。URL 指向压缩包时，工具会解包到 `unpacked/` 并逐个文件登记哈希，`manifest.json` 里同时保留包级哈希与文件清单。
3. 运行 `course-pack index` 解析讲次页面与讲义文件名，生成 `index.json`，并可一次性写出 `sources.yaml` 的 `lectures` 段。
4. 运行 `course-pack extract` 抽取 PDF 与字幕文本，PDF 保留页码标记，字幕保留时间轴。
5. 写一份 `plans/<course-id>.yaml` 描述模块、概念、前置关系与讲次归属，运行 `course-pack scaffold --plan` 生成目录骨架；已有文件用 `--keep-existing` 保护。
6. 按 `references/schema.md` 填写概念正文与五类题目。
7. 运行 `course-pack validate <path>`，修完所有 V01–V10。
8. 运行 `course-pack review <path>` 生成审核清单，逐条确认后运行 `course-pack review --approve` 写入批准记录。
9. 运行 `course-pack validate <path> --strict`，修完 P01–P05。
10. 运行 `course-pack publish <path>`，把课程状态改为 `ready`。

## 命令

命令在仓库根的 `course-pack-builder` 目录里，开发环境是仓库根的 `.venv`。`course-pack` 不在 PATH 时，把命令入口换成：

```powershell
python -m course_pack
```

等价命令：

```bash
course-pack intake --course-id linalg --out _sources \
  --source ocw1806=https://ocw.mit.edu/courses/18-06sc-linear-algebra-fall-2011/18.06sc-fall-2011.zip \
  --license ocw1806=CC-BY-NC-SA-4.0
course-pack index _sources/linalg/manifest.json
course-pack extract _sources/linalg/manifest.json --suffix .pdf --suffix .srt
course-pack scaffold --plan plans/linalg.yaml --out courses/linalg \
  --sources-from _sources/linalg/index.json --course-id linalg --keep-existing
course-pack validate courses/linalg
course-pack review courses/linalg
course-pack review courses/linalg --approve --by <审核人> --note <依据>
course-pack validate courses/linalg --strict
course-pack report courses/linalg
course-pack publish courses/linalg
```

整包归档比逐页抓取更可复现：一次哈希覆盖全部文件，`index.json` 再把讲次与文件对齐，后续任何一次重建都能验证拿到的是同一份快照。

## 参考文件

- `references/schema.md`：Course Pack 字段、题型、来源与校验规则。
- `references/source-recipes.md`：MIT OCW、开放教材、视频与 PDF 的登记方式。
- `references/review-rules.md`：概念、计算题、证明题与来源的人工审核清单。
- `templates/`：可直接复制的课程、概念、题目和术语表模板。

## 交付

交付时必须说明课程状态、概念数、题目数、审核覆盖、未通过校验项，以及原始资料保存在 `_sources/<course-id>/` 的位置。
