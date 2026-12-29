"""Configuration for file validation."""

import re
from typing import List, Pattern

# Required files in each module
REQUIRED_FILES: List[str] = ["README.md", "AGENTS.md"]

# Legacy assignments are optional. When present, their naming rules still apply.
REQUIRED_DIRECTORIES: List[str] = []

# Authored filenames in current modules, alongside legacy module-N-* names.
MATERIAL_TYPES = {
    "module.md": "lecture",
    "questions.md": "study_guide",
    "practice_quiz.md": "quiz",
    "lab.md": "lab",
    "dashboard.html": "dashboard",
    "syllabus.md": "syllabus",
}
MODEL_NAME = re.compile(r"[a-z0-9]+(?:_[a-z0-9]+)*\.md")

# Naming convention patterns
KEBAB_CASE_PATTERN: Pattern[str] = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")

# Module prefix pattern (e.g., "module-1-assignment-1")
MODULE_PREFIX_PATTERN: Pattern[str] = re.compile(r"^module-\d+-")

# Valid file extensions for course materials
VALID_EXTENSIONS: List[str] = [
    ".md",
    ".pdf",
    ".pptx",
    ".docx",
    ".txt",
    ".html",
]

# Assignment naming pattern
ASSIGNMENT_PATTERN: Pattern[str] = re.compile(
    r"^module-\d+-assignment-\d+(-[a-z0-9-]+)?\.(md|pdf)$"
)

# Lecture naming pattern
LECTURE_PATTERN: Pattern[str] = re.compile(r"^module-\d+-lecture-[a-z0-9-]+\.(pdf|pptx)$")

# Lab protocol naming pattern
LAB_PATTERN: Pattern[str] = re.compile(r"^module-\d+-lab-\d+-[a-z0-9-]+\.md$")

# Study guide naming pattern
STUDY_GUIDE_PATTERN: Pattern[str] = re.compile(r"^module-\d+-study-guide\.(md|pdf)$")

# Quiz naming pattern
QUIZ_PATTERN: Pattern[str] = re.compile(r"^module-\d+-quiz\.(md|pdf)$")
