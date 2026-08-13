---
name: graph-add-triple
description: Add or invalidate a temporal knowledge-graph edge with valid-time and confidence
inputs: [src, relation, dst, valid_from, valid_to, confidence, source, as_of]
outputs: [edge_id, action]
version: 1.0
---

# When to use

Whenever a task yields a durable fact (who, what, current vendor, price, status, preference).

# Steps

1. Normalize entity names (`graph.query` for aliases).
2. Validate against `memory/schemas/graph-schema.md`.
3. `graph.query` open edges with same `(src, relation)` as of `as_of` (default now).
4. If an open edge has the same `dst`, refresh `source` and `confidence`; return `action=noop`.
5. If an open edge has a different `dst` and new `confidence >= 0.8`, set old `valid_to=now`, `invalidated_by=new_id`, then insert.
6. If `confidence < 0.5`, insert with `status=hypothesis` only.
7. Return `edge_id` and `action` in `{added, invalidated_and_added, hypothesis, noop, rejected}`.

# Failure modes

- Missing timestamps → reject.
- Relation not in allowlist and not namespaced `custom.` → reject or queue.
- Two high-confidence contradictions in the same minute → queue for human.

# Example

`(Acme Plumbing, uses_bookkeeper, Wave, valid_from=2026-01-01, confidence=0.9)` later invalidated when they migrate to QuickBooks Online.
