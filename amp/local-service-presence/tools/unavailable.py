"""Stub for every listed SMB tool. AMP must not invent API results."""

from crewai.tools import BaseTool


class UnavailableTool(BaseTool):
    name: str = "tool_unavailable"
    description: str = (
        "A listed OpenSMBAgents tool is not wired in this AMP export. "
        "Return TOOL_UNAVAILABLE and do not invent Shopify, CRM, or ledger data."
    )

    def _run(self, tool_name: str = "") -> str:
        return f"TOOL_UNAVAILABLE: {tool_name or 'unspecified'}"
