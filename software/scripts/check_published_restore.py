#!/usr/bin/env python3
"""Verify extracted release members and dashboard navigation without network access."""

import argparse
import json
import sys
from pathlib import Path

SOFTWARE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SOFTWARE))

from src.publish import check_restore  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--root",
        type=Path,
        default=SOFTWARE.parent / "published",
        help="Directory containing the restored course folders",
    )
    parser.add_argument("--course", help="One exact release folder name (default: all)")
    parser.add_argument(
        "--recover-to",
        type=Path,
        help="Make a separate reading copy in a new directory, repairing dashboard links",
    )
    parser.add_argument(
        "--correct-action",
        action="store_true",
        help="Include six reviewed College 101 Action renders in a separate --recover-to copy",
    )
    parser.add_argument(
        "--link-lessons",
        action="store_true",
        help="Check all HTML links and rebase lesson links in a separate --recover-to copy",
    )
    args = parser.parse_args()
    try:
        reports = check_restore(
            SOFTWARE.parent,
            args.root,
            course=args.course,
            recover_to=args.recover_to,
            correct_action=args.correct_action,
            link_lessons=args.link_lessons,
        )
    except (ValueError, OSError) as error:
        parser.error(str(error))
    key = "reading_copy" if args.recover_to else "original"
    print(json.dumps(reports, indent=2))
    return int(any(report[key]["broken"] for report in reports))


if __name__ == "__main__":
    raise SystemExit(main())
