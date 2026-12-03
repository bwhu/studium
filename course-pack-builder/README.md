# Course Pack Builder

将开放课程、教材、讲义和习题加工为 `agent` 可载入的 Course Pack。

## 安装与命令

```bash
python -m pip install -e .
course-pack intake --course-id linalg --out _sources \
  --source ocw1806=https://ocw.mit.edu/courses/18-06sc-linear-algebra-fall-2011/ \
  --license ocw1806=CC-BY-NC-SA-4.0
course-pack extract _sources/linalg/manifest.json
course-pack scaffold --course-id linalg --title 线性代数 --out courses/linalg \
  --concept elimination=消元 --source ocw1806=https://ocw.mit.edu/courses/18-06sc-linear-algebra-fall-2011/
course-pack validate courses/linalg
course-pack validate courses/linalg --strict
course-pack report courses/linalg
course-pack publish courses/linalg
```

`validate` 在结构问题存在时返回非零码。`publish` 会先跑发布校验，通过后把课程状态改为 `ready`。

## 代码结构

```text
course_pack/
├── models.py      # Course Pack 的 pydantic 模型
├── loader.py      # 解析、载入、V01–V10 结构校验
├── validate.py    # 发布校验 P01–P05
├── compute.py     # sympy 表达式白名单、解析与等价比较
├── intake.py      # robots 检查、下载与 manifest
├── extract.py     # HTML/PDF/文本提取
├── scaffold.py    # 课程骨架
├── report.py      # 资产统计
└── cli.py         # 命令行入口
```

可复用的 Agent Skill 说明位于 `skills/course-pack-builder/SKILL.md`。
