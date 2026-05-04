from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage

router = APIRouter(prefix="/debug", tags=["debug"])


def _message_role(message: BaseMessage) -> str:
    if isinstance(message, HumanMessage):
        return "user"
    if isinstance(message, AIMessage):
        return "assistant"
    return message.type


def _serialize_message(message: BaseMessage) -> dict[str, str]:
    return {
        "role": _message_role(message),
        "content": str(message.content),
    }


def _extract_summary(values: dict[str, Any]) -> str | None:
    context = values.get("context", {})
    running_summary = context.get("running_summary")
    if running_summary is None:
        return None
    summary_text = getattr(running_summary, "summary", "")
    summary = str(summary_text).strip()
    return summary or None


@router.get("/threads/{thread_id}")
def get_thread_debug(thread_id: str) -> dict[str, Any]:
    from app.main import chat_service

    graph = chat_service.graph
    if graph is None:
        raise HTTPException(status_code=503, detail="Graph runtime unavailable.")

    snapshot = graph.get_state({"configurable": {"thread_id": thread_id}})
    values = snapshot.values or {}
    messages = values.get("messages", [])
    if not messages:
        raise HTTPException(status_code=404, detail="Thread not found.")

    summary = _extract_summary(values)

    return {
        "thread_id": thread_id,
        "message_count": len(messages),
        "messages": [_serialize_message(message) for message in messages],
        "model": values.get("model"),
        "sources": values.get("sources", []),
        "summary": summary,
        "has_summary": summary is not None,
    }
