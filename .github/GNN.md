# GNN conformance

| Field | Value |
| --- | --- |
| Workflow | [`.github/workflows/ci.yml`](workflows/ci.yml) |
| Job key | `gnn-conformance` |
| Display name | `gnn conformance (pinned)` |
| Local arm | `./run.sh gnn` |
| Implementation | [`software/scripts/verify_gnn_conformance.py`](../software/scripts/verify_gnn_conformance.py) |
| Pin file | [`.github/gnn-pin.json`](gnn-pin.json) |
| Pin schema | `gnn-importer-pin/v1` |
| Pinned repository | `ActiveInferenceInstitute/Generalized_Notation_Notation` |
| Pinned release | `v6.0.0` |
| Pinned revision | `fe5f9cc0d717e71e3855e0029843da4cc98ef3d4` |

The job and local arm use the same non-mutating verifier. Select an already
prepared `COURSES_GNN_PYTHON` and explicit `COURSES_GNN_MODE=source|installed`.
Both modes require independent frozen bootstrap and complete manifest bytes via
`COURSES_GNN_BOOTSTRAP` and `COURSES_GNN_MANIFEST`. Source mode additionally
requires `COURSES_GNN_PACKAGE_ROOT` and `PYTHONPATH` resolving that exact source.
Installed mode requires genuine matching PEP 610 Git origin plus full content;
it never falls back to source mode. Neither the gate nor its controls install GNN.

The bootstrap digest is checked before executing those exact bytes. All parser
imports and verdicts stay inside the source guard. Receipts remain provisional
until the post-execution guard succeeds; prior imports, foreign roots and
changed/missing/extra package files are rejected.

## What it parses

- The five committed exemplars in
  [`course_development/gnn/01_gnn_syntax/models`](../course_development/gnn/01_gnn_syntax/models)
  (`README.md` in that directory is not an exemplar). The count is asserted, so
  adding or removing a sketch without updating the check fails the job.
- Each sketch is passed by filesystem path to `parse_gnn_formal`, must have no
  parse errors, and must pass `validate_gnn_syntax`.
- The real serial type checker runs inside the same guard and must return
  literal `True`; warning value `2` is not success.

## What it does not do

- It does not scan the rest of the repository for `*.gnn.md`; adding a
  repository-owned model elsewhere does not change the job's scope.
- It does not render framework code or execute models. Parse and type-check
  results do not depend on a renderer being installed.
- Both modes verify parsing, syntax and types for the same five models.
  The local installed control also records the genuine VCS origin. Source
  mode does not verify installed provenance. Scientific execution and foreign
  VCS environments are outside this qualification.
- The historical frozen bootstrap `f638d4c0…` had a documented limitation
  when normalizing malformed non-GitHub installed-origin URLs.

## Setup actions

The workflow does **not** use the shared composite action
`ActiveInferenceInstitute/.github/.github/actions/setup-python-uv@7159e67315330aac8e414aebae0ad1e999a41448`.
The GNN job selects the exact source artifact and provisions dependencies outside
the gate. It downloads the reviewed [bootstrap](https://raw.githubusercontent.com/ActiveInferenceInstitute/Generalized_Notation_Notation/e9fc507386259a6d04f45ae0e1e5991d0b0cec28/gnn_bootstrap.py) and
[complete v6.0.0 source manifest](https://raw.githubusercontent.com/ActiveInferenceInstitute/Generalized_Notation_Notation/56024aa2ba7a07864eb9c985df2d23dc1914392d/interop/v6.0.0-fe5f9cc0-source-manifest.json). The verifier checks
bootstrap `e04e9114…` and the 1,281-file
manifest `2913acea…` before importing the pinned
revision `fe5f9cc0d717e71e3855e0029843da4cc98ef3d4`.
The hosted lane selects source mode. The local installed-origin lane uses
`COURSES_GNN_INSTALLED_PYTHON` to select a genuine VCS installation.

## Updating the pin

Pin migration is an owner decision, not a way to make a failing check green.
It requires a matching independently reviewed bootstrap/manifest, compatible
prepared runtime and actual affected consumer proof. Do not change the pin or
rewrite generated metrics merely to align releases across the estate.
