from __future__ import annotations

from dataclasses import dataclass
from typing import Literal, Protocol

ProviderRouteName = Literal[
    "direct_answer",
    "retrieve_answer",
    "clarify_user",
    "tool_reserved",
]


@dataclass(slots=True)
class ClassifierRouteDecision:
    route: ProviderRouteName
    reason: str
    confidence: float


class RouterClassifier(Protocol):
    def classify_route(
        self,
        *,
        message: str,
        history: list[tuple[str, str]],
    ) -> ClassifierRouteDecision: ...
