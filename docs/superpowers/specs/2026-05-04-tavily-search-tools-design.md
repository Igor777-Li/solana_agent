# Tavily Search Tools Design

## Summary

This document defines the first-stage Tavily integration for Solana Agent. The goal is to add a backend-only web search capability that can support official Solana documentation lookup, Anchor documentation lookup, and code example search without exposing raw search infrastructure directly to the rest of the application.

This phase does not wire Tavily into the chat graph yet. It establishes a provider boundary, a service boundary, and a normalized result format so the system can validate search quality before introducing automatic tool invocation.

## Goals

- Add a backend-managed Tavily provider using `TAVILY_API_KEY`.
- Keep Tavily isolated behind a provider interface, not embedded directly in graph nodes or route handlers.
- Expose domain-focused search capabilities through a service layer:
  - official Solana docs
  - Anchor docs
  - code examples
- Normalize remote search results into one internal schema.
- Leave the chat graph unchanged for this phase.

## Non-Goals

- Automatic tool calling from the chat router or graph.
- Page scraping, crawling, or full-page content extraction.
- Frontend exposure of Tavily or any secret-backed search endpoint.
- Broad autonomous web search across arbitrary domains.
- RPC or live-chain tool integration.

## Problem Statement

The current system can only answer well from the local retrieval corpus. That creates two immediate gaps:

1. The local docs set does not include enough Anchor material.
2. The model cannot provide useful code-example answers when the local corpus lacks examples.

The system needs a controlled network search capability to bridge those gaps, but the integration must preserve repository architecture rules:

- backend only for secret-backed access
- `routes -> services -> providers/adapters`
- domain-focused internal interfaces instead of vendor-specific calls spread throughout the codebase

## Recommended Approach

Use Tavily as a backend search provider only.

The application should not expose a generic raw Tavily tool to orchestration logic. Instead, domain-focused search methods should be provided through a service layer that applies domain filters and returns normalized results.

Recommended layering:

`graph/service -> search_tool_service -> tavily provider`

Not:

`graph/service -> tavily provider directly`

## Architecture

### Provider layer

Create:

- `apps/api/app/providers/tavily.py`

Responsibilities:

- read Tavily configuration from backend settings
- execute Tavily search requests
- apply optional domain filters
- normalize response items into an internal result schema
- handle provider-level HTTP and payload failures

The provider should not make product-level decisions such as whether a search result is suitable for docs grounding or whether a query should be sent to Tavily at all.

### Schema layer

Create:

- `apps/api/app/schemas/tools.py`

Recommended schema:

- `ToolSearchResult`
  - `title: str`
  - `url: str`
  - `snippet: str`
  - `source_type: str`

This schema exists so provider output is normalized before service consumers touch it.

### Service layer

Create:

- `apps/api/app/services/search_tool_service.py`

Responsibilities:

- expose domain-specific search methods
- apply domain restrictions and source labeling
- centralize Tavily-backed tool behavior in one place

Initial methods:

- `search_official_solana_docs(query: str) -> list[ToolSearchResult]`
- `search_anchor_docs(query: str) -> list[ToolSearchResult]`
- `search_code_examples(query: str) -> list[ToolSearchResult]`

This keeps orchestration logic aligned with domain intent instead of vendor mechanics.

## Configuration

Add to backend settings:

- `tavily_api_key`
- `tavily_max_results`

Environment variable:

- `TAVILY_API_KEY`

The frontend must never see this value.

## Domain Strategy

### Official Solana docs

Method:

- `search_official_solana_docs(query)`

Initial domain filter:

- `solana.com`

Returned `source_type`:

- `solana_docs`

### Anchor docs

Method:

- `search_anchor_docs(query)`

Initial domain filter:

- `anchor-lang.com`

Returned `source_type`:

- `anchor_docs`

If later validation shows additional trusted Anchor domains are needed, they can be added deliberately.

### Code examples

Method:

- `search_code_examples(query)`

Initial domain filters:

- `solana.com`
- `anchor-lang.com`
- `github.com`

Returned `source_type`:

- `code_example`

This is intentionally broader than docs search, but still curated.

## Provider API

Recommended provider method:

- `search(query: str, *, domains: list[str] | None = None, max_results: int | None = None) -> list[ToolSearchResult]`

The provider should:

- send the query to Tavily
- pass domain restrictions when requested
- cap result count
- map response items into `ToolSearchResult`

The provider should not infer `source_type`; that belongs to the service layer because it depends on which service method invoked the provider.

## Error Handling

Provider-level failures should be translated into backend-controlled exceptions rather than leaking raw Tavily payloads upward.

Recommended behavior:

- network failure -> provider-specific error
- missing or malformed Tavily response -> provider-specific error
- empty result set -> return empty list, not an exception

The first phase should optimize for predictable behavior, not aggressive recovery logic.

## Debugging And Validation

Before wiring search into the chat graph, validate that search results are useful through a backend-only entrypoint such as:

- a temporary debug route
- or focused service/provider tests

This phase should verify:

- the provider can authenticate with `TAVILY_API_KEY`
- domain filtering behaves as expected
- normalized results are shaped correctly
- queries for missing local knowledge, especially Anchor and code-example prompts, return useful documents

## Testing Strategy

Add tests around:

- settings/config parsing for `TAVILY_API_KEY`
- provider response normalization
- domain filter propagation
- service-level source labeling
- service method domain restrictions

The first phase should favor service and provider contract tests over graph-level tests because the chat graph is intentionally out of scope.

## Acceptance Criteria

This phase is complete when:

- Tavily is configured through backend settings only
- the codebase has a dedicated Tavily provider
- the codebase has a dedicated search tool service
- search results are normalized into a shared internal schema
- Solana docs, Anchor docs, and code example search methods all exist
- search can be validated independently from chat orchestration
- the frontend still does not directly access any secret-backed search capability

## Risks

- Domain filters may be too narrow and miss useful results.
- Domain filters may be too broad and reduce trust.
- Tavily snippets may be too shallow for some code-example questions.
- Adding chat integration too early would make debugging harder.

## Mitigations

- Start with explicit trusted-domain methods instead of raw search.
- Validate results outside the chat graph first.
- Keep provider logic thin and replaceable.
- Treat this as search enablement, not full tool orchestration.

## Implementation Sequence

Recommended order:

1. add Tavily settings
2. add `ToolSearchResult` schema
3. add `TavilySearchProvider`
4. add `SearchToolService`
5. add tests or a backend validation path
6. only then decide how and where to connect search into chat routing
