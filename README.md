# OpenSMBAgents

**Hyper-specific, self-improving AI agents for small business and day-to-day operations.**

Agents are **pure Markdown**. Every file follows one research-backed template so you can mix, match, version, and orchestrate them in LangGraph, CrewAI, AutoGen, Claude Code, Cursor, or any other harness.

This is not a weight-training project. An agent here is a **frozen foundation model + a scaffold** (prompt, memory, tools, control logic). Self-improvement happens by evolving that scaffold from experience.

- **License:** MIT
- **Intended GitHub:** [github.com/syedahmad0786/OpenSMBAgents](https://github.com/syedahmad0786/OpenSMBAgents)
- **Agent count:** see [`agents/INDEX.md`](agents/INDEX.md)

---

## Why this exists

Generic “marketing agent” or “finance bot” prompts fail in real SMB work. A dentist in a secondary city, a Shopify store selling physical goods, and a two-person agency do not share the same workflow, tools, or failure modes.

OpenSMBAgents ships **narrow, immediately usable specialists**: one job, one tool list, one evaluation rubric, and a shared self-improvement protocol. After each task the agent reflects, writes episodic memory, updates a temporal knowledge graph, and (when a procedure is novel and successful) packages a reusable skill.

---

## Research foundation

The system is an applied synthesis of:

| Idea | Source | What we take |
|---|---|---|
| Agent = FM + scaffold | Stanford CS329A; 2025–2026 self-evolving agent surveys | Improve prompts, memory, tools, and control — not weights |
| Verbal self-reflection | Reflexion (Shinn et al., NeurIPS 2023) | After success/failure, write a lesson into episodic memory and retry |
| Skill library + curriculum | Voyager (Wang et al., 2023) | Successful procedures become indexed, reusable skills |
| Memory stream + periodic reflection | Generative Agents (Park et al., Stanford 2023) | Timestamped events, higher-level summaries, hierarchical plans |
| Temporal knowledge graphs | Graphiti / Zep-style | Entities, relations, valid-from/valid-to, confidence |
| Hierarchical memory | MemGPT / Letta | Short-term working context vs. retrieved long-term pages |
| Scaffold evolution | CS329A + surveys | Reflection → skill extraction → proposed `.md` / graph updates |

Full citations and design decisions: [`docs/research-brief.md`](docs/research-brief.md).  
Runtime blueprint: [`docs/architecture.md`](docs/architecture.md).

---

## Architecture (scaffold, not weights)

```mermaid
flowchart TB
    subgraph harness [Any harness]
        FM[Frozen foundation model]
        CTRL[ReAct + Reflexion controller]
    end

    MD[Agent .md scaffold]
    SK[skills/ library]
    VEC[Episodic vector store]
    KG[Temporal knowledge graph]
    TOOLS[External tools]

    MD --> CTRL
    SK --> CTRL
    VEC --> CTRL
    KG --> CTRL
    CTRL --> FM
    FM --> CTRL
    CTRL --> TOOLS
    CTRL -->|reflect + extract| VEC
    CTRL -->|triples add/invalidate| KG
    CTRL -->|novel success| SK
    CTRL -->|high-confidence only| MD
```

ASCII equivalent:

```
  agent.md ──┐
  skills/  ──┤
  vector   ──┼──► ReAct + Reflexion loop ──► tools
  tKG      ──┘         │
                       ├── episodic reflection
                       ├── graph triples
                       ├── new skill (if novel)
                       └── proposed agent.md patch (gated)
```

---

## Repository layout

```
OpenSMBAgents/
├── README.md
├── LICENSE
├── CONTRIBUTING.md
├── docs/
│   ├── research-brief.md
│   ├── architecture.md
│   ├── how-to-run.md
│   └── how-to-self-improve.md
├── templates/agent-template.md
├── agents/                      # 15 categories, 350+ specialists
├── skills/                      # Voyager-style shared procedures
├── memory/schemas/              # graph + episodic contracts
├── runtime/                     # LangGraph loop, CrewAI adapter, evals, traces
├── amp/                         # Generated CrewAI AMP JSON-first crews (import pack)
└── .github/workflows/
```

---

## How to use one agent

1. Pick a specialist from [`agents/INDEX.md`](agents/INDEX.md).
2. Load the `.md` as the system / skill prompt (Claude Code skill, Cursor rule, LangGraph node, CrewAI agent spec — same file).
3. Wire the tools listed in the frontmatter. If a tool is missing, the agent must say so and degrade, not invent API results.
4. Attach memory tools: vector retrieve/store + graph query/upsert (see [`runtime/`](runtime/)).
5. Run the ReAct + Reflexion workflow printed in every agent.
6. After the task, persist reflection, triples, and any new skill.

Minimal Python sketch:

```python
from pathlib import Path
from runtime.langgraph_example import load_agent, run_reflexion_loop

agent = load_agent(Path("agents/marketing/linkedin-thought-leadership-hooks-b2b-saas.md"))
result = run_reflexion_loop(agent, user_task="Draft 3 LinkedIn posts for our Series A launch")
print(result.output)
```

Details: [`docs/how-to-run.md`](docs/how-to-run.md).

**Crews.** Load a pre-wired graph from [`crews/`](crews/) (Shopify launch, local-service presence, founder week, freelancer close, agency QBR). Each node is still one `.md` specialist. The CrewAI adapter maps those files — no hand-written `agents.yaml`:

```bash
python runtime/crewai_adapter.py --dry-run --crew crews/shopify-physical-launch.md
```

**Eval.** Held-out tasks live in `runtime/eval_suite.yaml`. Heuristic CI is the default. Optional LangSmith/Langfuse upload needs keys:

```bash
python runtime/eval_harness.py
python runtime/eval_harness.py --upload-langsmith
```

---

## How the self-improvement loop works

After every task (or every N tasks / on failure):

1. **Reflect** — what worked, what failed, why, generalizable lesson, confidence (Reflexion).
2. **Write episodic memory** — full trajectory + verbal reflection, timestamped.
3. **Update the graph** — extract triples; add or invalidate with valid-time and confidence.
4. **Extract a skill** — if the successful procedure is novel, package it under `skills/` and index it (Voyager).
5. **Propose scaffold edits** — periodically suggest patches to the agent `.md`.
6. **Gate writes** — auto-apply only high-confidence, schema-valid updates; otherwise log for human review.

Human-in-the-loop rules and promotion criteria: [`docs/how-to-self-improve.md`](docs/how-to-self-improve.md).

---

## Categories

| Category | Folder | Typical work |
|---|---|---|
| Marketing & content | `agents/marketing/` | Posts, ads, SEO, campaigns |
| Sales & lead gen | `agents/sales/` | Outreach, pipeline, proposals |
| Customer support & success | `agents/customer-support/` | Tickets, onboarding, retention |
| Finance & bookkeeping | `agents/finance/` | Invoices, cash, close, tax prep |
| Operations & admin | `agents/operations/` | SOPs, vendors, scheduling |
| HR & talent | `agents/hr/` | Hiring, onboarding, handbooks |
| Research & CI | `agents/research/` | Competitors, markets, briefs |
| Product (no-code) | `agents/product/` | Specs, roadmaps, experiments |
| Legal & compliance (non-advisory) | `agents/legal-compliance/` | Checklists, policy drafts |
| Founder OS | `agents/personal-productivity/` | Planning, email, decisions |
| Data & BI | `agents/data-analytics/` | Dashboards, cohorts, QA |
| E-commerce & retail | `agents/ecommerce/` | Merch, carts, marketplaces |
| Agency ops | `agents/agency-ops/` | Retainers, utilization, QA |
| Community & partnerships | `agents/community-partnerships/` | Partners, events, sponsors |
| Technical enablement | `agents/technical-enablement/` | Sites, no-code, integrations |

Every agent uses [`templates/agent-template.md`](templates/agent-template.md).

---

## Contribute a new agent

1. Copy `templates/agent-template.md`.
2. Make the job **narrower than a department**. If the name still fits three industries, it is too broad.
3. Fill every section. Two to four concrete examples. Measurable evaluation criteria.
4. Keep Workflow / Memory / Self-Improvement Protocol **verbatim** unless you are proposing a protocol change in a PR.
5. Add the file under the correct `agents/<category>/` folder and a line in `agents/INDEX.md`.
6. Open a PR. See [`CONTRIBUTING.md`](CONTRIBUTING.md).

---

## Roadmap

- [x] Canonical Markdown agent contract
- [x] Research + architecture docs
- [x] Shared skill library (reflect, extract, graph upsert)
- [x] Hybrid memory schemas (episodic + temporal graph)
- [x] Minimal LangGraph + memory runtime examples
- [x] 350+ hyper-specific SMB agents
- [x] Graphiti / Zep adapter surface (`runtime/graphiti_adapter.py`, local fallback)
- [x] Skill + crew lint in CI
- [x] Multi-agent crews (`crews/`)
- [x] Held-out eval harness (`runtime/eval_harness.py`)
- [x] Letta / MemGPT-style paging example (`runtime/letta_paging_example.py`)
- [x] CrewAI adapter from Markdown crews (`runtime/crewai_adapter.py`)
- [x] Env-gated LangSmith / Langfuse traces (`runtime/observe.py`)
- [x] Hosted eval upload from `eval_suite.yaml` (heuristic suite stays CI-default)
- [x] CrewAI AMP JSON-first export (`amp/`, `scripts/export_amp_crews.py`)
- [ ] Hosted Graphiti/Zep wiring in a real workspace
- [ ] Model-in-the-loop evals in CI (local `--model-loop` is available)

---

## Disclaimer

These agents draft, organize, and check work. They are **not** lawyers, CPAs, fiduciaries, or medical advisors. Legal, tax, and compliance agents produce checklists and drafts for a qualified human. Do not auto-send money movement, legal filings, or medical claims without a human gate.

---

## Author

Ahmad Bukhari · [github.com/syedahmad0786](https://github.com/syedahmad0786)
