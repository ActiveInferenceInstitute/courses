"""Utilities for the translation module."""

import logging
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit

from markdown import markdown  # type: ignore[import-untyped]

from .config import SUPPORTED_LANGUAGES, TRANSLATABLE_EXTENSIONS

logger = logging.getLogger(__name__)


class _Destinations(HTMLParser):
    """Read the links a reader sees, ignoring Markdown examples in code."""

    def __init__(self, text: str) -> None:
        super().__init__()
        self.links: list[tuple[str, str]] = []
        self.feed(markdown(text, extensions=["tables", "fenced_code"]))
        self.close()

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in {"a", "img"}:
            url = dict(attrs).get("href" if tag == "a" else "src")
            if url is not None:
                self.links.append((tag, url))


def _relative_target(url: str) -> str:
    """Allow a redundant ./ only before another relative path."""
    path = url.removeprefix("./")
    parts = urlsplit(path)
    if parts.scheme or path.startswith("/") or not parts.path:
        return url
    return path


def preserve_markdown_links(source: str, translated: str) -> str:
    """Restore a dropped parent step only when the inline target is unambiguous.

    Compare in reading order, including repetitions. Never guess a new label's
    destination or rewrite a URL in prose, a code example or a reference table.
    """
    expected = _Destinations(source).links
    actual = _Destinations(translated).links
    if len(actual) != len(expected):
        raise ValueError(f"Translation changed link count from {len(expected)} to {len(actual)}")

    repaired = actual.copy()
    for i, ((kind, original), (translated_kind, url)) in enumerate(
        zip(expected, actual, strict=True)
    ):
        if kind == translated_kind and _relative_target(original) == _relative_target(url):
            continue
        token = f"]({url})"
        if (
            kind != translated_kind
            or not original.startswith("../")
            or original.removeprefix("../") != _relative_target(url)
            or translated.count(token) != 1
        ):
            raise ValueError(f"Cannot safely restore translated link {url!r} to {original!r}")
        translated = translated.replace(token, f"]({original})")
        repaired[i] = (kind, original)

    if repaired != actual and _Destinations(translated).links != repaired:
        raise ValueError("Restored link does not match the rendered destination")
    return translated


def get_language_name(code: str) -> str:
    """Get language name from language code.

    Args:
        code: ISO language code (e.g. "es", "fr").

    Returns:
        Full language name, or the code itself if not found.
    """
    name = SUPPORTED_LANGUAGES.get(code.lower(), code)
    if name == code:
        logger.warning(f"Unknown language code '{code}', using as-is")
    return name


def get_output_path(input_path: Path, target_lang: str) -> Path:
    """Generate output path for translated file.

    Example: input.md -> input_es.md

    Args:
        input_path: Path to the source file.
        target_lang: Target language code.

    Returns:
        Path for the translated output file.
    """
    stem = input_path.stem
    suffix = input_path.suffix
    return input_path.parent / f"{stem}_{target_lang}{suffix}"


def validate_file_extension(file_path: Path) -> bool:
    """Check if a file has a translatable extension.

    Args:
        file_path: Path to the file to check.

    Returns:
        True if the file extension is in TRANSLATABLE_EXTENSIONS.
    """
    return file_path.suffix.lower() in TRANSLATABLE_EXTENSIONS
