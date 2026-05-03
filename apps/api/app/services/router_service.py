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
        has_live_state_request = any(
            phrase in normalized
            for phrase in (
                "latest solana devnet status",
                "latest devnet status",
                "live devnet status",
                "current devnet status",
                "solana's current status",
                "solana current status",
                "validator current status",
                "rpc current status",
            )
        )
        looks_like_doc_field_question = normalized.startswith(
            ("what is ", "what does ")
        ) and any(
            token in normalized
            for token in (" field ", " mean ", " means ", "account ", "spl token")
        )
        looks_like_conceptual_question = any(
            phrase in normalized
            for phrase in (
                "architecture",
                "fee model",
                "how does",
                "explain",
                "what is the current network architecture",
            )
        )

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

        if (
            has_live_state_request
            and not looks_like_doc_field_question
            and not looks_like_conceptual_question
        ):
            return RouteDecision(
                route="tool_reserved",
                reason="request points to dynamic external state",
                confidence=0.9,
            )

        if history and (
            normalized.startswith("show the anchor version")
            or "another example" in normalized
            or "rewrite that" in normalized
        ):
            return RouteDecision(
                route="direct_answer",
                reason="message is a thread-local follow-up",
                confidence=0.85,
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

        return RouteDecision(
            route="retrieve_answer",
            reason="default safe fallback prefers retrieval",
            confidence=0.5,
            needs_retrieval=True,
        )
