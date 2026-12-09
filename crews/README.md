# Crews

Pre-wired **graphs of specialists**. Each crew is Markdown so any harness can load the listed agents in order. Shared memory is namespaced by `workspace_id`. Downstream nodes receive artifacts, not hidden chain-of-thought.

## Contract

```yaml
name: crew-slug
goal: one sentence
agents: [slug, slug, ...]   # existing files under agents/
edges:                      # producer -> consumer
  - from: slug-a
    to: slug-b
    artifact: what is passed
human_gates: [send, pay, publish, file]
```

Do not invent a god-router. If a job needs a new specialist, add an agent first.

Run a crew without keys:

```bash
python runtime/crewai_adapter.py --dry-run --crew crews/shopify-physical-launch.md
```

The adapter sets `allow_delegation=False`, turns `human_gates` into `human_input=True`, and stubs every listed tool as `TOOL_UNAVAILABLE`.

CrewAI AMP import pack (generated, default `openrouter/openai/gpt-oss-20b:free`): [`amp/README.md`](../amp/README.md).

## Index

| Crew | Job |
|---|---|
| [shopify-physical-launch](shopify-physical-launch.md) | PDP + cart recovery + shipping promise for a physical SKU |
| [local-service-presence](local-service-presence.md) | GBP + review ask + intake form map for a secondary-city service |
| [b2b-saas-founder-week](b2b-saas-founder-week.md) | LinkedIn hooks + competitor teardown + changelog |
| [freelancer-month-close](freelancer-month-close.md) | Invoice extract + late chase + bookkeeper handoff |
| [agency-retainer-qbr](agency-retainer-qbr.md) | Scope one-pager + utilization note + QBR outline |
