# CrewAI AMP + LangSmith import pack

These folders are **generated** from `crews/*.md` so CrewAI AMP can import a
real GitHub repo. Markdown under `agents/` stays the source of truth.

```bash
python scripts/export_amp_crews.py
# optional: --llm openrouter/nvidia/nemotron-3-nano-30b-a3b:free
```

Default model is `openrouter/openai/gpt-oss-20b:free` ($0 tokens). Swap with
`--llm openrouter/nvidia/nemotron-3-nano-30b-a3b:free` or, if you 429,
`--llm openrouter/qwen/qwen3.7-flash`. Do **not** default to
`moonshotai/kimi-k3` — it is Sonnet-priced. Free accounts are capped at
50 requests/day; one Shopify crew fits, the full 10-case smoke does not.

## Import into CrewAI AMP

1. Push this branch to GitHub (`syedahmad0786/OpenSMBAgents`).
2. Open [app.crewai.com](https://app.crewai.com) → **Connect GitHub** → this repo.
3. Advanced → working directory, one automation per crew:
   - `amp/shopify-physical-launch`
   - `amp/local-service-presence`
   - `amp/b2b-saas-founder-week`
   - `amp/freelancer-month-close`
   - `amp/agency-retainer-qbr`
4. Deployment env vars (set in AMP, not in git):
   - `OPENROUTER_API_KEY`
   - optional `LANGSMITH_API_KEY`, `LANGSMITH_TRACING=true`, `LANGSMITH_PROJECT=opensmbagents`
5. Deploy. First build is about a minute. You get `/kickoff` + a bearer token.

This machine cannot log into your AMP account. After you connect GitHub (or
run `crewai login` locally), the working-directory deploy is the whole job.

Local check from a crew folder:

```bash
copy .env.example .env
# put OPENROUTER_API_KEY in .env
crewai run
```

## Import traces into LangSmith

LangSmith does not ingest Markdown agents. It ingests **runs**.

1. Create a project `opensmbagents` in [smith.langchain.com](https://smith.langchain.com).
2. Put `LANGSMITH_API_KEY` + `LANGSMITH_TRACING=true` in AMP env **or** in local `.env`.
3. Kick off a crew. Traces show retrieve / LLM / tools / human_input.
4. Optional dataset from the held-out suite (needs the key in `.env`, not chat):

```bash
python runtime/eval_harness.py --upload-langsmith
```

There is no LangSmith or CrewAI connector in this Cursor session. Access is
env vars + your browser login.

## Reliability (same as the Markdown contract)

- `allow_delegation` is false
- `human_input` is true on every task
- tools stub to `TOOL_UNAVAILABLE`
- no send / pay / publish
