# Published Outputs — Agent Guidelines

> **Quick Navigation**: [← Repository Root](../AGENTS.md) | [Software Engine](../software/AGENTS.md)

## Purpose

This directory contains **rendered outputs** produced by the publishing pipeline
(`publish.py` / `scripts/generate_all_outputs.py`) from source curricula in
[`course_development/`](../course_development/AGENTS.md). It is a generated artifact
tree, not a source directory.

## Critical Rules

### 1. Never Hand-Edit

Files here are generated artifacts. Manual edits will be overwritten or lost on the
next pipeline run. To change any published content:

1. Edit the source in `course_development/`.
2. Re-run the pipeline: `uv run --project software python publish.py` (repo root) or
   `uv run python scripts/generate_all_outputs.py --course <ID>` (from `software/`).

### 2. Source of Truth

The source of truth is always `course_development/`. If a published file is wrong,
fix the source module, not the generated output.

### 3. Layout

One top-level directory per course ID (as registered in `COURSE_REGISTRY` in
`software/src/batch_processing/config.py`), plus the `youtube/` transcript archive:

```text
published/
├── AGENTS.md                 # this guide
├── release-manifest.tsv      # asset, bytes, sha256, path — one row per course bundle
├── published-<course>.tar.zst.sha256s   # per-member digest inventory per bundle
├── active-inference/         # Consolidated core (units -> modules)
├── ai-philosophy/            # Individual track / level / domain courses
├── ...
└── youtube/                  # Rendered YouTube transcript archive
```

Rendered formats per module include PDF, DOCX, HTML, TXT, MD (and MP3 when
`[formats] mp3` is enabled in `publish.toml`), plus `dashboard.html` and per-element
`output/` subdirectories.

### 4. The Tree Comes From a Release

The course folders are **not tracked in Git** (`.gitignore` holds `published/*/`). Each
publish run attaches one deterministic `.tar.zst` per folder to a GitHub release — see
[`published-2026-12-12`](https://github.com/ActiveInferenceInstitute/courses/releases/tag/published-2026-12-12)
— and the tracked manifests record every archive and member digest. Restore them with:

```bash
software/scripts/fetch_release_assets.sh published
```

The fetch script verifies the archive SHA-256, extracts it, verifies every member
against the bundle's `published/<asset>.sha256s` inventory, and only then replaces
`published/<course>/`.
Run the fetch script from the checkout whose manifest and member inventories
match the desired snapshot. See the
[publication runbook](../software/docs/PIPELINE.md#publishing-renders-to-a-release).

### 5. Clean Before Publish

`publish.toml` sets `clean_before_publish = true` by default: the pipeline clears
`published/` before regenerating, so stale renderings are removed automatically.
Local folders that are not in the release (for example an older layout left behind by
a previous run) are not restored and can be deleted.

---

*Minimize surprise. Maximize evidence.*
