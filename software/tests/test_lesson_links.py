"""Check genuine lesson, web and course guide navigation in an isolated publication."""

from pathlib import Path

import pytest

from src.publish.lessons import publish_lesson_links


def _files(tmp_path: Path) -> tuple[Path, Path, set[str]]:
    course, output = tmp_path / "course", tmp_path / "published"
    links = (
        '<a href="../02_agents/module.md">Next</a>'
        '<a href="../../two/01_systems/module.md">Parallel</a>'
        '<a href="../../resources/glossary.md">Terms</a>'
        '<a href="../README.md">Home</a>'
        '<a href="https://example.org/module.md">Outside</a>'
        '<a href="#example">Example</a><script>let x = "module.md";</script>'
    )
    files = {
        "one/01_systems/lecture-content/01_systems-module.html": links,
        "one/01_systems/website/index.html": links,
        "one/02_agents/lecture-content/02_agents-module.html": "Agents",
        "two/01_systems/lecture-content/01_systems-module.html": "Systems",
    }
    for name, value in files.items():
        path = output / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(value)
    (course / "resources").mkdir(parents=True)
    (course / "resources/glossary.md").write_text("# Terms\n\n**Precision** is inverse variance.")
    (course / "one").mkdir()
    (course / "one/README.md").write_text("# Home\n\n[Agents](./02_agents/README.md)")
    return course, output, set(files)


def test_rebases_two_render_depths_and_publishes_guide_once(tmp_path: Path) -> None:
    course, output, members = _files(tmp_path)
    result = publish_lesson_links(course, output, members)
    assert result["rewritten"] == 8
    assert len(result["added"]) == len(result["changed"]) == 2
    for name in result["changed"]:
        text = (output / name).read_text()
        assert "../../02_agents/lecture-content/02_agents-module.html" in text
        assert "../../../two/01_systems/lecture-content/01_systems-module.html" in text
        assert "../../../resources/glossary.html" in text
        assert "../../README.html" in text
        assert 'href="https://example.org/module.md"' in text
        assert 'href="#example"' in text and 'let x = "module.md";' in text
    assert "<strong>Precision</strong>" in (output / "resources/glossary.html").read_text()
    assert (
        'href="02_agents/lecture-content/02_agents-module.html"'
        in (output / "one/README.html").read_text()
    )
    assert (course / "one/README.md").read_text().endswith("(./02_agents/README.md)")
    assert publish_lesson_links(course, output, members)["rewritten"] == 0


def test_stale_sibling_is_not_an_emitted_lesson(tmp_path: Path) -> None:
    course, output, members = _files(tmp_path)
    members.remove("one/02_agents/lecture-content/02_agents-module.html")
    publish_lesson_links(course, output, members)
    assert (
        'href="../02_agents/module.md"'
        in (output / "one/01_systems/website/index.html").read_text()
    )


def test_foreign_guide_is_preserved(tmp_path: Path) -> None:
    course, output, members = _files(tmp_path)
    guard = output / "one/README.html"
    guard.write_text("Reader notes")
    with pytest.raises(ValueError, match="guide"):
        publish_lesson_links(course, output, members)
    assert guard.read_text() == "Reader notes"


def test_reject_symlinked_resource_and_parent_traversal(tmp_path: Path) -> None:
    course, output, members = _files(tmp_path)
    source = course / "resources/glossary.md"
    source.rename(tmp_path / "other")
    source.symlink_to(tmp_path / "other")
    with pytest.raises(ValueError):
        publish_lesson_links(course, output, members)
    with pytest.raises(ValueError):
        publish_lesson_links(course, output, {"../escape/website/index.html"})
