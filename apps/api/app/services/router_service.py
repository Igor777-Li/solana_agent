from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from app.providers.router_model import ClassifierRouteDecision, RouterClassifier

RouteName = Literal[
    "direct_answer",
    "retrieve_answer",
    "clarify_user",
    "tool_reserved",
]


RULE_CONFIDENCE_THRESHOLD = 0.8
CLASSIFIER_CONFIDENCE_THRESHOLD = 0.7


@dataclass(slots=True)
class RouteDecision:
    route: RouteName
    reason: str
    confidence: float
    needs_retrieval: bool = False
    needs_clarification: bool = False
    clarifying_question: str | None = None


@dataclass(slots=True)
class RouterService:
    classifier: RouterClassifier | None = None

    def decide_route(
        self,
        *,
        message: str,
        history: list[tuple[str, str]],
    ) -> RouteDecision:
        rule_decision = self._decide_by_rule(message=message, history=history)
        if (
            rule_decision.confidence >= RULE_CONFIDENCE_THRESHOLD
            or self.classifier is None
        ):
            return rule_decision

        classifier_decision = self.classifier.classify_route(
            message=message,
            history=history,
        )
        if classifier_decision.confidence < CLASSIFIER_CONFIDENCE_THRESHOLD:
            return RouteDecision(
                route="retrieve_answer",
                reason=(
                    "low-confidence classifier fallback degraded to retrieval: "
                    f"{classifier_decision.reason}"
                ),
                confidence=classifier_decision.confidence,
                needs_retrieval=True,
            )

        return self._normalize_classifier_decision(classifier_decision)

    def _decide_by_rule(
        self,
        *,
        message: str,
        history: list[tuple[str, str]],
    ) -> RouteDecision:
        normalized = message.strip().lower()
        normalized_tokens = (
            normalized.replace("?", " ")
            .replace(".", " ")
            .replace("!", " ")
            .replace(",", " ")
            .replace("'", "")
        )
        normalized_compact = " ".join(normalized_tokens.split())
        recent_history = " ".join(content.lower() for _, content in history[-4:])
        has_ambiguous_follow_up = normalized in {
            "how does that work?",
            "how does this work?",
        }
        has_live_intent = any(
            token in normalized
            for token in (
                "latest",
                "current",
                "live",
                "newest",
                "check",
                "read",
                "fetch",
            )
        )
        has_dynamic_entity = any(
            token in normalized
            for token in (
                "status",
                "epoch",
                "tps",
                "devnet",
                "mainnet",
                "testnet",
                "validator",
                "rpc",
            )
        )
        has_shorthand_dynamic_query = normalized in {
            "latest epoch?",
            "current tps?",
        }
        has_natural_dynamic_metric_query = normalized_compact in {
            "latest epoch",
            "current tps",
            "what is the latest epoch",
            "what is the current tps",
            "what is solana tps right now",
        }
        has_runtime_subject = any(
            token in normalized
            for token in ("solana", "devnet", "mainnet", "testnet", "validator", "rpc")
        )
        looks_like_doc_request = any(
            phrase in normalized
            for phrase in (
                "docs",
                "documentation",
                "read the",
                "fetch docs",
                "rpc responses",
            )
        )
        looks_like_doc_field_question = normalized.startswith(
            ("what is ", "what does ")
        ) and any(
            token in normalized
            for token in (
                " field ",
                " mean ",
                " means ",
                "account ",
                "spl token",
                "rpc responses",
                "commitment status",
            )
        )
        looks_like_conceptual_question = any(
            phrase in normalized
            for phrase in (
                "architecture",
                "fee model",
                "how does",
                "explain",
                "what is the current network architecture",
                "introduced",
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

        if has_ambiguous_follow_up:
            return RouteDecision(
                route="clarify_user",
                reason="message is under-specified for a safe follow-up answer",
                confidence=0.95,
                needs_clarification=True,
                clarifying_question=(
                    "Can you point to the exact concept, code snippet, or behavior "
                    "you want me to explain?"
                ),
            )

        if looks_like_doc_request:
            return RouteDecision(
                route="retrieve_answer",
                reason="request explicitly asks for documentation grounding",
                confidence=0.95,
                needs_retrieval=True,
            )

        if (
            (
                has_shorthand_dynamic_query
                or has_natural_dynamic_metric_query
                or (
                    has_live_intent
                    and has_dynamic_entity
                    and has_runtime_subject
                )
            )
            and not looks_like_doc_field_question
            and not looks_like_conceptual_question
        ):
            return RouteDecision(
                route="tool_reserved",
                reason="request points to dynamic external state",
                confidence=0.9,
            )

        if history and (
            (
                normalized.startswith("show the anchor version")
                and any(
                    token in recent_history
                    for token in ("anchor", "version", "compatibility", "anchor.toml")
                )
            )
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

    def _normalize_classifier_decision(
        self,
        decision: ClassifierRouteDecision,
    ) -> RouteDecision:
        return RouteDecision(
            route=decision.route,
            reason=decision.reason,
            confidence=decision.confidence,
            needs_retrieval=decision.route == "retrieve_answer",
            needs_clarification=decision.route == "clarify_user",
            clarifying_question=(
                "Can you clarify what you want me to help with?"
                if decision.route == "clarify_user"
                else None
            ),
        )
