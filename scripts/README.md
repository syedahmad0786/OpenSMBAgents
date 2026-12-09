# Scripts

| Script | Purpose |
|---|---|
| `generate_all.py` | Render `catalogs/*.py` → `agents/**/*.md` + `agents/INDEX.md` |
| `validate_agents.py` | Contract lint (frontmatter, frozen protocol, examples, memory tools) |
| `stress_test.py` | Quality + runtime + memory stress on all 415 agents |
| `render_agent.py` | Shared Markdown renderer |
| `export_amp_crews.py` | Markdown crews → CrewAI AMP JSON-first folders under `amp/` |
| `catalogs/` | Source of truth for agent specs |

```bash
cd OpenSMBAgents
python scripts/generate_all.py
python scripts/validate_agents.py
python scripts/stress_test.py
python runtime/eval_harness.py
python runtime/crewai_adapter.py --dry-run --crew crews/shopify-physical-launch.md
python scripts/export_amp_crews.py
python -m pytest
```

Edit a catalog module (not 400 files) when you want systematic changes, then regenerate. Hand-tuned agents are fine; keep them on the template.
