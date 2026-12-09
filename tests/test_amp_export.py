from pathlib import Path
import json

from export_amp_crews import DEFAULT_LLM, export_crew
from crewai_adapter import map_all_crews


def test_amp_export_five_crews(tmp_path: Path) -> None:
    crews = map_all_crews()
    assert len(crews) == 5
    for mapped in crews:
        dest = tmp_path / mapped.name
        export_crew(mapped, dest, DEFAULT_LLM)
        crew = json.loads((dest / "crew.jsonc").read_text(encoding="utf-8"))
        assert crew["name"] == mapped.name
        assert crew["process"] == "sequential"
        assert crew["memory"] is False
        assert "task" in crew["inputs"]
        assert all(task["human_input"] is True for task in crew["tasks"])
        assert (dest / "pyproject.toml").read_text(encoding="utf-8").count('type = "crew"') == 1
        for slug in crew["agents"]:
            agent = json.loads((dest / "agents" / f"{slug}.jsonc").read_text(encoding="utf-8"))
            assert agent["llm"] == DEFAULT_LLM
            assert agent["settings"]["allow_delegation"] is False
            assert agent["tools"] == ["custom: unavailable"]
        assert (dest / "tools" / "unavailable.py").is_file()


def test_amp_shopify_uses_task_placeholders(tmp_path: Path) -> None:
    shopify = next(c for c in map_all_crews() if c.name == "shopify-physical-launch")
    dest = tmp_path / shopify.name
    export_crew(shopify, dest, DEFAULT_LLM)
    crew = json.loads((dest / "crew.jsonc").read_text(encoding="utf-8"))
    joined = "\n".join(t["description"] for t in crew["tasks"])
    assert "User task: {task}" in joined
    assert "Workspace: {workspace_id}" in joined
    cart = next(t for t in crew["tasks"] if t["agent"] == "abandoned-cart-recovery-shopify-physical")
    assert cart["context"] == ["task-pdp-copy-writer-shopify-physical"]
