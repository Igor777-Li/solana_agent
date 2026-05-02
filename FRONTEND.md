# FRONTEND

This document defines frontend-specific conventions for `apps/web`.

## Stack

- `Next.js`
- `TypeScript`
- `Tailwind CSS`
- `ESLint`
- `Prettier`

## Frontend Goals

- Keep the UI clean, minimal, and readable.
- Optimize for learning and trust, not visual noise.
- Make citations, answer structure, and model state easy to understand.

## Layering Rules

Frontend code should follow:

`routes/pages -> features -> shared`

### Routes or pages

- assemble screen-level behavior
- own URL-level concerns
- do not contain reusable business logic

### Features

- implement domain behavior such as chat input, answer rendering, source cards, or retrieval inspection
- may compose shared components and utilities
- should stay focused on one user-facing capability

### Shared

- hold UI primitives, generic hooks, formatting helpers, and non-domain utilities
- must not import feature modules or route logic

## Data Fetching

- The frontend talks only to backend APIs.
- The frontend must not call Firecrawl, Context7, model providers, or other secret-backed services directly.
- Route-level or feature-level data access should go through thin client utilities, not ad hoc fetch logic repeated across components.

## UI Principles

- Prefer a simple layout with strong hierarchy over dashboard clutter.
- Surface answer citations near the answer, not buried in a separate screen.
- Make loading, empty, and error states explicit.
- Keep forms and interactions keyboard-friendly.
- Do not hide important system state behind decorative UI.

## Component Boundaries

- Prefer small presentational components over monolithic page files.
- Extract shared patterns when they appear repeatedly.
- Avoid deep prop drilling by reorganizing feature boundaries before introducing unnecessary global state.

## Styling Guidelines

- Use Tailwind intentionally; avoid long unreadable class blobs when a component abstraction would be clearer.
- Reuse shared design tokens and layout patterns once they exist.
- Favor a restrained visual language that supports trust and readability.

## Frontend Maintenance

- Remove dead components promptly.
- If the same fetch or render pattern appears multiple times, centralize it.
- Keep page files thin and move reusable behavior into feature modules.
- Treat `ESLint` warnings that indicate architectural drift or unsafe patterns as issues to fix, not noise to suppress by default.
