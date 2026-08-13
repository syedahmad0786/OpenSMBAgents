# Architecture

This document is the blueprint for memory, control loops, the skill library, and self-improvement. Pair it with [`research-brief.md`](research-brief.md) for citations and [`how-to-self-improve.md`](how-to-self-improve.md) for operational rules.

## 1. System overview

```mermaid
flowchart LR
    U[User / harness] --> C[Controller]
    C --> P[Agent .md]
    C --> R[Retriever]
    R --> V[(Episodic vectors)]
    R --> G[(Temporal KG)]
    R --> S[(Skill index)]
    C --> T[Tools]
    C --> F[Foundation model]
    C --> W[Writers]
    W --> V
    W --> G
    W --> S
    W -.->|gated| P
```

The **controller** is ReAct + Reflexion. The **foundation model** is interchangeable. The **scaffold** is everything else.

## 2. Hybrid memory

### 2.1 Layers

| Layer | Store | Write | Read |
|---|---|---|---|
| Short-term | Context window | Working notes | Always in-prompt |
| Episodic | Vector DB (Chroma / FAISS) | Trajectories + verbal reflections | Similarity + filters (`agent`, `task_type`) |
| Semantic | Temporal KG (Graphiti / Zep / NetworkX) | Triples with valid-time | Entity / relation / as-of queries |
| Procedural | `skills/*.md` + embeddings | Novel successful procedures | Skill search by goal |

Schemas: [`../memory/schemas/episodic-schema.md`](../memory/schemas/episodic-schema.md), [`../memory/schemas/graph-schema.md`](../memory/schemas/graph-schema.md).

### 2.2 Retrieve-before-plan

Every agent’s step 1 is mandatory:

1. `graph.query` for entities mentioned in the task (customer, SKU, campaign, vendor).
2. `memory.retrieve` for similar past tasks and reflections (k=5 default).
3. Skill search for procedures tagged to this agent or category.

The controller concatenates a **working set** (budget ~2–4k tokens). It does not dump the whole graph.

### 2.3 Temporal graph rules

- Facts are edges, not blobs.
- Contradictions **invalidate** (`valid_to = now`, `invalidated_by = new_edge_id`).
- Confidence is required. Below 0.5: store as hypothesis, do not treat as current.
- Prune: archive edges with `valid_to` older than retention (default 24 months) to cold storage; do not rewrite history.

### 2.4 Episodic rules

Each record includes `trajectory`, `reflection`, `outcome`, `utility`, `timestamp`, `agent`, `version`.  
Utility starts at 1.0 and decays with unused retrievals. Items below 0.15 are pruned or summarized into a higher-level Generative-Agents-style reflection.

## 3. ReAct + Reflexion loop

```
for attempt in 1..MAX_RETRIES (default 2 extra):
    retrieve(working_set)
    thought = plan(task, working_set, last_reflection?)
    while tools needed:
        action = select_tool(thought)
        observation = execute(action)
        thought = update(thought, observation)
    draft = finalize()
    score = self_eval(draft, Evaluation Criteria)
    if score pass:
        reflect(success)
        write memory + triples
        maybe extract skill
        return draft
    else:
        reflection = reflect(failure)
        store episodic
        continue with reflection in context
escalate_or_return_best()
```

This is ReAct (Yao et al., 2023) for acting and Reflexion (Shinn et al., 2023) for the outer retry.

**Invariants**

- Tool observations are the only source of external facts.
- Self-eval uses the agent’s `# Evaluation Criteria`, not vibes.
- Reflections never authorize skipping guardrails.

## 4. Skill library (Voyager-style)

A skill is a **named, reusable procedure** with:

- Goal and when-to-use
- Inputs / outputs
- Steps (tool calls allowed)
- Failure modes
- `version`, `source_agent`, `created_at`

Shared skills live in [`../skills/`](../skills/). Agent-private drafts may live in a local `skills/local/` (gitignored).

**Extraction rule.** After a successful task, run `extract-skill-from-trajectory`:

- If an existing skill already covers the procedure (embedding cosine ≥ 0.88 and same I/O), increment its `use_count` and optionally append a note.
- Else draft a new skill and queue it. Auto-commit only if eval passed and no PII/secrets.

**Curriculum.** Agents do not invent random harder games. The curriculum is the user’s real queue, ordered by: (1) items matching existing skills, (2) near-transfer, (3) novel. The harness can implement this as a priority sort.

## 5. Self-improvement protocol

Identical on every agent:

1. Structured reflection after every task or on failure.
2. Triple extraction → graph add/invalidate.
3. Skill packaging if novel and successful.
4. Periodic or meta-call: propose `.md` patches (constraints, examples, tool notes).
5. Auto-apply only high-confidence, schema-valid updates; otherwise log.

Promotion policy is in [`how-to-self-improve.md`](how-to-self-improve.md).

```mermaid
stateDiagram-v2
    [*] --> Run
    Run --> Reflect
    Reflect --> Episodic
    Reflect --> Graph
    Reflect --> SkillCandidate
    SkillCandidate --> Review: low confidence or PII
    SkillCandidate --> Skills: high confidence
    Reflect --> PatchProposal
    PatchProposal --> Review
    Review --> AgentMd: approved
    Skills --> [*]
    Episodic --> [*]
    Graph --> [*]
    AgentMd --> [*]
```

## 6. Recommended runtime stack

| Concern | Default | Offline / small |
|---|---|---|
| Orchestration | LangGraph | A 40-line Python loop |
| Vectors | Chroma | FAISS or in-memory |
| Temporal graph | Graphiti or Zep | NetworkX + JSONL (`memory_client_example.py`) |
| Skills | Directory + embeddings | Filename + ripgrep |
| Models | Any chat API | Local OpenAI-compatible server |

`runtime/langgraph_example.py` loads one `.md`, binds stub tools, and runs the loop.  
`runtime/memory_client_example.py` shows episodic + graph write/read without a hosted DB.

CrewAI / AutoGen / Claude Code / Cursor should **parse the same frontmatter and sections**. Do not fork agent text per harness.

## 7. Multi-agent composition

Harnesses may chain agents (e.g. research brief → LinkedIn hooks → compliance check). Rules:

- Each node is one `.md` specialist.
- Shared memory is namespaced by `workspace_id`.
- Downstream agents receive artifacts, not hidden chain-of-thought, unless the user opts in.
- A “router” is just another narrow agent, not a god object. Prefer explicit graphs.

## 8. Security and tenancy

- Memory is per workspace. Do not embed one customer’s graph into another’s retrieve.
- Redact secrets before `memory.store` or skill extraction.
- Legal/finance agents cannot hold production credentials in the prompt; use tool-side auth.
- CI lints frontmatter and forbids credential-like strings in examples.

## 9. Versioning

- Agent `version` is semver in frontmatter.
- Skill `version` is independent.
- Graph edges are immutable except invalidation.
- Changing the frozen protocol sections is a **repo-level** version bump, not an agent bump.
