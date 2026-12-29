"""Main functions for file validation."""

import os
from collections.abc import Iterator
from pathlib import Path
from typing import Any, Dict, List

from . import config
from .utils import (
    check_required_directories_exist,
    check_required_files_exist,
    is_kebab_case,
    is_valid_extension,
    validate_assignment_name,
    validate_lab_name,
    validate_lecture_name,
    validate_quiz_name,
    validate_study_guide_name,
)


def iter_module_files(module_dir: Path) -> Iterator[Path]:
    """Yield the same authored files for validation, size checks and Canvas upload."""
    for root, dirs, files in os.walk(module_dir):
        dirs[:] = sorted(d for d in dirs if d not in {"output", "published"})
        for name in sorted(files):
            path = Path(root) / name
            if name != ".gitkeep" and not path.is_symlink() and path.is_file():
                yield path


def _standard_name(relative: Path) -> bool:
    """Allow module guides, current root materials and the GNN model examples."""
    return (
        relative.name in config.REQUIRED_FILES
        or (len(relative.parts) == 1 and relative.name in config.MATERIAL_TYPES)
        or (
            relative.parent == Path("models")
            and config.MODEL_NAME.fullmatch(relative.name) is not None
        )
    )


def validate_module_files(module_path: str) -> Dict[str, Any]:
    """Validate files in a module directory.

    Args:
        module_path: Path to module directory

    Returns:
        Dictionary with validation results including:
        - valid: bool indicating if module is valid
        - missing_files: List of missing required files
        - missing_directories: List of missing required directories
        - naming_violations: List of files with naming violations
        - invalid_extensions: List of files with invalid extensions
    """
    module_dir = Path(module_path)

    if not module_dir.is_dir():
        return {
            "valid": False,
            "missing_files": [],
            "missing_directories": [],
            "naming_violations": [],
            "invalid_extensions": [],
            "error": f"Module path does not exist: {module_path}",
        }

    missing_files = check_required_files_exist(module_dir)
    missing_directories = check_required_directories_exist(module_dir)

    naming_violations = []
    invalid_extensions = []

    for file_path in iter_module_files(module_dir):
        relative = file_path.relative_to(module_dir)
        if _standard_name(relative):
            continue
        if not is_valid_extension(file_path):
            invalid_extensions.append(str(relative))
        if "assignments" in relative.parts:
            if not validate_assignment_name(file_path.name):
                naming_violations.append(str(relative))
        elif file_path.suffix.lower() in {".md", ".pdf", ".pptx", ".docx"}:
            if not (
                validate_lecture_name(file_path.name)
                or validate_lab_name(file_path.name)
                or validate_study_guide_name(file_path.name)
                or validate_quiz_name(file_path.name)
                or (len(relative.parts) > 1 and is_kebab_case(file_path.stem))
            ):
                naming_violations.append(str(relative))

    valid = (
        len(missing_files) == 0
        and len(missing_directories) == 0
        and len(naming_violations) == 0
        and len(invalid_extensions) == 0
    )

    return {
        "valid": valid,
        "missing_files": missing_files,
        "missing_directories": missing_directories,
        "naming_violations": naming_violations,
        "invalid_extensions": invalid_extensions,
    }


def check_naming_conventions(directory: str) -> List[str]:
    """Check file naming convention compliance.

    Args:
        directory: Directory to check

    Returns:
        List of files with naming convention violations
    """
    dir_path = Path(directory)

    if not dir_path.exists():
        return []

    violations = []

    for file_path in iter_module_files(dir_path):
        relative = file_path.relative_to(dir_path)
        if _standard_name(relative):
            continue
        if not is_kebab_case(file_path.stem) or (
            "assignments" in relative.parts and not validate_assignment_name(file_path.name)
        ):
            violations.append(str(relative))

    return violations


def verify_required_structure(module_path: str) -> bool:
    """Verify module has required folder structure.

    Args:
        module_path: Path to module directory

    Returns:
        True if structure is complete, False otherwise
    """
    module_dir = Path(module_path)

    if not module_dir.is_dir():
        return False

    missing_files = check_required_files_exist(module_dir)
    missing_directories = check_required_directories_exist(module_dir)

    return len(missing_files) == 0 and len(missing_directories) == 0


def validate_course_structure(course_path: str) -> Dict[str, Any]:
    """Validate entire course structure.

    Args:
        course_path: Path to course directory

    Returns:
        Dictionary with validation results:
        - valid: bool indicating if course is valid
        - modules: List of module validation results
        - total_modules: Total number of modules
        - valid_modules: Number of valid modules
        - issues: List of course-level issues
    """
    course_dir = Path(course_path)

    if not course_dir.is_dir():
        return {
            "valid": False,
            "modules": [],
            "total_modules": 0,
            "valid_modules": 0,
            "issues": [f"Course path does not exist: {course_path}"],
        }

    from ..batch_processing.utils import find_modules_for_course

    modules: List[Dict[str, Any]] = []
    issues: List[str] = []
    module_dirs = find_modules_for_course(course_dir)
    if not module_dirs:
        issues.append("No modules found in course directory")

    for module_dir in module_dirs:
        module_validation = validate_module_files(str(module_dir))
        modules.append(
            {
                "module_path": str(module_dir),
                "module_name": module_dir.name,
                "validation": module_validation,
            }
        )

        if not module_validation["valid"]:
            issues.append(f"Module {module_dir.relative_to(course_dir)} has validation issues")

    valid_modules = sum(1 for m in modules if m["validation"]["valid"])

    return {
        "valid": len(issues) == 0,
        "modules": modules,
        "total_modules": len(modules),
        "valid_modules": valid_modules,
        "issues": issues,
    }


def get_validation_report(module_path: str) -> Dict[str, Any]:
    """Get detailed validation report for a module.

    Args:
        module_path: Path to module directory

    Returns:
        Dictionary with detailed validation report:
        - module_path: Path to module
        - is_valid: Overall validity
        - structure_valid: Structure validity
        - files_valid: Files validity
        - naming_valid: Naming conventions validity
        - details: Detailed breakdown
        - recommendations: List of recommendations
    """
    module_dir = Path(module_path)

    if not module_dir.is_dir():
        return {
            "module_path": module_path,
            "is_valid": False,
            "structure_valid": False,
            "files_valid": False,
            "naming_valid": False,
            "details": {"error": "Module path does not exist"},
            "recommendations": ["Create module directory"],
        }

    validation = validate_module_files(module_path)
    structure_valid = verify_required_structure(module_path)
    naming_violations = sorted(
        set(validation.get("naming_violations", [])) | set(check_naming_conventions(module_path))
    )

    details = {
        "missing_files": validation.get("missing_files", []),
        "missing_directories": validation.get("missing_directories", []),
        "naming_violations": validation.get("naming_violations", []),
        "invalid_extensions": validation.get("invalid_extensions", []),
        "naming_check_violations": naming_violations,
    }

    recommendations = []
    if validation.get("missing_files"):
        recommendations.append(f"Add missing files: {', '.join(validation['missing_files'])}")
    if validation.get("missing_directories"):
        recommendations.append(
            f"Create missing directories: {', '.join(validation['missing_directories'])}"
        )
    if validation.get("invalid_extensions"):
        recommendations.append(
            f"Check file extensions: {', '.join(validation['invalid_extensions'])}"
        )
    if naming_violations:
        recommendations.append(f"Fix naming violations: {len(naming_violations)} files")
    if not recommendations:
        recommendations.append("Module structure is valid")

    return {
        "module_path": module_path,
        "is_valid": validation["valid"] and structure_valid and len(naming_violations) == 0,
        "structure_valid": structure_valid,
        "files_valid": not validation.get("missing_files")
        and not validation.get("invalid_extensions"),
        "naming_valid": len(naming_violations) == 0,
        "details": details,
        "recommendations": recommendations,
    }


def find_missing_materials(module_path: str) -> Dict[str, Any]:
    """Find missing required materials in a module.

    Args:
        module_path: Path to module directory

    Returns:
        Dictionary with missing materials:
        - missing_required: List of missing required files/directories
        - missing_optional: List of missing optional materials
        - suggestions: Suggestions for completing module
    """
    module_dir = Path(module_path)

    if not module_dir.is_dir():
        return {
            "missing_required": [],
            "missing_optional": [],
            "suggestions": ["Module does not exist"],
        }

    validation = validate_module_files(module_path)

    missing_required = []
    missing_required.extend(validation.get("missing_files", []))
    missing_required.extend(validation.get("missing_directories", []))

    # Check for optional materials
    missing_optional = []
    optional_patterns = {
        "lectures": ["module.md", "*lecture*.pdf", "*lecture*.pptx"],
        "lab_protocols": ["*lab*.md", "*lab*.pdf"],
        "study_guides": ["questions.md", "*study-guide*.md", "*study-guide*.pdf"],
        "quizzes": ["*quiz*.md", "*quiz*.pdf"],
    }

    for material_type, patterns in optional_patterns.items():
        found = False
        for pattern in patterns:
            if list(module_dir.glob(pattern)):
                found = True
                break
        if not found:
            missing_optional.append(material_type)

    suggestions = []
    if missing_required:
        suggestions.append("Add required files and directories")
    if missing_optional:
        suggestions.append(f"Consider adding: {', '.join(missing_optional)}")

    return {
        "missing_required": missing_required,
        "missing_optional": missing_optional,
        "suggestions": suggestions,
    }


def check_file_sizes(module_path: str, max_size: int = 50 * 1024 * 1024) -> List[str]:
    """Check for files that exceed maximum size.

    Args:
        module_path: Path to module directory
        max_size: Maximum file size in bytes (default: 50MB)

    Returns:
        List of files that exceed maximum size
    """
    module_dir = Path(module_path)

    if not module_dir.is_dir():
        return []

    oversized_files = []

    for file_path in iter_module_files(module_dir):
        try:
            if file_path.stat().st_size > max_size:
                oversized_files.append(str(file_path.relative_to(module_dir)))
        except OSError:
            # Skip files that cannot be accessed.
            continue

    return oversized_files
