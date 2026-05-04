from app.main import search_tool_service, tavily_provider
from app.providers.tavily import TavilySearchProvider
from app.schemas.tools import ToolSearchResult
from app.services.search_tool_service import SearchToolService


class RecordingSearchProvider:
    def __init__(self) -> None:
        self.calls: list[dict[str, object | None]] = []

    def search(
        self,
        query: str,
        *,
        domains: list[str] | None = None,
        max_results: int | None = None,
    ) -> list[ToolSearchResult]:
        self.calls.append(
            {
                "query": query,
                "domains": domains,
                "max_results": max_results,
            }
        )
        return [
            ToolSearchResult(
                title="Result",
                url="https://example.com",
                snippet="Snippet",
                source_type="web_search",
            )
        ]


def test_search_official_solana_docs_applies_solana_domain_and_labels_results() -> None:
    provider = RecordingSearchProvider()
    service = SearchToolService(provider=provider)

    results = service.search_official_solana_docs("pda")

    assert provider.calls[0]["domains"] == ["solana.com"]
    assert results[0].source_type == "solana_docs"


def test_search_anchor_docs_applies_anchor_domain_and_labels_results() -> None:
    provider = RecordingSearchProvider()
    service = SearchToolService(provider=provider)

    results = service.search_anchor_docs("init_if_needed")

    assert provider.calls[0]["domains"] == ["anchor-lang.com"]
    assert results[0].source_type == "anchor_docs"


def test_search_code_examples_uses_curated_example_domains() -> None:
    provider = RecordingSearchProvider()
    service = SearchToolService(provider=provider)

    results = service.search_code_examples("pda code example")

    assert provider.calls[0]["domains"] == [
        "solana.com",
        "anchor-lang.com",
        "github.com",
    ]
    assert results[0].source_type == "code_example"


def test_main_wires_search_tool_service_with_tavily_provider() -> None:
    assert isinstance(tavily_provider, TavilySearchProvider)
    assert isinstance(search_tool_service, SearchToolService)
    assert search_tool_service.provider is tavily_provider
