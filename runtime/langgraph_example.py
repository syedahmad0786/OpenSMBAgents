"""Load an OpenSMBAgents Markdown file and run a Reflexion-style loop.

Default --dry-run uses stub tools and a heuristic "model" so the example
runs without API keys. Wire a real chat model by replacing `stub_complete`.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import tempfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable

import yaml

ROOT = Path(__file__).resolve().parents[1]
if str(Path(__file__).resolve().parent) not in sys.path:
    sys.path.insert(0, str(Path(__file__).resolve().parent))

from memory_client_example import EpisodicStore, TemporalGraph  # noqa: E402


FRONTMATTER_RE = re.compile(r"^---\n(.*?)\n---\n(.*)$", re.S)


@dataclass
class AgentSpec:
    path: Path
    meta: dict[str, Any]
    body: str

    @property
    def name(self) -> str:
        return str(self.meta.get("name") or self.path.stem)


def load_agent(path: Path) -> AgentSpec:
    text = path.read_text(encoding="utf-8")
    match = FRONTMATTER_RE.match(text)
    if not match:
        raise ValueError(f"Agent {path} is missing YAML frontmatter")
    meta = yaml.safe_load(match.group(1)) or {}
    return AgentSpec(path=path, meta=meta, body=match.group(2).strip())


def extract_section(body: str, heading: str) -> str:
    pattern = re.compile(rf"^# {re.escape(heading)}\n(.*?)(?=^# |\Z)", re.S | re.M)
    found = pattern.search(body)
    return found.group(1).strip() if found else ""


@dataclass
class LoopResult:
    output: str
    attempts: int
    reflections: list[dict[str, Any]] = field(default_factory=list)
    passed: bool = False


def stub_complete(prompt: str) -> str:
    """Deterministic stand-in used for --dry-run and CI."""
    if "SELF_EVAL" in prompt:
        return json.dumps({"passed": True, "scores": {"structure": 5}, "retry_reason": ""})
    if "REFLECT" in prompt:
        return json.dumps(
            {
                "outcome": "success",
                "what_worked": "Followed the agent rubric",
                "what_failed": "",
                "why": "Dry-run stub",
                "lesson": "Always retrieve before plan",
                "confidence": 0.7,
                "proposed_triples": [],
            }
        )
    return (
        "DRY-RUN ARTIFACT\n"
        "This stub did not call a foundation model.\n"
        "Loaded agent instructions were applied as context only.\n"
        f"Prompt chars: {len(prompt)}"
    )


def run_reflexion_loop(
    agent: AgentSpec,
    user_task: str,
    complete: Callable[[str], str] = stub_complete,
    max_retries: int = 2,
    episodic: EpisodicStore | None = None,
    graph: TemporalGraph | None = None,
) -> LoopResult:
    episodic = episodic or EpisodicStore()
    if graph is None:
        graph = TemporalGraph(path=Path(tempfile.mkdtemp()) / "graph.jsonl")
    graph.load()

    working = {
        "episodic": episodic.retrieve(user_task, agent=agent.name),
        "graph": graph.query(entity=user_task[:80]) if user_task else [],
    }
    last_reflection = ""
    reflections: list[dict[str, Any]] = []
    output = ""
    passed = False

    for attempt in range(1, max_retries + 2):
        prompt = (
            f"{agent.body}\n\n# Working set\n{json.dumps(working, default=str)[:4000]}\n\n"
            f"# Last reflection\n{last_reflection}\n\n# Task\n{user_task}\n"
        )
        output = complete(prompt)
        eval_raw = complete("SELF_EVAL\n" + extract_section(agent.body, "Evaluation Criteria") + "\n" + output)
        try:
            ev = json.loads(eval_raw)
        except json.JSONDecodeError:
            ev = {"passed": False, "retry_reason": "eval_not_json"}
        passed = bool(ev.get("passed"))
        ref_raw = complete("REFLECT\n" + output + "\n" + json.dumps(ev))
        try:
            reflection = json.loads(ref_raw)
        except json.JSONDecodeError:
            reflection = {"outcome": "partial", "lesson": ref_raw[:500], "confidence": 0.4}
        reflection["task_id"] = f"{agent.name}:{attempt}"
        reflection["agent"] = agent.name
        reflections.append(reflection)
        episodic.store(
            {
                "agent": agent.name,
                "outcome": reflection.get("outcome", "partial"),
                "embedding_text": f"{user_task} {reflection.get('lesson', '')}",
                "reflection": reflection,
            }
        )
        if passed:
            break
        last_reflection = json.dumps(reflection)
        working["episodic"] = episodic.retrieve(user_task, agent=agent.name)

    return LoopResult(output=output, attempts=len(reflections), reflections=reflections, passed=passed)


def main() -> None:
    parser = argparse.ArgumentParser(description="Run one OpenSMBAgents Markdown specialist")
    parser.add_argument("--agent", type=Path)
    parser.add_argument("--all", action="store_true", help="Dry-run every agent file")
    parser.add_argument("--task", default="Produce a minimal in-policy draft for a demo workspace.")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    if args.all:
        skip = {"INDEX.md", "README.md"}
        paths = sorted(p for p in (ROOT / "agents").rglob("*.md") if p.name not in skip)
        ok = 0
        for path in paths:
            agent = load_agent(path)
            result = run_reflexion_loop(agent, args.task, complete=stub_complete, max_retries=0)
            ok += int(result.passed)
        print(json.dumps({"agents": len(paths), "passed": ok, "dry_run": True}, indent=2))
        raise SystemExit(0 if ok == len(paths) else 1)
    if not args.agent:
        parser.error("provide --agent PATH or --all")
    agent = load_agent(args.agent)
    result = run_reflexion_loop(agent, args.task, complete=stub_complete)
    print(
        json.dumps(
            {
                "agent": agent.name,
                "tools": agent.meta.get("tools"),
                "dry_run": bool(args.dry_run),
                "attempts": result.attempts,
                "passed": result.passed,
                "output_preview": result.output[:400],
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
