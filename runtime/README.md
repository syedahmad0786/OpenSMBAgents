# Runtime examples

These scripts show how to **load the same Markdown agents** any harness would use.

```bash
# from repo root
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r runtime/requirements.txt
.\.venv\Scripts\python.exe -m pip install crewai   # optional live runner
.\.venv\Scripts\python.exe runtime/memory_client_example.py
.\.venv\Scripts\python.exe runtime/langgraph_example.py --dry-run --agent agents/marketing/linkedin-thought-leadership-hooks-b2b-saas.md
```

- `langgraph_example.py` — parse frontmatter, ReAct + Reflexion loop, stub model
- `memory_client_example.py` — episodic bag-of-words retrieve + temporal JSONL graph

They are teaching code, not a hosted product. Swap `stub_complete` for your chat API and the JSONL graph for Graphiti/Zep when you are ready.

| File | Role |
|---|---|
| `eval_harness.py` | Held-out suite (`eval_suite.yaml`); optional LangSmith/Langfuse upload |
| `crewai_adapter.py` | Markdown crew → CrewAI Agent/Task/Crew (`--dry-run` needs no extras) |
| `observe.py` | Env-gated LangSmith OTel or Langfuse OpenInference |
| `graphiti_adapter.py` | LocalGraph / RemoteGraph over the same triples |
| `letta_paging_example.py` | Budgeted working-set paging |

Crew dry-run (no `crewai` package, no keys):

```bash
python crewai_adapter.py --dry-run --crew ../crews/shopify-physical-launch.md
```

AMP import pack (generated, default LLM `openrouter/openai/gpt-oss-20b:free`):

```bash
python scripts/export_amp_crews.py
```

Then Connect GitHub at app.crewai.com with working directory `amp/<crew-name>`. Details: [`amp/README.md`](../amp/README.md).

Hosted eval dataset (needs a key; CI does not run this):

```bash
python eval_harness.py --upload-langsmith
python eval_harness.py --upload-langfuse
```
