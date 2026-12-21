# 🌐 Translation

> **Navigation**: [← Docs Index](README.md) | [CLI Reference](CLI_REFERENCE.md) | [Configuration](CONFIGURATION.md)

Translate course materials and YouTube transcripts into multiple languages using local LLMs via [Ollama](https://ollama.com).

---

## 🚀 Quick Start

```bash
cd software

# Translate a course to Spanish
uv run python scripts/translate_course.py --course ai-philosophy --lang es

# Translate pre-published outputs to Russian
uv run python scripts/translate_published.py --course active-inference --lang ru

# Translate YouTube transcripts to Japanese
uv run python scripts/translate_youtube.py --lang ja
```

---

## 🌍 Supported Languages

| Code | Language | Code | Language |
| :--- | :--- | :--- | :--- |
| `es` | Spanish | `ja` | Japanese |
| `fr` | French | `ko` | Korean |
| `de` | German | `hi` | Hindi |
| `zh` | Chinese (Simplified) | `ar` | Arabic |
| `pt` | Portuguese | `ru` | Russian |
| `it` | Italian | | |

---

## 🛠️ Translation Scripts

### `translate_course.py`

Translates source course content from `course_development/`. Reruns read the
authored Markdown again. From `software/`, the default output is
`published/translations/<language>/courses/<source directory>/`.

```bash
uv run python scripts/translate_course.py --course ai-101 --lang fr
```

Markdown translations keep the original link and image destinations in reading
order. If an inline path loses a parent step, the writer can restore it from
the source when the match is unambiguous. A missing link, a different document
or an ambiguous repair stops that file before writing.

To replay this step on the [Japanese mathematics syllabus](../published/translations/Japanese/courses/active_inference/03_math/syllabus.md)
using the [authored syllabus](../../course_development/active_inference/03_math/syllabus.md),
run the following from `software/`. This reuses the translated text and needs
no model. Add `--dry-run` to preview the paths.

```bash
uv run python scripts/translate_course.py --course active-inference --lang ja --links-only 03_math/syllabus.md
```

The [docs gate](../../docs/operations/gate.md) checks public targets in Git.
For nested lecture and website HTML, use the
[offline navigation check](PIPELINE.md#checking-offline-navigation) against the intended edition.

### `translate_published.py`

Translates the Markdown files in an already rendered course at the repository
root. It writes to `published/translations/<language>/<course>/` under that root.

```bash
uv run python scripts/translate_published.py --course active-inference --lang ru
```

### `translate_youtube.py`

Translates YouTube transcript archives.

```bash
uv run python scripts/translate_youtube.py --lang ja
```

---

## ⚙️ How It Works

1. **Chunking**: Long documents are split into chunks (default 4,096 tokens) to fit within the LLM context window.
2. **LLM Translation**: Each chunk is sent to Ollama with a system prompt preserving Markdown formatting.
3. **Reassembly**: Translated chunks are reassembled into the final document.
4. **Formatting Preservation**: Headers, code blocks, tables, and lists are preserved.

### Configuration

| Environment Variable | Default | Description |
| :--- | :--- | :--- |
| `OLLAMA_HOST` | `http://localhost:11434` | Ollama server URL |
| `OLLAMA_MODEL` | `gemma3:4b` | Model to use for translation |
| `OLLAMA_TIMEOUT` | `120` | Timeout per chunk (seconds) |

---

## 📂 Output Structure

For source translations, course folders retain their original names and layout.

```
published/
└── translations/
    ├── Russian/
    │   └── courses/
    │       └── active_inference/
    │           ├── 01_philosophy/...
    │           └── 02_cognitive_science/...
    ├── Japanese/
    │   └── courses/...
    └── Hindi/
        └── courses/...
```

---

## 🔧 Troubleshooting

**Error**: `Connection refused` on translation

**Fix**: Ensure Ollama is running:

```bash
ollama serve
```

**Error**: Timeout on large files

**Fix**: Increase the timeout or use a faster model:

```bash
export OLLAMA_TIMEOUT=300
export OLLAMA_MODEL=llama3.2:1b
```

**Error**: Formatting lost in translation

**Fix**: The chunking algorithm preserves Markdown boundaries. If formatting is broken, try reducing chunk size or using a larger model.

---

## 📊 Requirements

- **Ollama** installed and running locally
- A compatible LLM model downloaded (e.g., `ollama pull llama3.2`)
- Sufficient disk space for translated outputs (~1x source size per language)

---
*Last Updated: 2026-12-21*
