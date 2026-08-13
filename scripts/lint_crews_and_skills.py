"""Lint crews (agents exist) and shared skills (contract headings)."""

from __future__ import annotations

import re
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
FRONTMATTER_RE = re.compile(r"^---\n(.*?)\n---", re.S)
SKILL_HEADINGS = ("# When to use", "# Steps", "# Failure modes", "# Example")


def lint_skills() -> list[str]:
    errs: list[str] = []
    for path in sorted((ROOT / "skills").glob("*.md")):
        if path.name == "README.md":
            continue
        text = path.read_text(encoding="utf-8")
        m = FRONTMATTER_RE.match(text)
        if not m:
            errs.append(f"{path.name}: missing frontmatter")
            continue
        meta = yaml.safe_load(m.group(1)) or {}
        if meta.get("name") != path.stem:
            errs.append(f"{path.name}: name != filename")
        for h in SKILL_HEADINGS:
            if h not in text:
                errs.append(f"{path.name}: missing {h}")
    return errs


def lint_crews() -> list[str]:
    errs: list[str] = []
    agents = {p.stem for p in (ROOT / "agents").rglob("*.md") if p.name not in {"INDEX.md", "README.md"}}
    for path in sorted((ROOT / "crews").glob("*.md")):
        if path.name == "README.md":
            continue
        text = path.read_text(encoding="utf-8")
        m = FRONTMATTER_RE.match(text)
        if not m:
            errs.append(f"crew {path.name}: missing frontmatter")
            continue
        meta = yaml.safe_load(m.group(1)) or {}
        names = meta.get("agents") or []
        if len(names) < 2:
            errs.append(f"crew {path.stem}: need ≥2 agents")
        for slug in names:
            if slug not in agents:
                errs.append(f"crew {path.stem}: unknown agent {slug}")
        if not meta.get("human_gates"):
            errs.append(f"crew {path.stem}: missing human_gates")
    return errs


def main() -> int:
    errs = lint_skills() + lint_crews()
    print(f"skills+crews lint: {len(errs)} error(s)")
    for e in errs:
        print(e)
    return 1 if errs else 0


if __name__ == "__main__":
    raise SystemExit(main())
