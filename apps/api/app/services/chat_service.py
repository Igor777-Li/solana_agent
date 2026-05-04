from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Protocol

from langchain_core.messages import AIMessage, HumanMessage

from app.retrieval.prompt_context import build_prompt_context, extract_sources
from app.schemas.chat import ChatReply, RetrievedSource
from app.services.retrieval_service import RetrievalService


class HistoryChatProvider(Protocol):
    def generate_reply_from_history(
        self,
        messages: list[tuple[str, str]],
        context: str | None = None,
    ) -> ChatReply: ...


class GraphProtocol(Protocol):
    def invoke(
        self,
        input: dict[str, Any],
        config: dict[str, Any],
    ) -> dict[str, Any]: ...


def _as_text_content(content: Any) -> str:
    if isinstance(content, str):
        return content
    return str(content)


def _extract_reply_from_state(state: dict[str, Any]) -> ChatReply:
    messages = state.get("messages", [])
    assistant_messages = [
        message for message in messages if isinstance(message, AIMessage)
    ]
    if not assistant_messages:
        raise ValueError("graph state did not contain an assistant reply")

    last_assistant = assistant_messages[-1]
    return ChatReply(
        answer=_as_text_content(last_assistant.content).strip(),
        model=str(state.get("model", "")),
        sources=[
            (
                source
                if isinstance(source, RetrievedSource)
                else RetrievedSource.model_validate(source)
            )
            for source in state.get("sources", [])
        ],
        route=str(state.get("route", "retrieve_answer")),
    )


class ChatProvider(Protocol):
    def generate_reply(self, message: str, context: str | None = None) -> ChatReply: ...


@dataclass(slots=True)
class ChatService:
    provider: ChatProvider | None = None
    retrieval_service: RetrievalService | None = None
    graph: GraphProtocol | None = None

    def reply(self, message: str, thread_id: str | None = None) -> ChatReply:
        if self.graph is not None:
            if not thread_id:
                raise ValueError("thread_id is required for graph-backed chat")
            result = self.graph.invoke(
                {"messages": [HumanMessage(content=message)]},
                {"configurable": {"thread_id": thread_id}},
            )
            return _extract_reply_from_state(result)

        if self.provider is None or self.retrieval_service is None:
            raise ValueError("provider and retrieval_service are required")

        chunks = self.retrieval_service.retrieve(message)
        context = build_prompt_context(chunks)
        reply = self.provider.generate_reply(message, context=context or None)
        return reply.model_copy(
            update={
                "sources": extract_sources(chunks),
                "route": "retrieve_answer",
            }
        )
