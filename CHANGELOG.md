# Changelog

All notable changes to the Active Inference Institute courses repository.

## [Unreleased] — 2026-12-22 (dashboard links)

- Module dashboards link only the lesson files that exist, and leave out the quiz
  when a module has none. The 790 video dashboards no longer have dead Questions,
  Quiz and Lab links or a placeholder quiz.
- Add the missing dashboard for GuestStream 015.4.

## [Unreleased] — 2026-12-09 (published/ release bundles)

- Move the rendered `published/<course>/` tree (14,799 tracked files, about 499 MB) out
  of Git: `git rm --cached` the course folders and attach one deterministic
  `published-<course>.tar.zst` per folder to the `published-2026-12` release.
- Track `published/release-manifest.tsv` (archive size and SHA-256) and one
  `published/<asset>.sha256s` inventory per bundle; restore the tree with
  `software/scripts/fetch_release_assets.sh published`, which verifies archive and
  members before replacing a folder.
- Add `software/scripts/build_published_bundles.sh` (GNU tar `--sort=name
  --mtime=@0 --owner=0 --group=0 --numeric-owner`, `zstd -19 -T1`) and the
  per-publish release runbook in `software/docs/PIPELINE.md`.

## [Unreleased] — 2026-11-17 (canonical parser reconciliation)

- Preserve upstream PR #33's v5.1.0 parser pin and reconcile the guarded verifier
  and hosted checkout with its independently supplied 1,232-file manifest.
- Bind the existing immutable resource delivery to the matching v5.1.0 manifest,
  retaining the frozen source guard and all original model/type/negative controls.
- Carry upstream's documentation, model provenance and generated metrics forward;
  do not relabel earlier v5.0.3 passes as v5.1.0 or installed/scientific proof.
- Bind hosted parser artifact paths from the allocated runner environment in a
  workflow step; job-level environment expressions cannot access `runner`.

## [Unreleased] — 2026-11-16 (integration review corrections)

- Reject symlinked or escaped publication destinations and publication roots
  overlapping authored course sources before cleanup or copying.
- Repair repeat publication of owned flattened artifacts and cleanup with a
  relative repository root, preserving unrelated publication bytes. Ownership
  receipts admit only origin-derived filenames, never arbitrary root targets.
- Anchor the no-mocks gate to this checkout and compare every admitted
  cross-repository term definition, including later bundles from one owner.
- Wire hosted GNN artifact delivery to the immutable, independently published
  bootstrap and v5.0.3 manifest; remove the unavailable repository URL-variable
  prerequisite without changing the parser pin, content digests or gate scope.
- Retain the original bounded qualification and negative receipts as history;
  these corrections require their own focused acceptance. Hosted execution,
  genuine installed-origin cases and full-network acceptance are separate proofs.

## [Unreleased] — 2026-11-13 (bounded qualification)

- Qualified the explicit-source GNN bootstrap/full-manifest guard and actual
  five-exemplar gate at the unchanged pin. Fixed the parser caller to pass a
  filesystem path rather than file contents.
- Documented admitted manifest-scoped generation, complete publication identity,
  failure propagation, explicit-root multi-bundle education and bound YouTube resume.
- Reused earlier accepted engine evidence rather than repeating its suite.
  Installed-origin fixtures, hosted artifact delivery and full-network acceptance
  remain open; no coverage, timing or release result was manufactured.
- Replaced copied current counts with source-bound fact references, linked both
  documentation hubs and corrected numbered domain-tracker arithmetic without
  authoring or changing any domain's status.

## [Unreleased] — 2026-11-12 (gate entry point and docs tree)

### Added
- `run.sh`: the single gate entry point. Arms: `lint`, `types`, `no-mocks`,
  `test` (default), `test-full`, `docs`, `gnn`, `metrics`, `all`. Each arm is
  one command, and CI invokes the same arms.
- `docs/`: repository-level hub (`README.md`), `RUN_GUIDE.md`, flat
  `documentation-index.md`, folder `AGENTS.md`, and `_generated/` with
  `GATE_METRICS.md` and `ARM_TIMINGS.md`.
- `software/scripts/generate_gate_metrics.py`: produces the generated facts and
  `--check`s them; no count in the docs is hand-written.
- `software/scripts/check_docs.py`: resolves relative links across the
  documentation surfaces and fails on a stale generated document. The
  repository previously had no documentation check.
- `software/scripts/verify_gnn_conformance.py`: the GNN conformance check as a
  runnable script, replacing two heredocs embedded in the workflow.

### Changed
- `.github/workflows/ci.yml`: three independent jobs (`static`, `test`,
  `gnn-conformance`) instead of five chained ones; one environment sync per job
  and no `needs:` serialization. The `verify-no-mocks` job is now the `no-mocks`
  arm inside `static`.
- `.github/GNN.md`: records the job key (`gnn-conformance`), the display name,
  the pin path and schema, the implementing script, and the fact that the
  workflow does not use the shared `setup-python-uv` composite action.
- `.pre-commit-config.yaml`: the no-mocks hook runs the same command as the
  gate arm instead of a bare `python` that is not on `PATH`.
- Documentation counts corrected to the measured suite: 1,029 collected, 995 in
  the offline gate, 34 deselected.

### Fixed
- The `verify-no-mocks` CI job could not run: it called `python` without any
  Python setup step on a runner that provides only `python3`.

### Verified
- Offline arms green locally: `./run.sh lint`, `./run.sh types`,
  `./run.sh no-mocks`, `./run.sh test`, `./run.sh docs`, plus `./run.sh gnn`
  (parser 5.0.3, 5 parsed, 5 type-checked). Per-arm wall times in
  `docs/_generated/ARM_TIMINGS.md`.
- **Not verified:** `./run.sh test-full`. It reached 97% with one failure
  (`test_enumerate_known_playlist`, YouTube `HTTP 400`) and then blocked on
  caption download. This entry landed as #25 with that required arm red, against
  the "every arm green before landing" condition; the state is recorded in
  [`docs/RUN_GUIDE.md`](docs/RUN_GUIDE.md#known-red-arm--test-full) and
  [`TODO.md`](TODO.md).

## [Unreleased] — 2026-08-26 (lint/format hardening)

### Fixed
- All 15 ruff findings in `software/tests/` resolved with real behavior,
  not suppression: dead local variables replaced by assertions that actually
  check the code under test (`validate_upload_readiness` size reporting,
  markdown→HTML content, dry-run path return), dependency-availability checks
  moved to `importlib.util.find_spec`, unused imports/variables removed, and
  resume-semantics assertions strengthened in the YouTube transcript tests.
- Stray debug scratch file `software/test_new_modules.py` deleted (it sat at
  `software/` root outside the pytest gate and shadowed nothing).
- Ruff now excludes the generated `published/` output trees
  (`extend-exclude` in `pyproject.toml`), removing 57 false findings from the
  rendered Japanese translation tree.

### Changed
- `software/tests/` formatted repo-standard via `ruff format` (54 files).

### Verified
- `uv run ruff check .` clean; `uv run ruff format --check .` clean;
  `uv run mypy src/` — Success (109 source files); CI-equivalent gate
  **995 passed / 0 failed / 34 deselected**.

## [Unreleased] — 2026-08-01

### Added
- **danvas**: role-based authorization (403 on insufficient permission),
  `store.validate_course_id` path-traversal guard, `store.store_transaction`
  (per-course lock), POST body cap (64 KiB) and `Content-Length` validation,
  corrupt-store fallback, field-length / calendar-date / event_type
  validation, `fsync` on store writes, URL-id whitelist at dispatch.
- `validation.get_module_directories` now discovers flat, two-level, and
  legacy module layouts (was legacy-only).
- New tests across danvas (traversal, auth, body-limit, corrupt-store,
  transaction), translation (safe `target_lang`, fail-loud), course_config
  (malformed TOML), course_generator (shell-quoting, dir_name uniqueness),
  validation (layout discovery), llm (chunk overlap), and scripts.
- `CHANGELOG.md` for the repository.

### Changed
- **translation**: `translate_text` rejects unsafe `target_lang` and raises if
  no chunk translates (no silent English-in-a-"translated"-file corruption).
- **course_config**: malformed TOML now raises (no silent setting loss);
  `get_rendering_config` returns a copy; `is_format_enabled` honors scalar
  boolean toggles.
- **llm**: stream errors wrapped as `RuntimeError` (parity with non-stream) and
  malformed lines are counted/warned; availability TTL-cached and probe uses
  configured timeout; `generate` implements retry/backoff; chunk overlap now
  honored.
- **course_generator**: audit script shell-quotes titles/dir_names; `chmod`
  only on write; `validate()` checks for duplicate course `dir_name`.
- **html_website**: quiz grader now really grades matching and requires
  non-empty free-response (was auto-correct for both).
- **text_to_speech**: uses cross-platform gTTS honoring `lang`/`slow` (was
  macOS-only `say`+ffmpeg ignoring them).
- **batch_processing**: robust course-id resolution (no IndexError on short
  paths); preprocessed-lab temp cleanup in `finally`.
- **markdown_to_pdf**: `pdf_options` (page_size/margins) now applied; dead API
  now functional.
- **format_conversion**: PDF-to-text guards `None` extraction; Markdown→DOCX
  preserves headings/lists; text→HTML/PDF truly HTML-escapes.
- **publish**: `flatten_module` avoids silent overwrite on name collision.
- **speech_to_text**: audio recorded in bounded chunks (no unbounded load).
- **validation**: dropped spurious "expected 0 modules" issue for
  unconfigured courses.
- **scripts**: `validate_outputs.py` / `publish_course.py` propagate their exit
  code via `sys.exit()` (pipeline failure detection); removed dead imports and
  unused locals; documented the intentional `sys.path` bootstrap with
  `# noqa: E402`.
- **mypy config**: added `ignore_missing_imports` for stub-less first-party
  deps (markdown, weasyprint, gtts, speech_recognition, pydub, docx).
- **docs**: corrected stale test/coverage claims; added danvas security
  hardening + threat-model docs; updated repository TODO.

### Fixed
- 4 genuine test-suite defects (wrong assertions / monkeypatch lambda
  signatures).
- danvas stored-XSS gaps (unescaped announcement author/timestamps,
  gradebook/roster fields, role badge class).
- danvas non-finite/negative grade handling (was crashing / poisoning
  aggregates).
- Non-deterministic generators via salted `hash()` (dashboards / lab_manual).

### Removed
- Dead `pdf_options` no-op, `get_theme`/`DEFAULT_THEME` re-export corrected
  (kept with `# noqa` for tests), unused imports and locals (ruff F401/F841).

### Type-check gate
- **`mypy src/` now passes with zero errors** across all 109 source files
  (was ~288 chronic errors).  The reconciliation was annotation-only — explicit
  return/param types, `cast()` for `Any`-returning third-party APIs
  (`json.loads`, `requests` responses), `# type: ignore[...]` on
  runtime-dynamic constructs and stub-less imports, plus `ignore_missing_imports`
  for first-party deps without type stubs.  No runtime behavior changed.
- The CI type-check (`mypy src/`), lint (`ruff check`), format
  (`ruff format --check`), and the 995-test CI gate are now all green.

### Notes
- The CI-equivalent test gate passes: **995 passed / 0 failed / 34
  deselected**, **75% source coverage**; `ruff check` and `ruff format --check`
  are clean.
- Live-network YouTube and WeasyPrint-render tests fail only where the
  environment blocks YouTube or lacks native Pango/cairo — environmental.
