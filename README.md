<img src="agent/web/icon.svg" width="56" height="56" alt="Studium icon">

# Studium

Studium is a local-first study desk for a single course. It splits a course into a concept graph and a problem bank, then walks you through one concept at a time with a teaching agent that explains, gives worked examples, offers counterexamples, assigns problems, grades them, and records how far you have got.

The course pack, the teaching agent, and the browser interface all run on your own machine. Model calls go through an endpoint you configure.

The name comes from Latin *studium*: diligence, application to study. The English word *study* descends from it.

**Other languages**: [中文](README.zh-CN.md)

## Why this exists

A general chat assistant can explain a definition, but its words drift away from the course material, and it cannot tell whether you can actually solve anything. Studium moves both jobs into the host process:

- The teaching agent reads course text and source material only through tools, and its citations point back to a specific lecture and page.
- Objective answers are compared symbolically with SymPy, so grading does not depend on the model's opinion.
- Mastery is tracked in five states, and every upgrade is verified by the host against stored attempts. The agent can only apply for it.

## Features

- Concept graph navigation. A course is organised into modules and concepts with explicit prerequisites, and the teacher asks you to close the weakest gap when a prerequisite is not met.
- Five-part exposition. Definition, intuition, worked example, counterexample, common misconception. Text is written in LaTeX and rendered in the browser with a bundled KaTeX.
- Problems and grading. Compute, judge, and proof items each take a different grading path, and proofs are scored against a rubric point by point.
- Mastery tracking. `untouched`, `heard`, `solve`, `prove`, `transfer`, with upgrade conditions that can be reproduced from the attempt log.
- Source location. Every concept records its lecture notes, problems, solutions, subtitles, and video id, so you can return to the original MIT OCW session.
- Sessions and cost. Past sessions can be reopened, and every model call records tokens, unit price, cost, and latency.
- Calm palettes and settings. Seven low-saturation skins, each with a light and a dark face, and an appearance switch that follows the system. A pure black-and-white skin comes first, and the warm paper skin stands second as the flagship: it carries the paper grain and is what a first visit and a reset land on. A contrast check runs in the test suite. The settings panel is split into general, model, and about; general also carries reading size, tool trace display, send key, and motion, all stored in the browser.
- Replaceable core. The agent core is a separate process that speaks JSON Lines over stdio, and swapping it leaves assets, tools, storage, and the frontend untouched.

## Architecture

```mermaid
flowchart LR
  W["Browser web/"] <-->|"HTTP / SSE"| S["FastAPI host server/"]
  S <-->|"JSON Lines, stdio"| C["Agent core core/"]
  S -->|"OpenAI compatible"| P["Model proxy"]
  P --> M["DeepSeek or compatible endpoint"]
  S <--> DB[("MySQL 8.4")]
```

The host process owns course assets, teaching tools, session storage, the model proxy, and the static frontend. The agent core handles model calls and the tool loop only; it does not read course files, connect to the database, or reach the model provider directly.

## Layout

```text
studium/
├── agent/                 # Study agent: host, core, frontend, course packs
│   ├── core/              # Replaceable agent core
│   ├── server/            # FastAPI host, tools, data layer, model proxy
│   ├── web/               # Single-page frontend with bundled KaTeX
│   ├── courses/linalg/    # Linear algebra course pack
│   └── tests/             # Unit tests and an end-to-end streaming test
├── course-pack-builder/   # Course asset production and validation, plus a reusable skill
├── docs/                  # Design notes: implementation, data layer, appearance, settings, licensing
├── LICENSE                # MIT, source code only
└── NOTICE                 # Third-party components and the course content license
```

## Getting started

Requirements: Python 3.11 or newer and a MySQL 8.4 server you can connect to. The repository carries no database engine; `agent/config.yaml` points at `127.0.0.1:3306` by default, and any 8.4 instance works once that block matches it.

Create a virtual environment and install both packages:

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\Activate.ps1
python -m pip install -e course-pack-builder
python -m pip install -e agent
```

Create the schema and the development account. The script creates the `learning_agent` database, the `linalg` account, and its grants. Its password is a development default, so change it before you expose the service:

```bash
mysql -u root -p < agent/scripts/init_mysql.sql
```

Put the database password into `agent/config.local.yaml`, which is git-ignored:

```yaml
database:
  password: your-password
```

Start the server:

```bash
cd agent
python -m uvicorn server.main:app --host 127.0.0.1 --port 8000
```

Open `http://127.0.0.1:8000` and use the settings button in the top right corner to enter a model key on first run. The key lives in the `settings` table of your database, never in a config file and never in version control.

## Using it

1. Expand the course tree in the left column and pick a concept; the right column shows its text and sources.
2. Say "start" in the composer, and the teacher walks through the concept in five parts.
3. Say "give me a problem". One problem arrives at a time, easiest first.
4. Type your answer. Compute problems take SymPy expressions such as `3/2`, `sqrt(10)`, or `[[1,2],[2,4]]`; judge problems take yes or no; proofs take a full argument.
5. The teacher grades the answer and names the first mistake. Three consecutive objective problems whose latest attempts are all correct lift the concept to `solve`; a passed proof lifts it to `prove`; a passed transfer problem lifts it to `transfer`.

Enter sends, Shift+Enter or Ctrl+Enter inserts a newline, and Enter during IME composition only confirms the candidate.

## Course packs

A course is a directory. The agent loads it through `course.yaml`, `curriculum.yaml`, `concepts/`, `problems/`, and `sources.yaml`, and reads nothing outside that directory.

```text
courses/linalg/
├── course.yaml        # Title, status, text sections, problem types, minimum counts, license
├── curriculum.yaml    # Module and concept order
├── concepts/*.md      # Concept text; frontmatter declares prerequisites, sources, difficulty, review state
├── problems/*.yaml    # Stem, expected expression, rubric points, transfer flag
├── sources.yaml       # Lecture to notes, problems, solutions, subtitles, video
├── glossary.yaml      # Terminology
└── review.yaml        # Review records
```

The bundled linear algebra pack is adapted from MIT 18.06SC. It contains three modules, 32 concepts, and 192 problems (101 compute, 59 judge, 32 proof), is marked `ready`, and carries the CC BY-NC-SA 4.0 license.

Course assets are produced by `course-pack-builder`, whose commands run in order: `intake` (download and verify the archive), `index` (build the lecture index), `extract` (pull text), `scaffold --plan` (generate skeletons from a course plan), `review --approve` (record review), and `publish` (mark the pack ready). The full workflow is in `docs/course-pack-skill.md`.

Validation:

```bash
cd agent
python -m server.validate courses/linalg --strict
```

`--strict` checks minimum problem counts, the number of objective items, proof and transfer coverage, grading consistency for compute problems, review records, and source completeness.

## Teaching tools

The teacher has 14 tools. The host executes all of them, and their read and write scope stays inside the course directory and the database.

| Tool | Purpose |
|---|---|
| `course_list` | List available courses |
| `course_outline` | Return modules, concepts, and mastery states |
| `concept_get` | Read the five-part text of a concept |
| `concept_prereq_chain` | Expand the prerequisite closure |
| `concept_search` | Search concepts by keyword |
| `source_locate` | Locate lectures, pages, and file paths for a concept |
| `problem_pick` | Select a problem by concept, type, and difficulty |
| `problem_grade` | Grade an answer and store the attempt |
| `verify_compute` | Check an expression with SymPy |
| `progress_get` | Read mastery for every concept |
| `progress_update` | Apply for a mastery change, verified by the host |
| `session_note` | Save a note for the current session |
| `study_notes_get` | Read past notes |
| `attempts_recent` | Read recent attempts |

## Data layer

MySQL 8.4, schema `learning_agent`, seven business tables: `sessions`, `messages`, `mastery`, `attempts`, `study_notes`, `llm_calls`, and `settings`, plus `schema_versions` for structural checksums.

Table definitions come from entity metadata. On startup `SchemaManager.sync()` compares entity checksums against stored versions and creates missing tables, columns, and indexes. Dropping columns, changing column types, and adding foreign keys are not automatic. The design is documented in `docs/mysql-data-layer.md`.

## Tests

```bash
cd course-pack-builder
python -m pytest -q

cd ../agent
python -m pytest -q
```

The agent suite has 44 tests and the asset tool has 7. Agent tests run against a real MySQL instance: each test session creates `studium_test_<random>` and drops it afterwards. The end-to-end streaming test uses a local fake model service and covers core tool calls with results fed back into the loop. The five palette checks and the five preference checks call `node`, so it has to be on `PATH`.

## Replacing the core

The host depends on the `CoreAdapter` interface in `server/core_client.py`; the current implementation is `JsonLinesAdapter`. To swap the core, add an adapter and point `core.command` in `config.yaml` at the new process. Assets, tools, the database, context handling, and the frontend stay as they are.

If a new core brings its own file or shell tools, disable them so it cannot bypass the teaching tools and edit course assets directly.

## Versioning

Studium follows Semantic Versioning. The agent version lives in `agent/server/__init__.py` and `pyproject.toml` reads it from there, so the installed package, the running process, and `/health` all report the same number. The settings panel shows it in its title, and `course-pack --version` prints the asset tool version.

Every change goes into [CHANGELOG.md](CHANGELOG.md). Tag format, pre-release rules, and the release checklist are in [docs/versioning.md](docs/versioning.md). The current version is 0.1.0.

## License and credits

Source code is MIT licensed, copyright (c) 2026 bwhu. The full text is in [LICENSE](LICENSE).

Course content is licensed separately. The pack in `agent/courses/linalg/` is adapted from MIT OpenCourseWare 18.06SC and carries CC BY-NC-SA 4.0: no commercial use, and derivative works must keep the same license. The notice and the attribution travel with the pack, in `agent/courses/linalg/LICENSE` and `agent/courses/linalg/ATTRIBUTION.md`.

The two licenses cannot be merged. MIT grants commercial use and allows any relicensing; NonCommercial forbids the first and ShareAlike forbids the second. Declaring the whole repository MIT would hand out rights over the adapted course text that MIT OCW never granted.

The bundled browser libraries keep their own notices. KaTeX 0.16.11 and markdown-it 14.1.0 are MIT, and their license texts sit beside the files in `agent/web/`. [NOTICE](NOTICE) lists every component; [docs/licensing.md](docs/licensing.md) covers the reasoning and the checks to run before publishing.

MIT and Massachusetts Institute of Technology are trademarks of MIT. The name appears here only to credit the source material and does not indicate sponsorship or endorsement.

The original archive, lecture index, and extracted text live in `agent/_sources/` and are not committed.

Design notes: [implementation](docs/implementation.md) · [data layer](docs/mysql-data-layer.md) · [course pack tooling](docs/course-pack-skill.md) · [appearance](docs/appearance.md) · [settings](docs/settings.md) · [licensing](docs/licensing.md)
