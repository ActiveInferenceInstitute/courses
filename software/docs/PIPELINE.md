# Publishing Pipeline

> **Navigation**: [← Docs Index](README.md) | [Quick Start](QUICKSTART.md) | [Configuration](CONFIGURATION.md) | [Orchestration](ORCHESTRATION.md) | [CLI Reference](CLI_REFERENCE.md)

This guide describes the **end-to-end run** of the repository: how `publish.py` reads
`publish.toml`, drives the rendering engine, and populates the `published/` tree. For the
configuration schema see [CONFIGURATION.md](CONFIGURATION.md); for composing individual
modules see [ORCHESTRATION.md](ORCHESTRATION.md).

---

## Entry Points

| Entry point | Location | Scope |
| :--- | :--- | :--- |
| `publish.py` | repo root | Full pipeline: select courses, render, clean, and copy to `published/`. |
| `software/scripts/generate_all_outputs.py` | `software/` | Render one course into per-module `output/` directories only. |
| `software/scripts/*.py` | `software/` | Focused tools (single formats, translation, YouTube, validation). |

`publish.py` is intentionally outside the `software/` project, so it runs with plain
`python` (it only needs the standard library plus the `software/` package on `sys.path`).
Engine commands run through `uv run` from `software/`. See the
[CLI Reference](CLI_REFERENCE.md) for every script.

---

## Stage Order

`python publish.py` performs these stages in order:

```mermaid
graph TD
    TOML["publish.toml"] --> SEL["Select courses + formats"]
    SEL --> DASH["1. generate_dashboards.py<br/>(only with --generate-dashboards)"]
    DASH --> YT["2. render_youtube_courses.py<br/>(only when 'youtube' is selected)"]
    YT --> GEN["3. generate_all_outputs.py<br/>(per course)"]
    GEN --> CLEAN["4. clean selected generated destinations<br/>(unless cleanup is disabled)"]
    CLEAN --> COPY["5. copy module outputs + static dirs<br/>into published/&lt;course&gt;/"]
```

| Stage | Command | Notes |
| :--- | :--- | :--- |
| 1. Dashboards | `scripts/generate_dashboards.py` | Optional; failures are warnings, not aborts. |
| 2. YouTube scaffold | `scripts/render_youtube_courses.py --force-scaffold --skip-render --skip-whisper` | Only when `youtube` is enabled; injects real transcripts before rendering. |
| 3. Generate | `scripts/generate_all_outputs.py --course <id> --formats <list>` | One subprocess per course; a non-zero exit aborts the run. |
| 4. Clean | (in-process) | Removes selected courses' generated destinations only; preserves unselected courses and authored guides. Disabled by `--skip-clear` or `clean_before_publish = false`. |
| 5. Copy | (in-process) | Copies each module's `output/` plus `dashboard.html` and configured `static_dirs`. |

`.github/workflows/ci.yml` does **not** run this pipeline; it runs lint, the no-mocks
check, and the test suite.

The root publisher validates course and format selections before any mutation.
`--dry-run` is read-only, including publication-directory creation and cleanup.
These guarantees cover the root publisher, not all subprocess internals:
`generate_all_outputs.py` still invokes repository-wide `clear_all_outputs`.
Normal generation therefore remains unsafe for preserving unrelated generated
outputs; `--publish-only` avoids that generator and re-copies existing outputs.

---

## Common Commands

```bash
# Preview everything the current publish.toml would generate
python publish.py --dry-run

# Full run using publish.toml
python publish.py

# One course, quick text + markdown only
python publish.py --course ai-philosophy --override-formats txt,md

# Re-copy existing outputs without regenerating
python publish.py --publish-only
```

All flags are parsed in `publish.py` (`--dry-run`, `--course`, `--override-formats`,
`--skip-clear`, `--no-website`, `--skip-labs`, `--generate-dashboards`, `--publish-only`,
`--verbose`).

---

## Output Layout

Rendered material is collected under the `output_dir` from `publish.toml`
(`published/` by default):

```text
published/
├── AGENTS.md                     # guide for this generated tree
├── release-manifest.tsv          # one row per course bundle (asset, bytes, sha256, path)
├── published-<course>.tar.zst.sha256s   # per-member digest inventory per bundle
├── <course-id>/
│   ├── <module>/                 # one directory per module
│   │   ├── module.pdf / .docx / .html / .txt / .md
│   │   ├── questions.* / practice_quiz.*
│   │   └── dashboard.html
│   └── <unit>/<module>/          # two-level courses keep the unit level
└── <course-id>/<static_dir>/     # copied verbatim from COURSE_REGISTRY
```

The `published/` subdirectories are generated; edit the Markdown sources in
`course_development/` and re-run the pipeline instead of editing rendered files.

### Where Rendered Outputs Live

The per-course directories under `published/` are **not tracked in Git**; only
`published/AGENTS.md`, `published/release-manifest.tsv`, and the per-bundle inventories are. Each publish run snapshots the
tree into one deterministic `.tar.zst` per course folder and attaches it to a GitHub
release. The current [`published-2026-12-12`](https://github.com/ActiveInferenceInstitute/courses/releases/tag/published-2026-12-12)
snapshot contains 19 bundles. Restore them with:

```bash
software/scripts/fetch_release_assets.sh published           # every course bundle
software/scripts/fetch_release_assets.sh published 'ai-hs'   # only matching folders
```

The fetch script checks each archive's size and SHA-256 against
`published/release-manifest.tsv`, extracts it, verifies every member against that
bundle's `published/<asset>.sha256s` inventory, then replaces `published/<course>/`.
Use a checkout with the matching manifest and member inventories for each release.

### Checking Offline Navigation

From the repository root, run the following commands in the course Python environment.
The first command checks a restored course. The second creates a reading copy in
a **new** directory outside the checkout and the restored tree.

```bash
python software/scripts/check_published_restore.py --course ai-101
python software/scripts/check_published_restore.py --course ai-101 --recover-to ../college-reading
```

Open `../college-reading/ai-101/03_mathematical_frameworks/05_action/dashboard.html`.
Use `--root /path/to/published` for an external restore, or omit `--course` to
check every catalogued course. Both commands work offline. They match the files
in each selected folder against the checkout's member inventory, then check local
dashboard links within that course. They skip external URLs and page fragments.

For a complete HTML path check, include `--link-lessons`. Use a new directory
for every attempt. The December 12 release already includes the reviewed Action correction.

```bash
python software/scripts/check_published_restore.py --root ../restored \
  --link-lessons --recover-to ../reading
```

A lecture written in `module.md` can link to `../02_agents/module.md`.
The exported lecture is one directory deeper. The publisher looks up the
target from the original module folder, then builds a relative link to the
emitted HTML file. A stale file left by a previous run cannot qualify a target.
Unit introductions and the glossary, notation table and cross-course map
are rendered on demand from the trusted checkout. Related material absent
from the edition stays visible as a disabled label in those guides.

With the flag, the report counts local anchor paths in **all** HTML files.
`lesson_links.changed` records both hashes of each revised page.
`lesson_links.added` records the source path, source digest and new guide
digest. Original inputs remain unchanged. This checks relative file targets
only. Fragment IDs, external destinations and embedded assets require
separate checks.

The JSON report separates `original` from `reading_copy`. Exit code 0 means
no unresolved local links in the requested tree, 1 means unresolved links
(see `examples`), and 2 indicates an input, integrity or filesystem error.
Recovery rebuilds broken dashboards only when the affected course's authoring
dashboards match the archived bytes. If only nested lesson links need repair,
the reading copy keeps the published dashboards and verifies their digests.
Other broken links remain visible in the report. Always start with a fresh
destination. A failed copy may be incomplete.

For the original December 9 edition and its optional Action erratum, use
[the matching checkout](https://github.com/ActiveInferenceInstitute/courses/tree/1bf1fe1a93be6a993ed53403d55b2e67fecf230d)
and its tracked inventories. In that checkout, restore the older release and
request a separate copy with the [corrected lesson](../../course_development/active_inference_101/03_mathematical_frameworks/05_action/lab.md).

```bash
python software/scripts/check_published_restore.py --course ai-101 --recover-to ../college-corrected --correct-action
```

The corrected exercise compares the complete costs of both policies. It uses
`ln(2)` nats for perfect information about a fair binary state, making the known
option preferable at 70% and exploration preferable at 50%. Open the module’s
`lab-protocols/05_action-lab.html` to read the worked comparison.

The option requires a separate copy that includes College 101. It checks the
reviewed lesson source, the lab’s Word, HTML, Markdown, PDF and text files, and the
module website against distinct SHA-256 digests before copying. If a source or
render changes, review the complete set before updating the pins in
[`restore.py`](../src/publish/restore.py). Inspect `action_correction` for the source
digest and both hashes of every replaced member. All other lesson files must
retain their published digests. The procedure neither renders new output nor
changes the release manifest, tag or public downloads.

---

## Publishing Renders to a Release

`published/` is a release snapshot, not a source tree. Each publish run produces a new
release tag, and the tag plus the manifest and inventories move together in one PR:

1. Render with `python publish.py` (or a scoped run such as
   `python publish.py --course ai-hs`). The clean stage removes stale course folders.
2. Build the bundles with `software/scripts/build_published_bundles.sh` (all folders;
   `--courses "ai-hs ai-family"` rebuilds only changed folders and keeps the untouched
   manifest rows; `--verify` re-extracts each archive and hashes its members). Archives
   are written to `dist/published-bundles/` (gitignored). The archives are reproducible
   for a given tree and zstd version (GNU `tar --sort=name --mtime=@0 --owner=0
   --group=0 --numeric-owner`, then `zstd -19 -T1`).
3. Review the tracked `published/release-manifest.tsv` (asset, bytes, sha256, path) and
   each `published/<asset>.sha256s` inventory (sha256, repository path); the diff shows
   every changed artifact and digest.
4. Set `PUBLISHED_RELEASE_TAG` in `software/scripts/fetch_release_assets.sh` to the new
   tag (`published-<date>`, for example `published-2027-01`) and run `./run.sh docs`,
   `./run.sh contract`, and `./run.sh test`.
5. Open the PR; add a request row (tag, archive count, total bytes) to
   `agents/release-requests.tsv` in the supervisor workspace.
6. Once the PR is green, the supervisor creates the release from the archive directory,
   never as the repository's latest release:

   ```bash
   gh release create published-<date> dist/published-bundles/published-*.tar.zst \
     --title "published/ rendered course tree, <date>" --latest=false --notes-file <notes>
   ```

7. Verify what the release serves, not what was uploaded: download the assets back,
   compare `sha256sum` with `published/release-manifest.tsv`, and run the fetch command
   in a fresh clone. The restored `published/` tree must match the publisher's tree
   byte-for-byte. Run `python software/scripts/check_published_restore.py` without
   `--recover-to` and inspect both unresolved links and disabled labels before
   recommending the release to learners.

---

## Offline vs. Network Requirements

| Stage or format | Requirement |
| :--- | :--- |
| `txt`, `md`, `html`, `docx` | Fully offline once `uv sync` has completed. |
| `pdf` | System libs (Cairo/Pango); see [QUICKSTART.md](QUICKSTART.md). |
| `mp3` | Network access for gTTS (disabled by default in `publish.toml`). |
| YouTube scaffold | Existing transcript files; no network with `--skip-whisper`. |
| Translation / LLM enrichment | A running Ollama server with the configured model. |

A `--dry-run` preview needs no network and renders nothing.

---
*Last Updated: 2026-12-09*
