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


ACTION = Path("03_mathematical_frameworks/05_action")


def _action_edition(tmp_path: Path) -> tuple[Path, Path, Path]:
    repo, restored, _ = _edition(tmp_path, '<a href="module.md">Lesson</a>')
    source = Path("course_development/active_inference_101") / ACTION
    current = Path(__file__).resolve().parents[2] / source
    target = repo / source
    target.mkdir(parents=True)
    (target / "lab.md").write_bytes((current / "lab.md").read_bytes())
    records = next((repo / "published").glob("*.sha256s"))
    names = [
        "website/index.html",
        *(f"lab-protocols/05_action-lab.{ext}" for ext in ("docx", "html", "md", "pdf", "txt")),
    ]
    with records.open("a") as stream:
        for name in names:
            output = target / "output" / name
            output.parent.mkdir(parents=True, exist_ok=True)
            output.write_bytes((current / "output" / name).read_bytes())
            original = restored / "ai-101" / ACTION / name
            original.parent.mkdir(parents=True, exist_ok=True)
            original.write_text("Archived exercise")
            digest = hashlib.sha256(original.read_bytes()).hexdigest()
            stream.write(f"{digest}  published/ai-101/{ACTION}/{name}\n")
    return repo, restored, target


def test_action_correction_changes_only_requested_copy(tmp_path: Path) -> None:
    repo, restored, source = _action_edition(tmp_path)
    ordinary = tmp_path / "ordinary"
    corrected = tmp_path / "corrected"
    check_restore(repo, restored, recover_to=ordinary)
    (report,) = check_restore(repo, restored, recover_to=corrected, correct_action=True)
    assert report["reading_copy"]["broken"] == 0
    evidence = report["action_correction"]
    assert evidence["lesson_sha256"] == hashlib.sha256((source / "lab.md").read_bytes()).hexdigest()
    assert len(evidence["outputs"]) == 6
    for name, digests in evidence["outputs"].items():
        member = Path("ai-101") / name
        assert (
            (restored / member).read_text()
            == (ordinary / member).read_text()
            == "Archived exercise"
        )
        assert digests["original"] == hashlib.sha256((restored / member).read_bytes()).hexdigest()
        replacement = (source / "output" / Path(name).relative_to(ACTION)).read_bytes()
        assert (corrected / member).read_bytes() == replacement
        assert digests["replacement"] == hashlib.sha256(replacement).hexdigest()
    assert (corrected / "ai-101/unit/01_action/more reading.txt").read_text() == "Notes"


@pytest.mark.parametrize(
    "target", ["lab.md", "output/website/index.html", "output/lab-protocols/05_action-lab.docx"]
)
def test_unreviewed_action_revision_stops_before_copy(tmp_path: Path, target: str) -> None:
    repo, restored, source = _action_edition(tmp_path)
    (source / target).write_text("New revision")
    out = tmp_path / "copy"
    with pytest.raises(ValueError, match="Action correction"):
        check_restore(repo, restored, recover_to=out, correct_action=True)
    assert not out.exists()


def test_action_correction_needs_separate_copy_and_archived_members(tmp_path: Path) -> None:
    repo, restored, _ = _edition(tmp_path, "<h1>Lesson</h1>")
    with pytest.raises(ValueError, match="reading copy"):
        check_restore(repo, restored, correct_action=True)
    with pytest.raises(ValueError, match="missing"):
        check_restore(repo, restored, recover_to=tmp_path / "copy", correct_action=True)
    assert not (tmp_path / "copy").exists()


def test_lesson_recovery_is_opt_in_and_rechecks_resource_digests(tmp_path: Path) -> None:
    repo, restored, source = _edition(tmp_path, '<a href="#here">Here</a>')
    # A working release dashboard can differ from the editable source.
    (source / "dashboard.html").write_text('<a href="module.md">Authoring link</a>')
    member = "unit/01_action/lecture-content/01_action-module.html"
    lecture = restored / "ai-101" / member
    old = hashlib.sha256(lecture.read_bytes()).hexdigest()
    lecture.write_text('<a href="../../resources/glossary.md">Terms</a>')
    digest = hashlib.sha256(lecture.read_bytes()).hexdigest()
    record = repo / "published/published-ai-101.tar.zst.sha256s"
    record.write_text(record.read_text().replace(old, digest))
    glossary = source.parents[1] / "resources/glossary.md"
    glossary.parent.mkdir()
    glossary.write_text("# Terms\n\nA **policy** specifies a sequence of controls.")
    assert check_restore(repo, restored)[0]["original"]["broken"] == 0
    out = tmp_path / "recovered"
    (report,) = check_restore(repo, restored, recover_to=out, link_lessons=True)
    assert report["original"]["broken"] == 1 and report["reading_copy"]["broken"] == 0
    dashboard = Path("ai-101/unit/01_action/dashboard.html")
    assert (out / dashboard).read_bytes() == (restored / dashboard).read_bytes()
    assert report["lesson_links"]["changed"][member]["original"] == digest
    guide = out / "ai-101/resources/glossary.html"
    assert report["lesson_links"]["added"]["resources/glossary.html"]["replacement"] == (
        hashlib.sha256(guide.read_bytes()).hexdigest()
    )
    assert hashlib.sha256(lecture.read_bytes()).hexdigest() == digest
    assert not (restored / "ai-101/resources").exists()
