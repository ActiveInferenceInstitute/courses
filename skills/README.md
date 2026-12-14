# Active Inference Skills for courses

Use this portable bundle to choose a procedure and record what its result supports.

| Skill | Observable output | Role |
| --- | --- | --- |
| [Choose a learning path](aii-choose-learning-path/SKILL.md) | Short lesson sequence with exact source links | Task skill |
| [Run a discrete perception model](aii-discrete-perception/SKILL.md) | Hand-calculated prior-times-likelihood update | Prerequisite |
| [Explain policy selection and exploration](aii-explain-policy-selection/SKILL.md) | Policy comparison with a scope and sign convention | Task skill |

## Choose a workflow

- [courses-college-101-action](https://github.com/ActiveInferenceInstitute/courses/blob/e3876ad422df4d2c3be34d10a513cae2d5ac652a/course_development/active_inference_101/03_mathematical_frameworks/05_action/lab.md) uses `no-install`. Catalogue status `pass`. Recorded run IDs `college101-worksheet-merged`.
- [repo-1153031275](https://github.com/ActiveInferenceInstitute/courses/blob/86eeddc24e8ce491a628be59a5ed732ede608d2e/software/docs/COURSE_CATALOG.md) uses `unspecified runtime`. Catalogue status `reference`. Documentary route.

The source links identify reviewed procedures. Check the runtime, input and revision listed by the route before using a retained check as evidence. Record a new observation separately.

## Install or refresh

Use the [pinned Active Inference Skills source](https://github.com/ActiveInferenceInstitute/aii-active-inference-skills/tree/bf2042e70430b9ec5787559c7fca26b87d3c15aa) with Python 3.14 or 3.15. Set the source and destination to your checkouts. Review the dry run before installing in a project.

```sh
skills_source=/path/to/aii-active-inference-skills
project=/path/to/agent-project
test "$(git -C "$skills_source" rev-parse HEAD)" = "bf2042e70430b9ec5787559c7fca26b87d3c15aa" && \
PYTHONPATH="$skills_source/src" python3.14 -m aii_skills export \
  --target codex --out "$project" --repository ActiveInferenceInstitute/courses --dry-run
```

For Claude Code use `--target claude`. For Markdown that can be read without agent discovery use `--target portable`. An existing managed installation can be upgraded after inspecting conflicts. A fresh export to an empty staging directory gives an independent copy for comparison.

The [selection receipt](repository-selection.json) records the host baseline, source revision, closure and route evidence. The [install manifest](.aii-skills-install.json) maps files to SHA-256 hashes. Each skill directory carries its own license and notices.
