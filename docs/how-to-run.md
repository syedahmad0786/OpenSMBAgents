# How to run

Agents are Markdown. A runtime is anything that (1) loads the file, (2) binds the listed tools, (3) implements ReAct + Reflexion, (4) writes memory.

## 1. Use an agent as a prompt (zero install)

1. Open `agents/INDEX.md` and pick a slug.
2. Copy the file into Claude, ChatGPT, Cursor, or Claude Code as a skill / system prompt.
3. Tell the model which tools you will play (you paste search results, CRM rows, etc.).
4. After the task, keep the reflection block the agent emits; paste it back next time.

This is enough for a founder using one specialist a day.

## 2. Python example (LangGraph-style loop)

From the repo root, use the project venv (already gitignored as `.venv`):

```bash
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r runtime/requirements.txt
# optional live runner:
.\.venv\Scripts\python.exe -m pip install crewai
copy .env.example .env   # optional
.\.venv\Scripts\python.exe runtime/langgraph_example.py --dry-run --agent agents/marketing/linkedin-thought-leadership-hooks-b2b-saas.md
```

`--dry-run` uses stub tools and a fake model so CI and laptops without keys still execute the loop.

To stub-run **every** agent:

```bash
python langgraph_example.py --all --dry-run
```

Quality + memory stress (all 415): `python ../scripts/stress_test.py`. Details: [`stress-report.md`](stress-report.md).

Held-out eval suite (10 cases, offline heuristic):

```bash
python eval_harness.py
```

Crew + skill lint: `python ../scripts/lint_crews_and_skills.py`.

### CrewAI adapter (Markdown crews)

Maps `crews/*.md` to CrewAI Agent/Task/Crew. `--dry-run` does **not** import CrewAI or call a model:

```bash
python crewai_adapter.py --dry-run --crew ../crews/shopify-physical-launch.md
python crewai_adapter.py --all --dry-run
```

Live kickoff (optional extras + `OPENROUTER_API_KEY`). Default test model is OpenRouter `:free` — token cost $0:

```bash
pip install crewai
# .env: OPENROUTER_API_KEY=...  OPENSMB_MODEL=openrouter/openai/gpt-oss-20b:free
python crewai_adapter.py --crew ../crews/shopify-physical-launch.md --task "Launch a ceramic mug SKU"
```

Reliability rules the adapter always encodes: `allow_delegation=False`, `human_input=True` when the crew lists `human_gates`, every frontmatter tool is stubbed as `TOOL_UNAVAILABLE`, memory is namespaced by `--workspace-id`. After kickoff the existing Reflexion loop still runs.

### CrewAI AMP import (GitHub)

Generated folders live under [`amp/`](../amp/README.md). Markdown stays the source of truth; re-run `python scripts/export_amp_crews.py` after catalog changes.

1. Push this branch.
2. [app.crewai.com](https://app.crewai.com) → Connect GitHub → this repo.
3. Advanced working directory, one automation per crew, e.g. `amp/shopify-physical-launch`.
4. Set `OPENROUTER_API_KEY` on the deployment (not in git). Optional: `LANGSMITH_API_KEY` + `LANGSMITH_TRACING=true`.

This Cursor session has no CrewAI or LangSmith connector. Login stays in your browser or `crewai login` on your machine.

### Traces and hosted evals

Leave keys unset and nothing is exported (CI stays dark).

- **LangSmith:** set `LANGSMITH_API_KEY` (and optionally `LANGSMITH_TRACING=true`). `observe.py` attaches CrewAI + OpenAI OpenTelemetry instrumentors.
- **Langfuse (OSS swap):** set `LANGFUSE_PUBLIC_KEY` / `LANGFUSE_SECRET_KEY` instead.

Promote the same held-out YAML (does not replace heuristic CI):

```bash
python eval_harness.py --upload-langsmith
python eval_harness.py --upload-langfuse
python eval_harness.py --model-loop   # OPENROUTER_API_KEY + Qwen Flash by default
```

With keys:

```bash
python langgraph_example.py --agent ../agents/finance/invoice-data-extractor-wave-quickbooks.md --task "Extract this invoice PDF text: ..."
```

`memory_client_example.py` writes a reflection and a triple to a local JSONL graph + in-memory vectors.

## 3. Wire a real harness

### LangGraph

- One node per agent file.
- State: `{task, working_set, reflection, attempt, artifact}`.
- Tools: wrap your CRM/email/search SDKs with the names in the agent frontmatter.

### CrewAI / AutoGen

- Use `runtime/crewai_adapter.py` instead of hand-writing `agents.yaml`.
- `role` + `goal` = `# Role` + `# Mission`.
- `backstory` = Constraints + Memory Protocol.
- Sequential `Task(context=...)` = the crew `## Edges` section.
- `human_input=True` = crew `human_gates`.
- Share the same skill search tool across crew members. Do not turn on hierarchical process unless the crew file asks for it.

### Claude Code / Cursor

- Treat each agent as a skill or rule.
- Map `tools:` to allowed MCP / terminal commands.
- Persist reflections in `memory/local/` (gitignored).

## 4. Required tool contract

If the frontmatter lists a tool, the harness must either implement it or inject a stub that returns `TOOL_UNAVAILABLE: <name>`. Agents are instructed not to invent results.

Minimum viable set for most agents:

| Tool | Responsibility |
|---|---|
| `web.search` | Public web snippets + URLs |
| `memory.retrieve` / `memory.store` | Episodic |
| `graph.query` / `graph.upsert` | Temporal facts |
| `files.read` / `files.write` | Local artifacts |
| Domain APIs | CRM, email, shop, ledger — as listed |

## 5. Memory bootstrap

Empty stores are valid. First run: retrieve returns `[]`, agent proceeds from the `.md` examples only. After one success you should see:

- one episodic JSON record
- zero or more graph triples
- optionally a skill draft in a review folder

Example payloads: [`../memory/examples/`](../memory/examples/).

## 6. Evaluation during a run

The controller should parse `# Evaluation Criteria` and ask the model for a structured self-score. Fail → Reflexion retry. Pass → persist.

Do not skip self-score on “the user said thanks.” Thanks is not an eval.

## 7. Troubleshooting

| Symptom | Likely cause |
|---|---|
| Invented HubSpot fields | Tool stub not wired; agent ignored `TOOL_UNAVAILABLE` |
| Repeated same failure | Reflection not injected on retry |
| Graph contradictions | Upsert overwrote instead of invalidate |
| Prompt too long | Retriever not budgeting the working set |
| Guardrail drift | Ungated `.md` auto-edit — turn gating back on |
