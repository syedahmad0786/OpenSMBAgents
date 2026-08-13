---
name: extract-skill-from-trajectory
description: Turn a novel successful trajectory into a reusable skill file and index it
inputs: [trajectory, reflection, agent, eval_passed]
outputs: [skill_path_or_null]
version: 1.0
---

# When to use

On final success when the procedure is likely to recur and is not already in `skills/`.

# Steps

1. Abort if `eval_passed` is false or outcome is not success.
2. Summarize the procedure as goal, inputs, steps, outputs, failure modes.
3. Embed the draft; search existing skills. If cosine ≥ 0.88 and I/O match, increment `use_count` and stop.
4. Run `anonymize-before-persist`. Abort on residual PII.
5. If confidence ≥ 0.8 and harness allowlist says auto: write `skills/<slug>.md` and index.
6. Else write `skills/local/review/<slug>-draft.md` and log the review queue.

# Failure modes

- Trajectory is a one-off customer fact, not a procedure → return null.
- Steps depend on a private spreadsheet path → generalize or reject.
- Duplicate under a different title → merge, do not fork.

# Example

Successful “three-email abandoned cart for physical Shopify SKUs” → new skill `shopify-physical-cart-3email-skeleton` with merge tags, not customer emails.
