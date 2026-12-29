"""Retired maintenance command. Never rewrite authored or rendered course materials."""

if __name__ == "__main__":
    raise SystemExit(
        "fix_structural_issues.py has been retired because it overwrote course content. "
        "No files were changed. Run uv run python scripts/scan_modules.py from software/ "
        "to review structural issues."
    )
