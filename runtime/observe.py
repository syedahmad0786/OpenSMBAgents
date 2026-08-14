"""Env-gated traces for OpenSMBAgents.

LangSmith wins if LANGSMITH_API_KEY is set. Langfuse is the OSS swap
(LANGFUSE_PUBLIC_KEY). No keys and no optional packages → no-op so CI
stays dark and clones stay installable.
"""

from __future__ import annotations

import os
import warnings
from contextlib import contextmanager
from dataclasses import dataclass, field
from typing import Any, Iterator

from memory_client_example import redact


def silence_vendor_telemetry() -> None:
    """Do not phone home unless the user opted into a trace sink."""
    if not os.getenv("LANGSMITH_API_KEY") and not os.getenv("LANGFUSE_PUBLIC_KEY"):
        os.environ.setdefault("CREWAI_DISABLE_TELEMETRY", "true")


silence_vendor_telemetry()


def _truthy(value: str | None) -> bool:
    return (value or "").strip().lower() in {"1", "true", "yes", "on"}


def langsmith_requested() -> bool:
    return bool(os.getenv("LANGSMITH_API_KEY")) or _truthy(os.getenv("LANGSMITH_TRACING"))


def langfuse_requested() -> bool:
    return bool(os.getenv("LANGFUSE_PUBLIC_KEY"))


@dataclass
class ObserveStatus:
    enabled: bool
    backend: str | None = None
    error: str | None = None
    details: dict[str, Any] = field(default_factory=dict)


_STATUS: ObserveStatus | None = None


def redact_for_export(text: str) -> str:
    return redact(text)


def setup_observability(*, force: bool = False) -> ObserveStatus:
    """Attach one exporter. Safe to call more than once."""
    global _STATUS
    if _STATUS is not None and not force:
        return _STATUS

    if os.getenv("LANGSMITH_API_KEY"):
        _STATUS = _setup_langsmith()
        return _STATUS
    if langfuse_requested():
        _STATUS = _setup_langfuse()
        return _STATUS
    _STATUS = ObserveStatus(enabled=False, backend=None)
    return _STATUS


def _setup_langsmith() -> ObserveStatus:
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", UserWarning)
            from langsmith.integrations.otel import OtelSpanProcessor
            from opentelemetry import trace
            from opentelemetry.sdk.trace import TracerProvider
    except ImportError as exc:
        return ObserveStatus(
            enabled=False,
            backend="langsmith",
            error=f"langsmith/otel extras missing: {exc}",
        )

    try:
        current = trace.get_tracer_provider()
        if isinstance(current, TracerProvider):
            provider = current
        else:
            provider = TracerProvider()
            trace.set_tracer_provider(provider)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", UserWarning)
            provider.add_span_processor(OtelSpanProcessor())
    except Exception as exc:
        return ObserveStatus(
            enabled=False,
            backend="langsmith",
            error=f"langsmith/otel extras missing: {exc}",
        )

    crewai_ok = False
    openai_ok = False
    try:
        from opentelemetry.instrumentation.crewai import CrewAIInstrumentor

        CrewAIInstrumentor().instrument(tracer_provider=provider)
        crewai_ok = True
    except Exception:
        pass
    try:
        from opentelemetry.instrumentation.openai import OpenAIInstrumentor

        OpenAIInstrumentor().instrument(tracer_provider=provider)
        openai_ok = True
    except Exception:
        pass

    return ObserveStatus(
        enabled=True,
        backend="langsmith",
        details={"crewai_instrumented": crewai_ok, "openai_instrumented": openai_ok},
    )


def _setup_langfuse() -> ObserveStatus:
    try:
        from openinference.instrumentation.crewai import CrewAIInstrumentor
    except ImportError as exc:
        return ObserveStatus(
            enabled=False,
            backend="langfuse",
            error=f"openinference-instrumentation-crewai missing: {exc}",
        )
    try:
        CrewAIInstrumentor().instrument(skip_dep_check=True)
    except Exception as exc:
        return ObserveStatus(enabled=False, backend="langfuse", error=str(exc))
    return ObserveStatus(enabled=True, backend="langfuse")


@contextmanager
def span(name: str, **attrs: Any) -> Iterator[None]:
    """OTel span when a provider is configured; otherwise a no-op."""
    try:
        from opentelemetry import trace

        tracer = trace.get_tracer("opensmbagents")
        with tracer.start_as_current_span(name) as current:
            for key, value in attrs.items():
                if value is None:
                    continue
                current.set_attribute(key, redact_for_export(str(value))[:512])
            yield
        return
    except Exception:
        yield


def reset_observability() -> None:
    """Test helper."""
    global _STATUS
    _STATUS = None
