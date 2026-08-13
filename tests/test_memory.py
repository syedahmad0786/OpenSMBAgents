from pathlib import Path

from memory_client_example import EpisodicStore, TemporalGraph, redact


def test_redact_live_key() -> None:
    assert "[REDACTED]" in redact("prefix sk_live_51AbCdEfGhIjKlMn suffix")


def test_graph_invalidation(tmp_path: Path) -> None:
    g = TemporalGraph(path=tmp_path / "g.jsonl")
    g.upsert({"src": "Acme", "relation": "uses_tool", "dst": "Wave", "confidence": 0.9})
    assert g.upsert({"src": "Acme", "relation": "uses_tool", "dst": "Wave", "confidence": 0.95})["action"] == "noop"
    assert g.upsert({"src": "Acme", "relation": "uses_tool", "dst": "QBO", "confidence": 0.85})["action"] == "invalidated_and_added"
    hits = g.query("Acme", "uses_tool")
    assert len(hits) == 1 and hits[0]["dst"] == "QBO"


def test_graph_rejects_incomplete() -> None:
    g = TemporalGraph(path=Path("unused.jsonl"))
    assert g.upsert({"src": "A", "relation": "uses_tool"})["action"] == "rejected"


def test_episodic_agent_isolation_and_prune() -> None:
    ep = EpisodicStore()
    ep.store({"agent": "a", "workspace_id": "ws1", "embedding_text": "shopify cart shipping", "utility": 1.0})
    ep.store({"agent": "b", "workspace_id": "ws2", "embedding_text": "shopify cart shipping", "utility": 0.01})
    hits = ep.retrieve("shopify cart", agent="a")
    assert hits and all(h["agent"] == "a" for h in hits)
    assert ep.retrieve("shopify cart", workspace_id="ws2")
    removed = ep.prune(0.15)
    assert removed == 1
