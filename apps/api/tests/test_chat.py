from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.routes.chat import get_chat_service
from app.schemas.chat import ChatReply, RetrievedSource
from app.services.chat_service import ChatService
from app.services.errors import ModelProviderError


class FakeChatService(ChatService):
    def __init__(
        self,
        *,
        reply: ChatReply | None = None,
        error: Exception | None = None,
    ) -> None:
        self._reply = reply
        self._error = error

    def reply(self, message: str, thread_id: str | None = None) -> ChatReply:
        if self._error is not None:
            raise self._error
        assert self._reply is not None
        return self._reply


@pytest.fixture
def client() -> Iterator[TestClient]:
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


def test_chat_returns_model_answer(client: TestClient) -> None:
    app.dependency_overrides[get_chat_service] = lambda: FakeChatService(
        reply=ChatReply(
            answer="A Solana account stores chain state.",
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
    )

    response = client.post(
        "/chat",
        json={
            "thread_id": "thread-1",
            "message": "What is a Solana account?",
        },
    )

    assert response.status_code == 200
    assert response.json() == {
        "answer": "A Solana account stores chain state.",
        "model": "gemma3:4b",
        "sources": [
            {
                "title": "Accounts",
                "section": "Core Concepts > Accounts",
                "url": "https://solana.com/docs/core/accounts",
            }
        ],
        "route": "retrieve_answer",
    }


def test_chat_rejects_blank_messages(client: TestClient) -> None:
    response = client.post("/chat", json={"thread_id": "thread-1", "message": "   "})

    assert response.status_code == 422


def test_chat_rejects_missing_thread_id(client: TestClient) -> None:
    response = client.post("/chat", json={"message": "Explain PDAs."})

    assert response.status_code == 422


def test_chat_returns_bad_gateway_when_provider_fails(client: TestClient) -> None:
    app.dependency_overrides[get_chat_service] = lambda: FakeChatService(
        error=ModelProviderError("ollama is unavailable")
    )

    response = client.post(
        "/chat",
        json={"thread_id": "thread-1", "message": "Explain PDAs."},
    )

    assert response.status_code == 502
    assert response.json() == {"detail": "Model provider unavailable."}
