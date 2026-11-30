# Qualification and measurements

## GNN v5.4.0 local checks

The v5.4.0 update (2026-11-30) checked all five sketches in explicit-source mode
and against a genuine HTTPS Git installation of the pinned release
(`installed-vcs`, commit `e2bba8a`). Each mode parsed and type-checked five
sketches. The real-source qualification regressions passed 17 cases; the
same-version foreign-installation case was skipped because no such installation
was provisioned, so it is not origin-rejection evidence. GNN publishes its
example models under Apache-2.0 from v5.4.0; see the
[model copies](../../course_development/gnn/01_gnn_syntax/models/README.md).

## GNN v5.3.0 local checks

The v5.3.0 update checked all five sketches in both explicit-source mode and
against a genuine HTTPS Git installation of the pinned release. The receipts
cover parser admission, syntax, and type checks for the declared sketches. The
configured hosted job follows the separate source-mode path in the
[gate guide](gate.md#ci-mapping). [Courses #42](https://github.com/ActiveInferenceInstitute/courses/pull/42)
---

## Measurements

Generated timings and coverage are historical until measured against the final
source and runtime. Current receipts use version 2 and bind pre/post source and
runtime identity; drift is rejected. Coverage is accepted only with a matching
fresh provenance receipt. `GATE_TIMINGS=0` suppresses timing publication for bounded
qualification; it does not manufacture measurements. Preserve existing JSONL
history and never hand-edit generated numbers.

### Before → after, measured once each

macOS arm64, Python 3.11, commit `3632cf25`, 2026-11-12. "Before" is the command
the old workflow used; "after" is the arm that replaced it. The live table is
[`_generated/ARM_TIMINGS.md`](../_generated/ARM_TIMINGS.md); this comparison is a
dated record, not a second source of truth.

| Check | Before | After | Result |
| --- | --- | --- | --- |
| Ruff lint + format | two `uv run ruff` calls, < 1 s each | `./run.sh lint`, 0.1–0.2 s | pass, 135 files formatted |
| mypy | `uv run mypy src/`, 23 s on a cold environment | `./run.sh types`, 9.7 s cold cache / 1.0–1.3 s warm | pass, 109 files |
| No-mocks | `python scripts/verify_no_mocks.py` — **not runnable** (no `python` on PATH) | `./run.sh no-mocks`, 0.1–0.2 s | pass, 68 files, 0 violations |
| Offline tests | `uv run pytest tests/ -m "not requires_internet and not requires_api and not requires_whisper"`, 92 s | `./run.sh test`, 85–91 s | 995 passed, 34 deselected, 75% coverage |
| Full tests | `uv run pytest tests/` | `./run.sh test-full` | **red on this host** — not an accepted gate result; see [Known red arm](#known-red-arm--test-full) |
| Docs | no check existed | `./run.sh docs`, 1.6–1.8 s | 66 files, 0 broken relative links, generated facts current |
| GNN conformance | two heredocs inside `ci.yml`, not runnable outside Actions | `./run.sh gnn`, 29.8 s first run (installs the pin) / 0.4 s after | pass, parser 5.0.3, 5 parsed, 5 type-checked |

Two changes account for the offline-test difference: the arm writes `xml` and
`json` coverage reports for CI and the generator, and `--cov-report=html` was
removed from `addopts`, so the HTML tree is no longer written on every run
(ask for it with `--cov-report=html`).

The old workflow ran five jobs — `lint`, `verify-no-mocks`, `test` (3.11),
`test` (3.12), `gnn-conformance` — chained by `needs:` and repeating the
uv/Python setup in four of them. It now runs three independent jobs and syncs
the environment once per job.

### Known red arm — `test-full`

`./run.sh test-full` failed on the recorded host when the gate work merged as
#25. This result covers the run below.

- Run: `uv run pytest tests/` on 2026-11-12, macOS arm64, Python 3.11.
- Result: 97% complete, 1 failure —
  `tests/test_youtube_render.py::TestEnumeratePlaylistVideos::test_enumerate_known_playlist`
  with `yt_dlp.utils.DownloadError: ERROR: [youtube:tab] … Unable to download API
  page: HTTP Error 400: Bad Request`. Execution then blocked for more than two
  minutes in `tests/test_youtube_transcript_main.py` (caption download) and was
  interrupted at 2m16s.
- Cause shown by the run: live network dependency of the marked tests. These
  runs do not establish a code defect, and they do not establish that the arm
  passes anywhere.
- Not fixed. Making it green needs reachable network/API access, or a deliberate
  decision to make network tests self-skip when unreachable; neither was done.
- The review recorded that the estate's then-used full-gate condition was
  unmet at merge and required the next landing to satisfy that arm or stay open.

---

## Refreshing the generated facts

```bash
./run.sh test     # produces software/coverage.json for the coverage line
./run.sh metrics  # rewrites docs/_generated/GATE_METRICS.md and ARM_TIMINGS.md
./run.sh docs     # fails if GATE_METRICS.md is stale or a link is broken
```

`GATE_METRICS.md` is deterministic for a given tree; `ARM_TIMINGS.md` is a
record of measurements and reports a missing arm as `not measured` rather than
guessing.
