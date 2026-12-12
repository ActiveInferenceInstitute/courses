"""Offline release verification with real files, manifests, dashboards and rendering."""

import hashlib
from pathlib import Path

import pytest

from src.publish import check_restore


def _edition(tmp_path: Path, html: str) -> tuple[Path, Path, Path]:
    repo = tmp_path / "repo"
    catalog = repo / "published"
    asset = "published-ai-101.tar.zst"
    module = Path("unit/01_action")
    source = repo / "course_development/active_inference_101" / module
    restored = tmp_path / "restored"
    folder = restored / "ai-101"
    source.mkdir(parents=True)
    catalog.mkdir()
    (source / "dashboard.html").write_text(html)
    (source / "module.md").write_text("# Decision")
    (catalog / "release-manifest.tsv").write_text(
        "asset\tbytes\tsha256\tpath\n" + f"{asset}\t10\t{'a' * 64}\tpublished/ai-101\n"
    )
    inventory = []
    for name, content in (
        ("dashboard.html", html),
        ("lecture-content/01_action-module.html", "Rendered lesson"),
        ("more reading.txt", "Notes"),
    ):
        path = folder / module / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content)
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        inventory.append(f"{digest}  published/ai-101/{module}/{name}\n")
    (catalog / f"{asset}.sha256s").write_text("".join(inventory))
    return repo, restored, source


def test_check_restore_builds_separate_reading_copy(tmp_path: Path) -> None:
    html = (
        '<a href="module.md">Lesson</a><a href="../missing/dashboard.html">Sibling</a>'
        '<a href="more%20reading.txt?mode=read#part">Notes</a>'
        '<a href="https://example.org">Site</a><a href="#quiz">Quiz</a>'
    )
    repo, restored, source = _edition(tmp_path, html)
    out = tmp_path / "reading"
    (report,) = check_restore(repo, restored, course="ai-101", recover_to=out)
    original = report["original"]
    assert (original["resolved"], original["broken"], original["broken_dashboards"]) == (1, 2, 1)
    reading = report["reading_copy"]
    assert (reading["resolved"], reading["broken"], reading["disabled"]) == (2, 0, 1)
    module = Path("ai-101/unit/01_action")
    page = (out / module / "dashboard.html").read_text()
    assert 'href="lecture-content/01_action-module.html"' in page
    assert 'aria-disabled="true"' in page and "Sibling</a>" in page
    assert (source / "dashboard.html").read_text() == html
    assert (restored / module / "dashboard.html").read_text() == html
    assert check_restore(repo, restored)[0]["original"] == original
    with pytest.raises(FileExistsError):
        check_restore(repo, restored, recover_to=out)


@pytest.mark.parametrize("problem", ["missing", "changed", "extra", "symlink", "author"])
def test_check_restore_refuses_drift_before_copy(tmp_path: Path, problem: str) -> None:
    repo, restored, source = _edition(tmp_path, '<a href="module.md">Lesson</a>')
    folder = restored / "ai-101/unit/01_action"
    notes = folder / "more reading.txt"
    if problem == "missing":
        notes.unlink()
    elif problem == "changed":
        notes.write_text("Other edition")
    elif problem == "extra":
        (folder / "stale").touch()
    elif problem == "symlink":
        (folder / "link").symlink_to(notes)
    else:
        (source / "dashboard.html").write_text("Edited")
    out = tmp_path / "reading"
    with pytest.raises(ValueError):
        check_restore(repo, restored, recover_to=out)
    assert not out.exists()


def test_check_restore_reports_unrecognized_targets_and_forbids_overlap(tmp_path: Path) -> None:
    repo, restored, _ = _edition(tmp_path, '<a href="%2E%2E/other/file">Other</a>')
    with pytest.raises(ValueError, match="outside"):
        check_restore(repo, restored, recover_to=restored / "reading")
    with pytest.raises(ValueError, match="No matching"):
        check_restore(repo, restored, course="../unknown")
    (report,) = check_restore(repo, restored, recover_to=tmp_path / "reading")
    assert report["reading_copy"]["broken"] == 1
    assert report["reading_copy"]["examples"][0]["target"] == "../other/file"


def test_check_restore_rejects_escape_in_inventory(tmp_path: Path) -> None:
    repo, restored, _ = _edition(tmp_path, "<h1>Lesson</h1>")
    inventory = next((repo / "published").glob("*.sha256s"))
    inventory.write_text(f"{'0' * 64}  published/ai-101/../other\n")
    with pytest.raises(ValueError, match="Invalid or duplicate inventory"):
        check_restore(repo, restored)
