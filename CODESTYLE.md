# CODESTYLE

This document defines repository-wide code organization and maintenance expectations.

## General Principles

- Prefer clear, replaceable modules over clever abstractions.
- Keep files focused on one responsibility.
- Write code that makes dependency direction obvious.
- Add comments only when they explain intent or non-obvious behavior.

## Language Expectations

### Python

- Use type hints for public functions and service boundaries.
- Keep route handlers thin and move orchestration into services.
- Keep vendor-specific logic inside provider or adapter modules.

### TypeScript

- Prefer explicit types at component and API boundaries.
- Keep UI components focused and composable.
- Avoid mixing domain behavior with generic shared utilities.

## Naming And Structure

- Use names that reflect domain intent, not temporary implementation details.
- Keep directory structure aligned with architectural layers.
- Do not create catch-all modules that collect unrelated helpers.

## File Size And Complexity

- Split files before they become hard to scan or reason about.
- If a file grows because it serves multiple responsibilities, separate those responsibilities rather than adding regions or banners.

## Duplication Policy

- First occurrence: implement directly.
- Second occurrence: review whether the pattern is stable enough to extract.
- Before a third occurrence exists, extract shared behavior.

This is the repository's third-time rule. Repeated copy-paste is treated as technical debt, not harmless speed.

## Testing Expectations

- Add tests around business logic and integration boundaries as the codebase grows.
- Favor tests for services, adapters, and contract boundaries over fragile implementation-detail tests.
- When fixing a bug, prefer adding a regression test near the affected boundary.

## Formatting And Linting

- Standard frontend toolchain:
  - `ESLint` for TypeScript, React, and architectural rule checks
  - `Prettier` for formatting
- Standard backend toolchain:
  - `ruff` for linting, import cleanup, and a portion of auto-fixes
  - `black` for Python formatting
- Use stack-appropriate formatters and linters once the apps are scaffolded.
- Keep formatting automated and keep style debates out of review where tooling can decide.
- Do not rely on formatting tools to hide structural problems.

## Linter Expectations

- A linter is required for both frontend and backend code.
- Linters should run locally before commit and in CI once the project has CI.
- Lint errors should be treated as correctness or maintainability problems, not cosmetic warnings to ignore.
- Formatter output and linter rules should complement each other:
  - `Prettier` owns frontend formatting
  - `black` owns Python formatting
  - `ESLint` and `ruff` own rule enforcement and code-quality checks

## Maintenance And Refactoring

- Regularly scan for duplicate code, dead code, oversized modules, and direction violations.
- Refactor when structure starts to drift, not only when it breaks.
- If a refactor changes an architectural rule, update the governing docs in the same change.
