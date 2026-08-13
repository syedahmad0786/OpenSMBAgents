# Temporal knowledge graph schema

Inspired by Graphiti / Zep: facts are **edges with valid time**, not overwritten blobs.

## Node

```json
{
  "id": "n_...",
  "type": "Organization | Person | Product | Tool | Campaign | Document | Policy | Skill | Other",
  "name": "Acme Plumbing",
  "aliases": ["Acme", "Acme Plumbing LLC"],
  "properties": {},
  "workspace_id": "ws_local",
  "created_at": "2026-08-13T00:00:00Z"
}
```

## Edge

```json
{
  "id": "e_...",
  "src": "n_acme",
  "relation": "uses_tool",
  "dst": "n_wave",
  "valid_from": "2026-01-01T00:00:00Z",
  "valid_to": null,
  "confidence": 0.9,
  "status": "current | hypothesis | invalidated",
  "source": "agent:invoice-data-extractor-wave-quickbooks#task_1842",
  "invalidated_by": null,
  "workspace_id": "ws_local"
}
```

`valid_to: null` means open. Invalidation sets `valid_to` and `status=invalidated`.

## Relation allowlist (core)

`uses_tool`, `employs`, `has_role`, `customer_of`, `vendor_of`, `sells`, `sku_of`, `prefers`, `located_in`, `uses_channel`, `has_policy`, `price_is`, `status_is`, `reports_to`, `owns`, `depends_on`, `competes_with`, `partner_of`, `last_contacted`, `owes`, `subscribed_to`.

Custom relations MUST be prefixed `custom.`.

## Query

```
graph.query({
  "entity": "Acme Plumbing",
  "relation": "uses_tool",
  "as_of": "2026-08-01T00:00:00Z",
  "min_confidence": 0.5
})
```

Return only edges where `valid_from <= as_of` and (`valid_to` is null or `valid_to > as_of`).
