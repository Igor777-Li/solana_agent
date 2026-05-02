# AGENTS.md

This file is the primary collaboration entrypoint for both humans and AI agents.

## Project Baseline

- Product: Solana learning and development Q&A assistant
- Frontend: `Next.js` + `TypeScript` + `Tailwind CSS`
- Backend: `Python` + `FastAPI`
- Code quality: frontend `ESLint` + `Prettier`, backend `ruff` + `black`
- Repo shape: single repository with `apps/web` and `apps/api`
- API style: `RESTful API` for v1, with room for `SSE` later
- Model strategy: local `gemma3:4b` by default, external tools and retrieval orchestrated server-side

## Repo Layout

```text
/
  AGENTS.md
  README.md
  ARCHITECTURE.md
  FRONTEND.md
  SECURITY.md
  CODESTYLE.md
  apps/
    web/
    api/
  docs/
```

## Hard Rules

- All sensitive integrations must run on the backend. The browser must not call authenticated third-party tools directly.
- Dependency direction must remain one-way only.
- Frontend layering: routes/pages -> features -> shared UI/utilities.
- Backend layering: route handlers -> services -> providers/adapters.
- External tools such as Firecrawl and Context7 must be wrapped behind provider or adapter modules.
- Business logic must not scatter direct third-party API calls across the codebase.
- Repeated logic must be reviewed on the second occurrence and extracted before a third copy exists.
- Keep governance docs at the repository root and update them when architectural constraints change.

## How To Use This Repository

- Start with [README.md](/home/igor/llm/solana_agent/README.md) for project background and quick orientation.
- Read [ARCHITECTURE.md](/home/igor/llm/solana_agent/ARCHITECTURE.md) before adding modules, APIs, or tool integrations.
- Read [FRONTEND.md](/home/igor/llm/solana_agent/FRONTEND.md) before changing UI structure, routing, or client data flow.
- Read [SECURITY.md](/home/igor/llm/solana_agent/SECURITY.md) before handling secrets, external APIs, or user input.
- Read [CODESTYLE.md](/home/igor/llm/solana_agent/CODESTYLE.md) before adding files, abstractions, tests, or refactors.

## Agent Workflow

- Prefer small, focused changes that preserve module boundaries.
- Check whether a new dependency crosses a forbidden layer before adding it.
- When introducing a new external capability, define its backend interface first and keep the implementation behind an adapter.
- If code duplication or oversized modules appear, refactor early instead of normalizing drift.
- If a change invalidates any rule in these docs, update the relevant doc in the same change.
