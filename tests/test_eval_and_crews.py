from pathlib import Path

from eval_harness import run_suite
from graphiti_adapter import LocalGraph, Triple, connect
from letta_paging_example import page_in, page_out_note
from memory_client_example import EpisodicStore, TemporalGraph

ROOT = Path(__file__).resolve().parents[1]


def test_eval_suite_heuristic_all_pass() -> None:
    report = run_suite()
    assert report["n"] >= 10
    assert report["failed"] == 0, report["results"]


def test_local_graphiti_roundtrip(tmp_path: Path) -> None:
    g = LocalGraph(tmp_path / "g.jsonl")
    result = g.add_episode(Triple(src="Acme", relation="uses_tool", dst="Wave", confidence=0.9))
    assert result["action"] == "added"
    hits = g.search("Acme")
    assert any(h["dst"] == "Wave" for h in hits)


def test_connect_defaults_local(monkeypatch, tmp_path: Path) -> None:
    monkeypatch.delenv("GRAPHITI_URI", raising=False)
    monkeypatch.delenv("ZEP_API_URL", raising=False)
    client = connect(tmp_path / "x.jsonl")
    assert isinstance(client, LocalGraph)


def test_letta_paging_respects_budget(tmp_path: Path) -> None:
    graph = TemporalGraph(path=tmp_path / "g.jsonl")
    graph.upsert({"src": "Acme", "relation": "uses_tool", "dst": "Wave", "confidence": 0.9})
    ep = EpisodicStore()
    ep.store({"agent": "a", "embedding_text": "wave invoice due date"})
    ws = page_in("invoice wave", graph, ep, entities=["Acme"], agent="a", budget=500)
    assert ws.facts or ws.episodes
    page_out_note(ws, "working note")
    assert ws.chars() <= ws.token_budget or ws.token_budget < 50


def test_crew_agents_exist() -> None:
    from lint_crews_and_skills import lint_crews, lint_skills

    assert lint_skills() == []
    assert lint_crews() == []
