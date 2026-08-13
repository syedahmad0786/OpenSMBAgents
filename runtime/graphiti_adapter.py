"""Graphiti / Zep-shaped adapter over the same temporal edge contract.

This is an interface + offline fallback, not a hosted client. When GRAPHITI_URI
or ZEP_API_KEY is set, `RemoteGraph` documents the payload you would POST.
Otherwise `LocalGraph` wraps TemporalGraph so agents keep one schema.
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from urllib.request import Request, urlopen

from memory_client_example import TemporalGraph


@dataclass
class Triple:
    src: str
    relation: str
    dst: str
    valid_from: str | None = None
    valid_to: str | None = None
    confidence: float = 0.8
    source: str = "opensmbagents"
    workspace_id: str = "ws_local"

    def as_edge(self) -> dict[str, Any]:
        return {
            "src": self.src,
            "relation": self.relation,
            "dst": self.dst,
            "valid_from": self.valid_from,
            "valid_to": self.valid_to,
            "confidence": self.confidence,
            "source": self.source,
            "workspace_id": self.workspace_id,
        }


class LocalGraph:
    """Offline Graphiti-compatible surface."""

    def __init__(self, path: Path) -> None:
        self.inner = TemporalGraph(path=path)
        self.inner.load()

    def add_episode(self, triple: Triple) -> dict[str, Any]:
        result = self.inner.upsert(triple.as_edge())
        self.inner.persist()
        return result

    def search(self, query: str, as_of: str | None = None) -> list[dict[str, Any]]:
        return self.inner.query(entity=query, as_of=as_of)


class RemoteGraph:
    """Documented remote calls. Requires GRAPHITI_URI; never sends secrets in the body."""

    def __init__(self, uri: str, api_key: str | None = None) -> None:
        self.uri = uri.rstrip("/")
        self.api_key = api_key

    def add_episode(self, triple: Triple) -> dict[str, Any]:
        payload = {"type": "triple", "edge": triple.as_edge()}
        req = Request(
            f"{self.uri}/episodes",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json", **self._headers()},
            method="POST",
        )
        with urlopen(req, timeout=15) as resp:  # noqa: S310 — URI from env, operator-controlled
            return json.loads(resp.read().decode("utf-8"))

    def search(self, query: str, as_of: str | None = None) -> list[dict[str, Any]]:
        q = json.dumps({"q": query, "as_of": as_of})
        req = Request(
            f"{self.uri}/search",
            data=q.encode("utf-8"),
            headers={"Content-Type": "application/json", **self._headers()},
            method="POST",
        )
        with urlopen(req, timeout=15) as resp:  # noqa: S310
            data = json.loads(resp.read().decode("utf-8"))
        return list(data.get("edges") or data.get("results") or [])

    def _headers(self) -> dict[str, str]:
        if not self.api_key:
            return {}
        return {"Authorization": f"Bearer {self.api_key}"}


def connect(path: Path | None = None) -> LocalGraph | RemoteGraph:
    uri = os.environ.get("GRAPHITI_URI") or os.environ.get("ZEP_API_URL")
    if uri:
        return RemoteGraph(uri, api_key=os.environ.get("ZEP_API_KEY") or os.environ.get("GRAPHITI_API_KEY"))
    return LocalGraph(path or Path(__file__).with_name("chroma") / "graphiti-local.jsonl")
