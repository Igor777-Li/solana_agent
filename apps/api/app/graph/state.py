from __future__ import annotations

from typing import Any

from langgraph.graph import MessagesState


class ChatGraphState(MessagesState):
    route: str | None
    route_reason: str | None
    route_confidence: float | None
    needs_retrieval: bool
    needs_clarification: bool
    clarifying_question: str | None
    retrieved_context: str | None
    sources: list[dict[str, str]]
    model: str
    context: dict[str, Any]
