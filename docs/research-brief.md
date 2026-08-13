# Research brief

OpenSMBAgents treats every specialist as a **scaffold around a frozen foundation model**. This note records the papers, courses, and design decisions behind that choice so contributors do not silently reinvent a different theory of self-improvement.

## 1. The unit of improvement is the scaffold

**Claim.** An agent is not “the model.” It is:

```
Agent  =  Foundation Model (frozen)  +  Scaffold
Scaffold  =  prompts + memory + tools + control logic
```

This framing is the through-line of Stanford **CS329A: Self-Improving AI Agents** and of 2025–2026 surveys on self-evolving agents. Weight updates are expensive, brittle, and usually illegal on customer data. Scaffold updates are inspectable, reversible, and composable across models.

**Design decision.** We store the scaffold as versioned Markdown plus a skill directory and two memory stores. Swapping GPT-x for Claude-y should not require rewriting 400 agents.

**What we refuse.** Fine-tuning as the default improvement path. Optional adapters may exist outside this repo; they are not the protocol.

## 2. Reflexion — verbal self-reflection as episodic memory

**Paper.** Shinn, Labash, Gopinath, et al. *Reflexion: Language Agents with Verbal Reinforcement Learning.* NeurIPS 2023.

**Mechanism.** After a trial, the model writes a natural-language critique: what failed, why, what to try next. That text is stored and prepended on the retry. No gradient step. Empirically this lifts coding, reasoning, and decision tasks when the environment gives a signal (unit tests, user reject, schema fail).

**What we take.**

- Every agent has an identical **Reflect → store → retry** step.
- Reflections are structured (worked / failed / why / lesson / confidence) so they can be indexed and pruned.
- Retry is **bounded** (default 2) to avoid reflection loops that burn tokens and drift.

**What we do not take.** Treating Reflexion as a replacement for tools or ground truth. A reflection that invents a metric is a bug.

## 3. Voyager — automatic curriculum and a skill library

**Paper.** Wang, Xie, Jiang, et al. *Voyager: An Open-Ended Embodied Agent with Large Language Models.* 2023.

**Mechanism.** In Minecraft, Voyager (1) proposes increasingly hard goals, (2) writes executable skills (code) when a goal succeeds, (3) indexes those skills for later composition. The agent gets stronger because the **library** grows, not because the weights change.

**What we take.**

- `skills/` is a first-class, shared, executable-procedure store.
- A skill has inputs, steps, outputs, failure modes, and a retrieval embedding (title + description + tags).
- New skills are created only from **novel successful** trajectories.
- Curriculum is implicit in SMB work: start from the agent’s narrow mission; escalate complexity only when evaluation criteria pass.

**What we adapt.** Voyager skills were JS programs. Ours are Markdown procedures plus optional code snippets. Harnesses can compile them to tools.

## 4. Generative Agents — memory stream, reflection, hierarchical plans

**Paper.** Park, O’Brien, Cai, Morris, Liang, Bernstein. *Generative Agents: Interactive Simulacra of Human Behavior.* UIST 2023 (Stanford).

**Mechanism.** Agents append observations to a **memory stream**. Periodically they synthesize higher-level reflections (“the user always wants invoices before Friday”). Planning is hierarchical: a day plan decomposes into actions.

**What we take.**

- Timestamped episodic records, not a single rolling summary that overwrites history.
- Periodic **higher-level reflections** (weekly / every N tasks) that become semantic graph nodes.
- Hierarchical planning inside `# Workflow`: retrieve → plan → act → observe → reflect.

**What we do not take.** Full social simulacra. These agents are specialists, not towns.

## 5. Temporal knowledge graphs (Graphiti / Zep style)

**Problem.** Vector memory retrieves similar text. It does not reliably answer “who is the current bookkeeper?” or “when did the retainer change?”

**Approach.** A temporal KG stores:

```
(src, relation, dst, valid_from, valid_to, confidence, source, invalidated_by)
```

Graphiti and Zep popularized this for agent memory: edges have bi-temporal validity; contradictions **invalidate** rather than silently overwrite.

**What we take.**

- Schema in `memory/schemas/graph-schema.md`.
- Agents must emit triples on success and mark stale facts `valid_to = now` instead of deleting history.
- Queries are time-scoped: “as of 2026-08-01.”

**What we adapt.** Production Graphiti/Zep is optional. The example runtime can persist the same schema in NetworkX + JSONL so the contract is testable offline.

## 6. Hierarchical memory (MemGPT / Letta style)

**Paper / system.** Packer, Fang, et al. *MemGPT* (2023); successor product **Letta**.

**Mechanism.** Context is a small working set. The agent pages long-term memory in and out, like an OS. This is complementary to graphs: the graph is the index; the pages are the documents.

**What we take.**

- Four layers in every agent’s Memory Protocol: short-term, episodic (vector), semantic (graph), procedural (skills).
- Retrieve **before** plan, so the working set is chosen, not dumped.
- Prune low-utility episodic items (utility score, recency, reflection confidence).

## 7. Scaffold evolution loop

Surveys in 2025–2026 (self-evolving / self-improving agents) converge on a loop we instantiate as:

```
task → ReAct → outcome
     → Reflexion (verbal)
     → extract triples (semantic)
     → extract skill if novel (procedural)
     → propose agent.md / graph / skill patches
     → gate: auto-apply only high-confidence, schema-valid changes
```

**Gating is load-bearing.** Ungated self-modification is how agents overwrite their own guardrails. Default policy:

| Change | Auto-apply if | Else |
|---|---|---|
| Episodic reflection | Always (append-only) | — |
| Graph triple | confidence ≥ 0.8 and schema-valid | Review queue |
| New skill | novel + eval pass + no secret leakage | Review queue |
| Agent `.md` edit | confidence ≥ 0.9 **and** human or CI approve | PR / log |

## 8. Design decisions unique to SMB operations

1. **Narrowness over coverage.** A “LinkedIn hooks writer for B2B SaaS founders” beats a “social media agent.” Evaluation is possible only when the job is small.
2. **Human gates on irreversible acts.** Money, legal filings, medical claims, mass customer email.
3. **Non-advisory legal/tax/HR.** Those agents produce checklists and drafts. They do not “approve” filings.
4. **Harness-agnostic files.** Markdown is the source of truth. Python in `runtime/` is an example, not a lock-in.
5. **Shared skills, private memory.** Skills are OSS. A company’s graph and trajectories stay local.

## 9. Primary references

- Shinn et al., *Reflexion*, NeurIPS 2023.
- Wang et al., *Voyager*, 2023.
- Park et al., *Generative Agents*, UIST 2023.
- Packer et al., *MemGPT*, 2023; Letta documentation.
- Graphiti / Zep temporal graph memory writeups (Zep AI).
- Yao et al., *ReAct*, ICLR 2023 (control loop).
- Stanford CS329A, Self-Improving AI Agents (course framing).
- 2025–2026 surveys on self-evolving LLM agents (scaffold evolution, memory, skill libraries).

## 10. Non-goals

- Replacing accountants, lawyers, or clinicians.
- Training or publishing customer-derived weights.
- A single mega-agent that routes all SMB work (composition happens in the harness).
