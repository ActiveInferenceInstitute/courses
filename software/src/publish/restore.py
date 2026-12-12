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
from .utils import publish_dashboards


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


def _navigation(folder: Path, members: dict[str, str]) -> dict:
    dashboards = broken_pages = resolved = broken = disabled = 0
    examples: list[dict[str, str]] = []
    for name in sorted(members):
        if Path(name).name != "dashboard.html":
            continue
        dashboards += 1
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
                    examples.append({"dashboard": name, "target": path})
        broken_pages += missing
    return dict(
        dashboards=dashboards,
        broken_dashboards=broken_pages,
        resolved=resolved,
        broken=broken,
        disabled=disabled,
        examples=examples,
    )


def check_restore(
    repo: Path, restored: Path, *, course: str | None = None, recover_to: Path | None = None
) -> list[dict]:
    """Check selected restored course folders against this checkout's release inventories."""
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

    results: list[dict] = []
    plans: dict[str, tuple[Path, list[Path]]] = {}
    for identity, members in inventory.items():
        folder = restored / identity
        _verify(folder, members)
        navigation = _navigation(folder, members)
        results.append(dict(course=identity, members=len(members), original=navigation))
        if recover_to is None or not navigation["broken"]:
            continue
        if identity not in COURSE_REGISTRY:
            raise ValueError(f"No source course registered for {identity}")
        source = repo / COURSE_REGISTRY[identity]["rel_path"]
        require_contained(source, repo)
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
            if identity in plans:
                source, modules = plans[identity]
                publish_dashboards(source, copy, modules, root=copy)
            _verify(copy, inventory[identity], reading_copy=True)
            result["reading_copy"] = _navigation(copy, inventory[identity])
    return results
