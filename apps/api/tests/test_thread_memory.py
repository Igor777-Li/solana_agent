from langchain_core.language_models.fake_chat_models import FakeMessagesListChatModel
from langchain_core.messages import AIMessage, HumanMessage

from app.graph.chat_graph import build_chat_graph
from app.graph.nodes import trim_message_history
from app.schemas.chat import ChatReply
from app.services.chat_service import ChatService
from app.services.retrieval_service import RetrievalService
from app.services.router_service import RouteDecision


class RecordingProvider:
    def __init__(self) -> None:
        self.invocations: list[list[tuple[str, str]]] = []

    def generate_reply_from_history(
        self,
        messages: list[tuple[str, str]],
        context: str | None = None,
    ) -> ChatReply:
        self.invocations.append(messages)
        return ChatReply(
            answer="stubbed assistant reply",
            model="gemma3:4b",
            sources=[],
            route="direct_answer",
        )


class EmptyRetrievalService(RetrievalService):
    def __init__(self) -> None:
        pass

    def retrieve(self, query: str, limit: int = 5):  # type: ignore[override]
        return []


class StubRouterService:
    def decide_route(
        self,
        *,
        message: str,
        history: list[tuple[str, str]],
    ) -> RouteDecision:
        return RouteDecision(
            route="direct_answer",
            reason="test stub keeps memory flow focused",
            confidence=1.0,
        )


def test_same_thread_reuses_prior_messages() -> None:
    provider = RecordingProvider()
    graph = build_chat_graph(
        provider=provider,
        retrieval_service=EmptyRetrievalService(),
        router_service=StubRouterService(),
        checkpointer=None,
        summarization_model=FakeMessagesListChatModel(
            responses=[AIMessage(content="summary")]
        ),
    )
    service = ChatService(graph=graph)

    service.reply("My name is Bob.", thread_id="thread-a")
    service.reply("What's my name?", thread_id="thread-a")

    assert provider.invocations[-1] == [
        ("user", "My name is Bob."),
        ("assistant", "stubbed assistant reply"),
        ("user", "What's my name?"),
    ]


def test_different_threads_do_not_share_history() -> None:
    provider = RecordingProvider()
    graph = build_chat_graph(
        provider=provider,
        retrieval_service=EmptyRetrievalService(),
        router_service=StubRouterService(),
        checkpointer=None,
        summarization_model=FakeMessagesListChatModel(
            responses=[AIMessage(content="summary")]
        ),
    )
    service = ChatService(graph=graph)

    service.reply("My name is Bob.", thread_id="thread-a")
    service.reply("What's my name?", thread_id="thread-b")

    assert provider.invocations[-1] == [("user", "What's my name?")]


def test_trim_message_history_limits_total_character_budget() -> None:
    messages = [
        HumanMessage(content="a" * 2000),
        AIMessage(content="b" * 2000),
        HumanMessage(content="c" * 2000),
        AIMessage(content="d" * 2000),
        HumanMessage(content="e" * 2000),
    ]

    trimmed = trim_message_history(messages)

    assert sum(len(str(message.content)) for message in trimmed) <= 8000
    assert [str(message.content)[:1] for message in trimmed] == ["c", "d", "e"]
    assert isinstance(trimmed[0], HumanMessage)


def test_trim_message_history_drops_orphaned_leading_assistant_message() -> None:
    messages = [
        HumanMessage(content="u1"),
        AIMessage(content="a1"),
        HumanMessage(content="u2"),
        AIMessage(content="a2"),
        HumanMessage(content="u3"),
        AIMessage(content="a3"),
        HumanMessage(content="u4"),
        AIMessage(content="a4"),
        HumanMessage(content="u5"),
    ]

    trimmed = trim_message_history(messages)

    assert trimmed
    assert isinstance(trimmed[0], HumanMessage)


def test_summary_node_adds_running_summary_for_long_threads() -> None:
    provider = RecordingProvider()
    graph = build_chat_graph(
        provider=provider,
        retrieval_service=EmptyRetrievalService(),
        router_service=StubRouterService(),
        checkpointer=None,
        summarization_model=FakeMessagesListChatModel(
            responses=[AIMessage(content="User likes PDA examples.")]
        ),
        summary_max_tokens=80,
        summary_max_tokens_before_summary=40,
        summary_max_summary_tokens=64,
    )
    service = ChatService(graph=graph)
    thread_id = "summary-thread"

    service.reply(
        "Please remember that I like Program Derived Address examples a lot.",
        thread_id=thread_id,
    )
    service.reply(
        "Also remember I want practical Solana code walk-throughs, not theory.",
        thread_id=thread_id,
    )

    snapshot = graph.get_state({"configurable": {"thread_id": thread_id}})
    context = snapshot.values.get("context", {})
    running_summary = context.get("running_summary")

    assert running_summary is not None
    assert "PDA" in running_summary.summary or "Program Derived Address" in (
        running_summary.summary
    )
    assert provider.invocations[-1][0][0] == "system"
