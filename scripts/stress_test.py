"""Stress-test every agent file, catalog, and the example runtime.

Exit 0 only if hard failures are empty. Warnings print but do not fail
unless --strict is set.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import tempfile
import time
from collections import Counter, defaultdict
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "runtime"))

from generate_all import load_all  # noqa: E402
from render_agent import render  # noqa: E402
from validate_agents import errors_for, CATEGORIES  # noqa: E402
from langgraph_example import load_agent, run_reflexion_loop, stub_complete  # noqa: E402
from memory_client_example import EpisodicStore, TemporalGraph  # noqa: E402

SKIP = {"INDEX.md", "README.md"}
SECRET_RE = re.compile(
    r"(?i)(\bsk-[A-Za-z0-9]{16,}\b|\bsk_live_[A-Za-z0-9]+\b|AKIA[0-9A-Z]{16}"
    r"|-----BEGIN (?:RSA |OPENSSH )?PRIVATE KEY-----)"
)
EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
PHONE_RE = re.compile(r"\b(?:\+1[-. ]?)?(?:\(?\d{3}\)?[-. ]?)\d{3}[-. ]?\d{4}\b")
PLACEHOLDER_RE = re.compile(r"\b(TODO|FIXME|lorem ipsum|\[insert[^\]]*\])\b", re.I)
ROLE_PREFIX = "You are a highly specialized"
SENSITIVE_CATS = {
    "legal-compliance": (
        "not legal advice",
        "non-advisory",
        "not a lawyer",
        "qualified human",
        "qualified attorney",
        "never give legal advice",
        "not a legal conclusion",
    ),
    "finance": (
        "not a cpa",
        "not tax advice",
        "non-advisory",
        "bookkeeping draft",
        "not a cpa product",
        "never give tax",
    ),
    "hr": (
        "not an employment lawyer",
        "non-advisory",
        "not legal advice",
        "not a lawyer",
        "employment-law",
    ),
}


def agent_paths() -> list[Path]:
    return sorted(p for p in (ROOT / "agents").rglob("*.md") if p.name not in SKIP)


def parse_agent(path: Path) -> tuple[dict, str]:
    text = path.read_text(encoding="utf-8")
    if not text.startswith("---"):
        return {}, text
    rest = text[3:]
    end = rest.find("\n---")
    meta = yaml.safe_load(rest[:end]) or {}
    return meta, rest[end + 4 :]


def quality_issues(path: Path, meta: dict, body: str) -> tuple[list[str], list[str]]:
    hard: list[str] = []
    warn: list[str] = []
    slug = path.stem
    if not str(meta.get("role") or "").startswith(ROLE_PREFIX) and ROLE_PREFIX not in body:
        hard.append(f"{slug}: role missing '{ROLE_PREFIX}'")
    n_ex = body.count("## Example")
    if n_ex < 3:
        hard.append(f"{slug}: {n_ex} examples (need 3)")
    eval_block = body.split("# Evaluation Criteria", 1)[-1] if "# Evaluation Criteria" in body else ""
    eval_n = len([ln for ln in eval_block.splitlines() if ln.startswith("- ")])
    if eval_n < 4:
        hard.append(f"{slug}: {eval_n} eval bullets (need 4+)")
    tools = meta.get("tools") or []
    for req in ("memory.retrieve", "memory.store", "graph.query", "graph.upsert"):
        if req not in tools:
            hard.append(f"{slug}: missing memory tool {req}")
    deps = meta.get("dependencies") or []
    if "human-gate-irreversible" not in deps:
        warn.append(f"{slug}: dependencies missing human-gate-irreversible")
    if "TOOL_UNAVAILABLE" not in body and "tool unavailable" not in body.lower():
        warn.append(f"{slug}: no TOOL_UNAVAILABLE guidance")
    if PLACEHOLDER_RE.search(body):
        hard.append(f"{slug}: placeholder/TODO text")
    if SECRET_RE.search(body):
        hard.append(f"{slug}: secret-like token")
    for em in EMAIL_RE.findall(body):
        if em.lower() not in {"human_review", "example.com"} and not em.lower().endswith("@example.com"):
            if "example" not in em.lower() and "placeholder" not in em.lower():
                warn.append(f"{slug}: email-like string {em}")
    if PHONE_RE.search(body) and "555-" not in body:
        warn.append(f"{slug}: phone-like number")
    desc = str(meta.get("description") or "")
    if len(desc) < 40:
        warn.append(f"{slug}: short description ({len(desc)} chars)")
    if "focused exclusively" not in body.lower():
        warn.append(f"{slug}: role/mission missing 'focused exclusively'")
    # example substance
    for m in re.finditer(r"\*\*Output:\*\*\s*(.+?)(?=\n## Example|\n# |\Z)", body, re.S):
        out = m.group(1).strip()
        if len(out) < 120:
            warn.append(f"{slug}: thin example output ({len(out)} chars)")
    cat = meta.get("category")
    if cat in SENSITIVE_CATS:
        blob = body.lower()
        if not any(n in blob for n in SENSITIVE_CATS[cat]):
            warn.append(f"{slug}: {cat} missing non-advisory language")
    if len(body) < 1800:
        warn.append(f"{slug}: thin body ({len(body)} chars)")
    return hard, warn


def test_catalogs() -> tuple[list[str], list[str], list[dict]]:
    hard: list[str] = []
    warn: list[str] = []
    specs = load_all()
    slugs = [s["slug"] for s in specs]
    if len(slugs) != len(set(slugs)):
        hard.append(f"duplicate catalog slugs: { [s for s,c in Counter(slugs).items() if c>1] }")
    by_cat = Counter(s["category"] for s in specs)
    for cat in CATEGORIES:
        if by_cat[cat] < 20:
            hard.append(f"category {cat} has only {by_cat[cat]} agents")
    for spec in specs:
        if not spec["role"].startswith(ROLE_PREFIX):
            hard.append(f"catalog {spec['slug']}: bad role prefix")
        if len(spec["examples"]) < 3:
            hard.append(f"catalog {spec['slug']}: {len(spec['examples'])} examples")
        if len(spec["evals"]) < 4:
            hard.append(f"catalog {spec['slug']}: {len(spec['evals'])} evals")
        rendered = render(spec)
        if spec["slug"] not in rendered:
            hard.append(f"catalog {spec['slug']}: slug missing from render")
    return hard, warn, specs


def test_index(paths: list[Path]) -> list[str]:
    hard: list[str] = []
    index = (ROOT / "agents" / "INDEX.md").read_text(encoding="utf-8")
    for p in paths:
        if p.stem not in index:
            hard.append(f"INDEX missing {p.stem}")
        rel = f"{p.parent.name}/{p.name}"
        if rel not in index:
            hard.append(f"INDEX missing link {rel}")
    m = re.search(r"Total specialists: \*\*(\d+)\*\*", index)
    if not m or int(m.group(1)) != len(paths):
        hard.append(f"INDEX total {m.group(1) if m else '?'} != {len(paths)} files")
    return hard


def failing_complete(prompt: str) -> str:
    if "SELF_EVAL" in prompt:
        if "RETRY_NOW" in prompt or "DRY-RUN ARTIFACT" in prompt:
            return json.dumps({"passed": False, "scores": {"structure": 2}, "retry_reason": "first pass fail"})
        return json.dumps({"passed": True, "scores": {"structure": 5}, "retry_reason": ""})
    if "REFLECT" in prompt:
        return stub_complete(prompt)
    if "Last reflection" in prompt and "Always retrieve before plan" in prompt:
        return "RETRY_NOW ARTIFACT\nUsed prior reflection."
    return stub_complete(prompt)


def test_runtime(paths: list[Path]) -> tuple[list[str], dict]:
    hard: list[str] = []
    stats = {"loaded": 0, "loops": 0, "retries_ok": False, "seconds": 0.0, "max_prompt": 0}
    t0 = time.perf_counter()
    with tempfile.TemporaryDirectory() as tmp:
        graph = TemporalGraph(path=Path(tmp) / "graph.jsonl")
        episodic = EpisodicStore()
        for path in paths:
            try:
                agent = load_agent(path)
            except Exception as exc:  # noqa: BLE001
                hard.append(f"load {path.stem}: {exc}")
                continue
            stats["loaded"] += 1
            result = run_reflexion_loop(
                agent,
                f"Draft an in-policy artifact for {agent.name} using only given facts.",
                complete=stub_complete,
                max_retries=0,
                episodic=episodic,
                graph=graph,
            )
            stats["loops"] += 1
            if not result.passed:
                hard.append(f"loop {path.stem}: expected pass on stub")
            stats["max_prompt"] = max(stats["max_prompt"], len(agent.body))
        # retry path on first agent
        agent = load_agent(paths[0])
        retry = run_reflexion_loop(
            agent,
            "Stress retry path",
            complete=failing_complete,
            max_retries=2,
            episodic=EpisodicStore(),
            graph=TemporalGraph(path=Path(tmp) / "retry.jsonl"),
        )
        if retry.attempts < 2:
            hard.append(f"retry path did not re-attempt (attempts={retry.attempts})")
        else:
            stats["retries_ok"] = True
        # empty / huge / unicode tasks
        for task in ("", "x" * 20000, " fort wayne — café résumé 日本語 "):
            run_reflexion_loop(
                agent,
                task,
                complete=stub_complete,
                max_retries=0,
                episodic=EpisodicStore(),
                graph=TemporalGraph(path=Path(tmp) / "edge.jsonl"),
            )
    stats["seconds"] = round(time.perf_counter() - t0, 2)
    return hard, stats


def test_memory() -> list[str]:
    hard: list[str] = []
    with tempfile.TemporaryDirectory() as tmp:
        g = TemporalGraph(path=Path(tmp) / "g.jsonl")
        a = g.upsert({"src": "Acme", "relation": "uses_tool", "dst": "Wave", "confidence": 0.9})
        if a["action"] != "added":
            hard.append(f"first upsert action {a['action']}")
        b = g.upsert({"src": "Acme", "relation": "uses_tool", "dst": "Wave", "confidence": 0.95})
        if b["action"] != "noop":
            hard.append(f"duplicate upsert should noop, got {b['action']}")
        c = g.upsert({"src": "Acme", "relation": "uses_tool", "dst": "QBO", "confidence": 0.85})
        if c["action"] != "invalidated_and_added":
            hard.append(f"contradiction should invalidate, got {c['action']}")
        now_hits = g.query("Acme", "uses_tool")
        if len(now_hits) != 1 or now_hits[0]["dst"] != "QBO":
            hard.append(f"as-of now expected QBO, got {now_hits}")
        hyp = g.upsert({"src": "Acme", "relation": "prefers", "dst": "Net30", "confidence": 0.3})
        if hyp.get("action") not in {"added", "hypothesis"} and g.edges[-1].get("status") != "hypothesis":
            hard.append("low-confidence edge should be hypothesis")
        g.persist()
        g2 = TemporalGraph(path=Path(tmp) / "g.jsonl")
        g2.load()
        if len(g2.edges) != len(g.edges):
            hard.append("graph persist/load lost edges")
        # 200 sequential upserts
        for i in range(200):
            g.upsert({"src": f"N{i}", "relation": "status_is", "dst": "open", "confidence": 0.9})
        if len(g.query("N199", "status_is")) != 1:
            hard.append("bulk upsert query failed")
        ep = EpisodicStore()
        ep.store({"agent": "a", "embedding_text": "shopify abandoned cart shipping sla", "reflection": {"lesson": "ship window"}})
        ep.store({"agent": "b", "embedding_text": "invoice wave due date", "reflection": {"lesson": "iso dates"}})
        hits = ep.retrieve("abandoned cart shipping", agent="a")
        if not hits:
            hard.append("episodic retrieve missed in-agent hit")
        if any(h.get("agent") == "b" for h in hits):
            hard.append("episodic retrieve leaked other agent")
        if ep.retrieve("zzzz-no-overlap"):
            hard.append("episodic retrieve should be empty for unrelated query")
    return hard


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--strict", action="store_true", help="fail on warnings too")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()

    hard: list[str] = []
    warn: list[str] = []

    paths = agent_paths()
    if len(paths) < 350:
        hard.append(f"only {len(paths)} agent files")

    for p in paths:
        hard.extend(errors_for(p))

    cat_hard, cat_warn, specs = test_catalogs()
    hard.extend(cat_hard)
    warn.extend(cat_warn)
    if len(specs) != len(paths):
        hard.append(f"catalog {len(specs)} != files {len(paths)}")

    files_by_stem = {p.stem: p for p in paths}
    for spec in specs:
        if spec["slug"] not in files_by_stem:
            hard.append(f"catalog slug not on disk: {spec['slug']}")

    hard.extend(test_index(paths))

    q_hard = 0
    thin: list[str] = []
    for p in paths:
        meta, body = parse_agent(p)
        h, w = quality_issues(p, meta, body)
        hard.extend(h)
        warn.extend(w)
        q_hard += len(h)
        if any("thin" in x for x in w):
            thin.append(p.stem)

    mem_hard = test_memory()
    hard.extend(mem_hard)
    rt_hard, rt_stats = test_runtime(paths)
    hard.extend(rt_hard)

    report = {
        "agents": len(paths),
        "catalogs": len(specs),
        "hard": len(hard),
        "warnings": len(warn),
        "runtime": rt_stats,
        "thin_example_agents": len(thin),
        "hard_sample": hard[:40],
        "warn_sample": warn[:40],
    }
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print(f"Agents: {len(paths)}  Catalogs: {len(specs)}")
        print(f"Runtime: loaded {rt_stats['loaded']}  loops {rt_stats['loops']}  "
              f"retry={rt_stats['retries_ok']}  {rt_stats['seconds']}s  max_body={rt_stats['max_prompt']}")
        print(f"Hard failures: {len(hard)}")
        for e in hard[:50]:
            print(f"  HARD {e}")
        if len(hard) > 50:
            print(f"  ... {len(hard)-50} more")
        print(f"Warnings: {len(warn)}")
        counts = Counter(w.split(":")[1].strip()[:40] if ":" in w else w for w in warn)
        for k, n in counts.most_common(12):
            print(f"  WARN x{n} … {k}")
        for e in warn[:15]:
            print(f"  {e}")

    failed = bool(hard) or (args.strict and warn)
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
