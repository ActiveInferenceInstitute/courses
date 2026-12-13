"""Resolve links authored in module.md from nested lecture and website pages."""

import hashlib
import posixpath
from html import escape
from pathlib import Path

from markdown import markdown  # type: ignore[import-untyped]

from ..batch_processing.utils import require_contained
from .utils import _DashboardLinks, copy_file


class _LessonLinks(_DashboardLinks):
    """Reuse the offset-preserving HTML writer, never scan script or style text."""

    def __init__(
        self, document: str, page: str, emitted: set[str], guides: set[str], *, guide: bool = False
    ) -> None:
        super().__init__(document, {})
        self.folder = posixpath.dirname(page)
        self.base = self.folder if guide else posixpath.dirname(self.folder)
        self.guide = guide
        self.emitted = emitted
        self.guides = guides

    def select(self, href: str) -> bool:
        if not href.startswith(("./", "../")) or not href.endswith(".md") or "\\" in href:
            return False
        if posixpath.normpath(posixpath.join(self.folder, href)) in self.emitted:
            return False
        source = posixpath.normpath(posixpath.join(self.base, href))
        if set(source.split("/")) & {"", "..", "."}:
            return False
        folder, name = posixpath.split(source)
        module = posixpath.basename(folder)
        lecture = posixpath.join(folder, "lecture-content", f"{module}-module.html")
        if name in {"module.md", "README.md"} and lecture in self.emitted:
            target = lecture
        elif source in self.guides:
            target = source[:-3] + ".html"
        elif not self.guide and (
            source
            in {
                "resources/cross_course_map.md",
                "resources/glossary.md",
                "resources/notation_table.md",
            }
            or (href == "../README.md" and folder and "/" not in folder)
        ):
            self.guides.add(source)
            target = source[:-3] + ".html"
        else:
            # An optional reference from a newly rendered guide has no page in
            # this edition. Leave the text visible with the usual disabled label.
            return self.guide
        self.links[href] = posixpath.relpath(target, self.folder)
        return True


def publish_lesson_links(course: Path, output: Path, members: set[str]) -> dict:
    """Plan all changes against this run's emitted names before writing any page."""
    if (
        output.is_symlink()
        or course.is_symlink()
        or (
            output.resolve().is_relative_to(course.resolve())
            or course.resolve().is_relative_to(output.resolve())
        )
    ):
        raise ValueError("Require separate course and publication roots")
    guides: set[str] = set()
    pages: dict[str, bytes] = {}
    changed: dict[str, dict[str, str]] = {}
    added: dict[str, dict[str, str]] = {}
    rewritten = 0
    for name in sorted(members):
        if set(name.split("/")) & {"", ".", ".."} or "\\" in name:
            raise ValueError(f"Invalid publication member: {name}")
        if not (
            name.endswith("-module.html")
            and "/lecture-content/" in name
            or name.endswith("/website/index.html")
        ):
            continue
        page = require_contained(output / name, output)
        data = page.read_bytes()
        links = _LessonLinks(data.decode("utf-8"), name, members, guides)
        edited = links.render()
        if edited != data:
            pages[name] = edited
            changed[name] = {
                "original": hashlib.sha256(data).hexdigest(),
                "replacement": hashlib.sha256(edited).hexdigest(),
            }
            rewritten += len(links.edits)

    for source in sorted(guides):
        path = require_contained(course / source, course)
        raw = path.read_bytes()
        name = source[:-3] + ".html"
        dest = require_contained(output / name, output)
        title = escape(raw.decode().splitlines()[0].lstrip("# "))
        body = markdown(raw.decode(), extensions=["tables", "fenced_code"])
        text = (
            '<!doctype html><html lang="en"><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width, initial-scale=1">'
            f"<title>{title}</title>"
            "<style>body{margin:2rem auto;padding:0 1rem;max-width:70ch;font:18px/1.55 system-ui;"
            "background:white;color:#161616}a{color:#921b17}table{border-collapse:collapse}"
            "th,td{padding:.4rem;border:1px solid #888}main{overflow:auto}"
            "[aria-disabled=true]{color:#555}</style>"
            f"<main>{body}</main></html>"
        )
        guide = _LessonLinks(text, name, members, guides, guide=True).render()
        if name in members or (dest.exists() and dest.read_bytes() != guide):
            raise ValueError(f"Refusing to overwrite an existing guide: {dest}")
        pages[name] = guide
        added[name] = {
            "source": source,
            "original": hashlib.sha256(raw).hexdigest(),
            "replacement": hashlib.sha256(guide).hexdigest(),
        }

    for name, body in pages.items():
        original = course / added[name]["source"] if name in added else output / name
        copy_file(original, output / name, root=output, content=body)
    return {"changed": changed, "added": added, "rewritten": rewritten}
