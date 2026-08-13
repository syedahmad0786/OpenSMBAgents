"""Validate every agent Markdown file against the canonical contract."""

from __future__ import annotations

import re
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
AGENTS = ROOT / "agents"
REQUIRED_META = {
    "name",
    "description",
    "category",
    "tools",
    "memory",
    "version",
    "self_improve",
    "dependencies",
}
REQUIRED_HEADINGS = [
    "# Role",
    "# Mission",
    "# Constraints / Guardrails",
    "# Workflow (ReAct + Reflexion)",
    "# Memory Protocol",
    "# Self-Improvement Protocol",
    "# Tools",
    "# Examples",
    "# Evaluation Criteria",
]
CATEGORIES = {
    "marketing",
    "sales",
    "customer-support",
    "finance",
    "operations",
    "hr",
    "research",
    "product",
    "legal-compliance",
    "personal-productivity",
    "data-analytics",
    "ecommerce",
    "agency-ops",
    "community-partnerships",
    "technical-enablement",
}
FRONTMATTER_RE = re.compile(r"^---\n(.*?)\n---\n(.*)$", re.S)
FROZEN = [
    "1. Retrieve relevant skills and memory (graph + vector).",
    "Short-term: current conversation + working notes",
    "After every task (or every N tasks / on failure): generate structured reflection",
]


def errors_for(path: Path) -> list[str]:
    errs: list[str] = []
    text = path.read_text(encoding="utf-8")
    match = FRONTMATTER_RE.match(text)
    if not match:
        return [f"{path}: missing YAML frontmatter"]
    try:
        meta = yaml.safe_load(match.group(1)) or {}
    except yaml.YAMLError as exc:
        return [f"{path}: invalid YAML frontmatter ({exc})"]
    body = match.group(2)
    missing = REQUIRED_META - set(meta)
    if missing:
        errs.append(f"{path}: missing frontmatter keys {sorted(missing)}")
    if meta.get("name") != path.stem:
        errs.append(f"{path}: name {meta.get('name')!r} != filename {path.stem!r}")
    if meta.get("category") not in CATEGORIES:
        errs.append(f"{path}: invalid category {meta.get('category')!r}")
    if path.parent.name != meta.get("category"):
        errs.append(f"{path}: folder {path.parent.name} != category {meta.get('category')}")
    if meta.get("memory") != "hybrid-graph-vector":
        errs.append(f"{path}: memory must be hybrid-graph-vector")
    if not meta.get("self_improve"):
        errs.append(f"{path}: self_improve must be true")
    if not isinstance(meta.get("tools"), list) or not meta["tools"]:
        errs.append(f"{path}: tools must be a non-empty list")
    for heading in REQUIRED_HEADINGS:
        if heading not in body:
            errs.append(f"{path}: missing heading {heading}")
    for needle in FROZEN:
        if needle not in body:
            errs.append(f"{path}: frozen protocol text missing: {needle[:48]}...")
    if "NEVER" not in body:
        errs.append(f"{path}: constraints must include NEVER")
    if "Escalate to human" not in body and "Escalate to a human" not in body:
        errs.append(f"{path}: missing human escalation")
    if "You are a highly specialized" not in body:
        errs.append(f"{path}: role must include 'You are a highly specialized'")
    if body.count("## Example") < 3:
        errs.append(f"{path}: need at least 3 examples")
    tools = meta.get("tools") or []
    for req in ("memory.retrieve", "memory.store", "graph.query", "graph.upsert"):
        if req not in tools:
            errs.append(f"{path}: missing memory tool {req}")
    if "TOOL_UNAVAILABLE" not in body:
        errs.append(f"{path}: tools must mention TOOL_UNAVAILABLE")
    return errs


def main() -> int:
    skip = {"INDEX.md", "README.md"}
    files = sorted(p for p in AGENTS.rglob("*.md") if p.name not in skip)
    if not files:
        print("No agent files found", file=sys.stderr)
        return 1
    all_errs: list[str] = []
    for path in files:
        all_errs.extend(errors_for(path))
    print(f"Checked {len(files)} agents")
    if all_errs:
        print(f"{len(all_errs)} error(s)")
        for e in all_errs[:80]:
            print(e)
        if len(all_errs) > 80:
            print(f"... {len(all_errs) - 80} more")
        return 1
    print("OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
