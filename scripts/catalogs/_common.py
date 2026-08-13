"""Helpers for catalog modules."""

from __future__ import annotations

from typing import Any

MEMORY_TOOLS = [
    "memory.retrieve",
    "memory.store",
    "graph.query",
    "graph.upsert",
]


def S(
    slug: str,
    description: str,
    category: str,
    role: str,
    mission: str,
    escalate: str,
    tools: list[str],
    examples: list[dict[str, str]],
    evals: list[str],
    constraints: list[str] | None = None,
    tool_notes: list[Any] | None = None,
) -> dict[str, Any]:
    if not role.startswith("You are a highly specialized"):
        raise ValueError(f"{slug}: role must start with 'You are a highly specialized'")
    if len(examples) < 3:
        raise ValueError(f"{slug}: need 3 examples, got {len(examples)}")
    if len(evals) < 4:
        raise ValueError(f"{slug}: need 4 evals, got {len(evals)}")
    merged = list(dict.fromkeys([*tools, *MEMORY_TOOLS]))
    return {
        "slug": slug,
        "description": description,
        "category": category,
        "role": role,
        "mission": mission,
        "escalate": escalate,
        "tools": merged,
        "examples": examples,
        "evals": evals,
        "constraints": constraints or [],
        "tool_notes": tool_notes or [],
    }


def ex(title: str, inp: str, thought: str, action: str, output: str) -> dict[str, str]:
    return {"title": title, "input": inp, "thought": thought, "action": action, "output": output}
