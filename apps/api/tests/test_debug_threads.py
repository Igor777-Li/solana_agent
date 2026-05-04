from fastapi.testclient import TestClient

from app.main import app, chat_service

client = TestClient(app)


def test_debug_thread_returns_thread_state_messages() -> None:
    thread_id = "debug-route-thread"
    chat_service.reply("Remember that I like PDA examples.", thread_id=thread_id)
    chat_service.reply("What do I like?", thread_id=thread_id)

    response = client.get(f"/debug/threads/{thread_id}")

    assert response.status_code == 200
    payload = response.json()
    assert payload["thread_id"] == thread_id
    assert payload["message_count"] >= 3
    assert payload["messages"][-1]["role"] == "assistant"
    assert (
        any(
            "Remember that I like PDA examples." in message["content"]
            for message in payload["messages"]
        )
        or payload["has_summary"] is True
    )
    if payload["has_summary"]:
        assert payload["summary"]
    else:
        assert payload["summary"] is None


def test_debug_thread_returns_404_for_unknown_thread() -> None:
    response = client.get("/debug/threads/unknown-thread-id")

    assert response.status_code == 404
    assert response.json() == {"detail": "Thread not found."}
