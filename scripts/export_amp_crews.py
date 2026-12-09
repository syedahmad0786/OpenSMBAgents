"""Export Markdown crews to CrewAI AMP JSON-first project folders.

Markdown stays the source of truth. Re-run this after catalog changes.
Default LLM is an OpenRouter :free model for the first test.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "runtime"))

from crewai_adapter import map_all_crews  # noqa: E402

DEFAULT_LLM = "openrouter/openai/gpt-oss-20b:free"

PYPROJECT = """[project]
name = "{pkg}"
version = "0.1.0"
description = "OpenSMBAgents AMP export: {name}"
readme = "README.md"
requires-python = ">=3.11,<3.14"
dependencies = [
    "crewai>=1.15.0",
]

[tool.crewai]
type = "crew"
"""

CREW_README = """# {name}

Generated from `crews/{name}.md`. Do not hand-edit agents here — change the
Markdown and re-run `python scripts/export_amp_crews.py`.

```bash
# from this folder, after OPENROUTER_API_KEY is in .env
crewai run
```

CrewAI AMP: Connect GitHub → repo `OpenSMBAgents` → Advanced working directory
`amp/{name}`. Set `OPENROUTER_API_KEY`. Optional: `LANGSMITH_API_KEY` +
`LANGSMITH_TRACING=true`.
"""

ENV_EXAMPLE = """# Copy to .env — never commit real keys.
OPENROUTER_API_KEY=
OPENAI_API_KEY=
LANGSMITH_API_KEY=
LANGSMITH_TRACING=
LANGSMITH_PROJECT=opensmbagents
CREWAI_DISABLE_TELEMETRY=true
"""

UNAVAILABLE_TOOL = '''"""Stub for every listed SMB tool. AMP must not invent API results."""

from crewai.tools import BaseTool


class UnavailableTool(BaseTool):
    name: str = "tool_unavailable"
    description: str = (
        "A listed OpenSMBAgents tool is not wired in this AMP export. "
        "Return TOOL_UNAVAILABLE and do not invent Shopify, CRM, or ledger data."
    )

    def _run(self, tool_name: str = "") -> str:
        return f"TOOL_UNAVAILABLE: {tool_name or 'unspecified'}"
'''


def _pkg(name: str) -> str:
    return "opensmbagents-" + name.replace("_", "-")


def export_crew(mapped, dest: Path, llm: str) -> None:
    dest.mkdir(parents=True, exist_ok=True)
    (dest / "agents").mkdir(exist_ok=True)
    (dest / "tools").mkdir(exist_ok=True)
    (dest / "knowledge").mkdir(exist_ok=True)
    (dest / "skills").mkdir(exist_ok=True)

    for agent in mapped.agents:
        payload = {
            "role": agent.role,
            "goal": agent.goal,
            "backstory": agent.backstory[:4000],
            "llm": llm,
            "tools": ["custom: unavailable"],
            "settings": {
                "verbose": True,
                "allow_delegation": False,
            },
        }
        (dest / "agents" / f"{agent.slug}.jsonc").write_text(
            json.dumps(payload, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )

    task_name = {t.agent: t.name for t in mapped.tasks}
    tasks = []
    for task in mapped.tasks:
        description = task.description
        if mapped.goal:
            description = description.replace(f"User task: {mapped.goal}", "User task: {task}")
        description = description.replace(
            f"Workspace: {mapped.workspace_id}",
            "Workspace: {workspace_id}",
        )
        item = {
            "name": task.name,
            "description": description,
            "expected_output": task.expected_output,
            "agent": task.agent,
            "human_input": task.human_input,
            "markdown": True,
        }
        ctx = [task_name[s] for s in task.context if s in task_name]
        if ctx:
            item["context"] = ctx
        tasks.append(item)

    crew = {
        "name": mapped.name,
        "agents": [a.slug for a in mapped.agents],
        "tasks": tasks,
        "process": mapped.process,
        "verbose": True,
        "memory": False,
        "inputs": {
            "task": mapped.goal,
            "workspace_id": "demo",
        },
    }
    (dest / "crew.jsonc").write_text(json.dumps(crew, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    (dest / "pyproject.toml").write_text(
        PYPROJECT.format(pkg=_pkg(mapped.name), name=mapped.name),
        encoding="utf-8",
    )
    (dest / "README.md").write_text(CREW_README.format(name=mapped.name), encoding="utf-8")
    (dest / ".env.example").write_text(ENV_EXAMPLE, encoding="utf-8")
    (dest / "tools" / "unavailable.py").write_text(UNAVAILABLE_TOOL, encoding="utf-8")
    (dest / "tools" / "__init__.py").write_text("", encoding="utf-8")
    (dest / "knowledge" / ".gitkeep").write_text("", encoding="utf-8")
    (dest / "skills" / ".gitkeep").write_text("", encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description="Export crews to CrewAI AMP folders")
    parser.add_argument("--out", type=Path, default=ROOT / "amp")
    parser.add_argument("--llm", default=DEFAULT_LLM)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    crews = map_all_crews()
    for mapped in crews:
        export_crew(mapped, args.out / mapped.name, args.llm)
        print(f"wrote amp/{mapped.name} ({len(mapped.agents)} agents, llm={args.llm})")
    print(f"exported {len(crews)} crews to {args.out}")


if __name__ == "__main__":
    main()
