from __future__ import annotations

from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from app.services.router_service import RouteDecision


class RouterClassifier(Protocol):
    def classify_route(
        self,
        *,
        message: str,
        history: list[tuple[str, str]],
    ) -> RouteDecision: ...
