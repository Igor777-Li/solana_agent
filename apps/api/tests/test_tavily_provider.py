import json

import httpx
import pytest

from app.providers.tavily import TavilyConfig, TavilySearchProvider
from app.schemas.tools import ToolSearchResult
from app.services.errors import SearchProviderError


def test_tavily_provider_normalizes_results_and_uses_content_as_snippet() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url == "https://api.tavily.com/search"
        assert request.method == "POST"
        assert json.loads(request.content) == {
            "api_key": "test-key",
            "query": "solana pda docs",
            "max_results": 3,
        }
        return httpx.Response(
            200,
            json={
                "results": [
                    {
                        "title": "Program Derived Addresses",
                        "url": "https://solana.com/docs/core/pda",
                        "content": "PDAs let programs derive deterministic addresses.",
                    },
                    {
                        "title": "",
                        "url": "https://ignored.example.com",
                        "content": "missing title should be dropped",
                    },
                    {
                        "title": "Missing URL",
                        "url": "",
                        "content": "missing url should be dropped",
                    },
                ]
            },
        )

    provider = TavilySearchProvider(
        config=TavilyConfig(api_key="test-key", max_results=3),
        client=httpx.Client(transport=httpx.MockTransport(handler)),
    )

    assert provider.search("solana pda docs") == [
        ToolSearchResult(
            title="Program Derived Addresses",
            url="https://solana.com/docs/core/pda",
            snippet="PDAs let programs derive deterministic addresses.",
            source_type="web_search",
        )
    ]


def test_tavily_provider_passes_include_domains_and_explicit_max_results() -> None:
    captured_payload: dict[str, object] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal captured_payload
        captured_payload = json.loads(request.content)
        return httpx.Response(200, json={"results": []})

    provider = TavilySearchProvider(
        config=TavilyConfig(api_key="test-key", max_results=5),
        client=httpx.Client(transport=httpx.MockTransport(handler)),
    )

    results = provider.search(
        "anchor account constraints",
        domains=["solana.com", "anchor-lang.com"],
        max_results=2,
    )

    assert results == []
    assert captured_payload == {
        "api_key": "test-key",
        "query": "anchor account constraints",
        "max_results": 2,
        "include_domains": ["solana.com", "anchor-lang.com"],
    }


def test_tavily_provider_preserves_explicit_zero_max_results_and_empty_domains(
) -> None:
    captured_payload: dict[str, object] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal captured_payload
        captured_payload = json.loads(request.content)
        return httpx.Response(200, json={"results": []})

    provider = TavilySearchProvider(
        config=TavilyConfig(api_key="test-key", max_results=5),
        client=httpx.Client(transport=httpx.MockTransport(handler)),
    )

    results = provider.search(
        "solana epoch",
        domains=[],
        max_results=0,
    )

    assert results == []
    assert captured_payload == {
        "api_key": "test-key",
        "query": "solana epoch",
        "max_results": 0,
        "include_domains": [],
    }


def test_tavily_provider_returns_empty_list_when_results_are_empty() -> None:
    provider = TavilySearchProvider(
        config=TavilyConfig(api_key="test-key", max_results=4),
        client=httpx.Client(
            transport=httpx.MockTransport(
                lambda request: httpx.Response(200, json={"results": []})
            )
        ),
    )

    assert provider.search("solana runtime") == []


def test_tavily_provider_drops_null_title_or_url_and_normalizes_null_content() -> None:
    provider = TavilySearchProvider(
        config=TavilyConfig(api_key="test-key", max_results=4),
        client=httpx.Client(
            transport=httpx.MockTransport(
                lambda request: httpx.Response(
                    200,
                    json={
                        "results": [
                            {
                                "title": None,
                                "url": "https://ignored.example.com/null-title",
                                "content": "should be dropped",
                            },
                            {
                                "title": "Null URL",
                                "url": None,
                                "content": "should be dropped",
                            },
                            {
                                "title": "Null Content",
                                "url": "https://solana.com/docs/null-content",
                                "content": None,
                            },
                        ]
                    },
                )
            )
        ),
    )

    assert provider.search("solana runtime") == [
        ToolSearchResult(
            title="Null Content",
            url="https://solana.com/docs/null-content",
            snippet="",
            source_type="web_search",
        )
    ]


def test_tavily_provider_raises_on_malformed_non_list_results() -> None:
    provider = TavilySearchProvider(
        config=TavilyConfig(api_key="test-key", max_results=4),
        client=httpx.Client(
            transport=httpx.MockTransport(
                lambda request: httpx.Response(200, json={"results": {}})
            )
        ),
    )

    with pytest.raises(SearchProviderError, match="tavily request failed"):
        provider.search("solana runtime")


def test_tavily_provider_raises_on_non_dict_json_body() -> None:
    provider = TavilySearchProvider(
        config=TavilyConfig(api_key="test-key", max_results=4),
        client=httpx.Client(
            transport=httpx.MockTransport(
                lambda request: httpx.Response(200, json=["unexpected", "shape"])
            )
        ),
    )

    with pytest.raises(SearchProviderError, match="tavily request failed"):
        provider.search("solana runtime")


def test_tavily_provider_wraps_httpx_transport_failures() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("network down", request=request)

    provider = TavilySearchProvider(
        config=TavilyConfig(api_key="test-key", max_results=4),
        client=httpx.Client(transport=httpx.MockTransport(handler)),
    )

    with pytest.raises(SearchProviderError, match="tavily request failed"):
        provider.search("solana runtime")
