from app.schemas.chat import ChatReply, RetrievedSource
from app.schemas.retrieval import DocumentChunk
from app.services.chat_service import ChatService
from app.services.retrieval_service import RetrievalService


class RecordingProvider:
    def __init__(self) -> None:
        self.received_message: str | None = None
        self.received_context: str | None = None

    def generate_reply(self, message: str, context: str | None = None) -> ChatReply:
        self.received_message = message
        self.received_context = context
        return ChatReply(
            answer="Programs are deployed code on Solana.",
            model="gemma3:4b",
            sources=[],
            route="retrieve_answer",
        )


class FakeRetrievalService(RetrievalService):
    def __init__(self, chunks: list[DocumentChunk]) -> None:
        self._chunks = chunks

    def retrieve(self, query: str, limit: int = 5) -> list[DocumentChunk]:
        return self._chunks[:limit]


def test_chat_service_delegates_to_provider() -> None:
    provider = RecordingProvider()
    retrieval_service = FakeRetrievalService(
        chunks=[
            DocumentChunk(
                chunk_id="accounts-0",
                doc_id="accounts",
                title="Accounts",
                section="Core Concepts > Accounts",
                url="https://solana.com/docs/core/accounts",
                content="Accounts store data and lamports on chain.",
            )
        ]
    )
    service = ChatService(provider=provider, retrieval_service=retrieval_service)

    reply = service.reply("What is a Solana program?")

    assert provider.received_message == "What is a Solana program?"
    assert provider.received_context is not None
    assert "Title: Accounts" in provider.received_context
    assert reply == ChatReply(
        answer="Programs are deployed code on Solana.",
        model="gemma3:4b",
        sources=[
            RetrievedSource(
                title="Accounts",
                section="Core Concepts > Accounts",
                url="https://solana.com/docs/core/accounts",
            )
        ],
        route="retrieve_answer",
    )


def test_chat_service_supplies_guardrail_when_retrieval_is_empty() -> None:
    provider = RecordingProvider()
    retrieval_service = FakeRetrievalService(chunks=[])
    service = ChatService(provider=provider, retrieval_service=retrieval_service)

    reply = service.reply("How should I close a token account?")

    assert provider.received_message == "How should I close a token account?"
    assert provider.received_context is not None
    assert "No official Solana documentation context was retrieved." in (
        provider.received_context
    )
    assert reply.sources == []
    assert reply.route == "retrieve_answer"
