# Run repository checks

Run `./run.sh <arm>` from the repository root. The
[CI workflow](../../.github/workflows/ci.yml) calls the same arms.
---

## Prerequisites

```bash
# uv (manages Python and the locked environment)
curl -LsS https://astral.sh/uv/install.sh | sh

# the locked engine environment (once, from the repository root)
uv sync --project software --locked --extra dev
```

Set `COURSES_PYTHON` to an existing engine interpreter to run it directly.
Otherwise the gate runs the `software` project through `uv run --no-sync`.
In that mode, `UV_PYTHON` selects the interpreter when set. Synchronize
the locked environment as a separate setup step before running the gate.

The `gnn` arm uses the interpreter selected by `COURSES_GNN_PYTHON` or
`software/.venv-gnn/bin/python` by default. It requires explicit `COURSES_GNN_MODE`
(`source` or `installed`), and independently reviewed `COURSES_GNN_BOOTSTRAP`
and `COURSES_GNN_MANIFEST`. Source mode additionally requires
`COURSES_GNN_PACKAGE_ROOT` and import resolution selecting its parent directory.
No install or environment creation occurs inside the gate; `--install` is removed.
See [the GNN pointer](../../.github/GNN.md) for guard and provenance boundaries.

---

## Arms

The ordinary arms use the selected engine interpreter. The table shows
the Python commands and scope of each arm.

| Arm | What it runs | Proves |
| --- | --- | --- |
| `lint` | `python -m ruff check src/ scripts/ tests/` then `python -m ruff format --check src/ scripts/ tests/` | Style and formatting match the committed configuration. |
| `types` | `python -m mypy src/` | `src/` type-checks under `disallow_untyped_defs`. |
| `no-mocks` | `python software/scripts/verify_no_mocks.py` | No test imports or uses `unittest.mock`, `patch`, `MagicMock`, or a mock library. |
| `test` *(default)* | `python -m pytest tests/ -m "not requires_internet and not requires_api and not requires_whisper" --cov-report=xml --cov-report=json` | The offline gate: hermetic, no network, no external API, no Whisper. |
| `test-full` | `python -m pytest tests/` | Every test, including the network/API/Whisper-marked ones. Needs network; see below. |
| `docs` | `python software/scripts/check_docs.py` | Checks public Markdown targets against Git, verifies translated syllabus destinations, exercises nested HTML publication and checks generated facts. |
| `contract` | Canonical checker and exporter through the registry in `run.sh` | Explicit roots, contained multi-bundle members, schema/semantic rules, export freshness and one complete JSON value on `--json`; either phase's failure is nonzero. |
| `gnn` | Selected `COURSES_GNN_PYTHON` and `verify_gnn_conformance.py` | Frozen bootstrap, independent full manifest, explicit origin and real guarded parse/syntax/type verdicts. |
| `metrics` | `python software/scripts/generate_gate_metrics.py` | Rewrites `docs/_generated/` from the current tree. Not a check. |
| `all` | `lint`, `types`, `no-mocks`, `test`, `docs`, `contract` in order | The offline gate in one command. |

Stage new public link targets before running `./run.sh docs`. The gate includes
the [tracked course translations](../../software/docs/TRANSLATION.md). Markdown
copies in a module's `output/` folder are checked too: the renderer rewrites
their relative links to reach the same files from the deeper folder. The HTML
copies keep paths relative to the source module until publication.
The [lesson tests](../../software/tests/test_lesson_links.py) exercise the
publisher against files emitted in a temporary directory. To check a specific
release, follow the [offline navigation procedure](../../software/docs/PIPELINE.md#checking-offline-navigation).

Full acceptance includes `test-full`, which needs external services. The
[qualification record](qualification.md#known-red-arm--test-full)
contains the historical full-network failure and the scope of later local checks.

---

## CI mapping

**Hosted CI is currently unavailable.** GitHub Actions is turned off for the
ActiveInferenceInstitute organization, so the workflow does not run and a
hosted run is not evidence. The evidence for a change is a local `./run.sh all`
plus `./run.sh gnn` with the qualified source runtime (see
[`.github/GNN.md`](../../.github/GNN.md)). The workflow stays as the contract for
when hosted CI returns.

| Job key | Display name | Arms |
| --- | --- | --- |
| `static` | Static checks (lint, types, no-mocks, docs, contract) | `lint`, `types`, `no-mocks`, `docs`, `contract` |
| `test` | Tests (Python 3.11 / 3.12 / 3.14) | `test` |
| `gnn-conformance` | gnn conformance (pinned) | `gnn` |

The Python matrix selects its interpreter explicitly. The GNN job uses a
separate Python 3.12 runtime, the source commit in the registered pin, and the
bootstrap and full manifest from the immutable release bundle. The exact URLs
are in [the workflow](../../.github/workflows/ci.yml). The verifier checks the
reviewed hashes before it imports the parser. Hosted conformance selects
`source` mode. [GNN job scope](../../.github/GNN.md)
---

## Troubleshooting

- **`uv: command not found`** — install uv; the arms assume it is on `PATH`.
- **WeasyPrint/PDF failures on macOS** — `export DYLD_LIBRARY_PATH="/opt/homebrew/lib:$DYLD_LIBRARY_PATH"` before running the test arms.
- **GNN admission fails** — check the explicit mode, selected interpreter/import root, frozen bootstrap and full manifest. Do not install implicitly, change the pin, or fall back from failed installed admission to source mode.
- **`docs` arm reports a stale generated document** — run `./run.sh metrics`; never hand-edit `docs/_generated/`.
- **`git status` shows `docs/_generated/arm-timings-v2.jsonl`** — it is a host receipt and is ignored; if you see it, your checkout predates the ignore rule. Publish it only deliberately (see [`docs/_generated/README.md`](../_generated/README.md)).
