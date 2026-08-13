---
name: reflect-and-update-memory
description: Write a structured Reflexion block and persist it to episodic memory with timestamp and confidence
inputs: [trajectory, outcome, task_id, agent, eval_score]
outputs: [reflection_record_id]
version: 1.0
---

# When to use

After every task attempt (success, failure, or partial) and on tool/schema errors.

# Steps

1. Read the trajectory (thoughts, tool calls, observations, draft).
2. Fill the reflection schema in `docs/how-to-self-improve.md`.
3. Run `anonymize-before-persist` on the record.
4. `memory.store` with `timestamp=now`, `utility=1.0`, `agent`, `version`.
5. If `proposed_triples` is non-empty, call `graph-add-triple` for each.
6. Return the store id.

# Failure modes

- Missing `outcome` or `task_id` → do not store; ask the controller to fill them.
- Detected secret/PII after anonymize fail → store a redacted stub + flag `needs_review`.
- Vector store down → write JSONL fallback under `memory/local/episodic.jsonl`.

# Example

**Input:** invoice extract failed because the PDF was a scan.

**Output:**

```yaml
reflection:
  outcome: failure
  what_failed: "OCR not invoked; treated image PDF as text"
  lesson: "If files.read returns empty text, call ocr.extract before giving up"
  confidence: 0.86
```
