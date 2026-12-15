"""Check an extracted release and optionally build a separate offline reading copy."""

import csv
import hashlib
import posixpath
import re
import shutil
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit

from ..batch_processing.config import COURSE_REGISTRY
from ..batch_processing.utils import require_contained
from .lessons import publish_lesson_links
from .utils import copy_file, publish_dashboards


def _digest(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def _inventory(catalog: Path, course: str) -> dict[str, str]:
    inventory = catalog / f"published-{course}.tar.zst.sha256s"
    expected: dict[str, str] = {}
    for line in inventory.read_text(encoding="utf-8").splitlines():
        digest, _, name = line.partition(f"  published/{course}/")
        if (
            not re.fullmatch("[0-9a-f]{64}", digest)
            or set(name.split("/")) & {"", ".", ".."}
            or "\\" in name
            or name in expected
        ):
            raise ValueError(f"Invalid or duplicate inventory member in {inventory}: {line}")
        expected[name] = digest
    if not expected:
        raise ValueError(f"Empty inventory: {inventory}")
    return expected


def _verify(folder: Path, expected: dict[str, str], *, reading_copy: bool = False) -> None:
    """Reject stale files, missing members, special files and links before using a tree."""
    if folder.is_symlink() or not folder.is_dir():
        raise ValueError(f"Expected a restored course directory: {folder}")
    seen = set()
    for path in folder.rglob("*"):
        if path.is_symlink() or not (path.is_dir() or path.is_file()):
            raise ValueError(f"Unexpected link or special file: {path}")
        if path.is_dir():
            continue
        name = path.relative_to(folder).as_posix()
        if name not in expected:
            raise ValueError(f"Extra member: {path}")
        if not (reading_copy and path.name == "dashboard.html") and _digest(path) != expected[name]:
            raise ValueError(f"Digest mismatch: {path}")
        seen.add(name)
    missing = expected.keys() - seen
    if missing:
        raise ValueError(f"Missing member: {folder / min(missing)}")


class _Links(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.paths: list[str] = []
        self.disabled = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attributes = dict(attrs)
        if tag == "base" and "href" in attributes:
            raise ValueError("Offline dashboards cannot override their base URL")
        if tag != "a":
            return
        self.disabled += attributes.get("aria-disabled") == "true"
        url = urlsplit(attributes.get("href") or "")
        if url.path and not url.scheme and not url.netloc:
            self.paths.append(unquote(url.path))


def _navigation(folder: Path, members: dict[str, str], *, lessons: bool = False) -> dict:
    dashboards = pages = broken_dashboards = broken_pages = resolved = broken = disabled = 0
    examples: list[dict[str, str]] = []
    for name in sorted(members):
        if Path(name).name != "dashboard.html" and not (lessons and name.endswith(".html")):
            continue
        is_dashboard = Path(name).name == "dashboard.html"
        dashboards += is_dashboard
        pages += 1
        links = _Links()
        links.feed((folder / name).read_text(encoding="utf-8"))
        links.close()
        disabled += links.disabled
        missing = False
        for path in links.paths:
            target = posixpath.normpath(posixpath.join(posixpath.dirname(name), path))
            if target in members and not path.endswith("/"):
                resolved += 1
            else:
                missing = True
                broken += 1
                if len(examples) < 5:
                    examples.append(
                        {"dashboard" if is_dashboard else "lesson": name, "target": path}
                    )
        broken_pages += missing
        broken_dashboards += missing and is_dashboard
    return dict(
        dashboards=dashboards,
        broken_dashboards=broken_dashboards,
        **({"pages": pages, "broken_pages": broken_pages} if lessons else {}),
        resolved=resolved,
        broken=broken,
        disabled=disabled,
        examples=examples,
    )


# Reviewed College 101 lesson and renders for the December 9 erratum (#62).
# A new lesson or any changed format requires a fresh review of the complete set.
_ACTION = "03_mathematical_frameworks/05_action"
_LESSON = "dd02bf6065ceb5ebd9cd14fa4b74c8ecc55ed3f8630229be5952f612ed709731"
_RENDERS = {
    "lab-protocols/05_action-lab.docx": "2d3f0004d19e352d880339657a3076e471ed918e0a96da669a3096057858d37a",
    "lab-protocols/05_action-lab.html": "9d3dc16165fa8660a7790d741d76ad6d7caa06a360986cb016272ae7da01d74b",
    "lab-protocols/05_action-lab.md": "8aacdbfbbfc88025a255926acbd04712342a2dffe3998a2f6d594110a6e0aa0b",
    "lab-protocols/05_action-lab.pdf": "36166d73ac22cac8a5ca5fa183a95e14e09e6c49a58c4af21a36391252be49f3",
    "lab-protocols/05_action-lab.txt": "defab7b1ac906daa225b4924ff12a7852481a91611b1ba745e4c84694a8f9768",
    "website/index.html": "4d810fc61c8c2c7bd1030889ee9ca83d00bc308ecc3a0aefb1e5b97bd4b87d46",
}


def _action_correction(repo: Path, members: dict[str, str]) -> dict:
    """Bind each reviewed render to its own digest, separate from the lesson source."""
    module = repo / COURSE_REGISTRY["ai-101"]["rel_path"] / _ACTION
    lesson = module / "lab.md"
    outputs = {}
    for name, replacement in _RENDERS.items():
        member = f"{_ACTION}/{name}"
        if member not in members:
            raise ValueError(f"Action correction missing archived member: {member}")
        outputs[member] = {"original": members[member], "replacement": replacement}
    require_contained(lesson, repo)
    if _digest(lesson) != _LESSON:
        raise ValueError(f"Action correction source changed: {lesson}")
    for name, digest in _RENDERS.items():
        render = module / "output" / name
        require_contained(render, repo)
        if _digest(render) != digest:
            raise ValueError(f"Action correction render changed: {render}")
    return {"lesson_sha256": _LESSON, "outputs": outputs}


def check_restore(
    repo: Path,
    restored: Path,
    *,
    course: str | None = None,
    recover_to: Path | None = None,
    correct_action: bool = False,
    link_lessons: bool = False,
) -> list[dict]:
    """Check selected restored course folders against this checkout's release inventories."""
    if correct_action and (recover_to is None or course not in (None, "ai-101")):
        raise ValueError("The Action correction requires a separate reading copy including ai-101")
    catalog = repo / "published"
    with (catalog / "release-manifest.tsv").open(encoding="utf-8") as stream:
        rows = list(csv.DictReader(stream, delimiter="\t"))
    inventory = {}
    for row in rows:
        identity = (row.get("path") or "").removeprefix("published/")
        if (
            not re.fullmatch(r"[\w-]+", identity)
            or row.get("path") != f"published/{identity}"
            or row.get("asset") != f"published-{identity}.tar.zst"
            or not re.fullmatch("[1-9][0-9]*", row.get("bytes") or "")
            or not re.fullmatch("[0-9a-f]{64}", row.get("sha256") or "")
            or identity in inventory
        ):
            raise ValueError(f"Invalid or duplicate release manifest row: {row}")
        inventory[identity] = _inventory(catalog, identity)
    if not inventory or (course is not None and course not in inventory):
        raise ValueError(f"No matching release manifest entry for {course or 'all courses'}")
    if course is not None:
        inventory = {course: inventory[course]}

    correction = _action_correction(repo, inventory.get("ai-101", {})) if correct_action else None
    results: list[dict] = []
    plans: dict[str, tuple[Path, list[Path]]] = {}
    for identity, members in inventory.items():
        folder = restored / identity
        _verify(folder, members)
        navigation = _navigation(folder, members, lessons=link_lessons)
        results.append(dict(course=identity, members=len(members), original=navigation))
        if recover_to is None or not navigation["broken"]:
            continue
        if identity not in COURSE_REGISTRY:
            raise ValueError(f"No source course registered for {identity}")
        source = repo / COURSE_REGISTRY[identity]["rel_path"]
        require_contained(source, repo)
        # Lesson-only repairs keep already usable published dashboards byte for byte.
        if not navigation["broken_dashboards"]:
            plans[identity] = source, []
            continue
        modules = []
        for name, digest in members.items():
            if Path(name).name == "dashboard.html":
                dashboard = source / name
                require_contained(dashboard, source)
                if _digest(dashboard) != digest:
                    raise ValueError(f"Authoring dashboard differs from the release: {dashboard}")
                modules.append(dashboard.parent)
        plans[identity] = source, modules

    if recover_to is not None:
        if any(recover_to.resolve().is_relative_to(root.resolve()) for root in (repo, restored)):
            raise ValueError("Choose a new reading directory outside the checkout and restore")
        recover_to.mkdir()
        for result in results:
            identity = result["course"]
            copy = recover_to / identity
            shutil.copytree(restored / identity, copy, symlinks=True)
            rebuild_dashboards = identity in plans and bool(plans[identity][1])
            if rebuild_dashboards:
                source, modules = plans[identity]
                publish_dashboards(source, copy, modules, root=copy)
            expected = inventory[identity].copy()
            if identity == "ai-101" and correction is not None:
                source = repo / COURSE_REGISTRY[identity]["rel_path"] / _ACTION / "output"
                for name, digests in correction["outputs"].items():
                    render = source / Path(name).relative_to(_ACTION)
                    copy_file(render, copy / name, root=copy)
                    expected[name] = digests["replacement"]
                result["action_correction"] = correction
            if link_lessons and identity in plans:
                details = publish_lesson_links(plans[identity][0], copy, set(expected))
                for key in ("changed", "added"):
                    for page, entry in details[key].items():
                        if key == "changed" and expected[page] != entry["original"]:
                            raise ValueError(f"Unexpected lesson digest: {page}")
                        expected[page] = entry["replacement"]
                result["lesson_links"] = details
            _verify(copy, expected, reading_copy=rebuild_dashboards)
            result["reading_copy"] = _navigation(copy, expected, lessons=link_lessons)
    return results
