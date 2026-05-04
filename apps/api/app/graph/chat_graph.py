from __future__ import annotations

from typing import Any

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langmem.short_term import SummarizationNode

from app.graph.nodes import (
    ClarifyQuestionNode,
    GenerateAnswerNode,
    HistoryChatProvider,
    RetrieveContextNode,
    RouteQuestionNode,
)
from app.graph.state import ChatGraphState
from app.services.retrieval_service import RetrievalService
from app.services.router_service import RouterService


def _route_after_summary(state: ChatGraphState) -> str:
    route = state.get("route")
    if route == "direct_answer":
        return "generate_answer"
    if route == "clarify_user":
        return "clarify_question"
    return "retrieve_context"


def build_chat_graph(
    *,
    provider: HistoryChatProvider,
    retrieval_service: RetrievalService,
    router_service: RouterService,
    checkpointer: Any | None,
    summarization_model: Any,
    summary_max_tokens: int = 1024,
    summary_max_tokens_before_summary: int = 768,
    summary_max_summary_tokens: int = 192,
):
    builder = StateGraph(ChatGraphState)
    builder.add_node(
        "summarize",
        SummarizationNode(
            model=summarization_model,
            max_tokens=summary_max_tokens,
            max_tokens_before_summary=summary_max_tokens_before_summary,
            max_summary_tokens=summary_max_summary_tokens,
            input_messages_key="messages",
            output_messages_key="messages",
        ),
    )
    builder.add_node("route_question", RouteQuestionNode(router_service))
    builder.add_node("retrieve_context", RetrieveContextNode(retrieval_service))
    builder.add_node("generate_answer", GenerateAnswerNode(provider))
    builder.add_node("clarify_question", ClarifyQuestionNode())
    builder.add_edge(START, "summarize")
    builder.add_edge("summarize", "route_question")
    builder.add_conditional_edges(
        "route_question",
        _route_after_summary,
        {
            "generate_answer": "generate_answer",
            "retrieve_context": "retrieve_context",
            "clarify_question": "clarify_question",
        },
    )
    builder.add_edge("retrieve_context", "generate_answer")
    builder.add_edge("generate_answer", END)
    builder.add_edge("clarify_question", END)
    return builder.compile(checkpointer=checkpointer or InMemorySaver())
