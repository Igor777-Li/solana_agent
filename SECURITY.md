# SECURITY

This document defines baseline security expectations for the repository.

## Security Ownership

- Browser: presentation and user interaction only
- Backend: validation, secrets, tool access, model access, and outbound integrations
- External services: accessed only through backend-controlled interfaces

## Secrets And Environment Variables

- API keys, tokens, and credentials must live in backend environment variables only.
- Secrets must never be committed to the repository.
- Frontend code must never embed secret values or direct secret-backed endpoints.
- Example placeholders may be documented, but real keys must remain out of version control.

## Third-Party Tool Access

- Firecrawl, Context7, and similar services must be called only from backend adapters or providers.
- The browser must never call these services directly.
- If a third-party tool requires authentication, the backend is the only allowed caller.

## Input And Output Handling

- Validate all external input at backend boundaries.
- Sanitize or constrain tool inputs before forwarding them to third-party services.
- Avoid returning raw internal errors to the browser.
- Normalize backend responses so the frontend receives stable, predictable shapes.

## Logging And Observability

- Never log secrets, tokens, or raw credentials.
- Redact sensitive request or response data when logging failures.
- Prefer structured logging so sensitive fields can be filtered systematically.

## Dependency And Supply Chain Hygiene

- Review new dependencies before adoption.
- Prefer well-maintained packages with clear ownership and active updates.
- Remove unused dependencies instead of letting them accumulate.
- Plan for regular dependency audits during implementation.

## Basic Abuse Resistance

- Design API boundaries with rate limiting in mind, even if enforcement is added later.
- Avoid unconstrained pass-through endpoints that expose arbitrary tool execution.
- Keep backend tool interfaces narrow and explicit.

## Security Maintenance

- Run periodic checks for committed secrets and unsafe configuration drift.
- Revisit security rules whenever a new external provider or deployment target is introduced.
