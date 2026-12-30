#!/usr/bin/env python3
"""Translate a published course into a target language.

Operates on the published output tree (e.g. published/active-inference/),
refreshes assets, and translates each source Markdown file into the language tree
using the repo's OllamaClient and src.translation module.

Usage:
    uv run python scripts/translate_published.py --course active-inference --lang ru
    uv run python scripts/translate_published.py --course active-inference --lang ja --dry-run
"""

import argparse
import logging
import shutil
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from unicodedata import normalize

# Add software/ to path
software_dir = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(software_dir))

from src.batch_processing.utils import require_contained  # noqa: E402
from src.llm import OllamaClient  # noqa: E402
from src.translation import translate_file  # noqa: E402
from src.translation.config import SUPPORTED_LANGUAGES  # noqa: E402
from src.translation.utils import get_language_name  # noqa: E402

logging.basicConfig(
    level=logging.INFO,
    format="[%(levelname)s] %(asctime)s - %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger(__name__)

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
DEFAULT_PUBLISHED = REPO_ROOT / "published"


def translate_published_course(
    course_name: str,
    lang: str,
    dry_run: bool = False,
    model: str | None = None,
    published_dir: Path | None = None,
) -> bool:
    """Translate an entire published course tree into a target language.

    Args:
        course_name: Directory name under published/ (e.g. 'active-inference').
        lang: ISO language code (e.g. 'ru', 'ja', 'hi').
        dry_run: If True, log what would happen without executing.
        model: Optional Ollama model override.
        published_dir: Base published directory (default: published/).
    """
    if lang not in SUPPORTED_LANGUAGES:
        logger.error(
            f"Unsupported language code '{lang}'. Supported: {list(SUPPORTED_LANGUAGES.keys())}"
        )
        return False

    if (
        not course_name
        or Path(course_name).name != course_name
        or course_name in {".", ".."}
        or course_name.casefold() == "translations"
    ):
        logger.error("Expected a single published course directory name")
        return False

    published_dir = published_dir or DEFAULT_PUBLISHED
    lang_name = get_language_name(lang)
    try:
        source_dir = require_contained(published_dir / course_name, published_dir)
        target_dir = require_contained(
            published_dir / "translations" / lang_name / course_name, published_dir
        )
    except ValueError as exc:
        logger.error("%s", exc)
        return False
    if not source_dir.is_dir():
        logger.error("Published course not found: %s", source_dir)
        return False

    logger.info("Translating %s to %s", source_dir, target_dir)
    client = None
    if not dry_run:
        client = OllamaClient(model=model) if model else OllamaClient()
        if not client.is_available():
            logger.error("Ollama is not available. Please run 'ollama serve'.")
            return False
        logger.info("Model: %s", client.model)

    return _refresh_tree(source_dir, target_dir, lang, client)


def _refresh_plan(source_dir: Path, target_dir: Path) -> list[tuple[Path, Path]]:
    """Reject aliased trees and colliding names before refreshing any asset."""
    source_root, target_root = source_dir.resolve(), target_dir.resolve()
    if source_root.is_relative_to(target_root) or target_root.is_relative_to(source_root):
        raise ValueError("Published source and translation trees must be separate")
    seen: dict[str, Path] = {}
    plan = []
    for source in sorted(source_dir.rglob("*")):
        relative = source.relative_to(source_dir)
        if "__pycache__" in relative.parts or source.name == ".DS_Store":
            continue
        require_contained(source, source_dir)
        target = require_contained(target_dir / relative, target_dir)
        key = normalize("NFC", relative.as_posix()).casefold()
        if key in seen:
            raise ValueError(f"Conflicting translation destinations for {seen[key]} and {relative}")
        if target.exists() and (source.is_dir() != target.is_dir() or target.samefile(source)):
            raise ValueError(f"Invalid translation destination for {relative}")
        seen[key] = relative
        plan.append((source, target))
    return plan


def _refresh_tree(
    source_dir: Path, target_dir: Path, lang: str, client: OllamaClient | None
) -> bool:
    """Update from the published originals. A missing client means preview only."""
    failures = 0
    translated = 0
    copied = 0
    try:
        plan = _refresh_plan(source_dir, target_dir)
    except (OSError, ValueError) as exc:
        logger.error("Cannot plan translation: %s", exc)
        return False
    for source, target in plan:
        relative = source.relative_to(source_dir)
        try:
            require_contained(source, source_dir)
            require_contained(target, target_dir)
            if source.is_dir():
                if client is not None:
                    target.mkdir(parents=True, exist_ok=True)
                continue
            markdown = source.suffix.lower() == ".md"
            if client is None:
                logger.info("[DRY RUN] Would %s: %s", "translate" if markdown else "copy", relative)
                continue

            # Never use a previous translation as input. Stage each result on
            # the destination filesystem so a failed update leaves it intact.
            target.parent.mkdir(parents=True, exist_ok=True)
            with TemporaryDirectory(dir=target.parent) as staging:
                temporary = Path(staging) / target.name
                if markdown:
                    translate_file(str(source), lang, str(temporary), client=client)
                else:
                    shutil.copy2(source, temporary)
                temporary.replace(target)
            if markdown:
                translated += 1
            else:
                copied += 1
        except Exception as exc:
            failures += 1
            logger.error("Failed to refresh %s: %s", relative, exc)

    logger.info("Translated %d files, copied %d assets, %d failures", translated, copied, failures)
    return failures == 0


def parse_args(argv=None):
    parser = argparse.ArgumentParser(
        description="Translate a published course into a target language"
    )
    parser.add_argument(
        "--course",
        default="active-inference",
        help="Published course directory name (default: active-inference)",
    )
    parser.add_argument(
        "--lang",
        required=True,
        choices=list(SUPPORTED_LANGUAGES.keys()),
        help="Target language code",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Preview what would be translated without running LLM",
    )
    parser.add_argument(
        "--model",
        help="Ollama model override (default: gemma3:4b)",
    )
    parser.add_argument(
        "--published-dir",
        type=Path,
        default=DEFAULT_PUBLISHED,
        help="Path to published/ directory",
    )
    return parser.parse_args(argv)


def main():
    args = parse_args()
    ok = translate_published_course(
        course_name=args.course,
        lang=args.lang,
        dry_run=args.dry_run,
        model=args.model,
        published_dir=args.published_dir,
    )
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
