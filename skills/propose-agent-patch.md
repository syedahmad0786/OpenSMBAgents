---
name: propose-agent-patch
description: Draft a high-confidence, additive patch to an agent Markdown file without removing guardrails
inputs: [agent_path, lesson, new_example, confidence]
outputs: [patch_diff, auto_applicable]
version: 1.0
---

# When to use

On meta-call or every N=20 successes when a lesson is stable across tasks.

# Steps

1. Load the current agent `.md`.
2. Propose the smallest additive change (example, tool note, extra eval check).
3. Refuse if the patch deletes a `NEVER` line, widens `# Mission`, or drops human escalation.
4. Set `auto_applicable` true only if `confidence >= 0.9` and the change is additive.
5. Write the proposal to the review queue; do not overwrite the shipped file unless policy allows.

# Failure modes

- Lesson is customer-specific → convert to a graph triple, not an agent patch.
- Conflicting examples → add a constraint, do not keep both without a distinguishing tag.

# Example

Three failures on image PDFs → add one example + a constraint “empty `files.read` ⇒ OCR” to the invoice extractor.
