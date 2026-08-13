---
name: retrieve-working-set
description: Build a token-budgeted working set from graph, episodic memory, and skills before planning
inputs: [task, agent, token_budget, as_of]
outputs: [working_set]
version: 1.0
---

# When to use

Step 1 of every agent workflow, before Thought.

# Steps

1. Extract entities and task type from the user message (no tools yet, or a cheap NER pass).
2. `graph.query` those entities as of `as_of`.
3. `memory.retrieve` with the task question, filter `agent` or category, `k=5`.
4. Skill search with the mission + task, `k=3`.
5. Pack into `working_set` under `token_budget` (default 3000). Priority: graph current facts > last failure reflection > skills > older episodes.
6. Drop items that fail anonymize or belong to another `workspace_id`.

# Failure modes

- Empty stores → return empty lists; do not hallucinate “remembered” facts.
- Over-budget → drop oldest episodic first, never drop contradicting graph facts (include both + flag).

# Example

Task “rewrite GBP description for Riverside HVAC” → graph node `Riverside HVAC` + last local-SEO reflection + skill `gbp-secondary-city-optimizer`.
