---
name: self-eval-against-rubric
description: Score the draft artifact against the agent Evaluation Criteria and decide pass/retry
inputs: [artifact, evaluation_criteria, min_score]
outputs: [passed, scores, retry_reason]
version: 1.0
---

# When to use

After a draft is produced, before success reflection and skill extraction.

# Steps

1. Parse `# Evaluation Criteria` into a list of measurable checks.
2. For each check, assign pass/fail or 0–5 with a one-line evidence quote from the artifact.
3. `passed` if all must-pass checks pass and mean score ≥ `min_score` (default 4).
4. If fail, set `retry_reason` to the failing checks only (not a new essay).
5. Return JSON to the controller.

# Failure modes

- Vague criteria (“be good”) → fail the eval harness, not the agent run; file a patch proposal.
- Model scores 5/5 with empty artifact → controller must reject (length/schema guard).

# Example

Hooks writer: 3 posts, each with hook + body + CTA, no invented metrics → pass.
