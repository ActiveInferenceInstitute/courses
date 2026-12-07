# Lab: Reading and Running a GNN Specification

> **Learning Goal:** Read a real GNN exemplar section by section, compute the perception update it describes, and run the GNN pipeline over the shipped models.

## Part 1: Read the Exemplar

> **Learning Goal:** Identify each section of a GNN file and what it declares.

Open [`models/static_perception.md`](./models/static_perception.md). For each section listed below, write the value the exemplar gives:

| Section | Value in the exemplar |
|---------|-----------------------|
| `ModelName` | {fill:textarea rows=1} |
| `StateSpaceBlock` — dimensions and type of `A` | {fill:textarea rows=1} |
| `StateSpaceBlock` — dimensions and type of `D` | {fill:textarea rows=1} |
| `Connections` — which variables point into `o` | {fill:textarea rows=1} |
| `Time` | {fill:textarea rows=1} |
| `ActInfOntologyAnnotation` — what `A` means | {fill:textarea rows=1} |
| `ModelParameters` — `num_hidden_states`, `num_obs` | {fill:textarea rows=1} |

Then answer: which two sections separate *declaration* from *value*, and why is that separation useful when comparing two models?

{fill:textarea}

## Part 2: Run the Pipeline

> **Learning Goal:** Parse and type-check the five course exemplars. Optionally render and run one model with PyMDP.

Use a [GNN v6.0.0 checkout](https://github.com/ActiveInferenceInstitute/Generalized_Notation_Notation/tree/574a43ed25670d52e1e6c0a8418ab25cb2f47041), matching the current [course conformance pin](../../../.github/gnn-pin.json). Run the commands from that checkout. Set `MODELS` to the absolute path of this module's model directory. Keep the generated files in a temporary directory.

```bash
uv sync --frozen --python 3.14
MODELS=/absolute/path/to/courses/course_development/gnn/01_gnn_syntax/models
lab_output=$(mktemp -d)

uv run --frozen --no-sync python src/gnn/main.py \
  --target-dir "$MODELS" --output-dir "$lab_output/check" --only-steps "3,5"
```

Open `check/3_gnn_output/gnn_processing_results.json` and
`check/5_type_checker_output/type_check_results.json` inside `$lab_output`.
Find the entries for all five exemplars and compare the parser and checker
results.

For an optional native run, copy only the static perception model and select
PyMDP explicitly:

```bash
mkdir "$lab_output/one-model"
cp "$MODELS/static_perception.md" "$lab_output/one-model/"
uv run --frozen --no-sync python src/gnn/main.py \
  --target-dir "$lab_output/one-model" --output-dir "$lab_output/pymdp" \
  --only-steps "3,5,11,12" --frameworks pymdp
```

Compare the requested and completed steps in `$lab_output/pymdp/PIPELINE_REPORT.md`.
A successful PyMDP execution also produces
`pymdp/12_execute_output/static_perception/pymdp/simulation_data/simulation_results.json`.
The command can report exit status 2 if execution succeeded with warnings.
Read the execution report and look for `success` in the simulation JSON before
recording a result.

| Step | What it reported | Which models were affected |
|------|------------------|----------------------------|
| 3 — parse | {fill:textarea rows=1} | {fill:textarea rows=1} |
| 5 — type check | {fill:textarea rows=1} | {fill:textarea rows=1} |
| 11 — render | {fill:textarea rows=1} | {fill:textarea rows=1} |
| 12 — execute | {fill:textarea rows=1} | {fill:textarea rows=1} |

Why do steps 3 and 5 need only the GNN environment, while step 12 also needs the selected simulator?

{fill:textarea}

## Part 3: Compute the Perception Update

> **Learning Goal:** Apply the exemplar's single-observation update to two alternative readings of the same sensor.

The exemplar declares `A = {(0.9, 0.2), (0.1, 0.8)}` and `D = (0.5, 0.5)`. The update is:

```text
q(s) = D[s] · A[o,s] / Σ_j D[j] · A[o,j]
```

1. Compute `q(s)` for `o = 0`. Show numerator, denominator, and the two posterior values.
2. Compute `q(s)` for `o = 1`. Show the same steps.
3. Compare the largest probability in the two posteriors. Which reading leaves the agent more confident, by how much, and why? Start from the same prior for both readings.

Check your arithmetic against the parameter values extracted from the shipped
model. From the same GNN checkout, use `MODELS` and `lab_output` above:

```bash
uv run --frozen --no-sync gnn extract "$MODELS/static_perception.md" \
  --strict --json > "$lab_output/static-perception.json"
uv run --frozen --no-sync python - "$lab_output/static-perception.json" <<'PY'
from fractions import Fraction
import json
import sys

with open(sys.argv[1], encoding="utf-8") as source:
    report = json.load(source)

assert report["status"] == "success", report
model = report["data"]
prior = [Fraction(str(value)) for value in model["D_vector"]]
for observation, likelihood in enumerate(model["A_matrix"]):
    joint = [p * Fraction(str(value)) for p, value in zip(prior, likelihood, strict=True)]
    evidence = sum(joint)
    posterior = tuple(weight / evidence for weight in joint)
    print(f"o={observation}: {posterior[0]}, {posterior[1]}")
PY
```

The posteriors are `(9/11, 2/11)` for `o = 0` and `(1/9, 8/9)` for `o = 1`.
Observation 1 has the larger maximum by `7/99`, about 7.1 percentage points.

{fill:textarea}

## Part 4: Follow the Model Up the Levels

> **Learning Goal:** See how each curriculum level adds one new idea to the same notation.

Pick the exemplar for your level from the table in [`module.md`](./module.md#5-which-model-for-which-course-level) and open it.

| Level | File | New sections or variables compared with `static_perception.md` |
|-------|------|----------------------------------------------------------------|
| Dynamic perception | `dynamic_perception.md` | {fill:textarea rows=1} |
| Simple MDP | `simple_mdp.md` | {fill:textarea rows=1} |
| Full POMDP agent | `actinf_pomdp_agent.md` | {fill:textarea rows=1} |
| Parameter learning | `dirichlet_likelihood_learning.md` | {fill:textarea rows=1} |

The static-perception file already declares transitions and actions. Which
parts of the full POMDP exemplar help explain how an agent chooses among
its available actions?

{fill:textarea}

## Part 5: Reflection

In 150 words, reflect: how does reading the model as text change your understanding compared with reading only its equations or only its code?

{fill:textarea}

## Lab Summary

| Part | Skill Practiced | Key Concept |
|------|----------------|-------------|
| 1 | Reading GNN sections | Declaration vs. value, ontology annotation |
| 2 | Running the pipeline | Parse, type-check, render, execute |
| 3 | Hand computation | Bayes' rule as a likelihood update |
| 4 | Model comparison | One new idea per level |
| 5 | Reflection | Notation as a shared language |
