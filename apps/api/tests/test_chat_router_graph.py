from langchain_core.language_models.fake_chat_models import FakeMessagesListChatModel
from langchain_core.messages import AIMessage

from app.graph.chat_graph import build_chat_graph
from app.schemas.chat import ChatReply
from app.schemas.retrieval import DocumentChunk
from app.services.chat_service import ChatService
from app.services.retrieval_service import RetrievalService
from app.services.router_service import RouteDecision


class StubRouterService:
    def __init__(self, decision: RouteDecision) -> None:
        self._decision = decision

    def decide_route(
        self,
        *,
        message: str,
        history: list[tuple[str, str]],
    ) -> RouteDecision:
        return self._decision


class RecordingProvider:
    def __init__(self) -> None:
        self.contexts: list[str | None] = []

    def generate_reply_from_history(
        self,
        messages: list[tuple[str, str]],
        context: str | None = None,
    ) -> ChatReply:
        self.contexts.append(context)
        return ChatReply(
            answer="stubbed assistant reply",
            model="gemma3:4b",
            sources=[],
        )


class FakeRetrievalService(RetrievalService):
    def __init__(self, chunks: list[DocumentChunk]) -> None:
        self._chunks = chunks

    def retrieve(self, query: str, limit: int = 5) -> list[DocumentChunk]:
        return self._chunks[:limit]


def _build_service(
    *,
    route_decision: RouteDecision,
    retrieval_chunks: list[DocumentChunk],
    provider: RecordingProvider | None = None,
) -> tuple[ChatService, RecordingProvider]:
    chat_provider = provider or RecordingProvider()
    graph = build_chat_graph(
        provider=chat_provider,
        retrieval_service=FakeRetrievalService(retrieval_chunks),
        router_service=StubRouterService(route_decision),
        checkpointer=None,
        summarization_model=FakeMessagesListChatModel(
            responses=[AIMessage(content="summary")]
        ),
    )
    return ChatService(graph=graph), chat_provider


def test_direct_route_skips_retrieval_and_passes_no_context() -> None:
    service, provider = _build_service(
        route_decision=RouteDecision(
            route="direct_answer",
            reason="thread-local follow-up",
            confidence=0.9,
        ),
        retrieval_chunks=[
            DocumentChunk(
                chunk_id="programs-0",
                doc_id="programs",
                title="Programs",
                section="Core Concepts > Programs",
                url="https://solana.com/docs/core/programs",
                content="Programs are executable accounts on Solana.",
            )
        ],
    )

    reply = service.reply("Rewrite that example for PDAs.", thread_id="direct-thread")

    assert reply.answer == "stubbed assistant reply"
    assert provider.contexts == [None]


def test_retrieve_route_supplies_prompt_context_to_provider() -> None:
    service, provider = _build_service(
        route_decision=RouteDecision(
            route="retrieve_answer",
            reason="needs docs grounding",
            confidence=0.95,
            needs_retrieval=True,
        ),
        retrieval_chunks=[
            DocumentChunk(
                chunk_id="accounts-0",
                doc_id="accounts",
                title="Accounts",
                section="Core Concepts > Accounts",
                url="https://solana.com/docs/core/accounts",
                content="Accounts store data and lamports on chain.",
            )
        ],
    )

    reply = service.reply("What is a Solana account?", thread_id="retrieve-thread")

    assert reply.answer == "stubbed assistant reply"
    assert provider.contexts
    assert provider.contexts[-1] is not None
    assert "Title: Accounts" in provider.contexts[-1]


def test_clarify_route_returns_clarifying_question() -> None:
    service, provider = _build_service(
        route_decision=RouteDecision(
            route="clarify_user",
            reason="under-specified",
            confidence=1.0,
            needs_clarification=True,
            clarifying_question="Can you clarify which PDA behavior you mean?",
        ),
        retrieval_chunks=[],
    )

    reply = service.reply("How does that work?", thread_id="clarify-thread")

    assert reply.answer == "Can you clarify which PDA behavior you mean?"
    assert provider.contexts == []
