# GNN Syntax Track

> **Quick Navigation**: [Curriculum Home](../README.md) | [Course Development AGENTS](../AGENTS.md) | [Lesson](./01_gnn_syntax/README.md)

A supplementary skills track for the Active Inference Institute curriculum:
reading, writing, and running **Generalized Notation Notation (GNN)**
specifications of generative models.

---

## Why this track exists

The fourteen curriculum courses teach Active Inference as theory, practice, and
domain application. This track adds the *specification layer*: a plain-text
notation in which a generative model is declared once and then checked,
rendered, and executed by the GNN processing pipeline.

GNN was introduced by Smékal and Friedman (2023) as an interlingua for Active
Inference — a notation that "bridges and respects gaps among different modeling
approaches" so that models can be compared and reused across frameworks. The
Institute's Active InferAnt Stream episodes
[014.1](https://www.youtube.com/watch?v=3tYOBVIOLyU) and
[014.2](https://www.youtube.com/watch?v=Y3-FMoaEZYE) document the project's
development, including the "triple play" of text, graph, and executable forms.

> **This track is not one of the fourteen 8-topic spiral courses.** It is not
> included in the 464-module count and does not follow the 8-topic unit
> structure. It is a supporting track, like the YouTube transcript archive.

---

## Contents

| Path | Description |
|------|-------------|
| [`01_gnn_syntax/`](./01_gnn_syntax/) | Lesson: reading a real GNN exemplar section by section, computing its perception update, and running the pipeline |
| [`01_gnn_syntax/models/`](./01_gnn_syntax/models/README.md) | Five verbatim GNN exemplars (GNN v5.1.0) mapped to course levels |

---

## Exemplar mapping

| Level | Exemplar | Concept introduced |
|-------|----------|--------------------|
| Elementary / Family | *(none shipped)* | Story and movement levels do not introduce a text notation |
| Middle school (guided) | `static_perception.md` | Perception as inference over a likelihood |
| High school | `dynamic_perception.md` | Belief updating over time |
| College 101 | `simple_mdp.md` | Action selection |
| Core curriculum | `actinf_pomdp_agent.md` | Canonical full Active Inference agent |
| Advanced 401 | `dirichlet_likelihood_learning.md` | Parameter learning |

---

## Learning path from notation to research

1. **Read a model.** Open the [static perception exemplar](01_gnn_syntax/models/static_perception.md).
   Find the prior D and likelihood A. With equal priors, observing the first
   outcome gives weights 0.45 and 0.10. Normalise them. Your posterior should
   be (9/11, 2/11). Explain why the first hidden state gains probability.
2. **Transfer the model.** Choose a setting below. For transit, for example,
   let the hidden state be whether a train is delayed and the observation be
   a delay alert. Describe a false alarm and identify its entry in A.
3. **Design a comparison.** Predict what happens if both states produce the
   alert equally often. Check your answer by repeating step 1 with identical
   columns. The posterior should equal the prior.

### Optional public research extensions

Use [GNN research](https://github.com/ActiveInferenceInstitute/gnn-research) to explore these settings.
Compare your proposed states and observations with one project's assumptions.

- **Living systems and observation** — [Ants](https://github.com/ActiveInferenceInstitute/gnn-domain-ants), [Bees](https://github.com/ActiveInferenceInstitute/gnn-domain-bees), [Astronomy](https://github.com/ActiveInferenceInstitute/gnn-domain-astronomy).
- **Networks and culture** — [Transit](https://github.com/ActiveInferenceInstitute/gnn-domain-transit), [Supply chains](https://github.com/ActiveInferenceInstitute/gnn-domain-supply-chains), [Music](https://github.com/ActiveInferenceInstitute/gnn-domain-music), [Case law](https://github.com/ActiveInferenceInstitute/gnn-domain-case-law).
- **Evidence and inference** — [Causal discovery](https://github.com/ActiveInferenceInstitute/gnn-domain-causal-discovery), [Proof repair](https://github.com/ActiveInferenceInstitute/gnn-domain-proof-repair), [Replication design](https://github.com/ActiveInferenceInstitute/gnn-domain-replication-design).

For a reproducibility exercise, choose one tool and identify its inputs and
outputs in its documentation. Use [GNN benchmarks](https://github.com/ActiveInferenceInstitute/gnn-benchmarks)
to look for a comparison that holds the input model fixed.

[gnn-categorical](https://github.com/ActiveInferenceInstitute/gnn-categorical) ·
[gnn-models](https://github.com/ActiveInferenceInstitute/gnn-models) ·
[gnn-connector](https://github.com/ActiveInferenceInstitute/gnn-connector) ·
[gnn-router](https://github.com/ActiveInferenceInstitute/gnn-router) ·
[gnn-orchestrate](https://github.com/ActiveInferenceInstitute/gnn-orchestrate) ·
[gnn-execute](https://github.com/ActiveInferenceInstitute/gnn-execute) ·
[gnn-viz](https://github.com/ActiveInferenceInstitute/gnn-viz)

### Record the versions independently

For a GNN research release, record the repository, commit and exact tag.
The first tag on a UTC date uses `vYYYY.MM.DD`. Later tags that day add
`.N` in order (`.1`, `.2`, …). The exemplar declares `GNN v1` under
`GNNVersionAndFlags`. This describes model syntax. Record installed package
versions separately and keep the course conformance pin for the lab.

---

## Running the pipeline over the exemplars

Use the GNN checkout selected by the [course conformance pin](../../.github/gnn-pin.json).
[Part 2 of the lab](01_gnn_syntax/lab.md#part-2-run-the-pipeline) walks through
installing that checkout's environment, parsing and type-checking all five
exemplars, and optionally rendering and running the static perception model
with PyMDP. It also explains how to verify the execution result.

The [GNN conformance check](../../.github/GNN.md) verifies parsing, syntax, and
types for the same five exemplars. The [exemplar provenance](01_gnn_syntax/models/README.md)
records the GNN release from which the course files were copied.

---

## Publishing

The track is registered in `COURSE_REGISTRY` (ID `gnn`) and enabled in
`publish.toml`, so the standard pipeline renders it like any other content tree:

```bash
cd software && uv run python scripts/generate_all_outputs.py --course gnn --formats txt,md
```

---

## References

- Smékal, J., & Friedman, D. A. (2023). *Generalized Notation Notation for
  Active Inference Models.* Zenodo. <https://zenodo.org/records/7803328>
- Active Inference Institute. *Generalized_Notation_Notation* repository.
  <https://github.com/ActiveInferenceInstitute/Generalized_Notation_Notation>
- Transcripts: [Episode 014.1](../youtube/active-inferant-stream/17_active-inferant-stream-014-1-generalized-notation-notation/module.md),
  [Episode 014.2](../youtube/active-inferant-stream/18_active-inferant-stream-014-2-generalized-notation-notation/module.md)

---

> *"Minimize surprise. Maximize evidence."* — Active Inference Institute
