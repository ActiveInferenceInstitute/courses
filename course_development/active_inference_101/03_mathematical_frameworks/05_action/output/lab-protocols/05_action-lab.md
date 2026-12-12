# Lab: Expected Free Energy and Policy Selection

> **Learning Goal:** Compute and decompose EFE for simple policies and analyze exploration-exploitation trade-offs.

## Part 1: EFE for Simple Policies

**Scenario**: A foraging agent with two policies:

- π₁: Go to known food source (certain food, no new information)
- π₂: Explore unknown area (uncertain food, high information gain)

Use outcome scores `C = [food: +3, no_food: -1]`. In this exercise,
pragmatic value is the expected outcome score and epistemic value is expected
information gain in nats. Use equal numerical weights for the two terms and
define the cost as `G = -(pragmatic value + epistemic value)`.

1. For π₁: Expected observation = food (100% certain). Compute pragmatic value.
2. For π₁: Information gain = 0 (already knows this area). Compute epistemic value.
3. For π₂: Expected observation = food (50%) or no_food (50%). Compute pragmatic value.
4. For π₂: A cue reveals which of two equally likely contexts applies. The cue
   reduces uncertainty from `ln(2)` nats to zero, giving epistemic value `ln(2)`.
5. Compute G(π) for each policy. Which has the lower cost?


<div style="border: 1px solid #ccc; border-radius: 4px; min-height: 96px; padding: 8px; margin: 8px 0; background-color: #fafafa;"><em style="color: #999; font-size: 0.85em;">Write your response here</em></div>


## Part 2: Exploration-Exploitation Dynamics

> **Learning Goal:** See how the balance shifts with uncertainty.

**Exercise**: Change only the known source's predicted probability of food.
Its epistemic value stays at zero. The exploratory policy retains its expected
outcome score and information gain from Part 1.

| Food probability at the known source | Pragmatic value (π₁) | Pragmatic value (π₂) | Epistemic value (π₂) | Which policy has lower cost? |
| --- | ---: | ---: | ---: | --- |
| 100% | +3 | +1 | ln(2) | |
| 70% | +1.8 | +1 | ln(2) | |
| 50% | +1 | +1 | ln(2) | |

As a check, the exploratory cost is `-(1 + ln(2))`, about `-1.693`. It lies
between the exploitation costs at 70% and 50%. Explain which term changed and
why the preference switches across these cases.


<div style="border: 1px solid #ccc; border-radius: 4px; min-height: 96px; padding: 8px; margin: 8px 0; background-color: #fafafa;"><em style="color: #999; font-size: 0.85em;">Write your response here</em></div>


## Part 3: Policy Precision (γ)

> **Learning Goal:** Understand how γ affects action selection.

**Exercise**: Two policies with G(π₁) = -5 and G(π₂) = -3 (lower is better, so π₁ is preferred).

Compute P(π₁) = softmax(-γ × G(π)) for different γ values:

| γ | P(π₁) | P(π₂) | How decisive? |
|---|-------|-------|--------------|
| 0.1 | | | |
| 1.0 | | | |
| 10.0 | | | |

Hint: softmax(-γ × G) = exp(-γG) / Σexp(-γG)


<div style="border: 1px solid #ccc; border-radius: 4px; min-height: 96px; padding: 8px; margin: 8px 0; background-color: #fafafa;"><em style="color: #999; font-size: 0.85em;">Write your response here</em></div>


## Part 4: Flat C Vector — Pure Curiosity

> **Learning Goal:** Analyze what happens when there are no preferences.

**Exercise**: If C = [0, 0, 0] (no preferences), what is the pragmatic value for any policy?

- If pragmatic value is zero, what is the only remaining drive?
- What kind of behavior would this agent exhibit?
- Is this a good model of infant exploration?


<div style="border: 1px solid #ccc; border-radius: 4px; min-height: 96px; padding: 8px; margin: 8px 0; background-color: #fafafa;"><em style="color: #999; font-size: 0.85em;">Write your response here</em></div>


## Part 5: Reflection

In 150 words, reflect: The EFE decomposition shows that a single mathematical quantity (Expected Free Energy) can explain both goal-directed behavior and curiosity. Why is this unification theoretically important? Are there behaviors this framework cannot explain?


<div style="border: 1px solid #ccc; border-radius: 4px; min-height: 96px; padding: 8px; margin: 8px 0; background-color: #fafafa;"><em style="color: #999; font-size: 0.85em;">Write your response here</em></div>


## Lab Summary

| Part | Skill Practiced | Key Concept |
|------|----------------|-------------|
| 1 | EFE computation | Pragmatic + Epistemic decomposition |
| 2 | Trade-off analysis | Exploration-exploitation dynamics |
| 3 | Softmax computation | Policy precision γ |
| 4 | Edge case analysis | Pure curiosity agents |
| 5 | Theoretical reflection | Unification of goals and curiosity |
