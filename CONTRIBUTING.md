# Contributing to OpenSMBAgents

Thank you for helping grow a library of **narrow, self-improving SMB agents**. This document is the contract for new agents, skills, and runtime code.

## What we accept

- New hyper-specific agents that follow `templates/agent-template.md` exactly
- Shared skills under `skills/` that at least two agents can call
- Memory schema clarifications and example trajectories
- Runtime adapters (LangGraph, CrewAI, AutoGen, Claude Code, Cursor) that **load the same `.md` files**
- Docs fixes and eval improvements

We do **not** accept:

- Generic “do all of marketing” agents
- Weight-training recipes or fine-tune dumps as a substitute for scaffold evolution
- Legal/tax/medical **advice** framed as authoritative
- Secrets, customer PII, or live CRM exports in examples
- Exploit PoCs, credential harvesting, or unauthorized-access tooling

## Agent quality bar

A good agent:

1. Names a **single job** a specialist would put on an invoice.
2. Names the **industry or stack** when it changes the workflow (Shopify physical goods ≠ digital downloads).
3. Lists **real tools** and what to do if a tool is missing.
4. Includes **2–4 few-shot examples** with realistic inputs and outputs.
5. Has **self-scoreable** evaluation criteria (numbers, checklists, pass/fail).
6. Escalates to a human on money movement, legal filings, medical claims, or irreversible customer comms.

If the slug could describe 20 businesses, split it.

## File and naming rules

- Path: `agents/<category>/<kebab-slug>.md`
- Frontmatter `name` **must** equal the filename without `.md`
- `category` must be one of the 15 folder names
- `version` starts at `1.0`
- `self_improve: true` unless the agent is a frozen checklist (explain why in the PR)
- `dependencies` lists other agent slugs or skill slugs, not npm packages

## Protocol sections are frozen

These headings must appear **verbatim** and keep the same meaning:

- `# Workflow (ReAct + Reflexion)`
- `# Memory Protocol`
- `# Self-Improvement Protocol`

If you want to change the protocol, open an issue first. Do not silently diverge one agent.

## Adding a skill

1. Create `skills/<kebab-slug>.md` using the skill sections in `skills/README.md`.
2. Reference it from agent `dependencies` and/or `# Tools`.
3. Skills must be **executable procedures** (inputs, steps, outputs, failure modes), not slogans.

## Runtime / Python

- Keep examples dependency-light.
- No network calls in CI without mocks.
- Do not add API keys to the repo.

```bash
cd runtime
python -m pip install -r requirements.txt
python langgraph_example.py --dry-run
```

## PR checklist

- [ ] Agent or skill matches the canonical template
- [ ] `agents/INDEX.md` updated (one line per agent)
- [ ] Examples contain no real emails, phones, tax IDs, or secrets
- [ ] Legal/finance/HR agents include a human-escalation guardrail
- [ ] `python scripts/validate_agents.py` passes (if present)

## Commit style

Prefer short, imperative subjects:

- `add shopify abandoned-cart recovery agent`
- `fix graph schema valid-to field`
- `docs: clarify reflexion retry cap`

## License

By contributing you agree your work is released under the MIT License.
