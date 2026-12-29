"""Offline legacy migration tests with actual chapter documents and slide PDFs."""

from pathlib import Path

import pytest
from docx import Document
from pypdf import PdfWriter

from scripts import import_legacy_materials as script


@pytest.fixture
def archive(tmp_path: Path):
    """Build one mapped chapter with both slide variants and an isolated destination."""
    source = tmp_path / "archive"
    base = tmp_path / "course_development"
    course = base / "active_inference" / "01_philosophy"
    course.mkdir(parents=True)
    questions = source / "files" / "Chapter Questions"
    questions.mkdir(parents=True)
    document = Document()
    document.add_paragraph("Where does the system end?")
    document.save(questions / "Chapter 01 Questions.docx")
    for kind in ("Full", "Notes"):
        slides = source / "files" / "Slides" / f"Slides_{kind}"
        slides.mkdir(parents=True)
        writer = PdfWriter()
        writer.add_blank_page(width=320, height=240)
        writer.write(slides / f"Chapter 01 {kind}.pdf")
    args = ["--source-dir", str(source), "--base", str(base), "--course", "ai-philosophy"]
    return source, course, args


def test_import_preview_and_execution(archive):
    """The same paths work for dry runs and real conversion and copying."""
    source, course, args = archive
    assert script.main([*args, "--dry-run"]) == 0
    assert list(course.iterdir()) == []
    assert script.main(args) == 0
    module = course / "course" / "module-1"
    questions = module / "resources" / "module-1-keys-to-success.md"
    assert "Where does the system end?" in questions.read_text(encoding="utf-8")
    for kind in ("Full", "Notes"):
        original = source / "files" / "Slides" / f"Slides_{kind}" / f"Chapter 01 {kind}.pdf"
        copied = module / "slides" / f"module-1-slides-{kind.lower()}.pdf"
        assert copied.read_bytes() == original.read_bytes()


@pytest.mark.parametrize(
    "folder,filename,skip",
    [
        ("Chapter Questions", "unmapped.docx", "--skip-questions"),
        ("Slides/Slides_Notes", "unmapped.pdf", "--skip-slides"),
    ],
)
def test_import_returns_processing_errors(archive, folder, filename, skip):
    """An unparseable chapter reports failure unless that material type is skipped."""
    source, course, args = archive
    (source / "files" / folder / filename).touch()
    assert script.main([*args, "--dry-run"]) == 1
    assert script.main([*args, "--dry-run", skip]) == 0
    assert list(course.iterdir()) == []


def test_import_rejects_missing_input_before_writing(archive):
    source, course, args = archive
    (source / "files" / "Slides").rename(source / "archived-slides")
    assert script.main(args) == 1
    assert list(course.iterdir()) == []
    assert script.main([*args, "--skip-slides"]) == 0
    assert not (course / "course" / "module-1" / "slides").exists()


def test_import_rejects_empty_selection(archive):
    """An existing directory without any eligible material cannot count as an import."""
    source, course, args = archive
    (source / "files" / "Chapter Questions" / "Chapter 01 Questions.docx").unlink()
    assert script.main([*args, "--skip-slides"]) == 1
    assert list(course.iterdir()) == []


def test_import_requires_an_archive_and_valid_course():
    with pytest.raises(SystemExit):
        script.parse_args([])
    with pytest.raises(SystemExit):
        script.parse_args(["--source-dir", "archive", "--course", "INVALID"])


@pytest.mark.parametrize(
    "folder,original,duplicate",
    [
        ("Chapter Questions", "Chapter 01 Questions.docx", "Chapter 01 B.docx"),
        ("Slides/Slides_Full", "Chapter 01 Full.pdf", "Chapter 1 revision.pdf"),
        ("Slides/Slides_Notes", "Chapter 01 Notes.pdf", "Chapter 1 revision.pdf"),
    ],
)
def test_duplicate_mappings_abort_the_entire_archive(archive, folder, original, duplicate, caplog):
    """No questions or slides are published when two inputs claim a single name."""
    source, course, args = archive
    directory = source / "files" / folder
    (directory / duplicate).write_bytes((directory / original).read_bytes())
    for flags in (["--dry-run"], []):
        assert script.main([*args, *flags]) == 1
        assert list(course.iterdir()) == []
        assert original in caplog.text and duplicate in caplog.text


@pytest.mark.parametrize(
    "relative",
    [
        "resources/module-1-keys-to-success.md",
        "slides/module-1-slides-full.pdf",
        "slides/module-1-slides-notes.pdf",
    ],
)
def test_existing_material_is_never_replaced(archive, relative, caplog):
    """An edited destination prevents unrelated writes even if discovered last."""
    _, course, args = archive
    target = course / "course" / "module-1" / relative
    target.parent.mkdir(parents=True)
    target.write_bytes(b"Reviewed course material")
    before = set(course.rglob("*"))
    assert script.main([*args, "--dry-run"]) == 1
    assert script.main(args) == 1
    assert set(course.rglob("*")) == before
    assert target.read_bytes() == b"Reviewed course material"
    assert "Refusing to overwrite" in caplog.text


def test_import_keeps_existing_guide_and_fails_on_rerun(archive):
    """Supplementary scaffolding can coexist with an edited guide."""
    _, course, args = archive
    guide = course / "course" / "module-1" / "resources" / "comprehension-questions.md"
    guide.parent.mkdir(parents=True)
    guide.write_bytes(b"Questions written in class")
    assert script.main(args) == 0
    assert guide.read_bytes() == b"Questions written in class"
    before = {path: path.read_bytes() for path in course.rglob("*") if path.is_file()}
    assert script.main(args) == 1
    assert before == {path: path.read_bytes() for path in course.rglob("*") if path.is_file()}


def test_direct_import_apis_preflight_before_creating_modules(archive):
    """Both four-argument entry points share the same collision checks."""
    from src.legacy_import import process_chapter_questions, process_slides

    source, course, _ = archive
    questions = source / "files" / "Chapter Questions"
    slides = source / "files" / "Slides"
    for directory, suffix in ((questions, "docx"), (slides / "Slides_Notes", "pdf")):
        original = next(directory.glob(f"*.{suffix}"))
        (directory / f"Chapter 01 duplicate.{suffix}").write_bytes(original.read_bytes())
    for result in (
        process_chapter_questions(questions, course, course / "course", False),
        process_slides(slides / "Slides_Full", slides / "Slides_Notes", course, False),
    ):
        assert result["summary"]["errors"] == 1
        assert not result["processed"]
    assert list(course.iterdir()) == []
