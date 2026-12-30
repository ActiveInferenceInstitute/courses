"""Main functions for Canvas integration."""

from pathlib import Path
from typing import Any, Dict, List, cast
from unicodedata import normalize

import requests  # type: ignore[import-untyped]

from . import config
from .utils import (
    get_canvas_api_url,
    get_file_mime_type,
    make_canvas_request,
    validate_file_size,
)
from ..file_validation.main import iter_module_files, validate_module_files


def _upload_plan(module_dir: Path) -> dict[Path, Path]:
    """Map authored files to unique, course-relative Canvas file paths."""
    resolved = module_dir.resolve()
    root = next((p for p in resolved.parents if p.name == "course_development"), None)
    if root is not None:
        folder = resolved.relative_to(root)
    elif resolved.name.startswith("module-"):
        # Preserve the legacy flat layout outside the registered source tree.
        folder = Path(resolved.name)
    else:
        folder = Path(resolved.parent.name) / resolved.name

    plan: dict[Path, Path] = {}
    seen: dict[str, Path] = {}
    for path in iter_module_files(module_dir):
        destination = folder / path.relative_to(module_dir)
        key = normalize("NFC", destination.as_posix()).casefold()
        if key in seen:
            raise ValueError(f"Conflicting Canvas destinations for {seen[key]} and {path}")
        seen[key] = path
        plan[path] = destination
    return plan


def upload_module_to_canvas(
    module_path: str, course_id: str, api_key: str, domain: str = "canvas.instructure.com"
) -> Dict[str, Any]:
    """Upload module materials to Canvas LMS.

    Args:
        module_path: Path to module directory
        course_id: Canvas course ID
        api_key: Canvas API key
        domain: Canvas domain (default: "canvas.instructure.com")

    Returns:
        Dictionary with upload results

    Raises:
        ValueError: If module path is invalid
        requests.RequestException: If API request fails
    """
    module_dir = Path(module_path)

    if not module_dir.is_dir():
        raise ValueError(f"Module path does not exist: {module_path}")

    # Validate module structure first
    validation = validate_module_files(module_path)
    if not validation["valid"]:
        raise ValueError(f"Module structure is invalid: {validation}")

    results: Dict[str, Any] = {
        "uploaded_files": [],
        "failed_files": [],
        "errors": [],
    }

    # Resolve every destination before issuing the first request.
    for file_path, destination in _upload_plan(module_dir).items():
        try:
            if not validate_file_size(file_path):
                results["failed_files"].append(str(file_path))
                results["errors"].append(f"File too large: {file_path.name}")
                continue

            upload_result = _upload_file_to_canvas(
                file_path, destination, course_id, api_key, domain
            )
            results["uploaded_files"].append(
                {
                    "file": str(file_path),
                    "canvas_url": upload_result.get("url", ""),
                    "destination": destination.as_posix(),
                    "canvas_name": upload_result.get("display_name", upload_result.get("filename")),
                }
            )
        except (requests.ConnectionError, requests.Timeout):
            raise
        except Exception as e:
            results["failed_files"].append(str(file_path))
            results["errors"].append(f"Error uploading {file_path.name}: {e}")

    return results


def validate_upload_readiness(module_path: str) -> List[str]:
    """Validate module is ready for Canvas upload.

    Args:
        module_path: Path to module directory

    Returns:
        List of validation issues (empty if ready)
    """
    issues = []

    module_dir = Path(module_path)
    if not module_dir.is_dir():
        issues.append(f"Module path does not exist: {module_path}")
        return issues

    # Validate module structure
    validation = validate_module_files(module_path)
    if not validation["valid"]:
        if validation.get("missing_files"):
            issues.append(f"Missing required files: {validation['missing_files']}")
        if validation.get("missing_directories"):
            issues.append(f"Missing required directories: {validation['missing_directories']}")
        if validation.get("naming_violations"):
            issues.append(f"File naming violations: {validation['naming_violations']}")
        if validation.get("invalid_extensions"):
            issues.append(f"Invalid file extensions: {validation['invalid_extensions']}")

    try:
        plan = _upload_plan(module_dir)
    except ValueError as exc:
        issues.append(str(exc))
        return issues
    for file_path in plan:
        if not validate_file_size(file_path):
            issues.append(f"File too large: {file_path}")

    return issues


def sync_module_structure(
    module_path: str, canvas_course_id: str, api_key: str, domain: str = "canvas.instructure.com"
) -> Dict[str, Any]:
    """Sync module structure with Canvas course.

    Args:
        module_path: Path to module directory
        canvas_course_id: Canvas course ID
        api_key: Canvas API key
        domain: Canvas domain (default: "canvas.instructure.com")

    Returns:
        Dictionary with sync results

    Raises:
        ValueError: If module path is invalid
        requests.RequestException: If API request fails
    """
    module_dir = Path(module_path)

    if not module_dir.is_dir():
        raise ValueError(f"Module path does not exist: {module_path}")

    # This is similar to upload_module_to_canvas but focuses on structure
    # For now, we'll use the upload function
    return upload_module_to_canvas(module_path, canvas_course_id, api_key, domain)


def _upload_parameters(file_path: Path, destination: Path) -> dict[str, str | int]:
    """Use Canvas's full folder path and retain existing remote files on a repeat."""
    return {
        "name": destination.name,
        "parent_folder_path": destination.parent.as_posix(),
        "on_duplicate": "rename",
        "size": file_path.stat().st_size,
        "content_type": get_file_mime_type(file_path),
    }


def _upload_file_to_canvas(
    file_path: Path, destination: Path, course_id: str, api_key: str, domain: str
) -> Dict[str, Any]:
    """Ask Canvas to resolve the full path, then send its form fields and the file."""
    url = get_canvas_api_url(domain, config.ENDPOINTS["upload_file"], course_id=course_id)
    params = _upload_parameters(file_path, destination)
    response = make_canvas_request("POST", url, api_key, data=params)
    upload_data = response.json()

    # The storage service receives the supplied upload fields, never our API key.
    with file_path.open("rb") as stream:
        files = {"file": (destination.name, stream, get_file_mime_type(file_path))}
        upload_response = requests.post(
            upload_data["upload_url"], data=upload_data["upload_params"], files=files
        )

    upload_response.raise_for_status()
    return cast(Dict[str, Any], upload_response.json())
