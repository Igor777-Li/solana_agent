from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Protocol

from langchain_core.messages import AIMessage, BaseMessage, HumanMessage

from app.graph.state import ChatGraphState
from app.retrieval.prompt_context import build_prompt_context, extract_sources
from app.schemas.chat import ChatReply
from app.services.retrieval_service import RetrievalService
from app.services.router_service import RouteDecision


class HistoryChatProvider(Protocol):
    def generate_reply_from_history(
        self,
        messages: list[tuple[str, str]],
        context: str | None = None,
    ) -> ChatReply: ...


class QuestionRouter(Protocol):
    def decide_route(
        self,
        *,
        message: str,
        history: list[tuple[str, str]],
    ) -> RouteDecision: ...


MAX_HISTORY_MESSAGES = 8
MAX_HISTORY_CHARS = 8000


def _message_role(message: BaseMessage) -> str:
    if isinstance(message, HumanMessage):
        return "user"
    if isinstance(message, AIMessage):
        return "assistant"
    return "system"


def trim_message_history(messages: Sequence[BaseMessage]) -> list[BaseMessage]:
    trimmed = list(messages[-MAX_HISTORY_MESSAGES:])
    trimmed = _trim_history_by_chars(trimmed, max_chars=MAX_HISTORY_CHARS)
    return _drop_orphaned_leading_assistant(trimmed)


def _trim_history_by_chars(
    messages: Sequence[BaseMessage],
    *,
    max_chars: int,
) -> list[BaseMessage]:
    kept: list[BaseMessage] = []
    total_chars = 0

    for message in reversed(messages):
        content_length = len(str(message.content))
        if kept and total_chars + content_length > max_chars:
            continue
        if not kept and content_length > max_chars:
            kept.append(message)
            break
        kept.append(message)
        total_chars += content_length

    kept.reverse()
    return kept


def _drop_orphaned_leading_assistant(
    messages: Sequence[BaseMessage],
) -> list[BaseMessage]:
    normalized = list(messages)
    while normalized and isinstance(normalized[0], AIMessage):
        normalized.pop(0)
    return normalized


def _latest_user_prompt(messages: Sequence[BaseMessage]) -> str:
    for message in reversed(messages):
        if isinstance(message, HumanMessage):
            return str(message.content).strip()
    return ""


def _history_pairs(messages: Sequence[BaseMessage]) -> list[tuple[str, str]]:
    return [
        (_message_role(message), str(message.content).strip())
        for message in trim_message_history(messages)
        if str(message.content).strip()
    ]


def _routing_history(messages: Sequence[BaseMessage]) -> list[tuple[str, str]]:
    prompt = _latest_user_prompt(messages)
    history = _history_pairs(messages)
    if history and history[-1] == ("user", prompt):
        return history[:-1]
    return history


@dataclass(slots=True)
class RouteQuestionNode:
    router_service: QuestionRouter

    def __call__(self, state: ChatGraphState) -> dict[str, object]:
        prompt = _latest_user_prompt(state["messages"])
        decision = self.router_service.decide_route(
            message=prompt,
            history=_routing_history(state["messages"]),
        )
        return {
            "route": decision.route,
            "route_reason": decision.reason,
            "route_confidence": decision.confidence,
            "needs_retrieval": decision.needs_retrieval,
            "needs_clarification": decision.needs_clarification,
            "clarifying_question": decision.clarifying_question,
            "retrieved_context": None,
            "sources": [],
        }


@dataclass(slots=True)
class ClarifyQuestionNode:
    fallback_question: str = "Can you clarify what you want me to help with?"
    clarify_model: str = "router:clarify"

    def __call__(self, state: ChatGraphState) -> dict[str, object]:
        question = state.get("clarifying_question") or self.fallback_question
        return {
            "messages": [AIMessage(content=question)],
            "model": self.clarify_model,
            "sources": [],
        }


@dataclass(slots=True)
class RetrieveContextNode:
    retrieval_service: RetrievalService

    def __call__(self, state: ChatGraphState) -> dict[str, object]:
        prompt = _latest_user_prompt(state["messages"])
        chunks = self.retrieval_service.retrieve(prompt)
        return {
            "retrieved_context": build_prompt_context(chunks),
            "sources": [source.model_dump() for source in extract_sources(chunks)],
        }


@dataclass(slots=True)
class GenerateAnswerNode:
    provider: HistoryChatProvider

    def __call__(self, state: ChatGraphState) -> dict[str, object]:
        reply = self.provider.generate_reply_from_history(
            messages=_history_pairs(state["messages"]),
            context=state.get("retrieved_context") or None,
        )
        sources = reply.sources or state.get("sources", [])
        return {
            "messages": [AIMessage(content=reply.answer)],
            "model": reply.model,
            "sources": sources,
        }
