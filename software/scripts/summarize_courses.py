#!/usr/bin/env python3
"""Generate 1-page summaries for courses using LLM.

Reads course module content and generates a concise summary of:
- What the course is about
- Target audience
- Key learning outcomes
"""

import argparse
import sys
from pathlib import Path

# Add software/ to path
software_dir = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(software_dir))

from src.batch_processing.config import COURSE_REGISTRY  # noqa: E402
from src.llm import OllamaClient  # noqa: E402
from src.batch_processing.utils import find_modules_for_course  # noqa: E402
from src.content_processing.utils import parse_module  # noqa: E402

DEFAULT_BASE = Path(__file__).resolve().parent.parent.parent / "course_development"

SUMMARY_PROMPT = """
You are an expert curriculum designer.
Analyze the following course modules and write a 1-PAGE summary (Markdown).

Course: {course_name}
Modules:
{module_summaries}

Your summary MUST include:
1. **Course Overview**: What is this course about?
2. **Target Audience**: Who is this for?
3. **What You Will Learn**: Key outcomes.
4. **Structure**: Brief mention of the progression.

Keep it engaging and professional.
"""


def get_course_modules(base: Path, course_key: str) -> list[Path]:
    """Select authored modules using the same course layout as publishing."""
    relative = Path(COURSE_REGISTRY[course_key]["rel_path"]).relative_to("course_development")
    return [
        module
        for module in find_modules_for_course(base / relative, course_key)
        if (module / "module.md").is_file()
    ]


def build_summary_prompt(course_key: str, base: Path) -> str:
    """Collect module titles and overviews without contacting the model."""
    modules = get_course_modules(base, course_key)
    if not modules:
        raise ValueError(f"No modules found for {course_key} under {base}")

    module_texts = []
    for module in modules:
        data = parse_module(module)
        title = data.get("title") or module.name
        overview = data.get("overview", "")[:500]
        module_texts.append(f"- Module {module.name}: {title}\n  Overview: {overview}")
    return SUMMARY_PROMPT.format(
        course_name=COURSE_REGISTRY[course_key]["display_name"],
        module_summaries="\n".join(module_texts),
    )


def generate_summary(course_key: str, base: Path, client: OllamaClient, output_dir: Path) -> bool:
    print(f"Summarizing {course_key}...")
    try:
        summary = client.generate(build_summary_prompt(course_key, base))
        if not isinstance(summary, str) or not summary.strip():
            raise ValueError("The model returned no summary")
        output_dir.mkdir(parents=True, exist_ok=True)
        out_file = output_dir / f"{course_key}_summary.md"
        out_file.write_text(summary, encoding="utf-8")
        print(f"Saved summary to {out_file}")
        return True
    except Exception as e:
        print(f"Error generating summary: {e}", file=sys.stderr)
        return False


def parse_args(argv=None):
    parser = argparse.ArgumentParser(description="Generate 1-page course summaries via LLM")
    parser.add_argument(
        "--course",
        choices=list(COURSE_REGISTRY.keys()) + ["all"],
        required=True,
        help="Target course or 'all'",
    )
    parser.add_argument("--base", type=Path, default=DEFAULT_BASE)
    parser.add_argument("--output", type=Path, default=Path("published/summaries"))
    parser.add_argument("--model", help="Ollama model override")
    return parser.parse_args(argv)


def main(argv=None) -> int:
    args = parse_args(argv)

    client = OllamaClient(model=args.model) if args.model else OllamaClient()

    if not client.is_available():
        print("Error: Ollama is not available. Please run 'ollama serve'.")
        return 1

    courses = [args.course] if args.course != "all" else list(COURSE_REGISTRY.keys())

    results = [generate_summary(course, args.base, client, args.output) for course in courses]
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main())
