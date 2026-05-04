# Tavily Search Tools Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a backend-only Tavily search provider and domain-focused search tool service for Solana docs, Anchor docs, and code examples without wiring search into the chat graph yet.

**Architecture:** Introduce Tavily as a thin provider in `providers`, normalize its output through a shared internal schema in `schemas`, and expose curated search methods through a dedicated service in `services`. Validation stays at the provider/service contract level so search quality can be assessed before any chat-orchestration integration.

**Tech Stack:** Python 3.12, FastAPI, httpx, pytest, ruff, black

---

### Task 1: Add Tavily Settings And Shared Search Result Schema

**Files:**
- Modify: `apps/api/app/settings.py`
- Create: `apps/api/app/schemas/tools.py`
- Test: `apps/api/tests/test_tavily_settings.py`

- [ ] **Step 1: Write the failing settings/schema tests**

```python
from app.settings import Settings
from app.schemas.tools import ToolSearchResult


def test_settings_reads_tavily_environment_values(monkeypatch) -> None:
    monkeypatch.setenv("TAVILY_API_KEY", "test-key")
    monkeypatch.setenv("TAVILY_MAX_RESULTS", "7")

    settings = Settings()

    assert settings.tavily_api_key == "test-key"
    assert settings.tavily_max_results == 7


def test_tool_search_result_preserves_source_type() -> None:
    result = ToolSearchResult(
        title="Program Derived Address",
        url="https://solana.com/docs/core/pda",
        snippet="A PDA is derived from seeds and a program id.",
        source_type="solana_docs",
    )

    assert result.source_type == "solana_docs"
```

- [ ] **Step 2: Run the new tests to verify they fail**

Run: `cd apps/api && .venv/bin/pytest tests/test_tavily_settings.py -v`

Expected: FAIL with import or attribute errors for missing `ToolSearchResult` and missing Tavily settings fields

- [ ] **Step 3: Add Tavily settings and the shared tool result schema**

```python
# apps/api/app/settings.py
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from app.providers.ollama import OllamaConfig


@dataclass(slots=True)
class Settings:
    project_root: Path = Path(__file__).resolve().parent.parent
    ollama_base_url: str = os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434")
    ollama_model: str = os.getenv("OLLAMA_MODEL", "gemma3:4b")
    ollama_timeout_seconds: float = float(os.getenv("OLLAMA_TIMEOUT_SECONDS", "60"))
    cors_origin: str = os.getenv("FRONTEND_ORIGIN", "http://127.0.0.1:3000")
    tavily_api_key: str = os.getenv("TAVILY_API_KEY", "")
    tavily_max_results: int = int(os.getenv("TAVILY_MAX_RESULTS", "5"))
```

```python
# apps/api/app/schemas/tools.py
from pydantic import BaseModel


class ToolSearchResult(BaseModel):
    title: str
    url: str
    snippet: str
    source_type: str
```

- [ ] **Step 4: Run the settings/schema tests to verify they pass**

Run: `cd apps/api && .venv/bin/pytest tests/test_tavily_settings.py -v`

Expected: PASS for both new tests

- [ ] **Step 5: Commit the settings/schema baseline**

```bash
git add \
  apps/api/app/settings.py \
  apps/api/app/schemas/tools.py \
  apps/api/tests/test_tavily_settings.py
git commit -m "feat: add Tavily settings and tool result schema"
```

### Task 2: Add The Tavily Search Provider

**Files:**
- Create: `apps/api/app/providers/tavily.py`
- Modify: `apps/api/app/services/errors.py`
- Modify: `apps/api/pyproject.toml`
- Test: `apps/api/tests/test_tavily_provider.py`

- [ ] **Step 1: Write the failing provider tests**

```python
import httpx

from app.providers.tavily import TavilyConfig, TavilySearchProvider
from app.schemas.tools import ToolSearchResult


class FakeResponse:
    def __init__(self, payload: dict) -> None:
        self._payload = payload

    def raise_for_status(self) -> None:
        return None

    def json(self) -> dict:
        return self._payload


class RecordingClient:
    def __init__(self, payload: dict) -> None:
        self.payload = payload
        self.calls: list[dict] = []

    def post(self, url: str, json: dict) -> FakeResponse:
        self.calls.append({"url": url, "json": json})
        return FakeResponse(self.payload)


def test_tavily_provider_normalizes_results_and_domains() -> None:
    client = RecordingClient(
        {
            "results": [
                {
                    "title": "Program Derived Address",
                    "url": "https://solana.com/docs/core/pda",
                    "content": "PDAs are derived from seeds.",
                }
            ]
        }
    )
    provider = TavilySearchProvider(
        config=TavilyConfig(api_key="test-key", max_results=5),
        client=client,
    )

    results = provider.search(
        "pda",
        domains=["solana.com"],
        max_results=3,
    )

    assert results == [
        ToolSearchResult(
            title="Program Derived Address",
            url="https://solana.com/docs/core/pda",
            snippet="PDAs are derived from seeds.",
            source_type="web_search",
        )
    ]
    assert client.calls[0]["json"]["include_domains"] == ["solana.com"]
    assert client.calls[0]["json"]["max_results"] == 3


def test_tavily_provider_returns_empty_list_for_empty_results() -> None:
    provider = TavilySearchProvider(
        config=TavilyConfig(api_key="test-key", max_results=5),
        client=RecordingClient({"results": []}),
    )

    assert provider.search("anchor") == []
```

- [ ] **Step 2: Run the provider tests to verify they fail**

Run: `cd apps/api && .venv/bin/pytest tests/test_tavily_provider.py -v`

Expected: FAIL because Tavily provider types and implementation do not exist yet

- [ ] **Step 3: Add the provider implementation and provider-level error type**

```python
# apps/api/app/services/errors.py
class ModelProviderError(RuntimeError):
    pass


class SearchProviderError(RuntimeError):
    pass
```

```python
# apps/api/app/providers/tavily.py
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
        *,
        domains: list[str] | None = None,
        max_results: int | None = None,
    ) -> list[ToolSearchResult]:
        payload = {
            "api_key": self._config.api_key,
            "query": query,
            "max_results": max_results or self._config.max_results,
        }
        if domains:
            payload["include_domains"] = domains

        try:
            response = self._client.post(self._config.base_url, json=payload)
            response.raise_for_status()
            body = response.json()
        except (httpx.HTTPError, ValueError, TypeError) as exc:
            raise SearchProviderError("tavily request failed") from exc

        results = body.get("results", [])
        if not isinstance(results, list):
            raise SearchProviderError("tavily returned malformed results")

        normalized: list[ToolSearchResult] = []
        for item in results:
            if not isinstance(item, dict):
                continue
            normalized.append(
                ToolSearchResult(
                    title=str(item.get("title", "")).strip(),
                    url=str(item.get("url", "")).strip(),
                    snippet=str(item.get("content", "")).strip(),
                    source_type="web_search",
                )
            )
        return [result for result in normalized if result.title and result.url]
```

- [ ] **Step 4: Run the provider tests to verify normalization works**

Run: `cd apps/api && .venv/bin/pytest tests/test_tavily_provider.py -v`

Expected: PASS for the normalization and empty-result tests

- [ ] **Step 5: Commit the provider layer**

```bash
git add \
  apps/api/app/providers/tavily.py \
  apps/api/app/services/errors.py \
  apps/api/pyproject.toml \
  apps/api/tests/test_tavily_provider.py
git commit -m "feat: add Tavily search provider"
```

### Task 3: Add The Domain-Focused Search Tool Service

**Files:**
- Create: `apps/api/app/services/search_tool_service.py`
- Test: `apps/api/tests/test_search_tool_service.py`

- [ ] **Step 1: Write the failing search-tool service tests**

```python
from app.schemas.tools import ToolSearchResult
from app.services.search_tool_service import SearchToolService


class RecordingSearchProvider:
    def __init__(self) -> None:
        self.calls: list[dict] = []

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
```

- [ ] **Step 2: Run the service tests to verify they fail**

Run: `cd apps/api && .venv/bin/pytest tests/test_search_tool_service.py -v`

Expected: FAIL because `SearchToolService` does not exist yet

- [ ] **Step 3: Implement the search tool service with result relabeling**

```python
# apps/api/app/services/search_tool_service.py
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
            result.model_copy(update={"source_type": source_type})
            for result in results
        ]
```

- [ ] **Step 4: Run the service tests to verify domain filters and labels**

Run: `cd apps/api && .venv/bin/pytest tests/test_search_tool_service.py -v`

Expected: PASS for all 3 domain-focused search methods

- [ ] **Step 5: Commit the service layer**

```bash
git add \
  apps/api/app/services/search_tool_service.py \
  apps/api/tests/test_search_tool_service.py
git commit -m "feat: add domain-focused search tool service"
```

### Task 4: Wire Provider Construction And Add Integration-Like Contract Tests

**Files:**
- Modify: `apps/api/app/settings.py`
- Modify: `apps/api/app/main.py`
- Modify: `apps/api/tests/test_tavily_provider.py`
- Modify: `apps/api/tests/test_search_tool_service.py`

- [ ] **Step 1: Add failing tests for Tavily config construction and provider errors**

```python
import pytest

from app.providers.tavily import TavilyConfig, TavilySearchProvider
from app.services.errors import SearchProviderError


class ErrorClient:
    def post(self, url: str, json: dict):
        raise RuntimeError("boom")


def test_tavily_provider_wraps_transport_failures() -> None:
    provider = TavilySearchProvider(
        config=TavilyConfig(api_key="test-key", max_results=5),
        client=ErrorClient(),
    )

    with pytest.raises(SearchProviderError, match="tavily request failed"):
        provider.search("pda")
```

```python
from app.main import settings


def test_settings_exposes_positive_tavily_max_results() -> None:
    assert settings.tavily_max_results > 0
```

- [ ] **Step 2: Run the Tavily-focused tests to verify at least one fails**

Run: `cd apps/api && .venv/bin/pytest tests/test_tavily_settings.py tests/test_tavily_provider.py tests/test_search_tool_service.py -v`

Expected: FAIL until transport errors are wrapped consistently and main/settings wiring is stable

- [ ] **Step 3: Wire Tavily construction in main without connecting it to chat yet**

```python
# apps/api/app/main.py
from app.providers.tavily import TavilyConfig, TavilySearchProvider
from app.services.search_tool_service import SearchToolService


tavily_provider = TavilySearchProvider(
    config=TavilyConfig(
        api_key=settings.tavily_api_key,
        max_results=settings.tavily_max_results,
    )
)
search_tool_service = SearchToolService(provider=tavily_provider)
```

This wiring is for backend availability only. Do not inject it into chat routing in this phase.

- [ ] **Step 4: Run the Tavily contract suite and backend lint**

Run: `cd apps/api && .venv/bin/pytest tests/test_tavily_settings.py tests/test_tavily_provider.py tests/test_search_tool_service.py -v`

Expected: PASS

Run: `cd apps/api && .venv/bin/ruff check app/providers/tavily.py app/services/search_tool_service.py app/schemas/tools.py app/settings.py tests/test_tavily_settings.py tests/test_tavily_provider.py tests/test_search_tool_service.py`

Expected: `All checks passed!`

- [ ] **Step 5: Commit the first-stage Tavily integration**

```bash
git add \
  apps/api/app/main.py \
  apps/api/app/providers/tavily.py \
  apps/api/app/schemas/tools.py \
  apps/api/app/services/errors.py \
  apps/api/app/services/search_tool_service.py \
  apps/api/app/settings.py \
  apps/api/tests/test_tavily_provider.py \
  apps/api/tests/test_tavily_settings.py \
  apps/api/tests/test_search_tool_service.py
git commit -m "feat: add Tavily-backed search tools"
```
