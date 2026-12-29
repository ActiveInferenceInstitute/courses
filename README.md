# 🧠 Active Inference Institute — Courses

[Documentation hub](docs/README.md) · [Research manuscript](docs/manuscript/README.md) · [Course catalogue](software/docs/COURSE_CATALOG.md) · [Module reference](software/docs/MODULES.md)
[![Formats](https://img.shields.io/badge/output_formats-6-orange)](software/docs/QUICKSTART.md)
[Measured test facts](docs/_generated/GATE_METRICS.md)
[![License](https://img.shields.io/badge/license-CC--BY--4.0-lightgrey)](#-license)

> **Minimize surprise. Maximize evidence.**

This repository hosts Active Inference curricula spanning Kindergarten to PhD, a YouTube transcript archive and a [GNN syntax track](course_development/gnn/README.md), powered by a modular Python publishing engine. See the [catalogue](software/docs/COURSE_CATALOG.md) and [source-bound measurements](docs/_generated/GATE_METRICS.md) rather than copied counts.

Maintained by **Dr. Daniel Ari Friedman** ([@docxology](https://github.com/docxology)) at the [Active Inference Institute](https://activeinference.institute).

---

## 📖 Contents

- [Curriculum Portfolio](#-curriculum-portfolio)
- [Quick Start](#-quick-start)
- [Status](#-status)
- [Architecture & Software](#-architecture--software)
- [Gate](#-gate)
- [Documentation](#-documentation)
- [YouTube Archive](#-youtube-archive)
- [Contributing](#-contributing)
- [License](#-license)

---

## 📚 Curriculum Portfolio

All courses share a unified **8-topic spine** grounded in the Free Energy Principle, revisited at increasing levels of mathematical and conceptual formalism.

| **Topic Spine** | Systems → Agents → Perception → Cognition → Action → Learning → Communication → Planning |
| :--- | :--- |

### 🎓 Level-Adapted Tracks

| Course | Audience | Focus |
| :--- | :--- | :--- |
| **[Elementary](course_development/active_inference_es)** | Grades K-5 | Stories, play, and drawing |
| **[Family](course_development/active_inference_family)** | Verified Families | Parent-child co-learning activities |
| **[Middle School](course_development/active_inference_ms)** | Grades 6-8 | Scratch programming & logic |
| **[High School](course_development/active_inference_hs)** | Grades 9-12 | Python basics & guided labs |
| **[College 101](course_development/active_inference_101)** | Undergraduates | Full notation & standard simulations |
| **[Advanced 401](course_development/active_inference_401)** | Graduate/PhD | Research seminars & formal proofs |

### 🔬 Disciplinary Core (`active_inference/`)

| Track | Focus | Lab Style |
| :--- | :--- | :--- |
| **Philosophy** | Argumentation & Ontology | Thought Experiments |
| **Cognitive Science** | Neuroscience & Psychology | Case Studies |
| **Mathematics** | Formal Derivations | Proofs & Exercises |
| **Computer Science** | Implementation & Algorithms | Python `active_inference` Lib |

### 🌐 Domain Applications

- **[Embodied Cognition](course_development/domains/active_inference_embodied)** (Somatic practice)
- **[Organizations](course_development/domains/active_inference_organizations)** (BioFirm framework)
- **[Robotics](course_development/domains/active_inference_robotics)** (ROS2 & Hardware)
- **[Crochet](course_development/domains/active_inference_crochet/README.md)** (Fiber arts & morphological computation)
- **[Inventions](course_development/domains/active_inference_inventions)** (Creative engineering)
- **[Metallurgy](course_development/domains/active_inference_metallurgy)** (Materials science)
- **[Comedy](course_development/domains/active_inference_comedy)** (Comedic structures & timing)

---

## ⚡ Quick Start

### 1. Prerequisites

- **Python 3.11+**
- **[uv](https://docs.astral.sh/uv/)** (recommended)

### 2. Setup

```bash
git clone https://github.com/ActiveInferenceInstitute/courses.git
cd courses/software
uv sync --extra dev
```

### 3. Render a Course

```bash
# Render the Philosophy track to Text and Markdown
uv run python scripts/generate_all_outputs.py --course ai-philosophy --formats txt,md

# Preview the full publishing pipeline
uv run python ../publish.py --dry-run
```

See the **[Quick Start Guide](software/docs/QUICKSTART.md)** for full details.

---

## 🚦 Status

What works today, and what needs extra setup:

| Capability | Status |
| :--- | :--- |
| `txt`, `md`, `html`, `docx` rendering | Works offline after `cd software && uv sync`. |
| `pdf` rendering | Needs system libraries (Cairo/Pango/GDK-PixBuf); see [TROUBLESHOOTING.md](software/docs/TROUBLESHOOTING.md). |
| `mp3` narration | Needs network access for gTTS; disabled by default in `publish.toml`. |
| YouTube transcript archive | Works from checked-in transcripts; live transcription needs `yt-dlp`/Whisper. |
| Translation and LLM enrichment | Needs a running Ollama server. |
| Canvas upload (`canvas_integration`) | Needs Canvas API URL and token; not exercised by CI. |
| Offline test gate | Run locally with `./run.sh test`. Hosted GitHub Actions is currently unavailable for the organization. |

---

## 📐 Architecture & Software

This repository is powered by a custom **Python rendering engine** (`software/`) that orchestrates the transformation of Markdown source files into 6 output formats.

```mermaid
graph TD
    Source["📚 Source Content<br/>(Markdown)"] --> Engine["⚙️ Publishing Engine<br/>(Python 3.11+)"]
    Engine --> PDF["📄 PDF<br/>(WeasyPrint)"]
    Engine --> HTML["🌐 HTML<br/>(Interactive)"]
    Engine --> DOCX["📝 DOCX<br/>(Word)"]
    Engine --> MP3["🎧 MP3<br/>(gTTS)"]
    Engine --> TXT["TXT"]
    Engine --> MD["MD"]

    style Source fill:#fef3c7,stroke:#d97706
    style Engine fill:#dbeafe,stroke:#2563eb
    style PDF fill:#d1fae5,stroke:#059669
```

- **[Architecture Guide](software/docs/ARCHITECTURE.md)**: Deep dive into the 5-layer system design.
- **[CLI Reference](software/docs/CLI_REFERENCE.md)**: Publishing, rendering, and maintenance commands.
- **[Module API](software/docs/MODULES.md)**: Reference for the Python source modules.

### 🤖 Agent-Friendly Codebase

We maintain `AGENTS.md` files at **every directory level** to provide context-aware guidelines for AI agents.

- **[Repository Guidelines](software/docs/AGENTS.md)**
- **Real Methods Only**: We strictly enforce a "no mocks" policy in testing.

---

## ✅ Gate

Run the [gate commands](docs/operations/gate.md) locally from the repository root.
The [CI workflow](.github/workflows/ci.yml) defines the same checks and a Python
3.11, 3.12, and 3.14 test matrix. Hosted runs are currently unavailable, so record
the checks and Python version you ran locally.

```bash
./run.sh lint      # ruff check + ruff format --check
./run.sh types     # mypy src/
./run.sh no-mocks  # no-mocks policy scan
./run.sh test      # offline test gate (default)
./run.sh test-full # every test, including internet/API/whisper
./run.sh docs      # relative links + generated facts current
./run.sh contract  # education contract and bundle freshness
./run.sh gnn       # pinned GNN conformance, separate from all
./run.sh all       # lint, types, no-mocks, test, docs and contract
```

Wall time per arm is measured, not estimated:
[`docs/_generated/ARM_TIMINGS.md`](docs/_generated/ARM_TIMINGS.md).

---

## 📘 Documentation

Repository-level documentation — the gate, CI, and the documentation map — lives
in **[`docs/`](docs/README.md)**. Engine documentation lives in
**[`software/docs/`](software/docs/README.md)**, which indexes every technical guide:

- **[Quick Start](software/docs/QUICKSTART.md)** — install, sync, and first render.
- **[Publishing Pipeline](software/docs/PIPELINE.md)** — the end-to-end `publish.py` run, stage order, and `published/` layout.
- **[Architecture](software/docs/ARCHITECTURE.md)** — the layered module design and `COURSE_REGISTRY`.
- **[CLI Reference](software/docs/CLI_REFERENCE.md)** — every `software/scripts/*.py` entry point.
- **[Course Catalog](software/docs/COURSE_CATALOG.md)** — all registered courses and their structure.
- **[Testing](software/docs/TESTING.md)** — the offline gate and the "no mocks" policy.
- **[Contributing](software/docs/CONTRIBUTING.md)** — code and content standards.

---

## 🎬 YouTube Archive

We maintain a structured archive of **~821 videos** (38 playlists) from the Active Inference Institute's YouTube channel, organized into playlists including:

- **Livestreams & Paper Discussions** (171 videos)
- **GuestStreams** (142 videos)
- **Textbook Cohorts** (Parr et al. 2022)
- **Applied Active Inference Symposia**

See **[YouTube Documentation](software/docs/YOUTUBE.md)** for the transcription and translation pipelines.

---

## 📦 Published Corpus

> **College 101 Action lab correction.** Use the
> [corrected Action lab](course_development/active_inference_101/03_mathematical_frameworks/05_action/lab.md)
> or its [updated rendered formats](course_development/active_inference_101/03_mathematical_frameworks/05_action/output/lab-protocols/).
> A perfect observation of a fair binary state gives `ln(2)` nats of information.
> Compare both policies’ total costs. Exploration costs `-(1 + ln(2))`, about
> `-1.693`. At 70% the known source costs `-1.8`, so it wins. At 50% it costs
> `-1`, so exploration wins. The December 12 snapshot includes the correction
> in all six Action lab outputs, including the Word and mobile formats.

`published/` holds the rendered course tree (19 course folders, about 486 MB of
members). Those folders are not tracked in Git; each is attached to a GitHub release as
a deterministic `.tar.zst` bundle (currently [`published-2026-12-12`](https://github.com/ActiveInferenceInstitute/courses/releases/tag/published-2026-12-12)),
with sizes and SHA-256 digests in
`published/release-manifest.tsv` and per-member digests in each bundle's
`published/<asset>.sha256s` inventory. Restore the tree before browsing or
re-publishing:

```bash
software/scripts/fetch_release_assets.sh published
```

The script verifies every archive and every extracted file. Dashboards
link to the files included in the release. An unavailable resource appears
as a disabled label. Check all dashboards from the course Python environment
with the first command below. The second command repairs links inside nested
lesson pages in a **new** reading directory outside the checkout.

```bash
python software/scripts/check_published_restore.py
python software/scripts/check_published_restore.py --link-lessons --recover-to ../course-reading
```

Keep the original restore for reproducibility. For the
[December 9 edition](https://github.com/ActiveInferenceInstitute/courses/releases/tag/published-2026-12),
use [its matching inventories and instructions](https://github.com/ActiveInferenceInstitute/courses/tree/1bf1fe1a93be6a993ed53403d55b2e67fecf230d/published).
Changing the download tag alone would leave the wrong checksums in place.

See the
[publishing runbook](software/docs/PIPELINE.md#publishing-renders-to-a-release) for how a
publish run becomes a new release.

---

## 🤝 Contributing

We welcome contributions to both the curriculum and the software engine!

1. Read **[CONTRIBUTING.md](software/docs/CONTRIBUTING.md)**.
2. Ensure you have `uv` installed.
3. Follow the **[Content Authoring](software/docs/CONTENT_AUTHORING.md)** guidelines.

### Testing

The offline gate excludes internet, external-API and Whisper-required tests.
Use [generated facts](docs/_generated/GATE_METRICS.md) with their source/runtime
provenance. The [qualification record](docs/operations/qualification.md)
records both local GNN origin modes and the historical full-network result.

```bash
./run.sh test      # the offline gate (default arm)
./run.sh test-full # every test, including the network-marked ones
```

---

## 📜 License

This work is licensed under **[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)**.
© 2026 Active Inference Institute.

---
*Generated by the Active Inference Institute Publishing Pipeline. Last updated: 2026-11-12.*

## InstituteOS sidecar

This repository carries a committed [`.aii/`](.aii/README.md) sidecar with curated
InstituteOS metadata (`aii-sidecar/v1`): category, maturity, ecosystem relations,
key artifacts, provenance, and portable tasks. It is read by
InstituteOS tooling and
does not affect the project's build or runtime.

## Methods manuscript

[Structured Active Inference Curricula and Their Publication Workflow](docs/manuscript/README.md) includes the paper source and reproducible PDF build.

## Active Inference Skills

See the [repository skill bundle](skills/README.md) for portable procedures, their source revisions, and installation instructions.
