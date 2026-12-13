from __future__ import annotations

from pathlib import Path

from server.main import SYSTEM_FILES, _system_prompt


ROOT = Path(__file__).resolve().parent.parent


def test_language_rules_close_the_system_prompt() -> None:
    assert SYSTEM_FILES[-1] == "language.md"
    assert SYSTEM_FILES == ("role.md", "teaching.md", "grading.md", "guards.md", "language.md")


def test_system_prompt_carries_every_file_in_order() -> None:
    prompt = _system_prompt(ROOT / "web")
    positions = [prompt.index((ROOT / "server" / "prompts" / name).read_text(encoding="utf-8").strip()[:40]) for name in SYSTEM_FILES]
    assert positions == sorted(positions)


def test_language_prompt_states_the_core_rules() -> None:
    text = (ROOT / "server" / "prompts" / "language.md").read_text(encoding="utf-8")
    for phrase in ("禁止电报体", "第一句就回答这个问题", "教学提问与结尾钩子的分界", "禁止用 ASCII 字符拼出矩阵框线与箭头"):
        assert phrase in text


def test_grading_prompt_requires_the_picked_problem() -> None:
    text = (ROOT / "server" / "prompts" / "grading.md").read_text(encoding="utf-8")
    assert "题干、数据、问法都不改写" in text
    assert "不是题库缺陷" in text
    assert "`stem`" in text


def test_language_prompt_marks_vectors_with_arrows() -> None:
    text = (ROOT / "server" / "prompts" / "language.md").read_text(encoding="utf-8")
    assert "\\vec{v}" in text
    assert "\\vec{0}" in text
    assert "\\boldsymbol" in text, "必须写明不用粗体，避免课程正文与教师讲解两种写法"
    assert "标量、分量、系数与下标保持普通斜体" in text


def test_grading_prompt_forbids_rewriting_the_submission() -> None:
    text = (ROOT / "server" / "prompts" / "grading.md").read_text(encoding="utf-8")
    assert "提交的内容必须是学生原话" in text
    assert "不要替他补全、修剪、改格式" in text


def test_language_prompt_translates_tool_output() -> None:
    text = (ROOT / "server" / "prompts" / "language.md").read_text(encoding="utf-8")
    assert "转述工具结果" in text
    assert "不要出现 `shape mismatch`" in text or "不出现 `shape mismatch`" in text
    assert "correct: false" in text


def test_grading_prompt_relays_the_tool_verdict() -> None:
    text = (ROOT / "server" / "prompts" / "grading.md").read_text(encoding="utf-8")
    assert "判分工具自己完成理解判断" in text
    assert "`summary`" in text and "`next_step`" in text
    assert "`hint_level`" in text
    assert "不再自己判断对错" in text
    assert "这份答案我没有看到新内容" in text


def test_rubric_prompt_judges_and_writes_the_student_message() -> None:
    text = (ROOT / "server" / "prompts" / "rubric.md").read_text(encoding="utf-8")
    assert "另一种同样成立的路线" in text
    assert '"items"' in text
    for verdict in ("covered", "partial", "missing"):
        assert verdict in text
    assert '"summary"' in text and '"next_step"' in text
    assert "hint_level" in text


def test_grader_prompt_reads_format_as_irrelevant() -> None:
    text = (ROOT / "server" / "prompts" / "grader.md").read_text(encoding="utf-8")
    assert "只看数学内容，不看书写形式" in text
    assert "4,4;10,13" in text, "必须给出分号分行这个具体例子"
    for field in ('`correct`', '`verdict`', '`summary`', '`next_step`', '`detail`'):
        assert field in text
    assert "不输出 JSON 以外的任何文字" in text


def test_prompts_do_not_ask_the_student_to_confirm_the_basics() -> None:
    language = (ROOT / "server" / "prompts" / "language.md").read_text(encoding="utf-8")
    assert "不预设学生水平" in language
    for phrase in ("你都会用吧", "没问题吧", "你应该知道"):
        assert phrase in language, f"必须点名禁止 {phrase}"
    teaching = (ROOT / "server" / "prompts" / "teaching.md").read_text(encoding="utf-8")
    assert "用陈述句把这几个词列出来" in teaching
    assert "不追加「你都会用吧」" in teaching


def test_prompt_files_are_not_empty() -> None:
    for name in SYSTEM_FILES:
        text = (ROOT / "server" / "prompts" / name).read_text(encoding="utf-8")
        assert len(text.strip()) > 200


def test_teaching_prompt_pauses_before_problems() -> None:
    text = (ROOT / "server" / "prompts" / "teaching.md").read_text(encoding="utf-8")
    pause = text.index("`lesson_round`")
    problems = text.index("用 `problem_pick` 取一至三道")
    assert pause < problems
    assert "学生回应后才进入出题" in text
    guards = (ROOT / "server" / "prompts" / "guards.md").read_text(encoding="utf-8")
    assert "`lesson_round` 返回的 `handoff`" in guards


def test_handoff_question_comes_from_the_tool_only() -> None:
    teaching = (ROOT / "server" / "prompts" / "teaching.md").read_text(encoding="utf-8")
    assert "`lesson_round` 是交接问句的唯一来源" in teaching
    assert "你不自己写结尾问句" in teaching
    assert "这一条消息只回答他的问题，答完就停，不调用 `lesson_round`" in teaching
    role = (ROOT / "server" / "prompts" / "role.md").read_text(encoding="utf-8")
    assert "交接问句由 `lesson_round` 给出" in role
    language = (ROOT / "server" / "prompts" / "language.md").read_text(encoding="utf-8")
    assert "回答学生提问之后，不要追加「还有哪里不清楚」" in language


def test_teaching_prompt_builds_vocabulary_first() -> None:
    text = (ROOT / "server" / "prompts" / "teaching.md").read_text(encoding="utf-8")
    assert "`lesson_plan`" in text
    plan = text.index("`lesson_plan`")
    body = text.index("`concept_get` 的正文是素材")
    assert plan < body
    for phrase in ("`new`", "`gap`", "`recap`", "`background`", "`ahead`"):
        assert phrase in text, f"缺术语分组 {phrase}"
    assert "不许把它整段贴给学生" in text
    role = (ROOT / "server" / "prompts" / "role.md").read_text(encoding="utf-8")
    assert "不把课程正文念给学生" in role


def test_language_prompt_keeps_asterisks_out_of_prose() -> None:
    text = (ROOT / "server" / "prompts" / "language.md").read_text(encoding="utf-8")
    assert "\\times" in text
    assert "不写裸 `*`" in text
    assert "1*2*5" in text, "必须写出会被吃字符的具体例子"


def test_teaching_prompt_makes_teachers_show_the_work() -> None:
    text = (ROOT / "server" / "prompts" / "teaching.md").read_text(encoding="utf-8")
    assert "把算式完整写出来" in text
    assert "先算 $AB$" in text, "必须点名禁止只写引导语就去调工具"
    assert "两次核验通过" in text
    guards = (ROOT / "server" / "prompts" / "guards.md").read_text(encoding="utf-8")
    assert "把这一步的算式完整写给学生" in guards
