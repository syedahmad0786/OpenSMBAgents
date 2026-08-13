"""Offline hybrid memory: JSONL temporal graph + in-memory episodic vectors.

This is a contract demo, not a production store. Swap the backends for
Chroma/FAISS + Graphiti/Zep without changing agent Markdown.
"""

from __future__ import annotations

import json
import math
import re
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


SECRET_RE = re.compile(
    r"(?i)(\bsk-[A-Za-z0-9]{16,}\b|\bsk_live_[A-Za-z0-9]{8,}\b|AKIA[0-9A-Z]{16}"
    r"|-----BEGIN (?:RSA |OPENSSH )?PRIVATE KEY-----)"
)


def _now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def redact(text: str) -> str:
    return SECRET_RE.sub("[REDACTED]", text)


def _tokenize(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", text.lower())


def _bow(text: str) -> dict[str, float]:
    counts: dict[str, float] = {}
    for tok in _tokenize(text):
        counts[tok] = counts.get(tok, 0.0) + 1.0
    return counts


def _cosine(a: dict[str, float], b: dict[str, float]) -> float:
    if not a or not b:
        return 0.0
    dot = sum(a[k] * b.get(k, 0.0) for k in a)
    na = math.sqrt(sum(v * v for v in a.values()))
    nb = math.sqrt(sum(v * v for v in b.values()))
    if na == 0 or nb == 0:
        return 0.0
    return dot / (na * nb)


@dataclass
class EpisodicStore:
    records: list[dict[str, Any]] = field(default_factory=list)

    def store(self, record: dict[str, Any]) -> str:
        record = dict(record)
        record.setdefault("id", f"ep_{len(self.records) + 1:04d}")
        record.setdefault("timestamp", _now())
        record.setdefault("utility", 1.0)
        if "embedding_text" in record and isinstance(record["embedding_text"], str):
            record["embedding_text"] = redact(record["embedding_text"])
        if isinstance(record.get("reflection"), dict):
            record["reflection"] = {
                k: redact(v) if isinstance(v, str) else v for k, v in record["reflection"].items()
            }
        self.records.append(record)
        return record["id"]

    def retrieve(
        self,
        query: str,
        k: int = 5,
        agent: str | None = None,
        workspace_id: str | None = None,
    ) -> list[dict[str, Any]]:
        q = _bow(query)
        scored: list[tuple[float, dict[str, Any]]] = []
        for rec in self.records:
            if agent and rec.get("agent") != agent:
                continue
            if workspace_id and rec.get("workspace_id") not in {None, workspace_id}:
                continue
            text = rec.get("embedding_text") or json.dumps(rec.get("reflection", {}))
            scored.append((_cosine(q, _bow(text)), rec))
        scored.sort(key=lambda x: x[0], reverse=True)
        return [rec for score, rec in scored[:k] if score > 0]

    def prune(self, min_utility: float = 0.15) -> int:
        before = len(self.records)
        self.records = [r for r in self.records if float(r.get("utility", 1.0)) >= min_utility]
        return before - len(self.records)


@dataclass
class TemporalGraph:
    path: Path
    edges: list[dict[str, Any]] = field(default_factory=list)

    def load(self) -> None:
        if not self.path.exists():
            self.edges = []
            return
        self.edges = [json.loads(line) for line in self.path.read_text(encoding="utf-8").splitlines() if line.strip()]

    def persist(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(
            "\n".join(json.dumps(e, ensure_ascii=False) for e in self.edges) + ("\n" if self.edges else ""),
            encoding="utf-8",
        )

    def query(
        self,
        entity: str,
        relation: str | None = None,
        as_of: str | None = None,
        min_confidence: float = 0.5,
    ) -> list[dict[str, Any]]:
        as_of = as_of or _now()
        out = []
        for e in self.edges:
            if e.get("src") != entity and e.get("dst") != entity:
                continue
            if relation and e.get("relation") != relation:
                continue
            if float(e.get("confidence", 0)) < min_confidence:
                continue
            valid_from = e.get("valid_from") or ""
            if valid_from and valid_from > as_of:
                continue
            valid_to = e.get("valid_to")
            if valid_to and valid_to <= as_of:
                continue
            out.append(e)
        return out

    def upsert(self, edge: dict[str, Any]) -> dict[str, Any]:
        edge = dict(edge)
        if not edge.get("src") or not edge.get("relation") or not edge.get("dst"):
            return {"edge_id": None, "action": "rejected"}
        edge.setdefault("id", f"e_{len(self.edges) + 1:04d}")
        if not edge.get("valid_from"):
            edge["valid_from"] = _now()
        edge.setdefault("valid_to", None)
        edge.setdefault("status", "current" if float(edge.get("confidence", 0)) >= 0.5 else "hypothesis")
        as_of = edge["valid_from"]
        open_edges = [
            e
            for e in self.edges
            if e.get("src") == edge["src"]
            and e.get("relation") == edge["relation"]
            and (e.get("valid_to") is None or e.get("valid_to") > as_of)
            and e.get("status") in {"current", "hypothesis"}
        ]
        action = "added"
        for old in open_edges:
            if old.get("dst") == edge.get("dst"):
                old["confidence"] = max(float(old.get("confidence", 0)), float(edge.get("confidence", 0)))
                return {"edge_id": old["id"], "action": "noop"}
            if float(edge.get("confidence", 0)) >= 0.8:
                old["valid_to"] = as_of
                old["status"] = "invalidated"
                old["invalidated_by"] = edge["id"]
                action = "invalidated_and_added"
        self.edges.append(edge)
        return {"edge_id": edge["id"], "action": action}


def demo(graph_path: Path | None = None) -> None:
    episodic = EpisodicStore()
    rid = episodic.store(
        {
            "agent": "invoice-data-extractor-wave-quickbooks",
            "outcome": "success",
            "embedding_text": "wave invoice extract line items due date",
            "reflection": {
                "lesson": "Always map Wave due_date to ISO before graph upsert",
                "confidence": 0.84,
            },
        }
    )
    hits = episodic.retrieve("extract Wave invoice due date")
    graph = TemporalGraph(path=graph_path or Path(__file__).resolve().parent / "chroma" / "graph.jsonl")
    graph.load()
    result = graph.upsert(
        {
            "src": "Demo Freelancer",
            "relation": "uses_tool",
            "dst": "Wave",
            "confidence": 0.9,
            "source": "memory_client_example",
        }
    )
    graph.persist()
    print(json.dumps({"stored": rid, "retrieve_n": len(hits), "graph": result}, indent=2))


if __name__ == "__main__":
    demo()
