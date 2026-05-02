# ARCHITECTURE

This document defines the structural rules for the Solana Agent codebase.

## Architecture Summary

The system is a lightweight two-application repository:

- `apps/web`: user-facing chat application
- `apps/api`: backend orchestration service

The backend is responsible for model invocation, retrieval, tool execution, and response assembly. The frontend is responsible for interaction, presentation, and backend API consumption.

## System Boundaries

### Frontend owns

- routes, layouts, and page composition
- local UI state
- rendering chat history, citations, errors, and loading states
- calling backend APIs

### Backend owns

- request validation
- prompt assembly and answer orchestration
- model provider access
- retrieval and ranking
- external tool execution
- secret-backed integrations
- output normalization for the frontend

## Dependency Direction

Dependency flow is strictly one-way.

### Frontend direction

`routes/pages -> features -> shared`

Allowed examples:

- a route imports a feature module
- a feature imports shared UI or utility code

Forbidden examples:

- shared UI importing a feature
- shared utilities importing route logic

### Backend direction

`routes -> services -> providers/adapters`

Allowed examples:

- an API route calls a chat service
- a service calls a retrieval provider
- a service calls a model adapter

Forbidden examples:

- providers importing route handlers
- adapters depending on business services
- route handlers embedding third-party API logic directly

## External Tool Integration

All third-party tools must be isolated behind dedicated backend adapters.

Examples:

- `firecrawl` access belongs in a provider or adapter layer
- `context7` access belongs in a provider or adapter layer
- future search or vector backends follow the same pattern

Business logic must consume internal interfaces, not vendor SDKs spread throughout the codebase.

## Request Flow

The intended v1 request flow is:

1. frontend sends a chat request to the backend
2. backend validates the input
3. backend decides whether retrieval or external tools are needed
4. backend gathers source context from official docs and approved tools
5. backend invokes the model with curated context
6. backend returns answer text plus source metadata
7. frontend renders the answer and citations

## API Conventions

V1 should use a simple `RESTful API`.

Expected baseline endpoints:

- `POST /chat`
- `POST /retrieve` for retrieval debugging or inspection
- `GET /health`

Streaming is not required in the baseline, but the service contract should leave room for `SSE` later.

## Structural Maintenance

- If a module starts to mix orchestration and vendor-specific code, split it.
- If a dependency violates direction rules, fix the dependency instead of documenting the exception.
- If a new subsystem cannot fit this layering, document the new boundary before implementing it.
