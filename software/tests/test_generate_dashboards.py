import importlib.util
import re
import sys
from pathlib import Path
import pytest

# Add project root to sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

# Load the script
SCRIPT_PATH = PROJECT_ROOT / "scripts" / "generate_dashboards.py"
spec = importlib.util.spec_from_file_location("generate_dashboards", SCRIPT_PATH)
generate_dashboards = importlib.util.module_from_spec(spec)
sys.modules["generate_dashboards"] = generate_dashboards
spec.loader.exec_module(generate_dashboards)


@pytest.fixture
def script():
    return generate_dashboards


@pytest.fixture
def course_structure(temp_dir):
    """Create a mock course structure."""
    base = temp_dir / "course_development"
    base.mkdir()

    # ai-philosophy (Core/Flat)
    course_dir = base / "active_inference" / "01_philosophy"
    course_dir.mkdir(parents=True)
    module_dir = course_dir / "01_intro"
    module_dir.mkdir()

    (module_dir / "module.md").write_text(
        "# Intro to Active Inference\n\n## Overview\nOverview here.\n\n## Key Concepts\n- **Concept A** - Description A\n\n## Learning Objectives\n1. Objective A\n",
        encoding="utf-8",
    )
    (module_dir / "practice_quiz.md").write_text(
        "# Practice Quiz\n\n**1.** Question?\nA) Answer A\nB) Answer B\nC) Answer C\nD) Answer D\n",
        encoding="utf-8",
    )

    return base


class TestGenerateDashboards:
    def test_parse_args(self, script, course_structure):
        args = script.parse_args(
            ["--base", str(course_structure), "--course", "ai-philosophy", "--dry-run"]
        )
        assert args.base == course_structure
        assert args.course == "ai-philosophy"
        assert args.dry_run is True

    def test_main_dry_run(self, script, course_structure, capsys):
        script.main(["--base", str(course_structure), "--dry-run", "--include-core"])

        captured = capsys.readouterr()
        # Should find our mock ai-philosophy module
        assert "Would generate" in captured.out
        assert "active_inference/01_philosophy/01_intro/dashboard.html" in captured.out

        # Verify no file written
        db_path = (
            course_structure / "active_inference" / "01_philosophy" / "01_intro" / "dashboard.html"
        )
        assert not db_path.exists()

    def test_main_execution(self, script, course_structure, capsys):
        script.main(["--base", str(course_structure), "--include-core"])

        captured = capsys.readouterr()
        assert "Generated:" in captured.out

        db_path = (
            course_structure / "active_inference" / "01_philosophy" / "01_intro" / "dashboard.html"
        )
        assert db_path.exists()

        html = db_path.read_text("utf-8")
        assert "Intro to Active Inference" in html
        assert "Concept A" in html
        assert "Active Inference: Philosophy" in html
        assert "Core" in html

    def test_default_includes_every_non_core_course(self, script, tmp_path):
        """Only the consolidated core and its individual tracks require opt-in."""
        base = tmp_path / "course_development"
        core_ids = {"ai-philosophy", "ai-cognitive-science", "ai-math", "ai-computer-science"}
        paths = {}
        for course_id, meta in script.COURSE_REGISTRY.items():
            if course_id == "active-inference":
                continue  # Covered by its four registered tracks.
            course = tmp_path / meta["rel_path"]
            if meta.get("unit_glob"):
                course /= "01_foundations"
            module = course / "01_systems"
            module.mkdir(parents=True)
            (module / "module.md").write_text("# Systems\n", encoding="utf-8")
            paths[course_id] = module / "dashboard.html"

        script.main(["--base", str(base)])
        assert {key for key, page in paths.items() if not page.is_file()} == core_ids
        script.main(["--base", str(base), "--course", "active-inference", "--include-core"])
        assert all(page.is_file() for page in paths.values())

    def test_only_modules_and_explicit_replacement(self, script, tmp_path):
        """Unit introductions, custom pages and rendered copies survive publishing."""
        base = tmp_path / "course_development"
        unit = base / "domains" / "active_inference_inventions" / "01_invention_foundations"
        custom = unit / "01_systems"
        missing = unit / "02_agents"
        rendered = custom / "output" / "01_systems"
        for directory in (custom, missing, rendered):
            directory.mkdir(parents=True)
        for directory in (unit, custom, missing, rendered):
            (directory / "module.md").write_text("# A new invention\n", encoding="utf-8")
        section_page = unit / "dashboard.html"
        module_page = custom / "dashboard.html"
        section_page.write_bytes(b"<nav>Section resources</nav>")
        module_page.write_bytes(b"<script>trackProgress()</script>")
        args = ["--base", str(base), "--course", "ai-inventions"]
        assert script.main(["--base", str(base)]) == 0
        assert "#10b981" in (missing / "dashboard.html").read_text(encoding="utf-8")
        assert script.main([*args, "--overwrite", "--dry-run"]) == 0
        assert module_page.read_bytes() == b"<script>trackProgress()</script>"
        assert script.main([*args, "--overwrite"]) == 0
        assert "A new invention" in module_page.read_text(encoding="utf-8")
        assert section_page.read_bytes() == b"<nav>Section resources</nav>"
        assert not (rendered / "dashboard.html").exists()
        section_page.unlink()
        assert script.main(args) == 0
        assert not section_page.exists()

    def test_theme_lookup(self, script):
        # ai-philosophy should have its specific theme
        theme = script.get_theme("ai-philosophy")
        assert theme["accent"] == "#38bdf8"

        # ai-101 should have its specific theme
        theme_101 = script.get_theme("ai-101")
        assert theme_101["accent"] == "#22d3ee"

        # Unknown should use default
        theme_unk = script.get_theme("unknown-course")
        assert theme_unk == script.DEFAULT_THEME

    def test_course_filter(self, script, course_structure, capsys):
        # Create another course
        other = course_structure / "courses" / "other" / "01_mod"
        other.mkdir(parents=True)
        (other / "module.md").write_text("# Other", "utf-8")

        script.main(
            [
                "--base",
                str(course_structure),
                "--course",
                "ai-philosophy",
                "--dry-run",
                "--include-core",
            ]
        )

        captured = capsys.readouterr()
        assert "active_inference/01_philosophy" in captured.out
        assert "courses/other" not in captured.out

    def test_module_with_only_a_lecture(self, script, temp_dir):
        base = temp_dir / "course_development"
        module_dir = base / "youtube" / "talks" / "01_talk"
        module_dir.mkdir(parents=True)
        (module_dir / "module.md").write_text("# A talk\n\nTranscript text.\n", encoding="utf-8")

        html = script.generate_dashboard_html(module_dir, base)

        assert '<a href="module.md">Lecture</a>' in html
        for name in ("questions.md", "practice_quiz.md", "lab.md"):
            assert name not in html
        assert "Self-Assessment Quiz" not in html
        assert "coming soon" not in html
        assert "__" not in html.replace("__proto__", "")

    def test_committed_dashboards_link_to_existing_files(self):
        course_root = PROJECT_ROOT.parent / "course_development"
        dashboards = [p for p in course_root.rglob("dashboard.html") if "output" not in p.parts]
        assert dashboards
        missing = [
            f"{page.relative_to(course_root)}: {target}"
            for page in dashboards
            for target in re.findall(r'<a [^>]*href="([^"#:]+)"', page.read_text(encoding="utf-8"))
            if not (page.parent / target).is_file()
        ]
        assert missing == []
