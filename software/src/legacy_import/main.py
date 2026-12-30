"""Core business logic for legacy material import."""

import logging
import re
import shutil
from dataclasses import dataclass
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Dict, Any

from ..batch_processing.utils import require_contained
from .config import (
    EXCLUDED_MD_FILES,
    QUESTION_FILE_PATTERN,
    SLIDE_FILE_PATTERN,
    get_chapter_to_module_mapping,
)
from .utils import (
    extract_chapter_number,
    ensure_module_exists,
    create_comprehension_questions,
)

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class _Material:
    source: Path
    destination: Path
    chapter: int
    module: int
    kind: str

    @property
    def group(self) -> str:
        return "questions" if self.kind == "questions" else "slides"


def _check_destination(path: Path, root: Path) -> None:
    """Reject aliases, occupied names and paths blocked by a non-directory."""
    require_contained(path, root)
    if path.exists():
        raise FileExistsError(f"Refusing to overwrite {path}")
    for parent in path.parents:
        if parent.exists() and not parent.is_dir():
            raise NotADirectoryError(f"Expected a directory at {parent}")
        if parent == root:
            break


def _write_material(item: _Material, course_root: Path) -> None:
    """Stage a complete file, then publish it only if its name is still free."""
    _check_destination(item.destination, course_root)
    with TemporaryDirectory(dir=course_root) as staging:
        temporary = Path(staging) / item.destination.name
        if item.kind == "questions":
            from src.format_conversion.utils import convert_docx_to_markdown

            temporary.write_text(convert_docx_to_markdown(item.source), encoding="utf-8")
        else:
            shutil.copy2(item.source, temporary)

        module = ensure_module_exists(course_root, item.module, dry_run=False)
        if item.kind == "questions":
            create_comprehension_questions(module, item.module, dry_run=False)
        item.destination.parent.mkdir(parents=True, exist_ok=True)
        # Unlike replace(), linking the staged file fails if the name appeared
        # after preflight. Closing the staging directory removes its other link.
        item.destination.hardlink_to(temporary)


def _record_error(result: Dict[str, Any], source: Path, error: Exception) -> None:
    logger.error("Error processing %s: %s", source.name, error)
    result["errors"].append({"file": source.name, "error": str(error)})
    result["summary"]["errors"] += 1


def process_legacy_materials(
    course_root: Path,
    *,
    questions: Path | None = None,
    slides: tuple[Path, Path] | None = None,
    dry_run: bool,
) -> dict[str, Dict[str, Any]]:
    """Preflight every selected destination before creating any files or modules."""
    results: dict[str, Dict[str, Any]] = {}
    sources: list[tuple[Path, str]] = []
    if questions is not None:
        results["questions"] = {
            "processed": [],
            "skipped": [],
            "errors": [],
            "summary": {"converted": 0, "skipped": 0, "errors": 0, "modules_created": 0},
        }
        sources.append((questions, "questions"))
    if slides is not None:
        results["slides"] = {
            "processed": [],
            "skipped": [],
            "errors": [],
            "summary": {"copied": 0, "skipped": 0, "errors": 0},
        }
        sources.extend([(slides[0], "full"), (slides[1], "notes")])

    mapping = get_chapter_to_module_mapping()
    plan: dict[Path, _Material] = {}
    for directory, kind in sources:
        is_docx = kind == "questions"
        result = results["questions" if is_docx else "slides"]
        pattern = QUESTION_FILE_PATTERN if is_docx else SLIDE_FILE_PATTERN
        for source in sorted(directory.glob(pattern)):
            try:
                if source.is_symlink() or not source.is_file():
                    raise ValueError(f"Expected a regular input file at {source}")
                chapter = extract_chapter_number(source.name)
                if chapter not in mapping:
                    reason = f"Chapter {chapter} not in mapping"
                    logger.warning("Skipping %s: %s", source.name, reason)
                    result["skipped"].append({"file": source.name, "reason": reason})
                    result["summary"]["skipped"] += 1
                    continue

                number = mapping[chapter]
                module = course_root / "course" / f"module-{number}"
                if is_docx:
                    destination = module / "resources" / f"module-{number}-keys-to-success.md"
                    guide = destination.with_name("comprehension-questions.md")
                    require_contained(guide, course_root)
                    if guide.exists() and not guide.is_file():
                        raise ValueError(f"Expected a file at {guide}")
                else:
                    destination = module / "slides" / f"module-{number}-slides-{kind}.pdf"
                if destination in plan:
                    raise ValueError(
                        f"Same destination as {plan[destination].source}: {destination}"
                    )
                _check_destination(destination, course_root)
                plan[destination] = _Material(source, destination, chapter, number, kind)
            except (OSError, ValueError) as exc:
                _record_error(result, source, exc)

    if any(result["errors"] for result in results.values()):
        return results

    for item in plan.values():
        result = results[item.group]
        is_docx = item.kind == "questions"
        try:
            if dry_run:
                action = "convert" if is_docx else "copy"
                logger.info("[DRY RUN] Would %s: %s -> %s", action, item.source, item.destination)
            else:
                new_module = not item.destination.parent.parent.exists()
                _write_material(item, course_root)
                result["summary"]["converted" if is_docx else "copied"] += 1
                if is_docx and new_module:
                    result["summary"]["modules_created"] += 1
            entry = {
                "source": item.source.name,
                "destination": str(item.destination),
                "chapter": item.chapter,
                "module": item.module,
            }
            if not is_docx:
                entry["type"] = item.kind
            result["processed"].append(entry)
        except Exception as exc:
            _record_error(result, item.source, exc)

    return results


def process_chapter_questions(
    source_dir: Path, course_root: Path, course_dir: Path, dry_run: bool
) -> Dict[str, Any]:
    """Import DOCX questions, retaining the legacy four-argument API.

    As before, course_root determines the module layout. The course_dir
    argument remains available for callers of the original API.
    """
    return process_legacy_materials(course_root, questions=source_dir, dry_run=dry_run)["questions"]


def process_slides(
    slides_full_dir: Path,
    slides_notes_dir: Path,
    course_root: Path,
    dry_run: bool,
) -> Dict[str, Any]:
    """Import full and notes slides after checking both destination sets."""
    return process_legacy_materials(
        course_root, slides=(slides_full_dir, slides_notes_dir), dry_run=dry_run
    )["slides"]


def create_for_upload_files(module_path: Path, module_num: int, dry_run: bool) -> Dict[str, Any]:
    """Create for_upload folder with DOCX and PDF of all markdown files plus slide PDFs.

    Converts markdown resources to PDF and DOCX formats, and copies slide
    PDFs into a for_upload directory for LMS upload.

    Args:
        module_path: Path to module directory
        module_num: Module number
        dry_run: If True, only show what would be created

    Returns:
        Dictionary with processing results containing:
            - processed: List of processed files
            - errors: List of errors encountered
            - summary: Aggregate counts (pdf, docx, slides_copied, errors)
    """
    results: Dict[str, Any] = {
        "processed": [],
        "errors": [],
        "summary": {"pdf": 0, "docx": 0, "slides_copied": 0, "errors": 0},
    }

    for_upload_dir = module_path / "for_upload"

    if dry_run:
        logger.info(f"[DRY RUN] Would create for_upload/ directory for module-{module_num}")
    else:
        for_upload_dir.mkdir(parents=True, exist_ok=True)

    # Find all markdown files in resources directory
    resources_dir = module_path / "resources"
    markdown_files = []
    if resources_dir.exists():
        markdown_files = [f for f in resources_dir.glob("*.md") if f.name not in EXCLUDED_MD_FILES]

    # Process each markdown file
    for md_file in markdown_files:
        base_name = md_file.stem

        if dry_run:
            logger.info(f"[DRY RUN] Would process {md_file.name} -> for_upload/")
            results["processed"].append({"file": md_file.name, "type": "markdown"})
        else:
            try:
                # Generate PDF
                pdf_file = for_upload_dir / f"{base_name}.pdf"
                from src.markdown_to_pdf.main import render_markdown_to_pdf

                logger.debug(f"Generating PDF: {pdf_file.name}")
                render_markdown_to_pdf(str(md_file), str(pdf_file))
                results["summary"]["pdf"] += 1
                results["processed"].append({"file": pdf_file.name, "type": "pdf"})

                # Generate DOCX
                docx_file = for_upload_dir / f"{base_name}.docx"
                from src.format_conversion.main import convert_file

                logger.debug(f"Generating DOCX: {docx_file.name}")
                convert_file(str(md_file), "docx", str(docx_file))
                results["summary"]["docx"] += 1
                results["processed"].append({"file": docx_file.name, "type": "docx"})

            except Exception as e:
                error_msg = f"Error processing {md_file.name}: {e}"
                logger.error(error_msg, exc_info=True)
                results["errors"].append({"file": md_file.name, "error": str(e)})
                results["summary"]["errors"] += 1

    # Copy slide PDFs to for_upload
    slides_dir = module_path / "slides"
    if slides_dir.exists():
        slide_pdfs = list(slides_dir.glob("*.pdf"))
        for slide_pdf in slide_pdfs:
            if dry_run:
                logger.info(f"[DRY RUN] Would copy {slide_pdf.name} -> for_upload/")
                results["processed"].append({"file": slide_pdf.name, "type": "slide"})
            else:
                try:
                    dest_file = for_upload_dir / slide_pdf.name
                    shutil.copy2(slide_pdf, dest_file)
                    logger.debug(f"Copied slide: {dest_file.name}")
                    results["summary"]["slides_copied"] += 1
                    results["processed"].append({"file": dest_file.name, "type": "slide"})
                except Exception as e:
                    error_msg = f"Error copying {slide_pdf.name}: {e}"
                    logger.error(error_msg, exc_info=True)
                    results["errors"].append({"file": slide_pdf.name, "error": str(e)})
                    results["summary"]["errors"] += 1

    return results


def process_for_upload_all_modules(course_dir: Path, dry_run: bool) -> Dict[str, Any]:
    """Process for_upload folders for all modules.

    Iterates over every module directory and creates for_upload content
    for each one.

    Args:
        course_dir: Course directory (e.g., biol-1/course)
        dry_run: If True, only show what would be created

    Returns:
        Dictionary with processing results containing:
            - modules_processed: Count of modules handled
            - modules_errors: Count of modules with errors
            - total_pdf: Total PDFs created
            - total_docx: Total DOCX files created
            - total_slides: Total slides copied
            - errors: List of error details
    """
    results: Dict[str, Any] = {
        "modules_processed": 0,
        "modules_errors": 0,
        "total_pdf": 0,
        "total_docx": 0,
        "total_slides": 0,
        "errors": [],
    }

    # Find all modules
    modules = sorted(
        [d for d in course_dir.iterdir() if d.is_dir() and d.name.startswith("module-")]
    )

    logger.info(f"Processing for_upload folders for {len(modules)} modules")

    for module_path in modules:
        # Extract module number
        match = re.search(r"module-(\d+)", module_path.name)
        if not match:
            continue

        module_num = int(match.group(1))

        try:
            module_results = create_for_upload_files(module_path, module_num, dry_run)
            results["modules_processed"] += 1
            results["total_pdf"] += module_results["summary"]["pdf"]
            results["total_docx"] += module_results["summary"]["docx"]
            results["total_slides"] += module_results["summary"]["slides_copied"]

            if module_results["errors"]:
                results["modules_errors"] += 1
                results["errors"].extend(module_results["errors"])
        except Exception as e:
            error_msg = f"Error processing for_upload for {module_path.name}: {e}"
            logger.error(error_msg, exc_info=True)
            results["modules_errors"] += 1
            results["errors"].append({"module": module_path.name, "error": str(e)})

    return results
