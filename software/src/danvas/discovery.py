"""Course discovery and module scanning for Danvas.

Reads the ``COURSE_REGISTRY`` from ``batch_processing.config`` when
available; otherwise falls back to directory scanning within the
``course_development/`` tree.
"""

from pathlib import Path
from typing import Any, Dict, List, Optional

try:
    from ..batch_processing.logging_config import get_logger
except Exception:
    import logging

    def get_logger(name: str = "danvas") -> logging.Logger:
        """Fallback logger factory."""
        _logger = logging.getLogger(name)
        if not _logger.handlers:
            handler = logging.StreamHandler()
            handler.setFormatter(logging.Formatter("%(levelname)s | %(name)s | %(message)s"))
            _logger.addHandler(handler)
            _logger.setLevel(logging.INFO)
        return _logger


logger = get_logger("danvas.discovery")


# ──────────────────────────────────────────────────────────────────────────────
# Course discovery
# ──────────────────────────────────────────────────────────────────────────────


def discover_courses(repo_root: Path) -> List[Dict[str, Any]]:
    """Discover courses from the repository's ``course_development/`` tree.

    Reads the ``COURSE_REGISTRY`` from ``batch_processing.config`` when
    available; otherwise falls back to directory scanning.

    The registry stores each course's path in ``rel_path`` (relative to
    ``repo_root``) and its display title in ``display_name``.

    Args:
        repo_root: Root of the courses repository.

    Returns:
        List of dicts, each with at least ``id``, ``title``, ``path``, and
        ``module_count``.
    """
    courses: List[Dict[str, Any]] = []

    # Try the registry first
    registry: Optional[Dict[str, Dict[str, Any]]] = None
    try:
        from ..batch_processing import config as bp_config

        registry = getattr(bp_config, "COURSE_REGISTRY", None)
    except Exception:
        pass

    dev_root = repo_root / "course_development"
    if not dev_root.exists():
        logger.warning("course_development/ not found at %s", repo_root)
        return courses

    if registry:
        for cid, reg in registry.items():
            # Use rel_path (e.g. "course_development/active_inference_101")
            rel_path = reg.get("rel_path", "")
            if rel_path:
                course_dir = repo_root / rel_path
            else:
                # Legacy fallback: try dir_name, then course id
                course_dir = dev_root / reg.get("dir_name", cid)

            if not course_dir.is_dir():
                continue

            modules = _count_modules(course_dir, cid)
            courses.append(
                {
                    "id": cid,
                    "title": reg.get(
                        "display_name", reg.get("title", cid.replace("_", " ").title())
                    ),
                    "path": str(course_dir),
                    "module_count": modules,
                    "description": reg.get("description", ""),
                }
            )

    # Fallback: if the registry import failed or produced no results
    # (e.g. paths don't match this repo_root), scan the directory directly.
    if not courses:
        for child in sorted(dev_root.iterdir()):
            if child.is_dir() and not child.name.startswith("."):
                modules = _count_modules(child)
                courses.append(
                    {
                        "id": child.name,
                        "title": child.name.replace("_", " ").title(),
                        "path": str(child),
                        "module_count": modules,
                        "description": "",
                    }
                )

    logger.info("Discovered %d courses", len(courses))
    return courses


def get_course_by_id(course_id: str, repo_root: Path) -> Optional[Dict[str, Any]]:
    """Return a single course dict, or ``None``."""
    for c in discover_courses(repo_root):
        if c["id"] == course_id:
            return c
    return None


# ──────────────────────────────────────────────────────────────────────────────
# Module scanning
# ──────────────────────────────────────────────────────────────────────────────


def _module_paths(course_path: Path, course_id: Optional[str] = None) -> List[Path]:
    """Share the registry's unit, module and legacy directory rules with publishing."""
    if not course_path.is_dir():
        return []
    try:
        from ..batch_processing.utils import find_modules_for_course
    except ImportError:
        # Standalone Danvas installations can still browse flat courses.
        return sorted(
            child
            for child in course_path.iterdir()
            if child.is_dir() and child.name.partition("_")[0].isdigit()
        )
    return find_modules_for_course(course_path, course_id)


def get_course_modules(course_path: Path, course_id: Optional[str] = None) -> List[Dict[str, Any]]:
    """List modules in unit order, with unique numeric routes across repeated topics.

    Flat courses keep the authored number in their URL. Nested courses use
    the course-wide position for routing and retain the local number and
    unit directory separately.
    """
    modules: List[Dict[str, Any]] = []
    for position, child in enumerate(_module_paths(course_path, course_id), start=1):
        unit = None if child.parent in (course_path, course_path / "course") else child.parent.name
        if child.name.startswith("module-"):
            number, _, topic = child.name.removeprefix("module-").partition("-")
        else:
            number, _, topic = child.name.partition("_")
        local_number = int(number)
        name = (topic or child.name).replace("_", " ").replace("-", " ").title()
        if unit:
            prefix, _, label = unit.partition("_")
            unit_title = (label if prefix.isdigit() and label else unit).replace("_", " ").title()
            name = f"{unit_title} · {name}"
        modules.append(
            {
                "number": position if unit else local_number,
                "module_number": local_number,
                "unit": unit,
                "name": name,
                "path": str(child),
                "dir_name": child.name,
                "files": sorted(f.name for f in child.iterdir() if f.is_file()),
            }
        )
    modules.sort(key=lambda m: m["number"])
    return modules


def _count_modules(course_dir: Path, course_id: Optional[str] = None) -> int:
    """Count the same paths used by the browser without reading every file."""
    return len(_module_paths(course_dir, course_id))
