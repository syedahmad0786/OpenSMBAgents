# Shared skill library

Voyager-style **executable procedures** that any agent can retrieve and run. Skills are Markdown so they travel with the agents across harnesses.

## Contract

Every skill file:

```markdown
---
name: skill-slug
description: One sentence
inputs: [list]
outputs: [list]
version: 1.0
---

# When to use
# Steps
# Failure modes
# Example
```

## Index

| Skill | Use |
|---|---|
| [reflect-and-update-memory](reflect-and-update-memory.md) | Structured Reflexion write to episodic store |
| [extract-skill-from-trajectory](extract-skill-from-trajectory.md) | Package a novel success as a skill |
| [graph-add-triple](graph-add-triple.md) | Add or invalidate temporal graph facts |
| [retrieve-working-set](retrieve-working-set.md) | Budgeted hybrid retrieve before plan |
| [self-eval-against-rubric](self-eval-against-rubric.md) | Score artifact vs `# Evaluation Criteria` |
| [anonymize-before-persist](anonymize-before-persist.md) | Strip PII/secrets before memory/skill writes |
| [human-gate-irreversible](human-gate-irreversible.md) | Block send/pay/file until approval |
| [propose-agent-patch](propose-agent-patch.md) | Draft a gated `.md` update |

Agent-private drafts belong in `skills/local/` (gitignored), not here.

## Dedup rule

Before adding a skill, embed `name + description + steps` and compare to the library. Cosine ≥ 0.88 with matching I/O → increment `use_count` on the existing skill instead of forking.
