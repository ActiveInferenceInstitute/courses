#!/usr/bin/env python3
"""Transcribe one course directory into an ``education-contract/v1`` bundle.

The transcription rules live in ``src/education_contract/catalog.py``. The optional
offline ZIP adds a reading index, lessons, practice quizzes and their local files.

Usage:
    python scripts/export_education_bundle.py                     # rewrite the bundle
    python scripts/export_education_bundle.py --check             # fail if it is stale
    python scripts/export_education_bundle.py --course active_inference_101 \\
        --out specs/education/active-inference-101.json
    python scripts/export_education_bundle.py --offline --out reading.zip
    python scripts/export_education_bundle.py --offline --out reading.zip --check

Extract the ZIP and open index.html. Offline --check uses only the ZIP's manifest
and members; it does not check freshness against the source course.
"""

from __future__ import annotations

import argparse
import difflib
import json
import posixpath
import sys
from collections.abc import Iterator
from html import escape
from html.parser import HTMLParser
from pathlib import Path, PurePosixPath
from urllib.parse import quote, unquote, urlsplit
from zipfile import ZIP_DEFLATED, BadZipFile, ZipFile

SOFTWARE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SOFTWARE))

from src.education_contract import build_bundle, render_bundle  # noqa: E402
from src.education_contract.registry import contained_member_path  # noqa: E402

ROOT = SOFTWARE.parent
DEFAULT_COURSE = "active_inference"
DEFAULT_OUT = ROOT / "specs" / "education" / "active-inference.json"
GUIDES = (
    ("resources/learning_pathways.md", "Learning pathways and prerequisites"),
    ("resources/glossary.md", "Glossary"),
)


class _PageLinks(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.links: list[tuple[str, str]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attribute = {"a": "href", "img": "src"}.get(tag)
        self.links.extend((tag, value) for key, value in attrs if key == attribute and value)


def _page(title: str, content: str) -> str:
    return (
        '<!doctype html>\n<html lang="en"><meta charset="utf-8">'
        f"<title>{escape(title)}</title>\n<main>{content}</main></html>\n"
    )


def _link(member: str, label: str) -> str:
    return f'<a href="{quote(member)}">{escape(label)}</a>'


def _local_members(body: str, source: str, context: str) -> Iterator[str]:
    links = _PageLinks()
    links.feed(body)
    links.close()
    for tag, href in links.links:
        url = urlsplit(href)
        if url.scheme or url.netloc:
            if url.scheme == "file":
                raise ValueError(f"{context}: member {href} is outside the course")
            if tag == "img" and url.scheme != "data":
                raise ValueError(f"{context}: image is not offline: {href}")
            continue
        if url.path:
            path = unquote(url.path).replace("\\", "/")
            yield posixpath.normpath(posixpath.join(posixpath.dirname(source), path))


def _course_relative(prefix: PurePosixPath, member: str, context: str) -> str:
    try:
        return PurePosixPath(member).relative_to(prefix).as_posix()
    except ValueError as error:
        raise ValueError(f"{context}: member {member} is outside the course") from error


def _write_offline(root: Path, course: str, destination: Path) -> None:
    from markdown import markdown

    prefix = PurePosixPath("course_development", course)
    course_root = contained_member_path(root, prefix.as_posix())
    if not course_root.is_relative_to(root / "course_development"):
        raise ValueError(f"course {course}: source is outside course_development")
    if destination.is_relative_to(course_root):
        raise ValueError("offline ZIP must be outside its source course")
    bundle = build_bundle(course, repo_root=root)

    pages: dict[str, str] = {}
    files: dict[str, Path] = {}
    lessons = []
    guides = []
    entries = []
    shared: set[str] = set()

    def require(member: str, context: str) -> Path:
        relative = _course_relative(prefix, member, context)
        try:
            target = contained_member_path(course_root, relative)
        except ValueError as error:
            raise ValueError(f"{context}: member {member} is outside the course") from error
        if not target.is_file():
            raise ValueError(f"{context}: missing member {member}")
        return target

    for path, label in GUIDES:
        member = (prefix / path).as_posix()
        context = f"course {course}, guide {member}"
        try:
            source_path = contained_member_path(course_root, path)
        except ValueError as error:
            raise ValueError(f"{context}: member {member} is outside the course") from error
        if source_path.is_file():
            files[member] = source_path
            shared.add(member)
            guides.append(f"<p>{_link(member, label)}</p>")
            body = markdown(
                source_path.read_text(encoding="utf-8"), extensions=["fenced_code", "tables"]
            )
            for dependency in _local_members(body, member, context):
                if dependency not in files:
                    files[dependency] = require(dependency, context)
                shared.add(dependency)

    for unit in bundle["units"]:
        identity = unit["unit_id"]
        title = unit["title"]
        source = PurePosixPath(unit["source_path"])
        lesson = source.with_suffix(".html")
        quiz_source = source.with_name("practice_quiz.md")
        quiz = quiz_source.with_suffix(".html")
        members: set[str] = {lesson.as_posix(), quiz.as_posix()}

        context = f"course {course}, lesson {identity}"

        for authored, page in ((source, lesson), (quiz_source, quiz)):
            original = authored.as_posix()
            if original not in files:
                files[original] = require(original, context)
            members.add(original)
            text = files[original].read_text(encoding="utf-8")
            body = markdown(text, extensions=["fenced_code", "tables"])
            for member in _local_members(body, page.as_posix(), context):
                if member not in files:
                    files[member] = require(member, context)
                members.add(member)

            if page == lesson:
                nav = _link(quiz.name, "Practice quiz")
            else:
                nav = _link(lesson.name, "Back to lesson")
            pages[page.as_posix()] = _page(title, f"{body}\n<nav>{nav}</nav>")

        lessons.append(
            {
                "unit_id": identity,
                "lesson": lesson.as_posix(),
                "assessment": quiz.as_posix(),
                "members": sorted(members),
            }
        )
        entries.append(f"<li>{_link(lesson.as_posix(), title)}</li>")
    pages["index.html"] = _page(
        course, f"<h1>{escape(course)}</h1>{''.join(guides)}<ul>{''.join(entries)}</ul>"
    )
    manifest = {
        "course": course,
        "index": "index.html",
        "shared": sorted(shared),
        "lessons": lessons,
        "bundle": bundle,
    }
    pages["manifest.json"] = json.dumps(manifest, indent=2, ensure_ascii=False) + "\n"

    destination.parent.mkdir(parents=True, exist_ok=True)
    with ZipFile(destination, "w", compression=ZIP_DEFLATED) as archive:
        for member, body in pages.items():
            archive.writestr(member, body)
        for member, path in files.items():
            if member not in pages:
                archive.write(path, member)


def _check_offline(destination: Path) -> None:
    from markdown import markdown

    with ZipFile(destination) as archive:
        manifest = json.loads(archive.read("manifest.json"))
        members = set(archive.namelist())
        course = manifest["course"]
        for lesson in manifest["lessons"]:
            for member in lesson["members"]:
                if member not in members:
                    raise ValueError(
                        f"course {course}, lesson {lesson['unit_id']}: missing member {member}"
                    )
        prefix = PurePosixPath("course_development", course)
        for path, _ in GUIDES:
            guide = (prefix / path).as_posix()
            if guide not in members:
                continue
            context = f"course {course}, guide {guide}"
            body = markdown(archive.read(guide).decode("utf-8"), extensions=["fenced_code", "tables"])
            for member in _local_members(body, guide, context):
                _course_relative(prefix, member, context)
                if member not in members:
                    raise ValueError(f"{context}: missing member {member}")
        for member in (manifest["index"], *manifest["shared"]):
            if member not in members:
                raise ValueError(f"course {course}: missing member {member}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--course", default=DEFAULT_COURSE, help="directory under course_development/"
    )
    parser.add_argument("--out", type=Path)
    parser.add_argument("--repo-root", type=Path, default=ROOT)
    parser.add_argument(
        "--offline", action="store_true", help="export a ZIP for offline reading; requires --out"
    )
    parser.add_argument(
        "--check", action="store_true", help="check JSON freshness or offline ZIP member presence"
    )
    args = parser.parse_args(argv)
    if args.offline and (args.out is None or args.out.suffix != ".zip"):
        parser.error("--offline requires --out pointing to a .zip file")

    try:
        root = args.repo_root.resolve()
        output = args.out or DEFAULT_OUT.relative_to(ROOT)
        relative = output.relative_to(root) if output.is_absolute() else output
        destination = contained_member_path(root, relative.as_posix())
        if args.offline:
            if args.check:
                _check_offline(destination)
                print(f"{relative} has all declared offline members")
            else:
                _write_offline(root, args.course, destination)
                print(f"wrote {relative} for offline reading (course_development/{args.course})")
            return 0
        rendered = render_bundle(build_bundle(args.course, repo_root=root))
    except (OSError, ValueError, BadZipFile, KeyError) as error:
        print(f"Cannot export education bundle: {error}", file=sys.stderr)
        return 1

    if args.check:
        if not destination.is_file():
            print(f"{destination} is missing; run without --check to create it")
            return 1
        current = destination.read_text(encoding="utf-8")
        if current == rendered:
            print(f"{destination.relative_to(root)} is current")
            return 0
        diff = list(
            difflib.unified_diff(
                current.splitlines(keepends=True),
                rendered.splitlines(keepends=True),
                fromfile=f"{destination} (committed)",
                tofile=f"{destination} (transcribed from course_development/{args.course})",
                n=1,
            )
        )
        print("".join(diff[:80]), end="")
        print(f"\n{destination.relative_to(root)} is stale; run without --check to rewrite it")
        return 1

    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(rendered, encoding="utf-8")
    print(f"wrote {destination.relative_to(root)} for course_development/{args.course}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
