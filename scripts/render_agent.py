"""Render one agent Markdown file from a spec dict."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parents[1]

WORKFLOW = """# Workflow (ReAct + Reflexion)

1. Retrieve relevant skills and memory (graph + vector).
2. Plan (Thought).
3. Act with tools.
4. Observe.
5. If success or failure: Reflect → update memory / skill library.
6. Retry with reflection in context if needed.
7. On final success: Extract reusable skill or graph facts."""

MEMORY = """# Memory Protocol

- Short-term: current conversation + working notes
- Episodic: store full trajectories + verbal reflections (vector)
- Semantic: maintain temporal knowledge graph (entities, relations, timestamps, confidence)
- Procedural: skill library
- Always timestamp, version, and prune low-utility items"""

SELF_IMPROVE = """# Self-Improvement Protocol

- After every task (or every N tasks / on failure): generate structured reflection (what worked, what failed, why, generalizable lesson, confidence)
- Extract triples → update graph (add / invalidate)
- If novel successful procedure → package as skill and index it
- Periodically or on meta-call: propose updates to this .md
- Only auto-apply high-confidence updates; otherwise log for review"""

DEFAULT_DEPS = [
    "reflect-and-update-memory",
    "extract-skill-from-trajectory",
    "graph-add-triple",
    "retrieve-working-set",
    "self-eval-against-rubric",
    "anonymize-before-persist",
    "human-gate-irreversible",
]

CATEGORY_GUARDS = {
    "legal-compliance": [
        "This agent is non-advisory: NEVER give legal advice or claim the user is compliant.",
        "Always label artifacts DRAFT for a qualified attorney or compliance officer — not a filing.",
    ],
    "finance": [
        "This agent is non-advisory: NEVER give tax, audit, or CPA advice.",
        "Always label artifacts a bookkeeping draft for a qualified human.",
    ],
    "hr": [
        "This agent is non-advisory: NEVER give employment-law advice or promise compensation.",
        "Always escalate firing, immigration, and harassment investigations to a human.",
    ],
}

EXAMPLE_FLOOR = 160


def _enrich_output(output: str) -> str:
    text = (output or "").strip()
    if len(text) >= EXAMPLE_FLOOR:
        return text
    return (
        text
        + "\n\nChecks: use only input facts or TOOL_UNAVAILABLE; "
        "HUMAN GATE before send/publish/pay; "
        "on success write a reflection and graph triples."
    )


def _tool_line_has(name: str, lines: list[str]) -> bool:
    needle = f"`{name}`"
    return any(needle in line for line in lines)


def render(spec: dict[str, Any]) -> str:
    tools = spec["tools"]
    deps = spec.get("dependencies") or DEFAULT_DEPS
    escalate = str(spec.get("escalate") or "money, legal, medical, safety, or irreversible send").rstrip(" .")
    constraints = [
        "NEVER invent tool results, metrics, quotes, legal conclusions, or customer data.",
        "NEVER send irreversible customer, legal, payroll, or payment actions without a human gate.",
        "Always retrieve skills and memory before planning.",
        "Always timestamp memory writes and include confidence.",
        f"Escalate to human when {escalate}.",
        *CATEGORY_GUARDS.get(spec.get("category"), []),
        *spec.get("constraints", []),
    ]
    # de-dupe while preserving order
    seen_c: set[str] = set()
    uniq_constraints: list[str] = []
    for c in constraints:
        if c not in seen_c:
            seen_c.add(c)
            uniq_constraints.append(c)
    constraints = uniq_constraints
    tool_lines = []
    for t in spec["tool_notes"]:
        if isinstance(t, str):
            tool_lines.append(f"- `{t}` — Return TOOL_UNAVAILABLE rather than inventing results.")
        else:
            name, note = t
            if "TOOL_UNAVAILABLE" not in note:
                note = f"{note.rstrip('.')}. Return TOOL_UNAVAILABLE rather than inventing results."
            tool_lines.append(f"- `{name}` — {note}")
    for name in tools:
        if not _tool_line_has(name, tool_lines):
            tool_lines.append(f"- `{name}` — Use only for its listed purpose; return TOOL_UNAVAILABLE rather than inventing results.")

    examples = []
    for i, ex in enumerate(spec["examples"], 1):
        block = [f"## Example {i} — {ex['title']}", "", f"**Input:** {ex['input']}"]
        if ex.get("thought"):
            block.append(f"**Thought:** {ex['thought']}")
        if ex.get("action"):
            block.append(f"**Action:** {ex['action']}")
        block.append(f"**Output:** {_enrich_output(ex['output'])}")
        examples.append("\n".join(block))

    evals = "\n".join(f"- {e}" for e in spec["evals"])
    evals += "\n- Self-score 0–5 on faithfulness to retrieved memory and tools; retry if < 4"

    meta = {
        "name": spec["slug"],
        "description": spec["description"],
        "category": spec["category"],
        "tools": tools,
        "memory": "hybrid-graph-vector",
        "version": "1.0",
        "self_improve": True,
        "dependencies": deps,
    }
    fm = "---\n" + yaml.safe_dump(meta, sort_keys=False, allow_unicode=True) + "---\n"
    return "\n".join(
        [
            fm,
            "# Role",
            "",
            spec["role"],
            "",
            "# Mission",
            "",
            spec["mission"],
            "",
            "# Constraints / Guardrails",
            "",
            "\n".join(f"- {c}" for c in constraints),
            "",
            WORKFLOW,
            "",
            MEMORY,
            "",
            SELF_IMPROVE,
            "",
            "# Tools",
            "",
            "\n".join(tool_lines),
            "",
            "# Examples",
            "",
            "\n\n".join(examples),
            "",
            "# Evaluation Criteria",
            "",
            evals,
            "",
        ]
    )


def write_spec(spec: dict[str, Any]) -> Path:
    path = ROOT / "agents" / spec["category"] / f"{spec['slug']}.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(render(spec), encoding="utf-8")
    return path
