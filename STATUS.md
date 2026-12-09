# OpenSMBAgents — STATUS

## 2026-08-14 — Switch test default to OpenRouter :free

Live OpenRouter catalog has 15 `:free` models ($0 tokens). Test default is now `openai/gpt-oss-20b:free`. Qwen / MiniMax / Kimi have no free variant today — they stay as paid overflow. Constraint is 50 req/day on a free account (one Shopify crew fits; full 10-case smoke does not).

Left off: AMP agents re-exported to the free model. Still need `OPENROUTER_API_KEY` in `.env` (key is free to create; tokens are $0).

Next: one Shopify crew on `:free` after a key is in `.env`, then LangSmith traces.

## 2026-08-14 — Chinese-model costs + AMP/LangSmith import pack

Corrected the cost sheet: first pass over-indexed on Gemini/GPT/Claude. Test default is now `openrouter/qwen/qwen3.7-flash` (~$0.007 smoke). MiniMax M3 and Kimi K2.5 are the mid options. Kimi K3 is $3/$15 — Sonnet money, not a bargain. “QN” = Qwen.

Generated CrewAI AMP JSON-first folders under `amp/` (5 crews, `uv.lock` each, default Qwen Flash). LangSmith is traces + `eval_harness.py --upload-langsmith`, not a Markdown import. No CrewAI/LangSmith MCP in this Cursor session — connect GitHub at app.crewai.com (working directory `amp/<crew>`) and put keys in AMP env or local `.env`, not chat.

Left off: AMP pack is on `cursor/crewai-langsmith-adapter` (uncommitted). Live kickoff still needs `OPENROUTER_API_KEY` in `.env`.

Next: push the branch, Connect GitHub → `amp/shopify-physical-launch`, set `OPENROUTER_API_KEY`, deploy. Optional LangSmith project `opensmbagents`.

## 2026-08-14 — OpenRouter cost estimates (no key used)

Priced the Reflexion loop from measured agent size (~1.4k tokens) against OpenRouter list prices. Smoke test ≈ $0.10 Flash / $0.47 Sonnet 5. Light founder month ≈ $0.58 Flash or ~$0.70 mixed. Do not run all 415 on a frontier model. Key stays in `.env` as OPENROUTER_API_KEY — not pasted in chat.

Left off: estimates only. Live OpenRouter run still needs a key in `.env`.

Next: if a key is in `.env`, run the 10-case suite on Gemini 2.5 Flash plus one Shopify crew.

## 2026-08-14 — Ran crews locally; checked CrewAI AMP repo deploy

Ran all 5 crews in `.venv` (`--all --dry-run`, 5/5). Built live CrewAI Agent/Task/Crew objects for `shopify-physical-launch`. No `OPENAI_API_KEY` in this shell, so no real `kickoff`.

CrewAI AMP will not take this repo as-is. Official deploy needs: GitHub repo, `pyproject.toml` with `[tool.crewai] type = "crew"|"flow"`, committed `uv.lock`, and either JSON-first (`crew.jsonc` + `agents/*.jsonc` at project root) or classic `@CrewBase` + `src/.../main.py`. Then `crewai login` + `crewai deploy create/push`, or Connect GitHub at app.crewai.com. Monorepo needs an Advanced working directory. Env vars (LLM keys) are set on the deployment, not in git.

Left off: OpenSMBAgents is Markdown-first; AMP packaging is a separate wrapper project.

Next: if you want AMP, generate one JSON-first crew folder (e.g. shopify-physical-launch) from the Markdown adapter and deploy that — do not rewrite 415 agents.

## 2026-08-14 — Local .venv created and tested

Created `OpenSMBAgents/.venv` (gitignored). Installed `runtime/requirements.txt` plus `crewai==1.15.16`. Ran the suite inside the venv: pytest 27 passed (including live `to_crewai_objects` on shopify-physical-launch), eval 10/10, 5/5 crew dry-runs, 415 agents OK, crew/skill lint 0, LangSmith upload correctly exits 2 without a key. CrewAI telemetry disabled unless a trace key is set.

Left off: environment works offline. Live `kickoff` still needs `OPENAI_API_KEY`; hosted traces need LangSmith or Langfuse.

Next: optional n8n webhook → adapter → trace id.

## 2026-08-14 — CrewAI adapter + LangSmith/Langfuse observe

Added `runtime/crewai_adapter.py` (Markdown crews → sequential Agent/Task/Crew; `--dry-run` needs no extras), `runtime/observe.py` (LangSmith OTel if `LANGSMITH_API_KEY`, Langfuse OpenInference if `LANGFUSE_PUBLIC_KEY`, else no-op), and `eval_harness.py --upload-langsmith|--upload-langfuse|--model-loop`. Reliability: `human_input` from `human_gates`, `allow_delegation=False`, `TOOL_UNAVAILABLE` stubs, workspace memory. Heuristic CI unchanged (10/10). Pytest 26 passed; all 5 crews dry-run.

Left off: live kickoff still needs `crewai` + a model key; hosted upload needs a LangSmith or Langfuse key.

Next: optional n8n webhook → adapter → trace id; DeepEval on the rubric if wanted.

## 2026-08-14 — Live on GitHub

Public repo: https://github.com/syedahmad0786/OpenSMBAgents (`main` @ 77cbb82).

Left off: shipped. Optional later: topics, model-in-the-loop evals.

## 2026-08-14 — Resume: crews, eval, Graphiti/Letta adapters

Re-ran full suite (415 OK, 0 warn). Added 5 crews, held-out eval (10/10), Graphiti LocalGraph + Letta paging, crew/skill lint in CI. Graph query no longer crashes on `valid_from=None`.

Left off: still no git remote / commit.

Next: push to `syedahmad0786/OpenSMBAgents` when asked.

## 2026-08-13 — Stress-tested and hardened

Ran full suite: contract lint, quality stress (secrets, thin examples, non-advisory), 415 stub Reflexion loops, retry path, temporal-graph invalidate, pytest (8). First pass: 1 live-key example, ~180 thin outputs, 11 legal phrasing gaps. Fixed via renderer guards, example floor, secret redact, graph reject, `--all` dry-run. Now 0 hard / 0 warn.

Left off: green locally. Still no git remote.

Next: push to `syedahmad0786/OpenSMBAgents` when asked.

## 2026-08-13 — 415 agents generated and validated

Rendered all 15 categories from `scripts/catalogs/` (415 specialists). Fixed YAML frontmatter quoting. `scripts/validate_agents.py` = OK. Dry-run loop + memory client succeed.

Left off: complete on disk; no git commit / GitHub remote yet.

Next: push to `syedahmad0786/OpenSMBAgents` when asked.

## 2026-08-13 — Ecommerce + agency-ops catalogs (25+25)

Wrote `scripts/catalogs/ecommerce.py` (25 physical-goods specialists, including `abandoned-cart-recovery-shopify-physical` with a 3-email 1h/24h/72h sequence) and `scripts/catalogs/agency_ops.py` (25 agency/service-ops specialists). Each agent: role starts "You are a highly specialized", 3 examples, 4 evals; escalate paid spend, mass email, legal, refunds.

Left off: remaining category catalogs still landing; `python scripts/generate_all.py` waits until all 15 modules exist.

Next: generate Markdown after remaining catalogs land, then `python scripts/validate_agents.py`.

## 2026-08-13 — Personal productivity + data analytics catalogs (25+25)

Wrote `scripts/catalogs/personal_productivity.py` (25 Founder OS agents, category `personal-productivity`) and `scripts/catalogs/data_analytics.py` (25 BI agents, category `data-analytics`). Each agent: role prefix, 3 examples, 4 evals. Analytics catalogs require sourced metrics or MISSING/ESTIMATE.

Left off: remaining category catalogs still needed before `python scripts/generate_all.py`.

Next: finish other catalogs, generate Markdown, run `scripts/validate_agents.py`.

## 2026-08-13 — Scaffold and docs landed; agent catalogs generating

Created the MIT repo under `Work\Fun Projects\OpenSMBAgents`: README, research brief, architecture, run/self-improve docs, canonical template, 8 shared skills, hybrid memory schemas, LangGraph + memory runtime examples, CI validator.

Left off: 15 category catalogs are being written to `scripts/catalogs/`, then `python scripts/generate_all.py` will emit 415 Markdown agents + `agents/INDEX.md`.

Next: generate agents, run `scripts/validate_agents.py`, dry-run the example loop, record final counts. GitHub remote not created yet (`syedahmad0786/OpenSMBAgents`).
