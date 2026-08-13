# Stress report

Last run: 2026-08-14. Command: `python scripts/stress_test.py`, `python runtime/eval_harness.py`, and `python -m pytest`.

## Suite

| Check | What it covers |
|---|---|
| `scripts/validate_agents.py` | Frontmatter, frozen protocol, 3 examples, memory tools, TOOL_UNAVAILABLE, role prefix |
| `scripts/stress_test.py` | Catalog↔disk sync, INDEX, secrets, thin examples, non-advisory language, 415 dry-run loops, Reflexion retry, temporal graph invalidate, episodic isolation |
| `tests/` | Memory redact/prune/isolation, graph contradiction, stub loop, retry-on-fail, every file loads |

## Results (post-hardening)

- **415 / 415** agents load and complete a stub Reflexion loop (~2s)
- Retry path: first eval fail → reflection injected → second attempt passes
- Temporal graph: add / noop / invalidate-and-add / reject incomplete / persist-load
- Episodic: agent + workspace isolation; utility prune
- Hard failures: **0**
- Warnings: **0**
- Pytest: **13 passed**
- Held-out eval: **10 / 10**
- Crew + skill lint: **0 errors**

## What the first pass found (and what changed)

1. **Live-key example** in `stripe-checkout-copy-and-tax-flags` — replaced with `sk_live_[REDACTED]`. `EpisodicStore.store` now redacts `sk_live_` / `sk-` / PEM keys.
2. **~180 thin example outputs** (agency-ops, ecommerce, sales, analytics) — renderer now appends a human-gate / TOOL_UNAVAILABLE / reflection trailer when an example is under 160 characters.
3. **11 legal agents** did not say “non-advisory” in a phrase the linter recognized — renderer injects explicit non-advisory lines for `legal-compliance`, `finance`, and `hr`.
4. **Runtime bugs** — `--dry-run` was hard-coded true; shared graph path polluted loops. Default graph is now a temp file. `--all` dry-runs every agent.
5. **Incomplete triples** used to insert empty edges — `graph.upsert` now returns `rejected`.

## How to re-run

```bash
python scripts/validate_agents.py
python scripts/stress_test.py
python -m pytest
python runtime/langgraph_example.py --all --dry-run
```
