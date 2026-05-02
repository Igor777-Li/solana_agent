# Solana Agent

Solana Agent is a learning-first Q&A assistant for Solana development. The goal is to combine a lightweight frontend, a Python AI backend, official Solana knowledge sources, and selective web retrieval so a small base model can answer reliably enough to be useful.

## Background

This project is aimed at a beginner-first workflow:

- explain Solana concepts clearly
- provide minimal runnable examples
- point to trustworthy source material
- reduce hallucinations with retrieval and tool support

The current baseline favors correctness and maintainability over platform complexity.

## V1 Scope

V1 is a single-user oriented application with:

- a clean web chat interface
- a backend `RESTful API`
- server-side orchestration for retrieval and tools
- local `gemma3:4b` as the default model
- official-document-first answer grounding

Out of scope for the baseline:

- public multi-tenant product concerns
- heavy workflow automation
- direct browser access to secret-backed tools

## Tech Stack

- Frontend: `Next.js`, `TypeScript`, `Tailwind CSS`
- Backend: `Python`, `FastAPI`
- AI runtime: local-first model strategy with optional stronger fallback later
- Tooling: backend-managed retrieval, MCP-compatible integrations, and web context tools
- Code quality: frontend uses `ESLint` + `Prettier`, backend uses `ruff` + `black`

## Repository Layout

```text
/
  apps/
    web/   # Next.js frontend
    api/   # FastAPI backend
  docs/    # future specs, ADRs, plans, notes
```

## Documentation Map

- [AGENTS.md](/home/igor/llm/solana_agent/AGENTS.md): project entrypoint and hard collaboration rules
- [ARCHITECTURE.md](/home/igor/llm/solana_agent/ARCHITECTURE.md): system boundaries and dependency rules
- [FRONTEND.md](/home/igor/llm/solana_agent/FRONTEND.md): frontend conventions and UI structure
- [SECURITY.md](/home/igor/llm/solana_agent/SECURITY.md): security ownership and secret handling
- [CODESTYLE.md](/home/igor/llm/solana_agent/CODESTYLE.md): coding standards, testing expectations, duplication rules

## Quick Start

The repository is currently in documentation-baseline mode. Implementation should follow this order:

1. scaffold `apps/web` and `apps/api`
2. establish API contracts and backend boundaries
3. build retrieval and tool adapters on the backend
4. connect the frontend to backend APIs only

## Working Principles

- Official documentation first, broad search second.
- Backend owns secrets, tool orchestration, and retrieval.
- Keep dependencies one-way and modules replaceable.
- Refactor before duplication turns into structure.
