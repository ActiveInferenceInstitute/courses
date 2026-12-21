"""Keep public Markdown navigation distinct from the publisher's HTML layout."""

import subprocess
from pathlib import Path

import pytest

from scripts import check_docs
from scripts.translate_course import translate_course
from src.batch_processing.config import COURSE_REGISTRY
from src.translation import translate_file


def test_japanese_syllabi_keep_the_authored_destinations() -> None:
    """Changing a link to a different existing file must also fail the gate."""
    root = check_docs.ROOT
    source = root / COURSE_REGISTRY["active-inference"]["rel_path"]
    japanese = root / "software/published/translations/Japanese/courses" / source.name

    def destinations(path: Path) -> list[str]:
        prose = check_docs.strip_non_prose(path.read_text(encoding="utf-8"))
        return [url.removeprefix("./") for url in check_docs.LINK_RE.findall(prose)]

    tracked = check_docs.tracked_paths(root)
    public = set(check_docs.documentation_files())
    syllabi = [
        path for path in tracked if path.parent.parent == source and path.name == "syllabus.md"
    ]
    assert source / "03_math/syllabus.md" in syllabi
    for original in syllabi:
        translated = japanese / original.relative_to(source)
        assert {original, translated} <= public & tracked
        assert destinations(translated) == destinations(original), translated


def test_public_navigation_ignores_local_build_products(tmp_path: Path) -> None:
    """Check exact Git names, including directories, even on a case-insensitive disk."""
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    guide = tmp_path / "README.md"
    guide.write_text(
        "[Resources](resources/) [Terms](resources/terms.md#term)\n"
        "[Build](output/local.md) [Untracked](draft.md) [Wrong case](resources/Terms.md)\n"
        "[Alias](alias.md)\n"
    )
    (tmp_path / "resources").mkdir()
    (tmp_path / "resources/terms.md").write_text("# Term")
    (tmp_path / ".gitignore").write_text("output/\n")
    (tmp_path / "output").mkdir()
    (tmp_path / "output/local.md").write_text("# Generated")
    (tmp_path / "draft.md").write_text("# Draft")
    (tmp_path / "alias.md").symlink_to(tmp_path / "resources/terms.md")
    subprocess.run(["git", "add", "README.md", "resources"], cwd=tmp_path, check=True)
    assert check_docs.check_file(guide, check_docs.tracked_paths(tmp_path)) == [
        (2, "output/local.md"),
        (2, "draft.md"),
        (2, "resources/Terms.md"),
        (3, "alias.md"),
    ]


def test_restore_links_only_preserves_translation_bytes(tmp_path: Path) -> None:
    """Replay the Markdown writing step without a language model."""
    source, translated = tmp_path / "original.md", tmp_path / "ja.md"
    source.write_text(
        "[Home](../README.md) [Resources](../resources/)\n"
        "[Terms](../resources/terms.md#term) [Web](https://example.org)\n"
    )
    content = (
        "[ホーム](./../README.md) [リソース](./resources/)\r\n"
        "[用語](./resources/terms.md#term) [サイト](https://example.org)\r\n"
        "`[Example](./example.md)`\r\n\r\n```md\r\n[Code](./code.md)\r\n```"
    ).encode()
    translated.write_bytes(content)
    for _ in range(2):
        translate_file(str(source), "ja", str(translated), links_only=True)
        assert translated.read_bytes() == content.replace(b"](./resources/", b"](../resources/")


@pytest.mark.parametrize(
    "content",
    [
        "リンクなし",
        "[別の資料](../resources/map.md)",
        "[用語](../resources/terms.md) [追加](./other.md)",
        "[用語](./resources/terms.md) `[例](./resources/terms.md)`",
        "[用語][terms] `[例](./resources/terms.md)`\n\n[terms]: ./resources/terms.md",
        "[用語](https://example.org/terms.md)",
        "![図](../resources/terms.md)",
    ],
)
def test_ambiguous_link_changes_leave_translation_intact(tmp_path: Path, content: str) -> None:
    """Refuse lost, invented or ambiguous destinations before any write."""
    source, translated = tmp_path / "original.md", tmp_path / "ja.md"
    source.write_text("[Terms](../resources/terms.md)")
    translated.write_text(content)
    with pytest.raises(ValueError, match="link"):
        translate_file(str(source), "ja", str(translated), links_only=True)
    assert translated.read_text() == content


@pytest.mark.parametrize("url", ["https://example.org", "#resources", "//example.org"])
def test_local_prefix_cannot_change_link_kind(tmp_path: Path, url: str) -> None:
    """Only redundant steps on ordinary relative paths are interchangeable."""
    source, translated = tmp_path / "original.md", tmp_path / "ja.md"
    source.write_text(f"[More]({url})")
    translated.write_text(f"[詳細](./{url})")
    with pytest.raises(ValueError, match="link"):
        translate_file(str(source), "ja", str(translated), links_only=True)


def test_course_link_replay_uses_one_existing_source_and_translation(tmp_path: Path) -> None:
    """An explicit replay must never copy the course or rewrite its source."""
    base = tmp_path / "course_development"
    output = tmp_path / "published/translations"
    relative = Path("03_math/syllabus.md")
    source = base / "active_inference" / relative
    target = output / "Japanese/courses/active_inference" / relative
    source.parent.mkdir(parents=True)
    target.parent.mkdir(parents=True)
    source.write_text("[Resources](../resources/)")
    target.write_text("[リソース](./resources/)")
    sibling = target.with_name("README.md")
    sibling.write_text("[資料](./resources/)")
    for dry_run in (True, False):
        translate_course(
            "active-inference", base, "ja", dry_run, output_dir=output, links_only=relative
        )
        assert target.read_text() == (
            "[リソース](./resources/)" if dry_run else "[リソース](../resources/)"
        )
        assert source.read_text() == "[Resources](../resources/)"
        assert sibling.read_text() == "[資料](./resources/)"
    with pytest.raises(ValueError, match="course-relative"):
        translate_course(
            "active-inference",
            base,
            "ja",
            False,
            output_dir=output,
            links_only=Path("../README.md"),
        )
    with pytest.raises(ValueError, match="Markdown"):
        translate_file(str(source), "ja", str(target.with_suffix(".txt")), links_only=True)
    with pytest.raises(FileNotFoundError, match="Registered source"):
        translate_course("ai-101", base, "ja", False, output_dir=output, links_only=relative)
