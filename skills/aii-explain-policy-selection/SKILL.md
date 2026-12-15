---
name: aii-explain-policy-selection
description: "Teach or work a College 101 exercise on expected free energy, exploration versus exploitation, policy precision, or how posterior policy probabilities determine action probabilities."
---


# Explain policy selection and exploration

Allow about 45 minutes for the paper exercise. Begin after the learner can normalize a prior-times-likelihood update. The College 101 Action lab provides the pedagogical entry point. The Step-by-Step `explore-exploit` lesson adds an executable generative model and policy trace. [College 101 Action lab](https://github.com/ActiveInferenceInstitute/courses/blob/e3876ad422df4d2c3be34d10a513cae2d5ac652a/course_development/active_inference_101/03_mathematical_frameworks/05_action/lab.md) · [Step-by-Step lesson registry](https://github.com/ActiveInferenceInstitute/Step_By_Step_Active_Inference/blob/30c25a2a730e639c97858b286b447e9e711d46cd/catalog/lessons.json)

## Procedure

1. Choose a paper calculation or a native trial. Identify the hidden context, outcomes, and quantities the user can observe.
2. Have the learner predict the preferred policy, then compare modeled outcomes and information gain under a declared cost convention.
3. For a native run, distinguish whole-policy probability from the combined probability of policies that prescribe the same first action.

## Check transfer

Give the learner an unfamiliar predicted food probability or change the initial context uncertainty. Ask them to report expected outcome score, information gain, cost-sign convention, normalized policy probabilities, and which assumptions changed. In the native case, ask them to label one observed variable and one hidden variable. Assess the result against the declared inputs. Label any native replay with source, environment and trace path, and distinguish it from a paper exercise.

## Separate changed predictions from changed precision

In the paper example, set the exploit food probability to `1.0`, `0.7` and `0.5` in turn. The exploration cue reveals a uniform binary context, yielding `ln(2)` nats under the stated assumptions. Holding those assumptions fixed, the retained exercise prefers exploit, exploit and then explore. In the separate precision comparison, hold the costs fixed and vary only policy precision.

Report the outcome and information terms, declared cost sign, policy probabilities and chosen action with their own labels. If multiple policies start with the same action, combine their probabilities to obtain the marginal for that action. A trace that records actions alone cannot identify the full policy distribution.

## First check

Start with the two-policy paper case and report expected outcomes, information gain, and the choice under its stated cost sign. For a separate interpretation check suppose three policies have probabilities 0.3, 0.3 and 0.4. If the first two share their first action, that action has marginal probability 0.6 even though the third policy is individually most probable. Report which selection rule the trace actually used.

## Choose a reference

- [Compare two policies on paper](references/paper-policy.md). Use the finite example to explain cost, expected information gain, and policy precision.
- [Trace one native decision](references/native-trial.md). Run the pinned Step-by-Step lesson and locate the actual policy and action quantities.

## Inputs

- A categorical belief update and familiarity with the exponential function
- Outcome preferences and predictive distributions for each policy
- A declared expected free-energy cost convention and precision

## Expected outputs

- Policy comparison with a scope and sign convention
- Normalized action or policy probabilities
- Explanation of the value of an informative observation

## Skill prerequisites

- aii-discrete-perception

## Sources

- <https://github.com/ActiveInferenceInstitute/courses/blob/e3876ad422df4d2c3be34d10a513cae2d5ac652a/course_development/active_inference_101/03_mathematical_frameworks/05_action/lab.md>
- <https://github.com/ActiveInferenceInstitute/Step_By_Step_Active_Inference/blob/30c25a2a730e639c97858b286b447e9e711d46cd/catalog/lessons.json>
- <https://github.com/ActiveInferenceInstitute/Step_By_Step_Active_Inference/blob/30c25a2a730e639c97858b286b447e9e711d46cd/docs/manuscript/30_policy_inference.md>
