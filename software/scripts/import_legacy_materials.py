#!/usr/bin/env python3
"""Import chapter questions and slides from a user-supplied legacy archive.

Preview with uv run python scripts/import_legacy_materials.py --source-dir ARCHIVE --dry-run.
The importer places legacy modules under the selected course's course/ directory.
"""

import argparse
import logging
import sys
from pathlib import Path

SOFTWARE_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SOFTWARE_DIR))

from src.batch_processing.config import COURSE_REGISTRY  # noqa: E402
from src.batch_processing.utils import require_contained  # noqa: E402
from src.legacy_import.main import process_legacy_materials  # noqa: E402
from src.legacy_import.config import (  # noqa: E402
    SOURCE_QUESTIONS_SUBDIR,
    SOURCE_SLIDES_FULL_SUBDIR,
    SOURCE_SLIDES_NOTES_SUBDIR,
)

logger = logging.getLogger(__name__)


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """Parse the archive location, destination and selected material types."""
    parser = argparse.ArgumentParser(description="Import legacy course materials.")
    parser.add_argument(
        "--source-dir", type=Path, required=True, help="Archive root containing files/"
    )
    parser.add_argument(
        "--base",
        type=Path,
        default=SOFTWARE_DIR.parent / "course_development",
        help="Destination course_development directory",
    )
    parser.add_argument(
        "--course",
        choices=list(COURSE_REGISTRY),
        default="ai-philosophy",
        help="Destination course",
    )
    parser.add_argument("--dry-run", action="store_true", help="Preview without writing files")
    selection = parser.add_mutually_exclusive_group()
    selection.add_argument("--skip-questions", action="store_true", help="Import only slides")
    selection.add_argument(
        "--skip-slides", action="store_true", help="Import only chapter questions"
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="[%(levelname)s] %(message)s")
    relative = Path(COURSE_REGISTRY[args.course]["rel_path"]).relative_to("course_development")
    try:
        course_root = require_contained(args.base / relative, args.base)
    except ValueError as exc:
        logger.error("%s", exc)
        return 1
    questions = args.source_dir / SOURCE_QUESTIONS_SUBDIR
    full = args.source_dir / SOURCE_SLIDES_FULL_SUBDIR
    notes = args.source_dir / SOURCE_SLIDES_NOTES_SUBDIR

    if not course_root.is_dir():
        logger.error("Course directory not found: %s", course_root)
        return 1
    if not args.skip_questions and not questions.is_dir():
        logger.error("Chapter questions directory not found: %s", questions)
        return 1
    if not args.skip_slides and not (full.is_dir() or notes.is_dir()):
        logger.error("Slides directory not found: %s or %s", full, notes)
        return 1

    results = process_legacy_materials(
        course_root,
        questions=None if args.skip_questions else questions,
        slides=None if args.skip_slides else (full, notes),
        dry_run=args.dry_run,
    )

    for kind, result in results.items():
        logger.info("%s: %s", kind, result["summary"])
        if not result["processed"] and not result["errors"]:
            logger.warning("No eligible %s found", kind)
    if any(result["errors"] for result in results.values()):
        return 1
    if not any(result["processed"] for result in results.values()):
        logger.error("No eligible files in the selected archive directories")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
