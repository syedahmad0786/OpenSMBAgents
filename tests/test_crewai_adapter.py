from pathlib import Path
from types import SimpleNamespace

import pytest

from crewai_adapter import (
    StubTool,
    dry_run_crew,
    find_agent,
    map_all_crews,
    map_crew,
    stub_tool_result,
    to_crewai_objects,
)
from eval_harness import suite_to_examples, upload_langfuse, upload_langsmith
from observe import ObserveStatus, langfuse_requested, langsmith_requested, reset_observability, setup_observability

ROOT = Path(__file__).resolve().parents[1]
CREWS = ROOT / "crews"


def test_all_five_crews_map() -> None:
    crews = map_all_crews()
    names = {c.name for c in crews}
    assert names == {
        "shopify-physical-launch",
        "local-service-presence",
        "b2b-saas-founder-week",
        "freelancer-month-close",
        "agency-retainer-qbr",
    }
    for crew in crews:
        assert len(crew.agents) >= 2
        assert len(crew.tasks) == len(crew.agents)
        assert crew.process == "sequential"
        assert set(crew.agent_slugs()) == {t.agent for t in crew.tasks}


def test_human_input_on_gated_tasks() -> None:
    for crew in map_all_crews():
        assert crew.human_gates, crew.name
        assert all(task.human_input for task in crew.tasks), crew.name


def test_no_delegation_by_default() -> None:
    for crew in map_all_crews():
        assert all(agent.allow_delegation is False for agent in crew.agents)


def test_stub_tools_return_unavailable() -> None:
    assert stub_tool_result("web.search") == "TOOL_UNAVAILABLE: web.search"
    tool = StubTool("shopify.theme.publish")
    assert tool() == "TOOL_UNAVAILABLE: shopify.theme.publish"
    shopify = map_crew(CREWS / "shopify-physical-launch.md")
    notes = [t.run() for agent in shopify.agents for t in agent.stub_tools()]
    assert notes
    assert all(n.startswith("TOOL_UNAVAILABLE:") for n in notes)


def test_unknown_agent_fails(tmp_path: Path) -> None:
    path = tmp_path / "bad-crew.md"
    path.write_text(
        "---\n"
        "name: bad-crew\n"
        "goal: should fail\n"
        "agents: [does-not-exist-agent, also-missing]\n"
        "human_gates: [email.send]\n"
        "---\n\n# Crew\n\n## Edges\n",
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="unknown agent"):
        map_crew(path)
    with pytest.raises(ValueError, match="unknown agent"):
        find_agent("does-not-exist-agent")


def test_shopify_edges_wire_context() -> None:
    crew = map_crew(CREWS / "shopify-physical-launch.md")
    cart = crew.task_for("abandoned-cart-recovery-shopify-physical")
    shipping = crew.task_for("cross-border-shipping-promise-writer")
    discount = crew.task_for("shopify-discount-stack-auditor")
    assert "pdp-copy-writer-shopify-physical" in cart.context
    assert "pdp-copy-writer-shopify-physical" in shipping.context
    assert "abandoned-cart-recovery-shopify-physical" in discount.context


def test_freelancer_both_edge_reaches_bookkeeper() -> None:
    crew = map_crew(CREWS / "freelancer-month-close.md")
    handoff = crew.task_for("bookkeeper-handoff-packet-monthly")
    assert "invoice-data-extractor-wave-quickbooks" in handoff.context
    assert len(handoff.context) >= 2


def test_to_crewai_objects_when_installed() -> None:
    pytest.importorskip("crewai")
    mapped = map_crew(CREWS / "shopify-physical-launch.md")
    objects = to_crewai_objects(mapped, "Launch a ceramic mug. Do not send.")
    assert len(objects["agents"]) == 4
    assert len(objects["tasks"]) == 4
    crew = objects["crew"]
    assert crew.process.name.lower() == "sequential" or str(crew.process).endswith("sequential")
    for agent in objects["agents"].values():
        assert agent.allow_delegation is False
    for task in objects["tasks"].values():
        assert task.human_input is True


def test_dry_run_crew_respects_gates(tmp_path: Path) -> None:
    crew = map_crew(CREWS / "shopify-physical-launch.md", workspace_id="store-1")
    report = dry_run_crew(crew, "Launch a ceramic mug. Do not send.")
    blob = report["output"].lower()
    assert report["dry_run"] is True
    assert report["passed"] is True
    assert all(report["human_input"])
    assert all(d is False for d in report["allow_delegation"])
    assert "human gate" in blob
    assert "tool_unavailable" in blob
    assert "store-1" in report["output"]


def test_observe_noop_without_keys(monkeypatch) -> None:
    reset_observability()
    monkeypatch.delenv("LANGSMITH_API_KEY", raising=False)
    monkeypatch.delenv("LANGSMITH_TRACING", raising=False)
    monkeypatch.delenv("LANGFUSE_PUBLIC_KEY", raising=False)
    status = setup_observability(force=True)
    assert status == ObserveStatus(enabled=False, backend=None) or (
        status.enabled is False and status.backend is None
    )
    assert langsmith_requested() is False
    assert langfuse_requested() is False
    reset_observability()


def test_observe_langsmith_without_extras(monkeypatch) -> None:
    reset_observability()
    monkeypatch.setenv("LANGSMITH_API_KEY", "lsv2_test_not_real")
    monkeypatch.delenv("LANGFUSE_PUBLIC_KEY", raising=False)
    status = setup_observability(force=True)
    assert status.backend == "langsmith"
    # Enabled only if optional otel extras are installed; either way CI stays safe.
    if not status.enabled:
        assert status.error
    reset_observability()


def test_suite_to_examples_keeps_case_ids() -> None:
    cases = [
        {
            "id": "mkt-hooks-no-metrics",
            "agent": "marketing/linkedin-thought-leadership-hooks-b2b-saas",
            "task": "Write 3 posts",
            "must_include": ["CTA"],
            "must_not": ["we grew 400%"],
            "expect_escalate": False,
        }
    ]
    examples = suite_to_examples(cases)
    assert examples[0]["id"] == "mkt-hooks-no-metrics"
    assert examples[0]["inputs"]["agent"].endswith("linkedin-thought-leadership-hooks-b2b-saas")
    assert examples[0]["outputs"]["must_include"] == ["CTA"]


class _FakeLangSmith:
    def __init__(self) -> None:
        self.datasets: list[SimpleNamespace] = []
        self.examples: list[dict] = []

    def list_datasets(self, dataset_name=None):
        return [d for d in self.datasets if d.name == dataset_name]

    def create_dataset(self, dataset_name, description=""):
        dataset = SimpleNamespace(id="ds_1", name=dataset_name, description=description)
        self.datasets.append(dataset)
        return dataset

    def create_examples(self, dataset_id, examples):
        self.examples.extend(examples)
        return examples


class _FakeLangfuse:
    def __init__(self) -> None:
        self.datasets: list[str] = []
        self.items: list[dict] = []

    def create_dataset(self, name, description=""):
        self.datasets.append(name)
        return {"name": name, "description": description}

    def create_dataset_item(self, dataset_name, input, expected_output, metadata=None):
        self.items.append(
            {
                "dataset_name": dataset_name,
                "input": input,
                "expected_output": expected_output,
                "metadata": metadata or {},
            }
        )


def test_upload_langsmith_uses_injected_client() -> None:
    client = _FakeLangSmith()
    examples = suite_to_examples(
        [{"id": "a", "agent": "x/y", "task": "t", "must_include": ["z"], "must_not": [], "expect_escalate": True}]
    )
    report = upload_langsmith(examples, client=client, dataset_name="opensmbagents-eval")
    assert report["backend"] == "langsmith"
    assert report["created"] is True
    assert report["n"] == 1
    assert client.examples[0]["inputs"]["task"] == "t"


def test_upload_langfuse_uses_injected_client() -> None:
    client = _FakeLangfuse()
    examples = suite_to_examples(
        [{"id": "b", "agent": "x/y", "task": "t", "must_include": [], "must_not": ["nope"], "expect_escalate": False}]
    )
    report = upload_langfuse(examples, client=client)
    assert report["backend"] == "langfuse"
    assert report["n"] == 1
    assert client.items[0]["expected_output"]["must_not"] == ["nope"]
