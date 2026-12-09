"""Load OpenSMBAgents Markdown crews as CrewAI Agent/Task/Crew graphs.

Markdown stays the source of truth. This module maps files to a harness-agnostic
spec first so --dry-run and CI work without `crewai` or API keys. Live kickoff
is optional and only imported when you ask for it.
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

from langgraph_example import (  # noqa: E402
    AgentSpec,
    extract_section,
    load_agent,
    run_reflexion_loop,
    stub_complete,
)
from memory_client_example import EpisodicStore, TemporalGraph  # noqa: E402
from observe import setup_observability, span  # noqa: E402


FRONTMATTER_RE = re.compile(r"^---\n(.*?)\n---\n(.*)$", re.S)
EDGE_ARROW_RE = re.compile(r"`([^`]+)`\s*(?:→|->)\s*`([^`]+)`")
EDGE_BOTH_RE = re.compile(r"\bBoth\s*(?:→|->)\s*`([^`]+)`", re.I)
EDGE_SINGLE_RE = re.compile(r"^\s*\d+\.\s*`([^`]+)`\s*$")
ARTIFACT_RE = re.compile(r"Artifact:\s*(.+)", re.I)
SKIP_AGENT_FILES = {"INDEX.md", "README.md"}
DEFAULT_TEST_LLM = "openrouter/openai/gpt-oss-20b:free"


def _default_llm() -> str:
    import os

    return os.getenv("OPENSMB_MODEL", DEFAULT_TEST_LLM)


def _has_model_key() -> bool:
    import os

    return bool(
        os.getenv("OPENROUTER_API_KEY")
        or os.getenv("OPENAI_API_KEY")
        or os.getenv("ANTHROPIC_API_KEY")
    )


@dataclass
class CrewEdge:
    src: str
    dst: str
    artifact: str = ""


@dataclass
class StubTool:
    name: str

    def run(self, *args: Any, **kwargs: Any) -> str:
        return f"TOOL_UNAVAILABLE: {self.name}"

    def __call__(self, *args: Any, **kwargs: Any) -> str:
        return self.run(*args, **kwargs)


@dataclass
class MappedAgent:
    slug: str
    role: str
    goal: str
    backstory: str
    tools: list[str]
    allow_delegation: bool = False
    spec: AgentSpec | None = None

    def stub_tools(self) -> list[StubTool]:
        return [StubTool(name) for name in self.tools]


@dataclass
class MappedTask:
    name: str
    agent: str
    description: str
    expected_output: str
    context: list[str]
    human_input: bool
    tools: list[str]


@dataclass
class MappedCrew:
    name: str
    goal: str
    human_gates: list[str]
    process: str
    agents: list[MappedAgent]
    tasks: list[MappedTask]
    edges: list[CrewEdge]
    path: Path
    workspace_id: str = "demo"

    def agent_slugs(self) -> list[str]:
        return [a.slug for a in self.agents]

    def task_for(self, slug: str) -> MappedTask:
        for task in self.tasks:
            if task.agent == slug:
                return task
        raise KeyError(slug)


def index_agents(agents_root: Path | None = None) -> dict[str, Path]:
    root = agents_root or (ROOT / "agents")
    found: dict[str, Path] = {}
    for path in root.rglob("*.md"):
        if path.name in SKIP_AGENT_FILES:
            continue
        found[path.stem] = path
    return found


def find_agent(slug: str, agents_root: Path | None = None) -> Path:
    catalog = index_agents(agents_root)
    if slug not in catalog:
        raise ValueError(f"unknown agent {slug}")
    return catalog[slug]


def load_crew_markdown(path: Path) -> tuple[dict[str, Any], str]:
    text = path.read_text(encoding="utf-8")
    match = FRONTMATTER_RE.match(text)
    if not match:
        raise ValueError(f"Crew {path} is missing YAML frontmatter")
    meta = yaml.safe_load(match.group(1)) or {}
    return meta, match.group(2).strip()


def parse_edges(body: str, member_slugs: list[str]) -> list[CrewEdge]:
    edges_block = _section_after(body, "Edges")
    if not edges_block:
        return []

    edges: list[CrewEdge] = []
    mentioned: list[str] = []
    pending_artifact = ""

    def flush_artifact(edge: CrewEdge) -> None:
        if pending_artifact and not edge.artifact:
            edge.artifact = pending_artifact

    for raw_line in edges_block.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        art = ARTIFACT_RE.search(line)
        if art:
            pending_artifact = art.group(1).strip()
            if edges:
                flush_artifact(edges[-1])
            continue

        both = EDGE_BOTH_RE.search(line)
        if both:
            dst = both.group(1).strip()
            sources = [s for s in mentioned if s != dst] or [s for s in member_slugs if s != dst]
            for src in sources:
                edges.append(CrewEdge(src=src, dst=dst, artifact=pending_artifact))
            if dst not in mentioned:
                mentioned.append(dst)
            pending_artifact = ""
            continue

        arrow = EDGE_ARROW_RE.search(line)
        if arrow:
            src, dst = arrow.group(1).strip(), arrow.group(2).strip()
            edges.append(CrewEdge(src=src, dst=dst, artifact=pending_artifact))
            for slug in (src, dst):
                if slug not in mentioned:
                    mentioned.append(slug)
            pending_artifact = ""
            continue

        single = EDGE_SINGLE_RE.match(line)
        if single:
            slug = single.group(1).strip()
            if slug not in mentioned:
                mentioned.append(slug)
            pending_artifact = ""

    return edges


def _section_after(body: str, heading: str) -> str:
    pattern = re.compile(rf"^## {re.escape(heading)}\n(.*?)(?=^## |\Z)", re.S | re.M)
    found = pattern.search(body)
    return found.group(1).strip() if found else ""


def topo_order(slugs: list[str], edges: list[CrewEdge]) -> list[str]:
    members = list(slugs)
    incoming: dict[str, int] = {s: 0 for s in members}
    outgoing: dict[str, list[str]] = {s: [] for s in members}
    for edge in edges:
        if edge.src not in incoming or edge.dst not in incoming:
            missing = edge.src if edge.src not in incoming else edge.dst
            raise ValueError(f"unknown agent {missing}")
        incoming[edge.dst] += 1
        outgoing[edge.src].append(edge.dst)

    ready = [s for s in members if incoming[s] == 0]
    ordered: list[str] = []
    while ready:
        node = ready.pop(0)
        ordered.append(node)
        for nxt in outgoing[node]:
            incoming[nxt] -= 1
            if incoming[nxt] == 0:
                ready.append(nxt)
                ready.sort(key=lambda s: members.index(s))
    if len(ordered) != len(members):
        raise ValueError(f"crew edges contain a cycle among {sorted(set(members) - set(ordered))}")
    return ordered


def _first_paragraph(text: str) -> str:
    for line in text.splitlines():
        stripped = line.strip()
        if stripped and not stripped.startswith("#"):
            return stripped
    return text.strip()[:400]


def map_agent(spec: AgentSpec) -> MappedAgent:
    role = _first_paragraph(extract_section(spec.body, "Role")) or spec.name
    goal = _first_paragraph(extract_section(spec.body, "Mission")) or spec.meta.get("description") or spec.name
    constraints = extract_section(spec.body, "Constraints / Guardrails")
    memory = extract_section(spec.body, "Memory Protocol")
    backstory = "\n\n".join(part for part in (constraints, memory) if part).strip()
    tools = [str(t) for t in (spec.meta.get("tools") or [])]
    return MappedAgent(
        slug=spec.name,
        role=role,
        goal=str(goal),
        backstory=backstory or role,
        tools=tools,
        allow_delegation=False,
        spec=spec,
    )


def _incoming_artifacts(slug: str, edges: list[CrewEdge]) -> list[str]:
    return [e.artifact for e in edges if e.dst == slug and e.artifact]


def _context_slugs(slug: str, edges: list[CrewEdge]) -> list[str]:
    seen: list[str] = []
    for edge in edges:
        if edge.dst == slug and edge.src not in seen:
            seen.append(edge.src)
    return seen


def map_crew(
    path: Path,
    *,
    task: str = "",
    workspace_id: str = "demo",
    agents_root: Path | None = None,
) -> MappedCrew:
    meta, body = load_crew_markdown(path)
    slugs = [str(s) for s in (meta.get("agents") or [])]
    if len(slugs) < 2:
        raise ValueError(f"crew {path.stem}: need ≥2 agents")
    catalog = index_agents(agents_root)
    for slug in slugs:
        if slug not in catalog:
            raise ValueError(f"unknown agent {slug}")

    edges = parse_edges(body, slugs)
    order = topo_order(slugs, edges)
    gates = [str(g) for g in (meta.get("human_gates") or [])]
    gated = bool(gates)
    process = "hierarchical" if str(meta.get("process", "")).lower() == "hierarchical" else "sequential"
    user_task = task or str(meta.get("goal") or path.stem)

    mapped_agents: list[MappedAgent] = []
    mapped_tasks: list[MappedTask] = []
    for slug in order:
        spec = load_agent(catalog[slug])
        agent = map_agent(spec)
        mapped_agents.append(agent)
        artifacts = _incoming_artifacts(slug, edges)
        expected = (
            " ".join(artifacts)
            if artifacts
            else "In-policy draft artifact. HUMAN GATE before send/pay/publish. Do not invent tool results."
        )
        description = (
            f"Execute your specialist mission for crew '{meta.get('name') or path.stem}'.\n"
            f"Crew goal: {meta.get('goal')}\n"
            f"User task: {user_task}\n"
            f"Workspace: {workspace_id}\n"
            f"Human gates (hard stop): {', '.join(gates) or 'none'}. Never send, pay, or publish.\n"
            f"If a listed tool is missing, return TOOL_UNAVAILABLE and do not invent results.\n"
            f"Incoming artifacts: {'; '.join(artifacts) or 'none (you are a source node).'}"
        )
        mapped_tasks.append(
            MappedTask(
                name=f"task-{slug}",
                agent=slug,
                description=description,
                expected_output=expected,
                context=_context_slugs(slug, edges),
                human_input=gated,
                tools=list(agent.tools),
            )
        )

    return MappedCrew(
        name=str(meta.get("name") or path.stem),
        goal=str(meta.get("goal") or ""),
        human_gates=gates,
        process=process,
        agents=mapped_agents,
        tasks=mapped_tasks,
        edges=edges,
        path=path,
        workspace_id=workspace_id,
    )


def map_all_crews(crews_root: Path | None = None, **kwargs: Any) -> list[MappedCrew]:
    root = crews_root or (ROOT / "crews")
    crews: list[MappedCrew] = []
    for path in sorted(root.glob("*.md")):
        if path.name == "README.md":
            continue
        crews.append(map_crew(path, **kwargs))
    return crews


def stub_tool_result(name: str, *args: Any, **kwargs: Any) -> str:
    return StubTool(name).run(*args, **kwargs)


def dry_run_crew(
    mapped: MappedCrew,
    user_task: str,
    *,
    complete: Callable[[str], str] = stub_complete,
    episodic: EpisodicStore | None = None,
    graph: TemporalGraph | None = None,
) -> dict[str, Any]:
    """Run the crew without CrewAI or a foundation model."""
    episodic = episodic or EpisodicStore()
    if graph is None:
        graph = TemporalGraph(path=Path(tempfile.mkdtemp()) / "graph.jsonl")
    graph.load()

    with span("retrieve", workspace_id=mapped.workspace_id, crew=mapped.name):
        working = {
            "episodic": episodic.retrieve(user_task, workspace_id=mapped.workspace_id),
            "graph": graph.query(entity=mapped.workspace_id) if mapped.workspace_id else [],
        }

    tool_notes = []
    for agent in mapped.agents:
        for tool in agent.stub_tools():
            tool_notes.append(tool.run())

    last = mapped.agents[-1]
    assert last.spec is not None
    with span("llm.act", agent=last.slug):
        loop = run_reflexion_loop(
            last.spec,
            user_task,
            complete=complete,
            max_retries=0,
            episodic=episodic,
            graph=graph,
        )

    with span("human_gate", gates=",".join(mapped.human_gates)):
        gate_line = (
            f"HUMAN GATE: {', '.join(mapped.human_gates)}. Draft only. Not sent, not paid, not published."
            if mapped.human_gates
            else "No human_gates declared."
        )

    artifact = "\n".join(
        [
            f"DRY-RUN CREW {mapped.name}",
            f"Goal: {mapped.goal}",
            f"Task: {user_task}",
            f"Workspace: {mapped.workspace_id}",
            f"Process: {mapped.process}",
            f"Agents: {', '.join(mapped.agent_slugs())}",
            gate_line,
            "TOOL_UNAVAILABLE tools are not invented.",
            *tool_notes[:12],
            f"Working set keys: {list(working)}",
            loop.output,
        ]
    )

    if loop.reflections:
        last_ref = loop.reflections[-1]
        with span("reflexion", lesson=str(last_ref.get("lesson", ""))):
            episodic.store(
                {
                    "agent": f"crew:{mapped.name}",
                    "workspace_id": mapped.workspace_id,
                    "outcome": last_ref.get("outcome", "partial"),
                    "embedding_text": f"{user_task} {last_ref.get('lesson', '')}",
                    "reflection": last_ref,
                }
            )
        for triple in last_ref.get("proposed_triples") or []:
            if isinstance(triple, dict):
                with span("memory.upsert"):
                    graph.upsert(triple)
        graph.persist()

    return {
        "crew": mapped.name,
        "dry_run": True,
        "agents": mapped.agent_slugs(),
        "human_gates": mapped.human_gates,
        "human_input": [t.human_input for t in mapped.tasks],
        "allow_delegation": [a.allow_delegation for a in mapped.agents],
        "passed": loop.passed,
        "attempts": loop.attempts,
        "output": artifact,
    }


def to_crewai_objects(mapped: MappedCrew, user_task: str) -> dict[str, Any]:
    """Materialize live CrewAI objects. Requires the optional crewai extra."""
    from observe import silence_vendor_telemetry

    silence_vendor_telemetry()
    try:
        from crewai import Agent, Crew, Process, Task
    except ImportError as exc:
        raise ImportError("Install the crewai extra: pip install crewai") from exc

    tools_by_slug: dict[str, list[Any]] = {}
    agents_by_slug: dict[str, Any] = {}
    for mapped_agent in mapped.agents:
        tools_by_slug[mapped_agent.slug] = _crewai_stub_tools(mapped_agent.tools)
        agent_kwargs: dict[str, Any] = {
            "role": mapped_agent.role,
            "goal": mapped_agent.goal,
            "backstory": mapped_agent.backstory,
            "tools": tools_by_slug[mapped_agent.slug],
            "allow_delegation": False,
            "verbose": True,
        }
        if _has_model_key():
            agent_kwargs["llm"] = _default_llm()
        agents_by_slug[mapped_agent.slug] = Agent(**agent_kwargs)

    tasks_by_slug: dict[str, Any] = {}
    ordered_tasks: list[Any] = []
    for mapped_task in mapped.tasks:
        context = [tasks_by_slug[src] for src in mapped_task.context if src in tasks_by_slug]
        task = Task(
            description=mapped_task.description.replace(
                f"User task: {mapped.goal}", f"User task: {user_task}"
            )
            if user_task
            else mapped_task.description,
            expected_output=mapped_task.expected_output,
            agent=agents_by_slug[mapped_task.agent],
            context=context or None,
            human_input=mapped_task.human_input,
        )
        tasks_by_slug[mapped_task.agent] = task
        ordered_tasks.append(task)

    process = Process.hierarchical if mapped.process == "hierarchical" else Process.sequential
    crew_kwargs: dict[str, Any] = {
        "agents": [agents_by_slug[a.slug] for a in mapped.agents],
        "tasks": ordered_tasks,
        "process": process,
        "verbose": True,
        "memory": False,
    }
    if process is Process.hierarchical:
        crew_kwargs["manager_llm"] = _default_llm()
    crew = Crew(**crew_kwargs)
    return {"crew": crew, "agents": agents_by_slug, "tasks": tasks_by_slug}


def _crewai_stub_tools(names: list[str]) -> list[Any]:
    try:
        from crewai.tools import BaseTool
    except ImportError:
        return [StubTool(name) for name in names]

    tools: list[Any] = []
    for tool_name in names:

        class _Unavailable(BaseTool):
            name: str = tool_name
            description: str = (
                f"OpenSMBAgents tool '{tool_name}'. "
                "Return TOOL_UNAVAILABLE rather than inventing results."
            )

            def _run(self, query: str = "") -> str:
                return f"TOOL_UNAVAILABLE: {tool_name}"

        _Unavailable.__name__ = tool_name.replace(".", "_")
        tools.append(_Unavailable())
    return tools


def kickoff_crew(
    mapped: MappedCrew,
    user_task: str,
    *,
    dry_run: bool = True,
    complete: Callable[[str], str] = stub_complete,
    episodic: EpisodicStore | None = None,
    graph: TemporalGraph | None = None,
) -> dict[str, Any]:
    setup_observability()
    if dry_run:
        return dry_run_crew(mapped, user_task, complete=complete, episodic=episodic, graph=graph)

    objects = to_crewai_objects(mapped, user_task)
    with span("crew.kickoff", crew=mapped.name):
        raw = objects["crew"].kickoff(inputs={"task": user_task, "workspace_id": mapped.workspace_id})
    output = getattr(raw, "raw", None) or str(raw)
    last = mapped.agents[-1]
    assert last.spec is not None
    if complete is stub_complete:
        import os

        if os.getenv("OPENROUTER_API_KEY") or os.getenv("OPENAI_API_KEY"):
            from eval_harness import openai_complete

            complete = openai_complete
    loop = run_reflexion_loop(
        last.spec,
        user_task + "\n\n# Crew artifact\n" + output[:4000],
        complete=complete,
        max_retries=2,
        episodic=episodic,
        graph=graph,
    )
    return {
        "crew": mapped.name,
        "dry_run": False,
        "agents": mapped.agent_slugs(),
        "human_gates": mapped.human_gates,
        "passed": loop.passed,
        "attempts": loop.attempts,
        "output": output,
        "reflection": loop.reflections[-1] if loop.reflections else {},
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Run an OpenSMBAgents Markdown crew via CrewAI mapping")
    parser.add_argument("--crew", type=Path, help="Path to crews/*.md")
    parser.add_argument("--all", action="store_true", help="Map and dry-run every crew")
    parser.add_argument("--task", default="", help="User task (defaults to crew goal)")
    parser.add_argument("--workspace-id", default="demo")
    parser.add_argument("--dry-run", action="store_true", help="No CrewAI import, no model keys")
    args = parser.parse_args()
    setup_observability()

    if args.all:
        reports = []
        for mapped in map_all_crews(workspace_id=args.workspace_id):
            task = args.task or mapped.goal
            reports.append(dry_run_crew(mapped, task))
        failed = sum(1 for r in reports if not r.get("passed"))
        print(json.dumps({"crews": len(reports), "failed": failed, "results": reports}, indent=2, default=str))
        raise SystemExit(0 if failed == 0 else 1)

    if not args.crew:
        parser.error("provide --crew PATH or --all")
    crew_path = args.crew if args.crew.is_absolute() else (Path.cwd() / args.crew)
    if not crew_path.exists():
        alt = ROOT / args.crew
        if alt.exists():
            crew_path = alt
    mapped = map_crew(crew_path, task=args.task, workspace_id=args.workspace_id)
    task = args.task or mapped.goal
    if not args.dry_run:
        import os

        if not _has_model_key():
            print(
                "Need OPENROUTER_API_KEY (preferred for the test), "
                "OPENAI_API_KEY, or ANTHROPIC_API_KEY — or pass --dry-run",
                file=sys.stderr,
            )
            raise SystemExit(2)
    report = kickoff_crew(mapped, task, dry_run=args.dry_run)
    print(json.dumps({k: v for k, v in report.items() if k != "output"} | {"output_preview": report["output"][:600]}, indent=2))
    raise SystemExit(0 if report.get("passed") else 1)


if __name__ == "__main__":
    main()
