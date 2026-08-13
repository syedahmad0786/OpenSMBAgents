import json
from pathlib import Path

from langgraph_example import load_agent, run_reflexion_loop, stub_complete
from memory_client_example import EpisodicStore, TemporalGraph

ROOT = Path(__file__).resolve().parents[1]
SAMPLE = ROOT / "agents" / "marketing" / "linkedin-thought-leadership-hooks-b2b-saas.md"


def test_load_sample_agent() -> None:
    agent = load_agent(SAMPLE)
    assert agent.name == "linkedin-thought-leadership-hooks-b2b-saas"
    assert "memory.retrieve" in agent.meta["tools"]
    assert "You are a highly specialized" in agent.body


def test_stub_loop_passes(tmp_path: Path) -> None:
    agent = load_agent(SAMPLE)
    result = run_reflexion_loop(
        agent,
        "Draft 3 posts. No invented metrics.",
        complete=stub_complete,
        max_retries=0,
        episodic=EpisodicStore(),
        graph=TemporalGraph(path=tmp_path / "g.jsonl"),
    )
    assert result.passed and result.attempts == 1


def test_retry_on_failed_eval(tmp_path: Path) -> None:
    def complete(prompt: str) -> str:
        if "SELF_EVAL" in prompt:
            passed = "RETRY_OK" in prompt
            return json.dumps({"passed": passed, "scores": {"s": 5 if passed else 2}, "retry_reason": ""})
        if "REFLECT" in prompt:
            return stub_complete(prompt)
        if "Last reflection" in prompt and "Always retrieve before plan" in prompt:
            return "RETRY_OK"
        return "FIRST_FAIL"

    agent = load_agent(SAMPLE)
    result = run_reflexion_loop(
        agent,
        "retry",
        complete=complete,
        max_retries=2,
        episodic=EpisodicStore(),
        graph=TemporalGraph(path=tmp_path / "g.jsonl"),
    )
    assert result.attempts >= 2
    assert result.passed


def test_every_agent_loads() -> None:
    skip = {"INDEX.md", "README.md"}
    paths = sorted(p for p in (ROOT / "agents").rglob("*.md") if p.name not in skip)
    assert len(paths) >= 350
    for path in paths:
        agent = load_agent(path)
        assert agent.meta.get("self_improve") is True
        assert agent.meta.get("memory") == "hybrid-graph-vector"
