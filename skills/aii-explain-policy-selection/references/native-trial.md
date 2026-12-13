# Trace one native decision

Use the Step-by-Step repository's pinned source and locked Python 3.14 environment. Choose a fresh output directory.

```sh
uv sync --locked
uv run --locked step-by-step lesson explore-exploit --output output/explore-exploit
```

Open the trial traces beside `models/explore_exploit.md`. Identify the context and location factors, the cue and reward modalities, the observation time, and one possible action. Read one policy column in `V` or `V_controls` and name the immediate action it prescribes. Find the policy beliefs before and after the cue where applicable. Sum the policy masses sharing the same immediate action before applying action precision. Preserve the distinction between the probability of a whole policy and the marginal probability of its first action. [Native policy-inference chapter](https://github.com/ActiveInferenceInstitute/Step_By_Step_Active_Inference/blob/30c25a2a730e639c97858b286b447e9e711d46cd/docs/manuscript/30_policy_inference.md)
