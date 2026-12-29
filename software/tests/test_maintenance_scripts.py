"""Offline tests for course maintenance entry points."""

import shutil
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"


def test_retired_structural_fixer_preserves_course_tree(tmp_path: Path) -> None:
    """Even an old invocation must leave authored and rendered copies untouched."""
    scripts = tmp_path / "software" / "scripts"
    scripts.mkdir(parents=True)
    command = shutil.copy2(SCRIPTS / "fix_structural_issues.py", scripts)
    module = tmp_path / "course_development" / "active_inference" / "03_math" / "06_learning"
    for directory in (module, module / "output", tmp_path / "published" / "06_learning"):
        directory.mkdir(parents=True)
        for name in ("module.md", "lab.md", "questions.md", "practice_quiz.md", "dashboard.html"):
            (directory / name).write_bytes(
                b"**1.** Describe learning.\r\n[delta_{o=i, s=j}](psi)\n"
            )

    before = {p: p.read_bytes() for p in tmp_path.rglob("*") if p.is_file()}
    result = subprocess.run(
        [sys.executable, str(command)], cwd=scripts.parent, capture_output=True, text=True
    )
    assert result.returncode != 0
    assert "retired" in result.stderr and "scan_modules.py" in result.stderr
    assert {p: p.read_bytes() for p in tmp_path.rglob("*") if p.is_file()} == before


def test_summary_cli_starts_and_parses_authored_modules(tmp_path: Path) -> None:
    """The CLI loads the real parser and omits generated copies from its prompt."""
    from scripts.summarize_courses import build_summary_prompt

    result = subprocess.run(
        [sys.executable, str(SCRIPTS / "summarize_courses.py"), "--help"],
        cwd=tmp_path,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stderr
    assert "--course" in result.stdout
    module = tmp_path / "active_inference" / "01_philosophy" / "01_systems"
    (module / "output").mkdir(parents=True)
    (module / "module.md").write_text(
        "# Systems\n\n## Overview\nHow does a boundary arise?\n", encoding="utf-8"
    )
    (module / "output" / "module.md").write_text("# Rendered copy\n", encoding="utf-8")
    prompt = build_summary_prompt("ai-philosophy", tmp_path)
    assert "Systems" in prompt and "How does a boundary arise?" in prompt
    assert "Rendered copy" not in prompt


def test_youtube_lectures_across_numbering_widths(tmp_path: Path) -> None:
    """The same two lecture paths reach publishing, summaries, Danvas and validation."""
    from scripts.generate_dashboards import main as generate_dashboards
    from scripts.summarize_courses import build_summary_prompt
    from src.batch_processing.utils import find_modules_for_course, select_modules
    from src.danvas.discovery import discover_courses, get_course_modules
    from src.file_validation.main import validate_course_structure

    base = tmp_path / "course_development"
    course = base / "youtube"
    playlist = course / "talks"
    expected = [playlist / "99_first", playlist / "100_second"]
    for path in (*expected, playlist / "12x_ignored", course / "output" / "99_copy"):
        path.mkdir(parents=True)
        (path / "module.md").write_text(f"# {path.name}\n", encoding="utf-8")
    assert find_modules_for_course(course) == expected
    assert select_modules(course, module_filter=100) == expected[1:]
    assert discover_courses(tmp_path)[0]["module_count"] == 2
    modules = get_course_modules(course)
    assert [(m["number"], m["module_number"]) for m in modules] == [(1, 99), (2, 100)]
    validation = validate_course_structure(str(course))
    assert validation["valid"] and validation["total_modules"] == 2
    prompt = build_summary_prompt("youtube", base)
    assert prompt.count("- Module ") == 2
    assert prompt.index("99_first") < prompt.index("100_second")
    assert generate_dashboards(["--base", str(base), "--course", "youtube"]) == 0
    assert sorted(course.rglob("dashboard.html")) == sorted(p / "dashboard.html" for p in expected)
    html = (expected[1] / "dashboard.html").read_text(encoding="utf-8")
    assert html.index("Module 99: First") < html.index("Module 100: Second")
    assert "12x_ignored" not in html


def test_nonempty_translation_spans_and_completion_checks() -> None:
    """Exercise real chunk boundaries and reassembly using local text and response data."""
    from src.llm.config import CHARS_PER_TOKEN_ESTIMATE
    from src.llm.main import _completion_text
    from src.translation.config import DEFAULT_CHUNK_SIZE
    from src.translation.main import _assemble_translation, _translation_chunks

    budget = int(DEFAULT_CHUNK_SIZE * CHARS_PER_TOKEN_ESTIMATE)
    source = "A" * (budget - 12) + "boundary.\n\n" + "B" * (budget + 7)
    chunks = _translation_chunks(source)
    assert len(chunks) == 3
    assert "".join(chunks) == source
    assert all(0 < len(chunk) <= budget for chunk in chunks)
    assert _assemble_translation(chunks, ["Inicio", "Centro", "Final"]) == "Inicio\n\nCentroFinal"
    for gap in ("\n\n", " \n\t\n", " " * (budget + 3), "\n" * (budget * 2)):
        exact = "A" * budget + gap + "B"
        spans = _translation_chunks(exact)
        assert "".join(spans) == exact
        assert all(0 < len(span) <= budget for span in spans)
        assert _assemble_translation(spans, ["Uno", "Dos"]) == "Uno" + gap + "Dos"
        with pytest.raises(RuntimeError, match="too many"):
            _assemble_translation(spans, ["Uno", "Dos", "Tres"])
    assert _completion_text({"response": "Hola", "done": True}) == "Hola"
    for replies in (["Inicio"], ["Inicio", "", "Final"], ["Inicio", " \n", "Final"], [None]):
        with pytest.raises(RuntimeError):
            _assemble_translation(chunks, replies)
    for outcome in ({"done": False}, {"done_reason": "length"}, {"response": None}):
        responses = [{"response": "Inicio"}, {"response": "Incompleto", **outcome}]
        with pytest.raises(RuntimeError, match="Ollama"):
            _assemble_translation(chunks, (_completion_text(data) for data in responses))


def test_nonempty_publication_failure_preserves_previous_file(tmp_path: Path, caplog) -> None:
    """A changed nonempty original must reach translation before the old file can change."""
    from scripts.translate_published import _refresh_tree
    from src.llm import OllamaClient

    source, target = tmp_path / "original", tmp_path / "translated"
    source.mkdir()
    target.mkdir()
    original = source / "lecture.md"
    previous = target / original.name
    previous.write_text("La lección anterior", encoding="utf-8")
    # A file URI has no HTTP adapter. The real client fails locally before any connection.
    client = OllamaClient(base_url=tmp_path.as_uri())
    original.write_text("New material\n" * 2000, encoding="utf-8")
    assert not _refresh_tree(source, target, "es", client)
    assert "Translation failed for chunk 1/2" in caplog.text
    assert previous.read_text(encoding="utf-8") == "La lección anterior"
    assert list(target.iterdir()) == [previous]


def test_published_preflight_rejects_colliding_destinations(tmp_path: Path) -> None:
    """The plan fails before refreshing any earlier asset or creating a nested tree."""
    from scripts.translate_published import _refresh_tree
    from src.llm import OllamaClient

    source, target = tmp_path / "original", tmp_path / "translated"
    source.mkdir()
    target.mkdir()
    client = OllamaClient()
    assert not _refresh_tree(source, source / "nested", "es", client)
    assert not (source / "nested").exists()
    (source / "a.css").write_bytes(b"new")
    (target / "a.css").write_bytes(b"orig")
    (source / "z.md").touch()
    (source / "Z.md").touch()
    if (source / "z.md").samefile(source / "Z.md"):
        pytest.skip("Case-insensitive filesystem cannot represent both names")
    assert not _refresh_tree(source, target, "es", client)
    assert (target / "a.css").read_bytes() == b"orig"
    assert list(target.iterdir()) == [target / "a.css"]


def test_published_rerun_reads_source_and_refreshes_assets(tmp_path: Path) -> None:
    """Empty originals use the real translator without making a model request."""
    from scripts.translate_published import _refresh_tree, translate_published_course
    from src.llm import OllamaClient

    source = tmp_path / "course"
    target = tmp_path / "translations" / "Spanish" / "course"
    source.mkdir()
    (source / "lesson.md").touch()
    (source / "style.css").write_text("body { color: black; }", encoding="utf-8")
    assert translate_published_course("course", "es", dry_run=True, published_dir=tmp_path)
    assert not target.exists()

    client = OllamaClient()
    assert _refresh_tree(source, target, "es", client)
    # A stale, unreadable target would fail if passed back into the translator.
    (target / "lesson.md").write_bytes(b"\xff")
    (source / "style.css").write_text("body { color: blue; }", encoding="utf-8")
    (source / "new").mkdir()
    (source / "new" / "unit.md").touch()
    assert _refresh_tree(source, target, "es", client)
    assert (target / "lesson.md").read_bytes() == b""
    assert (target / "new" / "unit.md").is_file()
    assert (target / "style.css").read_bytes() == (source / "style.css").read_bytes()
    assert sorted(p.name for p in source.iterdir()) == ["lesson.md", "new", "style.css"]

    # A failed source read must not replace a previously good translation.
    (target / "lesson.md").write_text("Lección", encoding="utf-8")
    (source / "lesson.md").write_bytes(b"\xff")
    assert not _refresh_tree(source, target, "es", client)
    assert (target / "lesson.md").read_text(encoding="utf-8") == "Lección"
    assert sorted(p.name for p in target.iterdir()) == ["lesson.md", "new", "style.css"]


def test_published_translation_rejects_non_course_paths(tmp_path: Path) -> None:
    """Reject aliases that could place the translation tree inside its source."""
    from scripts.translate_published import translate_published_course

    (tmp_path / "translations").mkdir()
    for name in (".", "..", "translations", str(tmp_path)):
        assert not translate_published_course(name, "es", dry_run=True, published_dir=tmp_path)
