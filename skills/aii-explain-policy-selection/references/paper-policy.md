# Compare two policies on paper

1. Define a hidden binary context and the outcomes that can be observed. Give food a score of `3` and no food a score of `-1`. Set the exploitation policy's predicted probability of food to `1.0`, `0.7`, and `0.5` in three comparisons. Its cue is uninformative, so its information gain about context is zero.
2. Set the exploration policy's food probability to `0.5`. Give exploration a separate observation that perfectly reveals an initially uniform binary context. The expected information gain about that context is `ln(2)` nats. This example stipulates equal numerical weights for natural-log information gain and the outcome score. The expectation over food is `3p - (1-p)`; compute it for both policies.
3. Use the toy cost `G = -(expected outcome score + expected information gain)`. The lower cost is preferred. Exploration's score is `1 + ln(2)`, so exploitation is preferred at `1.0` and `0.7`, and exploration is preferred at `0.5`. Specify whether a tabulation shows costs to minimize or scores to maximize.
4. For a separate precision exercise, fix policy costs to `[-5, -3]` and equal prior policy weights. Compute the probabilities with `softmax(-gamma * G)` at `gamma = 0.1, 1, 10`. Verify that they sum to one and that the lower-cost policy gains probability as `gamma` rises. Policy precision scales the preference among policies. Sensory precision changes how strongly observations affect inference.

Ask the learner to predict outcomes before checking the calculations. The catalogue records an independent finite exercise under `college101-policy-selection`. This fixture checks the arithmetic under its stated toy assumptions. The upstream model uses separate time-indexed policy distributions and a richer generative model.

## Locate the preference boundary

Let `p` be the exploit policy's predicted food probability. Its score is `4p - 1`, and the explore score stays `1 + ln(2)` in this exercise. Set these equal to obtain the tie at `p = (2 + ln(2)) / 4`, about `0.6733`. Try one probability on either side and explain the change in preference. At the tie, the two policies are equally probable under the same prior weight and finite precision.

For a different cue, first calculate its information gain under the declared context prior and likelihood. Recalculate the boundary only after identifying which predicted outcomes and numerical weights remain fixed.

## Distinguish a policy cost change from a prior change

Start with two one-step policies, equal costs and equal priors. The posterior weights should match. Change just one prior, then separately restore the priors and change just one cost. Record the sign convention and the normalization for both comparisons. Increased precision alone leaves equal-cost, equal-prior policies tied.

## Compute the first-action marginal

Consider a posterior over three policies with probabilities `[0.3, 0.3, 0.4]`. The first two policies begin with observe and the last begins with wait. Group by first action to get observe at 0.6 and wait at 0.4. A procedure taking the first action of the most probable whole policy would select wait. A procedure taking the most probable first action would select observe. Both use the same policy posterior, so record the aggregation rule separately from the output.
