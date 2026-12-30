"""Rules the structural scanner applies to course modules.

The scanner is the reporting gate over generated course content, so its
counting rules decide whether a module is reported as incomplete. These tests
pin the counts, the line numbers and the link exemptions, plus one end-to-end
module that must come back clean.
"""

from pathlib import Path

import pytest

from src.content_processing import generate_questions_content, generate_quiz_content
from src.content_processing.structure_scan import (
    REQUIRED_FILES,
    check_cross_references,
    check_learning_objectives,
    check_placeholders,
    check_quiz_structure,
    count_study_questions,
    format_report,
    scan_course,
)


def quiz(mc: int, fr: int, *, part_b: bool = True) -> str:
    part_a = "\n".join(f"{i}. Multiple choice question?" for i in range(1, mc + 1))
    if not part_b:
        return f"# Quiz\n\n{part_a}\n"
    part_b_text = "\n".join(f"{i}. Free response question?" for i in range(1, fr + 1))
    return f"# Quiz\n\n{part_a}\n\n## Part B\n\n{part_b_text}\n"


def study_questions(count: int) -> str:
    body = "\n".join(f"{i}. Study question?" for i in range(1, count + 1))
    return f"# Study Questions\n\n{body}\n"


class TestPlaceholders:
    def test_each_marker_is_reported_with_its_line(self, tmp_path):
        content = "# Title\n\nFine prose.\n[TODO] write this\nand Lorem ipsum\n"
        issues = check_placeholders(content, tmp_path / "module.md")
        assert [(issue["line"], issue["match"]) for issue in issues] == [
            (4, "[TODO]"),
            (5, "Lorem"),
        ]

    def test_case_insensitive_and_clean_prose(self, tmp_path):
        assert check_placeholders("tbd later; Coming Soon", tmp_path / "m.md")
        assert check_placeholders("A complete paragraph with no markers.", tmp_path / "m.md") == []


class TestQuizStructure:
    def test_exact_counts_pass(self, tmp_path):
        assert check_quiz_structure(quiz(7, 3), tmp_path / "practice_quiz.md") == []

    @pytest.mark.parametrize("mc,fr", [(6, 3), (8, 3), (7, 2), (7, 4)])
    def test_wrong_counts_are_reported(self, tmp_path, mc, fr):
        issues = check_quiz_structure(quiz(mc, fr), tmp_path / "practice_quiz.md")
        assert len(issues) == 1

    def test_missing_part_b_is_reported(self, tmp_path):
        issues = check_quiz_structure(quiz(7, 0, part_b=False), tmp_path / "practice_quiz.md")
        assert [issue["type"] for issue in issues] == ["quiz_structure"]


class TestStudyQuestions:
    @pytest.mark.parametrize("count", [15, 20, 25])
    def test_in_range_passes(self, tmp_path, count):
        issues, seen = count_study_questions(study_questions(count), tmp_path / "questions.md")
        assert issues == []
        assert seen == count

    @pytest.mark.parametrize("count", [14, 26])
    def test_out_of_range_is_reported(self, tmp_path, count):
        issues, seen = count_study_questions(study_questions(count), tmp_path / "questions.md")
        assert seen == count
        assert len(issues) == 1


def test_generated_assessments_round_trip_through_scanner(tmp_path):
    """Count generated questions once, including free responses with rubric hints."""
    module = {
        "title": "Systems",
        "key_concepts": [
            ("State", "A condition of the system"),
            ("Observation", "A measurement of the system"),
            ("Boundary", "The division between a system and its environment"),
            ("Input", "A signal received from outside the system"),
            ("Output", "A signal sent to the environment"),
        ],
        "objectives": ["Identify a state", "Draw a boundary", "Describe the inputs"],
    }
    info = {
        "course": "ai-101",
        "course_name": "Active Inference",
        "unit": "Foundations",
        "module_num": "01",
        "module_topic": "Systems",
    }
    generated = generate_quiz_content(module, info)
    assert check_quiz_structure(generated, tmp_path / "practice_quiz.md") == []
    questions = generate_questions_content(module, info)
    assert count_study_questions(questions, tmp_path / "questions.md") == ([], 20)

    # Sparse source material still warrants a count warning, with the actual count.
    sparse = {"key_concepts": module["key_concepts"][:1], "objectives": module["objectives"][:1]}
    partial = generate_questions_content(sparse, info)
    issues, count = count_study_questions(partial, tmp_path / "questions.md")
    assert issues and count == partial.count("### Question ") > 0
    partial_quiz = generate_quiz_content(sparse, info)
    errors = check_quiz_structure(partial_quiz, tmp_path / "practice_quiz.md")
    assert [e["detail"] for e in errors] == [
        "Part A has 2 questions (expected 7)",
        "Part B has 2 questions (expected 3)",
    ]

    # A rubric must never supply missing questions or even the Part B header.
    incomplete = generated.split("## Part B:")[0] + "## Answer Key\n### Part B\n**8.** Hint\n"
    issues = check_quiz_structure(incomplete, tmp_path / "practice_quiz.md")
    assert [issue["type"] for issue in issues] == ["quiz_structure"]


class TestLearningObjectives:
    @pytest.mark.parametrize(
        "heading", ["## Learning Objectives", "## Objectives", "## Learning Outcomes", "objectives"]
    )
    def test_recognized_headings_pass(self, tmp_path, heading):
        assert check_learning_objectives(f"# Module\n\n{heading}\n", tmp_path / "module.md") == []

    def test_absent_section_is_reported(self, tmp_path):
        assert check_learning_objectives("# Module\n\nContent.\n", tmp_path / "module.md")


class TestCrossReferences:
    def test_external_anchor_and_mailto_links_are_not_checked(self, tmp_path):
        content = "[site](https://example.org) [top](#top) [mail](mailto:x@example.org)\n"
        assert check_cross_references(content, tmp_path / "module.md") == []

    def test_existing_relative_link_passes_and_missing_one_is_reported(self, tmp_path):
        (tmp_path / "guide.md").write_text("# Guide\n", encoding="utf-8")
        content = "[guide](guide.md)\n[missing](absent.md)\n"
        issues = check_cross_references(content, tmp_path / "module.md")
        assert len(issues) == 1
        assert issues[0]["type"] == "broken_link"
        assert "absent.md" in issues[0]["detail"]


class TestScanCourse:
    def build_module(self, course_dir: Path, *, complete: bool = True) -> Path:
        module = course_dir / "01_topic"
        module.mkdir(parents=True)
        bodies = {
            "module.md": "# Module\n\n## Learning Objectives\n\nExplain the idea.\n",
            "questions.md": study_questions(20),
            "practice_quiz.md": quiz(7, 3),
            "lab.md": "# Lab\n\nDo the lab.\n",
            "dashboard.html": "<html><body>dashboard</body></html>\n",
            "AGENTS.md": "# Agent notes\n",
            "README.md": "# Module readme\n",
        }
        for name in REQUIRED_FILES:
            body = bodies[name]
            if not complete and name == "lab.md":
                continue
            # The scanner flags files at or under 500 bytes.
            (module / name).write_text(body + ("padding " * 100), encoding="utf-8")
        return module

    def test_a_complete_module_reports_no_issues(self, temp_dir):
        course_dir = temp_dir / "course"
        self.build_module(course_dir)
        stats, per_course, issues = scan_course("course", {"rel_path": "course"}, temp_dir)
        assert issues == []
        assert stats["total_modules_found"] == 1
        assert stats["missing_files"] == 0
        assert per_course["course"]["quiz_issues"] == 0

    def test_missing_required_file_is_reported_and_counted(self, temp_dir):
        course_dir = temp_dir / "course"
        self.build_module(course_dir, complete=False)
        stats, _, issues = scan_course("course", {"rel_path": "course"}, temp_dir)
        assert stats["missing_files"] == 1
        assert [issue["type"] for issue in issues] == ["missing_file"]

    def test_missing_course_directory_is_reported(self, temp_dir):
        stats, _per_course, issues = scan_course("absent", {"rel_path": "no-such-course"}, temp_dir)
        assert [issue["type"] for issue in issues] == ["missing_course_dir"]
        assert stats == {}


def test_report_lists_every_course_with_its_status(temp_dir):
    stats = {"total_modules_found": 1}
    summaries = {
        "clean": {
            "modules_found": 1,
            "missing_files": [],
            "small_files": [],
            "placeholder_count": 0,
            "quiz_issues": 0,
            "question_issues": 0,
            "learning_obj_issues": 0,
            "broken_links": 0,
        },
        "broken": {
            "modules_found": 1,
            "missing_files": ["x"],
            "small_files": [],
            "placeholder_count": 0,
            "quiz_issues": 0,
            "question_issues": 0,
            "learning_obj_issues": 0,
            "broken_links": 0,
        },
    }
    report = format_report(stats, summaries, [], str(temp_dir))
    assert "### broken [ISSUES]" in report
    assert "### clean [OK]" in report
