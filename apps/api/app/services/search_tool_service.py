from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from app.schemas.tools import ToolSearchResult


class SearchProvider(Protocol):
    def search(
        self,
        query: str,
        *,
        domains: list[str] | None = None,
        max_results: int | None = None,
    ) -> list[ToolSearchResult]: ...


@dataclass(slots=True)
class SearchToolService:
    provider: SearchProvider

    def search_official_solana_docs(self, query: str) -> list[ToolSearchResult]:
        return self._relabel(
            self.provider.search(query, domains=["solana.com"]),
            source_type="solana_docs",
        )

    def search_anchor_docs(self, query: str) -> list[ToolSearchResult]:
        return self._relabel(
            self.provider.search(query, domains=["anchor-lang.com"]),
            source_type="anchor_docs",
        )

    def search_code_examples(self, query: str) -> list[ToolSearchResult]:
        return self._relabel(
            self.provider.search(
                query,
                domains=["solana.com", "anchor-lang.com", "github.com"],
            ),
            source_type="code_example",
        )

    def _relabel(
        self,
        results: list[ToolSearchResult],
        *,
        source_type: str,
    ) -> list[ToolSearchResult]:
        return [
            result.model_copy(update={"source_type": source_type}) for result in results
        ]
