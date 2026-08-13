# How to self-improve

Self-improvement in OpenSMBAgents is **scaffold evolution from experience**. Weights stay frozen. This page is the operating manual for humans and harnesses.

## 1. When to reflect

| Trigger | Required |
|---|---|
| Task finished (success or fail) | Yes |
| Tool error or schema fail | Yes |
| Every N successful tasks (default N=5) | Higher-level reflection (Generative Agents style) |
| User says “remember this” | Yes — store as episodic + optional triple |
| Meta-call: “propose agent updates” | Yes — patch proposal only |

## 2. Reflection schema

Use this block (also emitted by `skills/reflect-and-update-memory.md`):

```yaml
reflection:
  task_id: "..."
  agent: "slug"
  outcome: success | failure | partial
  what_worked: |
    ...
  what_failed: |
    ...
  why: |
    ...
  lesson: |
    Generalizable rule, not a one-off anecdote.
  confidence: 0.0-1.0
  proposed_triples: []
  proposed_skill: null
  proposed_agent_patch: null
```

Store the full trajectory next to this block. Do not store secrets.

## 3. Graph updates

Run `skills/graph-add-triple.md`:

- Add when `confidence >= 0.8` and entities resolve.
- Invalidate when a new fact contradicts an open edge.
- Hypotheses (`confidence < 0.5`) are labeled `status: hypothesis` and never used as current truth.

## 4. Skill extraction

Run `skills/extract-skill-from-trajectory.md` only if:

1. Outcome is `success`.
2. Procedure is not already in the library (near-duplicate check).
3. Steps are reproducible without the original customer’s PII.
4. Evaluation criteria passed.

Otherwise write `skills/review/<slug>-draft.md` (local, gitignored) and stop.

## 5. Agent `.md` patches

The model may propose:

- A new few-shot example (anonymized)
- A tighter constraint
- A tool usage note
- A clearer evaluation metric

It may **not** auto-delete guardrails, widen the mission, or remove human escalation.

**Auto-apply** only if all of:

- `confidence >= 0.9`
- Patch is additive (example or tool note) or a typo fix
- CI / `scripts/validate_agents.py` still passes
- A human or `SELF_IMPROVE_AUTO=1` plus allowlist is set

Default for this OSS repo: **log a proposal**, open a PR. Do not rewrite shipped agents unattended.

## 6. Pruning

- Episodic utility < 0.15 → summarize into one higher-level reflection, then archive.
- Graph edges closed > 24 months → cold storage.
- Skills unused for 90 days and `use_count < 2` → move to `skills/deprecated/` with a reason.

## 7. Curriculum (Voyager, adapted)

Prefer the next user task that:

1. Matches an existing skill (exploitation),
2. Then near-transfer (one new tool or one new industry wrinkle),
3. Then novel work (exploration).

Do not generate fake Minecraft-style quests for a bookkeeping agent.

## 8. Failure modes to watch

- **Reflection theater:** long lessons that do not change the next action. Fix: require the retry to cite the lesson.
- **Memory poisoning:** one bad invoice becomes “policy.” Fix: confidence + invalidate + human review on policy nodes.
- **Skill spam:** 50 near-duplicate email openers. Fix: cosine dedupe.
- **Guardrail erosion:** “just this once” send-without-approval. Fix: patches cannot remove NEVER lines without a human PR.

## 9. Human review queue

A healthy workspace has a weekly 20-minute pass:

1. Read `memory/local/review-queue.jsonl`.
2. Accept / reject triples and skills.
3. Cherry-pick agent.md examples into a PR.

That is the CS329A lesson in practice: the operator improves the scaffold on purpose.
