"""Tests for course_generator main CLI and orchestration."""

import pytest
from src.course_generator.config import ALL_CURRICULA
from src.course_generator.main import main, generate, list_curricula, validate
from src.course_generator.utils import validate_structure


class TestListCurricula:
    """Tests for list_curricula function."""

    def test_returns_all_eight(self):
        """Test that list_curricula returns all 8 curricula."""
        result = list_curricula()
        assert len(result) == 8

    def test_entries_have_required_fields(self):
        """Test that each entry has the expected fields."""
        result = list_curricula()
        for entry in result:
            assert "id" in entry
            assert "title" in entry
            assert "audience" in entry
            assert "total_files" in entry
            assert "type" in entry

    def test_types_are_valid(self):
        """Test type values are age-level or domain."""
        result = list_curricula()
        types = {e["type"] for e in result}
        assert types == {"age-level", "domain"}

    def test_five_age_level(self):
        """Test there are 5 age-level curricula."""
        result = list_curricula()
        age = [e for e in result if e["type"] == "age-level"]
        assert len(age) == 5

    def test_three_domain(self):
        """Test there are 3 domain curricula."""
        result = list_curricula()
        domain = [e for e in result if e["type"] == "domain"]
        assert len(domain) == 3


class TestGenerate:
    """Tests for the generate function."""

    def test_generate_single(self, tmp_path):
        """Test generating a single curriculum."""
        stats = generate("active_inference_es", output_dir=tmp_path)
        assert stats["files_created"] > 0
        assert (tmp_path / "active_inference_es" / "README.md").exists()

    def test_generate_unknown_raises(self, tmp_path):
        """Test that unknown ID raises KeyError."""
        with pytest.raises(KeyError, match="Unknown curriculum"):
            generate("nonexistent_curriculum", output_dir=tmp_path)


class TestValidate:
    """Tests for the validate function."""

    def test_optional_manifest_and_explicit_custom_layout(self, tmp_path):
        """One-argument validation uses the real schema, never an empty default."""
        root = tmp_path / "active_inference_es"
        root.mkdir()
        (root / "README.md").touch()
        result = validate_structure(root)
        assert result == validate_structure(root, None) == validate(str(root))
        assert result["present"] == ["README.md"]
        assert len(result["missing"]) == ALL_CURRICULA[root.name].total_files - 1
        with pytest.raises(ValueError, match="Unknown curriculum"):
            validate_structure(tmp_path)
        (tmp_path / "custom.md").touch()
        assert validate_structure(tmp_path, ["custom.md"]) == {
            "present": ["custom.md"],
            "missing": [],
            "extra": [f"{root.name}/README.md"],
        }

    def test_validate_empty_and_unknown_directories(self, tmp_path):
        """An empty recognized curriculum reports every missing path and fails the CLI."""
        config = ALL_CURRICULA["active_inference_es"]
        empty = tmp_path / config.id
        empty.mkdir()
        result = validate(str(empty))
        assert result["present"] == []
        assert len(result["missing"]) == config.total_files
        assert main(["validate", str(empty)]) == 1
        assert "error" in validate(str(tmp_path))
        assert main(["validate", str(tmp_path)]) == 1

    def test_validate_generated_tree_then_remove_files(self, tmp_path):
        """Check every layer of the scaffold, even under a hidden parent directory."""
        config = ALL_CURRICULA["active_inference_101"]
        output = tmp_path / ".build"
        stats = generate(config.id, output_dir=output)
        curriculum = output / config.id
        result = validate(str(curriculum))
        assert result["missing"] == result["extra"] == []
        assert len(result["present"]) == stats["files_created"] == config.total_files
        assert main(["validate", str(curriculum)]) == 0

        course = config.courses[-1]
        missing = [
            "OVERVIEW.md",
            "resources/glossary.md",
            f"{course.dir_name}/syllabus.md",
            f"{course.dir_name}/{course.modules[-1].dir_name}/lab.md",
        ]
        for name in missing:
            (curriculum / name).unlink()
        (curriculum / "notes.md").touch()
        result = validate(str(curriculum))
        assert result["missing"] == sorted(missing)
        assert result["extra"] == ["notes.md"]
        assert main(["validate", str(curriculum)]) == 1

    def test_validate_nonexistent_dir(self):
        """Test validate on non-existent directory."""
        result = validate("/nonexistent/path")
        assert "error" in result


class TestMainCLI:
    """Tests for the main CLI function."""

    def test_list_command(self):
        """Test 'list' command returns 0."""
        exit_code = main(["list"])
        assert exit_code == 0

    def test_generate_command(self, tmp_path):
        """Test 'generate' command for a single curriculum."""
        exit_code = main(
            [
                "generate",
                "active_inference_es",
                "--output",
                str(tmp_path),
            ]
        )
        assert exit_code == 0
        assert (tmp_path / "active_inference_es").is_dir()

    def test_validate_command_nonexistent(self):
        """Test 'validate' on non-existent dir returns 1."""
        exit_code = main(["validate", "/nonexistent/path"])
        assert exit_code == 1

    def test_no_command(self):
        """Test running without a command returns 1."""
        exit_code = main([])
        assert exit_code == 1
