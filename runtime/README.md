# Runtime examples

These scripts show how to **load the same Markdown agents** any harness would use.

```bash
pip install -r requirements.txt
python memory_client_example.py
python langgraph_example.py --dry-run --agent ../agents/marketing/linkedin-thought-leadership-hooks-b2b-saas.md
```

- `langgraph_example.py` — parse frontmatter, ReAct + Reflexion loop, stub model
- `memory_client_example.py` — episodic bag-of-words retrieve + temporal JSONL graph

They are teaching code, not a hosted product. Swap `stub_complete` for your chat API and the JSONL graph for Graphiti/Zep when you are ready.

| File | Role |
|---|---|
| `eval_harness.py` | Held-out suite (`eval_suite.yaml`) |
| `graphiti_adapter.py` | LocalGraph / RemoteGraph over the same triples |
| `letta_paging_example.py` | Budgeted working-set paging |
