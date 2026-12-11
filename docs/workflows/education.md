# Education workflow group — shared curriculum contract

> **Navigation**: [docs hub](../README.md) | [Documentation index](../documentation-index.md) | [Run guide](../RUN_GUIDE.md) | [Canonical schema](../../specs/education/schema.json) | [Member registry](../../specs/education/contract.json)

Eleven repositories circulate the same four things: **units**, **prerequisite edges**,
**learning objectives**, and **glossary terms**. This document is the contract that makes
them one vocabulary. It is enforced by `./run.sh contract`, which reads
[`specs/education/schema.json`](../../specs/education/schema.json) and every member
checkout named in [`specs/education/contract.json`](../../specs/education/contract.json).

The lead repository is `courses`. Members keep their own gate; nothing here replaces it.

---

## 1. The four records

One or more declared `education-contract/v1` bundles per repository, each validated
against the canonical schema before semantic checks. A worked example is
[`specs/education/examples/reference.json`](../../specs/education/examples/reference.json);
this repository's own bundle is
[`specs/education/active-inference.json`](../../specs/education/active-inference.json).

### Unit

| Field | Required | Meaning |
| --- | --- | --- |
| `unit_id` | yes | Stable identity, `^[a-z0-9][a-z0-9._-]*$`. Repository-qualified key is `<repository>#<unit_id>`. |
| `title` | yes | Learner-facing title, verbatim from the authored source. |
| `objectives` | yes | At least one [learning objective](#learning-objective). |
| `prerequisites` | yes | The inbound **hard** edges, denormalized. Must equal the edge set (rule EC108). |
| `course_id` | no | Owning course, when the repository has courses. |
| `topic` | no | One of the eight-topic spine: `systems`, `agents`, `perception`, `cognition`, `action`, `learning`, `communication`, `planning`. |
| `stratum` | no | One of the eight pedagogical strata of the validated prerequisite graph: `math_foundations`, `probability`, `information_theory`, `variational_methods`, `free_energy_principle`, `active_inference`, `computation`, `applications`. |
| `audience_level` | no | `es`, `family`, `ms`, `hs`, `101`, `core`, `401` — the ladder in [`course_development/AGENTS.md`](../../course_development/AGENTS.md). |
| `glossary_terms` | no | Term ids this unit uses; each must resolve in the same document (rule EC110). |
| `source_path` | no | Repository-relative path of the authored source. |

`topic` and `stratum` are different axes and both are optional: `topic` is the
curriculum's fixed eight-topic spine, `stratum` is the pedagogical layer of the
prerequisite graph that `Active_Skillference` renders. A unit may carry both.

### Prerequisite edge

| Field | Required | Meaning |
| --- | --- | --- |
| `from_unit` | yes | The unit that must come first. |
| `to_unit` | yes | The unit that depends on it. |
| `kind` | yes | `hard` blocks progress and must stay acyclic; `soft` is advisory and never enters `unit.prerequisites`. |
| `rationale` | yes | Why the edge exists, quoting the authored statement. |

### Learning objective

| Field | Required | Meaning |
| --- | --- | --- |
| `objective_id` | yes | Unique within its unit. Generated bundles use positional `obj-1..N`; authored bundles may use any stable id. |
| `statement` | yes | The objective, verbatim, at least 8 characters. |

### Glossary term

| Field | Required | Meaning |
| --- | --- | --- |
| `term_id` | yes | Stable identity. `Active_Skillference` and `cognitive` must reuse the same id for the same concept. |
| `term` | yes | Display form. |
| `definition` | yes | At least 20 characters. A cross-reference such as "See D_KL." is not a definition. |
| `source` | yes | Repository-relative path of the authored definition, or the citation. |
| `aliases`, `notation` | no | Alternate names; the symbol the term is written with. |

---

## 2. Canonical home per concern

| Concern | Canonical home | Why there | What a member does |
| --- | --- | --- | --- |
| Document schema (all four records) | [`specs/education/schema.json`](../../specs/education/schema.json) in `courses` | The lead owns the multi-course corpus and the only Python engine with a test gate. | Vendors a byte-identical copy at `specs/education/schema.json`. |
| Schema evaluation | [`software/src/education_contract/schema.py`](../../software/src/education_contract/schema.py) | Reads the schema at call time; no second rule copy. | Uses the qualified producer through its explicit-root API. |
| Coherence rules (DAG, edge/prerequisite agreement, term resolution) | [`software/src/education_contract/rules.py`](../../software/src/education_contract/rules.py) | JSON Schema cannot express them; one implementation for the group. | Runs it over its own bundle before committing. |
| Prerequisite graph semantics and rendering | `Active_Skillference` `src/curriculum/model.py` and `src/curriculum/graph.py` | It is the only member with a validated, rendered, exported prerequisite DAG (`CurriculumGraph.validate()`, `topological_order()`, `prerequisite_edges()`). | Exports its graph to `education-contract/v1`; the lead validates the export. |
| Glossary term corpus | `cognitive` `knowledge_base/glossary.md` | Largest authored term set in the group, with typed frontmatter and `[[wikilink]]` identity. | Emits terms with `term_id` equal to its wikilink target. |
| Member adoption state and drift | [`software/src/education_contract/registry.py`](../../software/src/education_contract/registry.py) | One place decides adopted / pending / diverged. | Commits the pointer and the vendored schema. |
| Course-tree transcription | [`software/src/education_contract/catalog.py`](../../software/src/education_contract/catalog.py) | Turns `course_development/` into a bundle without inventing fields. | Copies the extractor for its own tree shape. |

---

## 3. Rules

Schema violations are `EC0xx`; coherence rules are `EC1xx`; adoption rules are `EC2xx`.

| Rule | Rejects |
| --- | --- |
| EC101 | A `unit_id` declared twice in one document. |
| EC102 | An `objective_id` declared twice in one unit. |
| EC103 | A `term_id` declared twice. |
| EC104 | The same `from_unit` → `to_unit` edge declared twice. |
| EC105 | A unit that requires itself. |
| EC106 | An edge endpoint that is not a declared unit. |
| EC107 | A cycle in the **hard** edges. |
| EC108 | `unit.prerequisites` that does not equal the unit's inbound hard edges. |
| EC109 | The same pair declared both `hard` and `soft`. |
| EC110 | A `glossary_terms` entry that is not declared in `glossary`. |
| EC111 | The same term text defined twice under different ids. |
| EC112 | The same objective statement repeated inside one unit. |
| EC120 | Two repositories claiming the same `unit_id` (cross-document). |
| EC121 | One `term_id` meaning different things in two repositories (cross-document). |
| EC201–EC208 | A member pointer or bundle that is missing, unreadable, or invalid. |
| EC210–EC213 | The registry's own digest, contract identity, or contract-document path. |

---

## 4. Members

The [member registry](../../specs/education/contract.json) owns the roster.
The table records the 2026-11-29 snapshot and later dated updates. The GNN
pin records parser conformance separately from Education contract adoption.

| Member | Teaching surface or local gate | Education pointer | GNN pin |
| --- | --- | --- | --- |
| `courses` | `./run.sh contract` and the [GNN syntax lab](../../course_development/gnn/01_gnn_syntax/lab.md) | Present | `.github/gnn-pin.json`, v5.2.1 |
| `cognitive` | Authored glossary and learning roadmap; `./run.sh docs` and `./run.sh gnn` use the current quality runner | Pending | `specs/gnn-pin.json`, v5.2.1 |
| `fundamentals` | Chapter exercises and weather model; `./gate.sh contract` and `./gate.sh gnn` | Present | `specs/gnn-pin.json`, v5.2.1 |
| `GEN24` (archived) | Archived read-only reference; existing GEN24 and NHIM source | Archived 2026-12-09; [archive request #24](https://github.com/ActiveInferenceInstitute/GEN24/issues/24) remains open | `NHIM/gnn-pin.json`, v5.1.0 |
| `gen25` (archived) | Archived read-only reference; existing course material | Archived 2026-12-09; [archive request #16](https://github.com/ActiveInferenceInstitute/gen25/issues/16) remains open | `.github/gnn-pin.json`, v5.1.0 |
| `Parr_et_al_2022_ActInf_Textbook` | Chapter notes and a headless Julia model check; `COURSES_ROOT` selects the producer for `./run.sh education` | Present | `.github/gnn-pin.json`, v5.2.1 |
| `ActiveInferenceImplementations` | Two RxInfer notebooks; `EDUCATION_ROOT` selects the producer for `./run.sh contract` | Present | `specs/gnn-pin.json`, v5.2.1 |
| `ActiveInferenceCategoryTheory` | Adventure syllabus and learner perception exercise; `./run.sh gnn` | Present | `.github/gnn-pin.json`, v5.2.1 |
| `Symposium` | Approved public program; `./gate.sh program` checks the data and builds a temporary site | Pending | `.github/gnn-pin.json`, v5.2.1 |
| `Start` | [Authored Gaussian perception lab](https://github.com/ActiveInferenceInstitute/Start/blob/9237d701bc67885953841242572090c565def9d7/docs/guides/gaussian_perception_lab.md) | [Present on 2026-12-10](https://github.com/ActiveInferenceInstitute/Start/blob/9237d701bc67885953841242572090c565def9d7/education-contract.json) | [v6.0.0](https://github.com/ActiveInferenceInstitute/Start/blob/9237d701bc67885953841242572090c565def9d7/.github/gnn-pin.json) |
| `Active_Skillference` | Validated curriculum graph and learner dashboard; `./gates.sh gnn` checks the discrete agent spec | Pending | `gnn/upstream.json`, v5.2.1 |

Every member carries an `.aii/config.yaml` sidecar. The canonical platform reader
resolves `docs[]` relative to `.aii/`, whereas `artifacts[].path` is repository-relative.
Do not prepend `.aii/` to an already sidecar-relative document or infer missing
paths from a repository-root lookup. Generated projections belong to the
source-bound canonical renderer, not a handwritten replacement.

---

## 5. What the group repeats today

Measured on 2026-11-12 in the member checkouts. A concern copied in two repositories is
duplication; copied in four it is a contract.

| Concern | Copies | Evidence |
| --- | --- | --- |
| Gate-arm dispatch shell (`case` over arm names) | 10 | `courses/run.sh:88`, `fundamentals/gate.sh:166`, `GEN24/run.sh:90`, `gen25/run.sh:136`, `Parr_et_al_2022_ActInf_Textbook/run.sh:16`, `ActiveInferenceImplementations/run.sh:157`, `ActiveInferenceCategoryTheory/run.sh:37`, `Symposium/gate.sh:80`, `Active_Skillference/gates.sh:107`, `Start/scripts/gate.py:65` |
| Relative-link checker | 6 Python + 1 npx + 1 pytest | `courses/software/scripts/check_docs.py:51-55`, `Parr_et_al_2022_ActInf_Textbook/scripts/check_docs.py:33-36`, `Symposium/scripts/check_docs.py:24-70`, `ActiveInferenceCategoryTheory/.github/scripts/check_docs.py:45-68`, `GEN24/scripts/check_docs_links.py`, `ActiveInferenceImplementations/scripts/check_docs_links.py`, `Active_Skillference/scripts/check_docs_links.py`, `gen25/run.sh:138` (markdown-link-check), `fundamentals/gate.sh:59` (pytest contracts) |
| Gate-metrics generator | 4 | `courses/software/scripts/generate_gate_metrics.py`, `GEN24/scripts/gate_metrics.py`, `ActiveInferenceImplementations/scripts/measure_gates.py`, `Active_Skillference/scripts/z_generate_gate_metrics.py` |
| GNN pin loader + tag/commit peel + version assertion | 7 | `courses/software/scripts/verify_gnn_conformance.py:33-81`, `Parr_et_al_2022_ActInf_Textbook/scripts/check_gnn_conformance.py:36-57`, `ActiveInferenceCategoryTheory/.github/scripts/check_gnn.py:25-45`, `fundamentals/scripts/validate_gnn_spec.py:3-33`, `ActiveInferenceImplementations/scripts/validate_gnn_spec.py:3-63`, `Start/scripts/check_gnn_pin.py:19-46`, `gen25/scripts/gnn_conformance.py:32-72` |
| GNN pin file location and field names | 3 spellings | `revision`+`tag` (`courses/.github/gnn-pin.json`), `commit`+`tag`+`parser_files` (`cognitive/specs/gnn-pin.json`), `commit`+`release`+`parser_files` (`GEN24/NHIM/gnn-pin.json`); pin path is `.github/`, `specs/`, or `NHIM/` |
| Manuscript variable builder | 2 | `fundamentals/manuscript/variables.yaml` + `scripts/render_manuscript.py`, `Active_Skillference/src/manuscript/variables.py:24` + `scripts/render_manuscript.py` |
| Learning objectives written three times per unit | 513 units, 4 772 statements | `module.md` 1 835, `README.md` 1 307, `dashboard.html` 1 630; **0** units agree on all three, 283 agree between `module.md` and `dashboard.html` |
| Glossary authored per course in four formats | 14 files, 0 shared term ids | `course_development/*/resources/glossary.md`; bold-bullet, `###`-heading, and mixed layouts |
| Prerequisite chain expressed as ASCII art | 1 per course | `course_development/active_inference/resources/learning_pathways.md:12-21` |

The objective and glossary rows are why the schema exists: the same fact is authored
three times and already disagrees with itself.

---

## 6. Adoption

A member adopts the contract by committing three things:

1. `specs/education/schema.json` — a byte-identical copy of the canonical schema.
2. `education-contract.json` at the repository root:

   ```json
   {
     "contract": "education-contract/v1",
     "schema_sha256": "<sha256 of specs/education/schema.json>",
     "bundles": ["specs/education/<name>.json"]
   }
   ```

3. Each bundle named in `bundles`, validating against the schema and the rules above.

`./run.sh contract` reports `adopted`, `pending`, or `diverged` per member. A diverged
member fails the gate; `--strict` also fails a pending one. The digest is the drift test:
edit the canonical schema and every member that has not re-vendored it is reported as
diverged, with the expected and actual digests.

### Explicit source and member roots

`check_member(member_root, spec, *, canonical_schema, repo_root=None)` accepts
`repo_root` for the actual member checkout; it does not infer a sibling name.
Legacy `member_root/spec.id` layout remains the explicit alternative.
`check_contract(..., member_paths={member_id: checkout})` selects individual members.
The CLI accepts repeated `--member-path ID=PATH`; `--repo-root` selects the
registry/export owner. Relative arguments retain caller-relative meaning.

Pointers, schema copies and every bundle must stay inside their member checkout.
Schema admission precedes semantic rules; group EC120/EC121 checks see every
bundle, not only the first. Malformed, missing or diverged inputs fail with
structured diagnostics. `./run.sh contract --json` emits one complete JSON value
covering checker and exporter; failure in either phase is nonzero.

The textbook adapter now uses this actual producer and passed its explicit-root
member controls and real CLI. This does not author missing topics, objectives,
glossary definitions or prerequisite edges for any other member.

### Work still needed

- `courses` owns the generated core bundle. Additional bundles require
  author-supplied objectives, topics and prerequisite edges with provenance.
- `cognitive` owns its glossary and roadmap. A bundle can reuse the glossary's
  term identifiers and the roadmap's explicitly authored learning order.
- `Active_Skillference` owns the validated curriculum graph. Its authored
  objectives and required prerequisites support a graph export. Related skills
  remain advisory unless the curriculum declares an actual requirement.
- `Symposium` can use its approved program as a source for sessions. An
  education bundle still needs author-supplied objectives for its units.
- `GEN24` and `gen25` are archived read-only references. Their roster and pin
  records stay as recorded; the open archive requests do not reopen them.

Use the real member checkouts for a group report. The checker reports pending
or unavailable members, and `--strict` fails when either remains. A member's
ordinary gate and a focused bundle check can still establish that member's
own result.

---

## 7. Verification

```bash
./run.sh contract                      # registry + every member copy
./run.sh contract --strict             # also fail members that have not adopted
./run.sh contract --json               # machine-readable report
./run.sh contract specs/education/active-inference.json   # one bundle
cd software && uv run python scripts/export_education_bundle.py --check
```

`./run.sh contract` is part of `./run.sh all`. It reads member checkouts; it never writes
to them.
