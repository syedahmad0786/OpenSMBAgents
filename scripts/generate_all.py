"""Render every catalog spec to agents/ and rebuild agents/INDEX.md."""

from __future__ import annotations

import importlib
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from render_agent import write_spec  # noqa: E402

MODULES = [
    "catalogs.marketing",
    "catalogs.sales",
    "catalogs.customer_support",
    "catalogs.finance",
    "catalogs.operations",
    "catalogs.hr",
    "catalogs.research",
    "catalogs.product",
    "catalogs.legal_compliance",
    "catalogs.personal_productivity",
    "catalogs.data_analytics",
    "catalogs.ecommerce",
    "catalogs.agency_ops",
    "catalogs.community_partnerships",
    "catalogs.technical_enablement",
]


def load_all() -> list[dict]:
    specs: list[dict] = []
    for name in MODULES:
        mod = importlib.import_module(name)
        specs.extend(mod.AGENTS)
    slugs = [s["slug"] for s in specs]
    if len(slugs) != len(set(slugs)):
        seen: set[str] = set()
        dups = [s for s in slugs if s in seen or seen.add(s)]  # type: ignore[func-returns-value]
        raise SystemExit(f"Duplicate slugs: {dups}")
    return specs


def write_index(specs: list[dict]) -> None:
    lines = [
        "# Agent index",
        "",
        f"Total specialists: **{len(specs)}**",
        "",
        "| Slug | Category | Description |",
        "|---|---|---|",
    ]
    for s in sorted(specs, key=lambda x: (x["category"], x["slug"])):
        desc = s["description"].replace("|", "/")
        lines.append(f"| [`{s['slug']}`]({s['category']}/{s['slug']}.md) | {s['category']} | {desc} |")
    lines.append("")
    (ROOT / "agents" / "INDEX.md").write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    specs = load_all()
    for spec in specs:
        write_spec(spec)
    write_index(specs)
    by_cat: dict[str, int] = {}
    for s in specs:
        by_cat[s["category"]] = by_cat.get(s["category"], 0) + 1
    print(f"Wrote {len(specs)} agents")
    for cat, n in sorted(by_cat.items()):
        print(f"  {cat}: {n}")


if __name__ == "__main__":
    main()
