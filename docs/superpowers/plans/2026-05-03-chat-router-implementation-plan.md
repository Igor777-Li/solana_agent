# Chat Router Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a hybrid backend chat router that can choose `direct_answer`, `retrieve_answer`, `clarify_user`, or `tool_reserved`, while keeping retrieval conditional and preserving the existing `POST /chat` contract.

**Architecture:** Add a dedicated `RouterService` in the service layer, keep model-backed routing behind a provider boundary, and update the LangGraph workflow to branch after summarization. Clarification and tool routing remain explicit graph branches, while low-confidence decisions degrade conservatively toward retrieval.

**Tech Stack:** Python 3.12, FastAPI, LangGraph, pytest, ruff, black

---

### Task 1: Add Router Result Types And Rule-Based Routing

**Files:**
- Create: `apps/api/app/services/router_service.py`
- Test: `apps/api/tests/test_router_service.py`

- [ ] **Step 1: Write the failing tests for rule-based routing**

```python
from app.services.router_service import RouteDecision, RouterService


def test_router_flags_ambiguous_short_message_for_clarification() -> None:
    service = RouterService()

    decision = service.decide_route(
        message="Why?",
        history=[("user", "Tell me about PDA bump derivation.")],
    )

    assert decision.route == "clarify_user"
    assert decision.needs_clarification is True
    assert decision.clarifying_question is not None


def test_router_flags_doc_question_for_retrieval() -> None:
    service = RouterService()

    decision = service.decide_route(
        message="What account constraints does Anchor support?",
        history=[],
    )

    assert decision.route == "retrieve_answer"
    assert decision.needs_retrieval is True


def test_router_flags_follow_up_for_direct_answer() -> None:
    service = RouterService()

    decision = service.decide_route(
        message="Show the Anchor version.",
        history=[("user", "Write a web3.js PDA example."), ("assistant", "Sure.")],
    )

    assert decision.route == "direct_answer"
    assert decision.needs_retrieval is False


def test_router_flags_live_state_requests_for_tool_reserved() -> None:
    service = RouterService()

    decision = service.decide_route(
        message="Check the latest Solana devnet status.",
        history=[],
    )

    assert decision.route == "tool_reserved"
```

- [ ] **Step 2: Run the router tests to verify they fail**

Run: `cd apps/api && pytest tests/test_router_service.py -v`

Expected: FAIL with `ModuleNotFoundError` or `ImportError` for `app.services.router_service`

- [ ] **Step 3: Write the minimal route decision model and rule service**

```python
from __future__ import annotations

from dataclasses import dataclass
from typing import Literal


RouteName = Literal[
    "direct_answer",
    "retrieve_answer",
    "clarify_user",
    "tool_reserved",
]


@dataclass(slots=True)
class RouteDecision:
    route: RouteName
    reason: str
    confidence: float
    needs_retrieval: bool = False
    needs_clarification: bool = False
    clarifying_question: str | None = None


class RouterService:
    def decide_route(
        self,
        *,
        message: str,
        history: list[tuple[str, str]],
    ) -> RouteDecision:
        normalized = message.strip().lower()

        if normalized in {"why?", "how?", "what?", "this?", "that?"}:
            return RouteDecision(
                route="clarify_user",
                reason="message is too short to resolve safely",
                confidence=1.0,
                needs_clarification=True,
                clarifying_question=(
                    "Are you asking for a concept explanation, a code example, "
                    "or debugging help?"
                ),
            )

        if any(token in normalized for token in ("latest", "live", "status", "current")):
            return RouteDecision(
                route="tool_reserved",
                reason="request points to dynamic external state",
                confidence=0.9,
            )

        if any(
            token in normalized
            for token in ("anchor", "constraint", "docs", "documentation", "account")
        ):
            return RouteDecision(
                route="retrieve_answer",
                reason="question likely needs grounding from docs",
                confidence=0.9,
                needs_retrieval=True,
            )

        if history and any(
            phrase in normalized
            for phrase in ("anchor version", "another example", "rewrite that", "show the")
        ):
            return RouteDecision(
                route="direct_answer",
                reason="message is a thread-local follow-up",
                confidence=0.85,
            )

        return RouteDecision(
            route="retrieve_answer",
            reason="default safe fallback prefers retrieval",
            confidence=0.5,
            needs_retrieval=True,
        )
```

- [ ] **Step 4: Run the router tests to verify the rules pass**

Run: `cd apps/api && pytest tests/test_router_service.py -v`

Expected: PASS for the 4 new tests

- [ ] **Step 5: Commit the rule-based router baseline**

```bash
git add apps/api/app/services/router_service.py apps/api/tests/test_router_service.py
git commit -m "feat: add rule-based chat router service"
```

### Task 2: Add Hybrid Classification Fallback Behind A Provider Boundary

**Files:**
- Create: `apps/api/app/providers/router_model.py`
- Modify: `apps/api/app/services/router_service.py`
- Modify: `apps/api/app/main.py`
- Test: `apps/api/tests/test_router_service.py`

- [ ] **Step 1: Add failing tests for classifier fallback and low-confidence degradation**

```python
from app.services.router_service import RouteDecision, RouterService


class StubRouterModel:
    def __init__(self, decision: RouteDecision) -> None:
        self._decision = decision

    def classify_route(
        self,
        *,
        message: str,
        history: list[tuple[str, str]],
    ) -> RouteDecision:
        return self._decision


def test_router_uses_classifier_for_gray_area_messages() -> None:
    service = RouterService(
        classifier=StubRouterModel(
            RouteDecision(
                route="direct_answer",
                reason="classifier selected direct route",
                confidence=0.82,
            )
        )
    )

    decision = service.decide_route(
        message="Can you make it shorter?",
        history=[("user", "Explain rent exemption on Solana.")],
    )

    assert decision.route == "direct_answer"
    assert decision.reason == "classifier selected direct route"


def test_router_degrades_low_confidence_classifier_results_to_retrieval() -> None:
    service = RouterService(
        classifier=StubRouterModel(
            RouteDecision(
                route="direct_answer",
                reason="classifier is unsure",
                confidence=0.41,
            )
        )
    )

    decision = service.decide_route(
        message="Compare these two approaches.",
        history=[("user", "I asked about PDA seeds."), ("assistant", "Answer.")],
    )

    assert decision.route == "retrieve_answer"
    assert decision.needs_retrieval is True
    assert "low-confidence" in decision.reason
```

- [ ] **Step 2: Run the router tests to verify the hybrid cases fail**

Run: `cd apps/api && pytest tests/test_router_service.py -v`

Expected: FAIL because `RouterService` does not yet accept a classifier dependency

- [ ] **Step 3: Add the classifier protocol, provider shell, and hybrid fallback**

```python
# apps/api/app/providers/router_model.py
from __future__ import annotations

from typing import Protocol

from app.services.router_service import RouteDecision


class RouterClassifier(Protocol):
    def classify_route(
        self,
        *,
        message: str,
        history: list[tuple[str, str]],
    ) -> RouteDecision: ...
```

```python
# apps/api/app/services/router_service.py
from app.providers.router_model import RouterClassifier


class RouterService:
    def __init__(self, classifier: RouterClassifier | None = None) -> None:
        self._classifier = classifier

    def decide_route(
        self,
        *,
        message: str,
        history: list[tuple[str, str]],
    ) -> RouteDecision:
        rule_result = self._decide_by_rule(message=message, history=history)
        if rule_result.confidence >= 0.8:
            return rule_result

        if self._classifier is None:
            return rule_result

        classified = self._classifier.classify_route(
            message=message,
            history=history,
        )
        if classified.confidence < 0.65:
            return RouteDecision(
                route="retrieve_answer",
                reason="low-confidence classifier result degraded to retrieval",
                confidence=classified.confidence,
                needs_retrieval=True,
            )
        return classified
```

```python
# apps/api/app/main.py
from app.services.router_service import RouterService


router_service = RouterService()
```

- [ ] **Step 4: Run the router tests to verify hybrid fallback behavior**

Run: `cd apps/api && pytest tests/test_router_service.py -v`

Expected: PASS for the original rule tests and the 2 new classifier tests

- [ ] **Step 5: Commit the hybrid router service boundary**

```bash
git add \
  apps/api/app/main.py \
  apps/api/app/providers/router_model.py \
  apps/api/app/services/router_service.py \
  apps/api/tests/test_router_service.py
git commit -m "feat: add hybrid router classifier fallback"
```

### Task 3: Route The LangGraph Flow And Make Retrieval Conditional

**Files:**
- Modify: `apps/api/app/graph/state.py`
- Modify: `apps/api/app/graph/nodes.py`
- Modify: `apps/api/app/graph/chat_graph.py`
- Modify: `apps/api/app/main.py`
- Test: `apps/api/tests/test_chat_router_graph.py`

- [ ] **Step 1: Add failing graph tests for direct, retrieval, and clarify branches**

```python
from langchain_core.messages import AIMessage
from langchain_core.language_models.fake_chat_models import FakeMessagesListChatModel

from app.graph.chat_graph import build_chat_graph
from app.schemas.chat import ChatReply
from app.services.chat_service import ChatService
from app.services.router_service import RouteDecision


class StubRouterService:
    def __init__(self, decision: RouteDecision) -> None:
        self._decision = decision

    def decide_route(self, *, message: str, history: list[tuple[str, str]]) -> RouteDecision:
        return self._decision


class RecordingProvider:
    def __init__(self) -> None:
        self.received_contexts: list[str | None] = []

    def generate_reply_from_history(
        self,
        messages: list[tuple[str, str]],
        context: str | None = None,
    ) -> ChatReply:
        self.received_contexts.append(context)
        return ChatReply(answer="assistant reply", model="gemma3:4b", sources=[])


def test_direct_route_skips_retrieval() -> None:
    provider = RecordingProvider()
    graph = build_chat_graph(
        provider=provider,
        retrieval_service=EmptyRetrievalService(),
        router_service=StubRouterService(
            RouteDecision(route="direct_answer", reason="follow-up", confidence=0.9)
        ),
        checkpointer=None,
        summarization_model=FakeMessagesListChatModel(
            responses=[AIMessage(content="summary")]
        ),
    )
    service = ChatService(graph=graph)

    service.reply("Show the Anchor version.", thread_id="direct-thread")

    assert provider.received_contexts == [None]


def test_retrieve_route_supplies_context() -> None:
    provider = RecordingProvider()
    graph = build_chat_graph(
        provider=provider,
        retrieval_service=FakeRetrievalService.with_default_chunk(),
        router_service=StubRouterService(
            RouteDecision(
                route="retrieve_answer",
                reason="doc question",
                confidence=0.9,
                needs_retrieval=True,
            )
        ),
        checkpointer=None,
        summarization_model=FakeMessagesListChatModel(
            responses=[AIMessage(content="summary")]
        ),
    )
    service = ChatService(graph=graph)

    service.reply("What is a PDA bump?", thread_id="retrieve-thread")

    assert provider.received_contexts[0] is not None
    assert "Title:" in provider.received_contexts[0]


def test_clarify_route_returns_clarifying_question() -> None:
    provider = RecordingProvider()
    graph = build_chat_graph(
        provider=provider,
        retrieval_service=EmptyRetrievalService(),
        router_service=StubRouterService(
            RouteDecision(
                route="clarify_user",
                reason="ambiguous pronoun",
                confidence=0.95,
                needs_clarification=True,
                clarifying_question="Are you asking about PDAs or token accounts?",
            )
        ),
        checkpointer=None,
        summarization_model=FakeMessagesListChatModel(
            responses=[AIMessage(content="summary")]
        ),
    )
    service = ChatService(graph=graph)

    reply = service.reply("How does that work?", thread_id="clarify-thread")

    assert reply.answer == "Are you asking about PDAs or token accounts?"
```

- [ ] **Step 2: Run the graph tests to verify routing support is missing**

Run: `cd apps/api && pytest tests/test_chat_router_graph.py -v`

Expected: FAIL because `build_chat_graph` does not yet accept `router_service` and the graph has no conditional routing

- [ ] **Step 3: Extend graph state and nodes with routing behavior**

```python
# apps/api/app/graph/state.py
from typing import Any, Literal

from langgraph.graph import MessagesState


class ChatGraphState(MessagesState):
    route: Literal[
        "direct_answer",
        "retrieve_answer",
        "clarify_user",
        "tool_reserved",
    ]
    route_reason: str
    route_confidence: float
    needs_retrieval: bool
    needs_clarification: bool
    clarifying_question: str
    retrieved_context: str
    sources: list[dict[str, str]]
    model: str
    context: dict[str, Any]
```

```python
# apps/api/app/graph/nodes.py
@dataclass(slots=True)
class RouteQuestionNode:
    router_service: RouterService

    def __call__(self, state: ChatGraphState) -> dict[str, object]:
        decision = self.router_service.decide_route(
            message=_latest_user_prompt(state["messages"]),
            history=_history_pairs(state["messages"][:-1]),
        )
        return {
            "route": decision.route,
            "route_reason": decision.reason,
            "route_confidence": decision.confidence,
            "needs_retrieval": decision.needs_retrieval,
            "needs_clarification": decision.needs_clarification,
            "clarifying_question": decision.clarifying_question or "",
        }


@dataclass(slots=True)
class ClarifyQuestionNode:
    def __call__(self, state: ChatGraphState) -> dict[str, object]:
        return {
            "messages": [AIMessage(content=state.get("clarifying_question") or "Can you clarify what you mean?")],
            "model": "router",
            "sources": [],
        }


def _route_branch(state: ChatGraphState) -> str:
    return state.get("route", "retrieve_answer")
```

```python
# apps/api/app/graph/chat_graph.py
builder.add_node("route_question", RouteQuestionNode(router_service))
builder.add_node("clarify_question", ClarifyQuestionNode())
builder.add_edge(START, "summarize")
builder.add_edge("summarize", "route_question")
builder.add_conditional_edges(
    "route_question",
    _route_branch,
    {
        "direct_answer": "generate_answer",
        "retrieve_answer": "retrieve_context",
        "clarify_user": "clarify_question",
        "tool_reserved": "tool_stub",
    },
)
builder.add_edge("retrieve_context", "generate_answer")
builder.add_edge("clarify_question", END)
```

- [ ] **Step 4: Run the graph tests to verify retrieval is now conditional**

Run: `cd apps/api && pytest tests/test_chat_router_graph.py -v`

Expected: PASS for direct, retrieval, and clarify branch tests

- [ ] **Step 5: Commit the routed graph baseline**

```bash
git add \
  apps/api/app/graph/chat_graph.py \
  apps/api/app/graph/nodes.py \
  apps/api/app/graph/state.py \
  apps/api/app/main.py \
  apps/api/tests/test_chat_router_graph.py
git commit -m "feat: route chat graph before retrieval"
```

### Task 4: Add Tool Stub Handling And Route-Aware Debug Output

**Files:**
- Modify: `apps/api/app/graph/nodes.py`
- Modify: `apps/api/app/graph/chat_graph.py`
- Modify: `apps/api/app/routes/debug.py`
- Modify: `apps/api/tests/test_debug_threads.py`
- Test: `apps/api/tests/test_chat_router_graph.py`

- [ ] **Step 1: Add failing tests for tool-route degradation and debug visibility**

```python
def test_tool_reserved_route_degrades_without_live_tool_execution() -> None:
    provider = RecordingProvider()
    graph = build_chat_graph(
        provider=provider,
        retrieval_service=EmptyRetrievalService(),
        router_service=StubRouterService(
            RouteDecision(route="tool_reserved", reason="live status", confidence=0.95)
        ),
        checkpointer=None,
        summarization_model=FakeMessagesListChatModel(
            responses=[AIMessage(content="summary")]
        ),
    )
    service = ChatService(graph=graph)

    reply = service.reply("Check the latest devnet status.", thread_id="tool-thread")

    assert "can't verify live external state" in reply.answer.lower()


def test_debug_thread_returns_route_metadata() -> None:
    response = client.get("/debug/threads/debug-route-thread")

    assert response.status_code == 200
    payload = response.json()
    assert payload["route"] in {
        "direct_answer",
        "retrieve_answer",
        "clarify_user",
        "tool_reserved",
    }
    assert "route_reason" in payload
```

- [ ] **Step 2: Run the graph and debug tests to verify the stub branch is missing**

Run: `cd apps/api && pytest tests/test_chat_router_graph.py tests/test_debug_threads.py -v`

Expected: FAIL because `tool_stub` is not implemented and `/debug/threads/{thread_id}` does not return route metadata

- [ ] **Step 3: Implement the stub node and expose route metadata in debug**

```python
# apps/api/app/graph/nodes.py
@dataclass(slots=True)
class ToolStubNode:
    def __call__(self, state: ChatGraphState) -> dict[str, object]:
        return {
            "messages": [
                AIMessage(
                    content=(
                        "I can't verify live external state yet in this environment. "
                        "If you want, I can answer from stored Solana documentation instead."
                    )
                )
            ],
            "model": "router",
            "sources": [],
        }
```

```python
# apps/api/app/graph/chat_graph.py
builder.add_node("tool_stub", ToolStubNode())
builder.add_edge("tool_stub", END)
```

```python
# apps/api/app/routes/debug.py
return {
    "thread_id": thread_id,
    "message_count": len(messages),
    "messages": [_serialize_message(message) for message in messages],
    "model": values.get("model"),
    "sources": values.get("sources", []),
    "summary": summary,
    "has_summary": summary is not None,
    "route": values.get("route"),
    "route_reason": values.get("route_reason"),
    "route_confidence": values.get("route_confidence"),
    "needs_retrieval": values.get("needs_retrieval"),
    "needs_clarification": values.get("needs_clarification"),
}
```

- [ ] **Step 4: Run the graph and debug tests to verify the branch and metadata work**

Run: `cd apps/api && pytest tests/test_chat_router_graph.py tests/test_debug_threads.py -v`

Expected: PASS for tool-stub degradation and debug route metadata assertions

- [ ] **Step 5: Commit the tool stub and observability updates**

```bash
git add \
  apps/api/app/graph/chat_graph.py \
  apps/api/app/graph/nodes.py \
  apps/api/app/routes/debug.py \
  apps/api/tests/test_chat_router_graph.py \
  apps/api/tests/test_debug_threads.py
git commit -m "feat: add tool stub branch and route debug metadata"
```

### Task 5: Add Router Evaluation Fixtures And Final Verification

**Files:**
- Create: `apps/api/tests/fixtures/router_cases.py`
- Modify: `apps/api/tests/test_router_service.py`
- Modify: `apps/api/tests/test_thread_memory.py`

- [ ] **Step 1: Add failing parameterized tests for representative Solana routing cases**

```python
from tests.fixtures.router_cases import ROUTER_CASES


@pytest.mark.parametrize(
    ("message", "history", "expected_route"),
    ROUTER_CASES,
)
def test_router_matches_expected_route_for_seed_cases(
    message: str,
    history: list[tuple[str, str]],
    expected_route: str,
) -> None:
    service = RouterService()

    decision = service.decide_route(message=message, history=history)

    assert decision.route == expected_route
```

```python
ROUTER_CASES = [
    ("Show the Anchor version.", [("user", "Write a web3.js PDA example.")], "direct_answer"),
    ("What account constraints does Anchor support?", [], "retrieve_answer"),
    ("How does that work?", [], "clarify_user"),
    ("Check the latest devnet status.", [], "tool_reserved"),
    ("Compare PDA seeds with bumps.", [], "retrieve_answer"),
]
```

- [ ] **Step 2: Run the router and memory tests to verify the seed cases fail where behavior is incomplete**

Run: `cd apps/api && pytest tests/test_router_service.py tests/test_thread_memory.py -v`

Expected: FAIL on at least one seed case until the rule keywords and history handling are tuned

- [ ] **Step 3: Tune the router heuristics and preserve memory behavior**

```python
# apps/api/app/services/router_service.py
FOLLOW_UP_PHRASES = (
    "anchor version",
    "another example",
    "rewrite that",
    "show the",
    "make it shorter",
    "use typescript",
)

DOC_KEYWORDS = (
    "anchor",
    "constraint",
    "constraints",
    "pda",
    "program derived address",
    "account",
    "accounts",
    "rent exemption",
    "web3.js",
)

LIVE_KEYWORDS = ("latest", "live", "status", "current", "right now")
```

```python
# apps/api/tests/test_thread_memory.py
assert provider.invocations[-1][0][0] == "system"
assert provider.invocations[-1][-1] == ("user", "What's my name?")
```

- [ ] **Step 4: Run the focused suite and repo-level backend checks**

Run: `cd apps/api && pytest tests/test_router_service.py tests/test_chat_router_graph.py tests/test_debug_threads.py tests/test_thread_memory.py -v`

Expected: PASS

Run: `cd apps/api && pytest -v`

Expected: PASS for the full backend test suite

Run: `cd apps/api && ruff check app tests`

Expected: `All checks passed!`

Run: `cd apps/api && black --check app tests`

Expected: `would reformat` does not appear

- [ ] **Step 5: Commit the evaluation fixtures and final router hardening**

```bash
git add \
  apps/api/tests/fixtures/router_cases.py \
  apps/api/tests/test_chat_router_graph.py \
  apps/api/tests/test_debug_threads.py \
  apps/api/tests/test_router_service.py \
  apps/api/tests/test_thread_memory.py \
  apps/api/app/services/router_service.py
git commit -m "test: add chat router evaluation coverage"
```
