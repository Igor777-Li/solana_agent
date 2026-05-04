from __future__ import annotations

from dataclasses import dataclass

import httpx

from app.schemas.tools import ToolSearchResult
from app.services.errors import SearchProviderError


@dataclass(slots=True)
class TavilyConfig:
    api_key: str
    max_results: int
    base_url: str = "https://api.tavily.com/search"
    timeout_seconds: float = 20.0


class TavilySearchProvider:
    def __init__(
        self,
        *,
        config: TavilyConfig,
        client: httpx.Client | None = None,
    ) -> None:
        self._config = config
        self._client = client or httpx.Client(timeout=config.timeout_seconds)

    def search(
        self,
        query: str,
        domains: list[str] | None = None,
        max_results: int | None = None,
    ) -> list[ToolSearchResult]:
        payload: dict[str, object] = {
            "api_key": self._config.api_key,
            "query": query,
            "max_results": (
                max_results if max_results is not None else self._config.max_results
            ),
        }
        if domains is not None:
            payload["include_domains"] = domains

        try:
            response = self._client.post(self._config.base_url, json=payload)
            response.raise_for_status()
            body = response.json()
            if not isinstance(body, dict):
                raise SearchProviderError("tavily request failed")
            results = body.get("results")
            if not isinstance(results, list):
                raise SearchProviderError("tavily request failed")
        except (httpx.HTTPError, ValueError, SearchProviderError) as exc:
            raise SearchProviderError("tavily request failed") from exc

        normalized_results: list[ToolSearchResult] = []
        for item in results:
            if not isinstance(item, dict):
                continue
            raw_title = item.get("title")
            raw_url = item.get("url")
            raw_content = item.get("content")

            title = raw_title.strip() if isinstance(raw_title, str) else ""
            url = raw_url.strip() if isinstance(raw_url, str) else ""
            if not title or not url:
                continue
            snippet = raw_content.strip() if isinstance(raw_content, str) else ""
            normalized_results.append(
                ToolSearchResult(
                    title=title,
                    url=url,
                    snippet=snippet,
                    source_type="web_search",
                )
            )

        return normalized_results
