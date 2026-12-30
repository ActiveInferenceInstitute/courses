#!/usr/bin/env python3
"""Generate interactive dashboards for registered Active Inference course modules."""

import argparse
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

# Add software/ to path
software_dir = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(software_dir))

from src.batch_processing.config import COURSE_REGISTRY  # noqa: E402
from src.batch_processing.utils import find_modules_for_course, require_contained  # noqa: E402
from src.content_processing.dashboards import (  # noqa: E402, F401  (re-exported for tests)
    generate_dashboard_html,
    get_theme,
    DEFAULT_THEME,
)

DEFAULT_BASE = Path(__file__).resolve().parent.parent.parent / "course_development"


def generate_dashboard_files(
    module_dir: Path, base: Path, dry_run: bool = False, *, overwrite: bool = False
) -> bool:
    """Create a module page, preserving existing work unless replacement was requested."""
    page = require_contained(module_dir / "dashboard.html", base)
    if page.exists() and not overwrite:
        return False
    html = generate_dashboard_html(module_dir, base)
    if dry_run:
        return True
    if overwrite:
        with TemporaryDirectory(dir=module_dir) as staging:
            temporary = Path(staging) / page.name
            temporary.write_text(html, encoding="utf-8")
            temporary.replace(page)
    else:
        # A concurrent edit after discovery must also survive.
        with page.open("x", encoding="utf-8") as stream:
            stream.write(html)
    return True


def parse_args(argv=None):
    """Parse command-line arguments."""
    parser = argparse.ArgumentParser(description="Generate dashboards for AI courses.")
    parser.add_argument(
        "--course", choices=list(COURSE_REGISTRY.keys()), help="Only process this course"
    )
    parser.add_argument(
        "--base", type=Path, default=DEFAULT_BASE, help="Base course_development directory"
    )
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Replace existing module dashboards, including custom pages",
    )
    parser.add_argument(
        "--include-core",
        action="store_true",
        help="Also include active_inference core modules",
    )
    return parser.parse_args(argv)


def main(argv=None) -> int:
    args = parse_args(argv)
    base = args.base

    core = Path(COURSE_REGISTRY["active-inference"]["rel_path"])
    generated = skipped = errors = 0
    for course_id, metadata in COURSE_REGISTRY.items():
        relative = Path(metadata["rel_path"])
        is_core = relative.is_relative_to(core)
        if args.course and args.course != course_id:
            continue
        # The consolidated course already includes all four registered tracks.
        if not args.course and is_core and relative != core:
            continue
        course = base / relative.relative_to("course_development")
        for module in find_modules_for_course(course, course_id):
            if not (module / "module.md").is_file():
                continue
            if is_core and not args.include_core:
                skipped += 1
                continue
            try:
                require_contained(module / "module.md", base)
                if not generate_dashboard_files(
                    module, base, dry_run=args.dry_run, overwrite=args.overwrite
                ):
                    skipped += 1
                    continue
                generated += 1
                action = "Would generate" if args.dry_run else "Generated"
                print(f"  {action}: {module.relative_to(base)}/dashboard.html")
            except Exception as e:
                errors += 1
                print(f"  ERROR: {module.relative_to(base)}: {e}")

    print(f"\nDone: {generated} generated, {skipped} skipped, {errors} errors")
    return int(errors > 0)


if __name__ == "__main__":
    sys.exit(main())
