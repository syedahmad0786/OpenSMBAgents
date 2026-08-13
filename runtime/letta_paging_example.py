"""MemGPT / Letta-style hierarchical paging over episodic + graph stores.

Working set is a small page. The controller pages long-term memory in
explicitly — it does not dump the whole graph into the prompt.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from memory_client_example import EpisodicStore, TemporalGraph


@dataclass
class WorkingSet:
    facts: list[dict[str, Any]] = field(default_factory=list)
    episodes: list[dict[str, Any]] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)
    token_budget: int = 3000

    def chars(self) -> int:
        return len(str(self.facts)) + len(str(self.episodes)) + len("\n".join(self.notes))


def page_in(
    task: str,
    graph: TemporalGraph,
    episodic: EpisodicStore,
    entities: list[str],
    agent: str | None = None,
    budget: int = 3000,
) -> WorkingSet:
    ws = WorkingSet(token_budget=budget)
    for ent in entities:
        ws.facts.extend(graph.query(ent))
        if ws.chars() > budget:
            ws.facts = ws.facts[:8]
            break
    ws.episodes = episodic.retrieve(task, k=5, agent=agent)
    if ws.chars() > budget:
        ws.episodes = ws.episodes[:3]
    return ws


def page_out_note(ws: WorkingSet, note: str) -> None:
    """Keep a short working note; overflow is the caller's to store episodically."""
    ws.notes.append(note[:400])
    while ws.chars() > ws.token_budget and ws.notes:
        ws.notes.pop(0)
