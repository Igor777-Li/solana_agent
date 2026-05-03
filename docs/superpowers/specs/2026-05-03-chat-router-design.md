# Chat Router Design

## Summary

This document defines the next-stage backend orchestration change for Solana Agent: introduce a hybrid chat router that decides whether a user turn should be answered directly, answered with retrieval, clarified first, or routed into a reserved future tool branch.

This phase does not implement real tools. It creates a stable routing boundary so retrieval and future tool execution remain explicit, testable, and aligned with the repository architecture rules.

## Goals

- Stop treating retrieval as a fixed step on every chat turn.
- Add a controlled clarify path for ambiguous user requests.
- Preserve existing short-term memory and summarization behavior.
- Leave a stable graph branch for future tool execution without implementing real tool calls yet.
- Keep backend dependencies aligned with `routes -> services -> providers/adapters`.

## Non-Goals

- Implement real Firecrawl, Context7, RPC, or other external tool calls.
- Build a full autonomous planner.
- Add frontend workflow changes beyond consuming the existing chat reply shape.
- Redesign retrieval quality, chunking, or ranking in this phase except where needed for routing fallback.

## Problem Statement

The current backend flow is effectively fixed:

`summarize -> retrieve_context -> generate_answer`

That creates three problems:

1. Retrieval runs even when the user is clearly asking a local follow-up that can be answered from thread context.
2. Ambiguous questions are likely to be answered directly instead of being clarified.
3. Future tool support has no explicit orchestration boundary and would likely be bolted onto the existing fixed flow.

For this project, the backend is expected to own orchestration decisions, not just provide isolated capabilities. The next architectural step is therefore a routing layer.

## Recommended Approach

Use a hybrid router:

- A rule layer handles high-confidence cases first.
- A lightweight model-based classifier handles gray-area cases.
- Fallback behavior prefers retrieval over direct answering when confidence is low.

This approach is preferred over a pure rule-based router because Solana questions contain many gray cases, and preferred over a pure model router because the baseline model strategy is local-first and should remain debuggable and bounded.

## Routing Outcomes

The router returns one of four outcomes:

- `direct_answer`
- `retrieve_answer`
- `clarify_user`
- `tool_reserved`

### `direct_answer`

Use when the turn is a clear continuation of the current thread and does not require external grounding.

Typical examples:

- "Give me another example."
- "Rewrite that in TypeScript."
- "Show the Anchor version."

### `retrieve_answer`

Use when the turn likely needs grounding from official docs or curated knowledge sources.

Typical examples:

- API details
- account model explanations
- framework constraints
- best-practice or limitation questions
- version-sensitive questions

### `clarify_user`

Use when the request is too ambiguous to answer safely.

Typical examples:

- unresolved pronouns
- missing subject
- too-short "why/this/that/how" turns where the thread does not uniquely resolve the meaning

### `tool_reserved`

Use when the user intent points toward dynamic external capabilities, but the current implementation does not yet execute real tools.

Typical examples:

- latest network status
- read live account state
- fetch newest external docs page

In this phase, `tool_reserved` remains a first-class route value but degrades safely instead of executing a real tool.

## Graph Design

The chat graph should evolve from a fixed sequence into a routed sequence.

Current shape:

`START -> summarize -> retrieve_context -> generate_answer -> END`

Target shape:

`START -> summarize -> route_question -> [clarify_question | retrieve_context | tool_stub | generate_answer] -> END`

Expected branch behavior:

- `clarify_question -> END`
- `retrieve_context -> generate_answer -> END`
- `tool_stub -> generate_answer` or `tool_stub -> retrieve_context -> generate_answer`
- `generate_answer -> END` for direct-answer turns

This preserves summarization while making retrieval conditional and reserving a stable place for future tools.

## Module Boundaries

### Graph state

Extend `app/graph/state.py` with routing-oriented fields:

- `route`
- `route_reason`
- `route_confidence`
- `needs_retrieval`
- `needs_clarification`
- `clarifying_question`
- `retrieved_context`
- `sources`

The graph remains the orchestration shell. It should not embed vendor-specific routing logic.

### Graph nodes

Add or adjust nodes in `app/graph/nodes.py`:

- `RouteQuestionNode`
- `ClarifyQuestionNode`
- `ToolStubNode`
- `RetrieveContextNode` updated to run only when selected
- `GenerateAnswerNode` updated to support both direct and retrieval-backed replies

Node responsibilities:

- route node: request a route decision and write route state
- clarify node: produce a user-facing clarification reply
- tool stub node: preserve branch shape and perform safe degradation
- retrieval node: gather context only when routing requires it
- answer node: generate final answer from history with or without retrieved context

### Services

Add a dedicated routing service:

- `app/services/router_service.py`

This service owns route decision logic and combines:

- rule-based heuristics
- optional model-based classification
- fallback policy

This keeps business logic out of routes and prevents graph nodes from becoming large decision blobs.

### Providers

If model-based routing is used, expose it via a provider boundary such as:

- `app/providers/router_model.py`

The provider may use the same local model family or a smaller classification-oriented configuration, but the service must depend on an internal protocol rather than a raw vendor implementation.

## Hybrid Routing Logic

### Rule layer

The rule layer should handle only high-confidence cases.

Recommended initial rules:

- Route to `clarify_user` when the message is too short or under-specified and thread history does not resolve the reference.
- Route to `direct_answer` when the message is a clear local follow-up and recent thread context likely contains the answer target.
- Route to `retrieve_answer` when the message clearly asks for documentation, API semantics, framework details, constraints, limits, or best practices.
- Route to `tool_reserved` when the message clearly asks for live external state or latest external information.

Rules should remain narrow and explicit. If a case is not high confidence, it should fall through to the model classifier.

### Model classifier

The classifier should produce a structured result:

- `route`
- `confidence`
- `reason`
- `clarifying_question` optional

The classifier is not responsible for answering the user question. It is responsible only for selecting the route and optionally proposing a clarification question.

### Fallback policy

Fallback behavior should be conservative:

- If rule confidence is high, trust the rule result.
- If rules do not decide, call the classifier.
- If classifier confidence is low, choose `retrieve_answer`.
- If classifier returns `tool_reserved`, degrade safely in this phase.
- If classifier returns `clarify_user` without a usable clarifying question, use a template-based clarify response.

The core principle is that false direct answers are worse than unnecessary retrieval for this product.

## Clarification Strategy

Clarification should narrow ambiguity instead of asking generic follow-up questions.

Good clarification prompts should:

- point at the ambiguous term or missing subject
- offer 2-3 likely interpretations when possible
- ask whether the user wants explanation, code, or debugging help when intent is broad

Examples:

- "Are you asking about PDA derivation, program accounts, or associated token accounts?"
- "Do you want an Anchor example or a `@solana/web3.js` example?"
- "Is this a concept explanation, a code example, or an error diagnosis?"

Avoid empty clarifications such as "Can you be more specific?"

## Tool Stub Behavior

The reserved tool branch exists to stabilize the architecture before real tools are added.

In this phase, `ToolStubNode` should do one of the following:

- record that a tool-oriented route was requested and degrade to retrieval if retrieval can still help
- return a conservative answer that the current system cannot yet verify live external state

The exact fallback can depend on the request type, but it must remain explicit and predictable.

## Answer Generation Strategy

Answer generation should behave differently by route:

- `direct_answer`: answer from history and memory without pretending to have retrieved sources
- `retrieve_answer`: answer using retrieved context and include sources
- `clarify_user`: do not answer the original question; return the clarification prompt
- `tool_reserved`: return the degraded path outcome for this phase

This keeps citations meaningful instead of attaching them mechanically to every turn.

## API Contract Impact

This phase should avoid breaking the existing `POST /chat` contract.

The current response model can remain the same if clarification is returned as normal assistant text. If a future frontend needs route-aware rendering, route metadata can be introduced later in a backward-compatible way.

For this phase, route metadata is primarily internal and debug-oriented.

## Debugging And Observability

Add route visibility to backend debugging paths so developers can inspect:

- chosen route
- route reason
- route confidence
- whether retrieval ran
- whether a clarification path was taken

This is important because the router introduces behavior changes that need explanation during tuning.

## Testing Strategy

Add focused tests around the routing boundary rather than only full chat snapshots.

Recommended test areas:

- rule routing for clear follow-up turns
- rule routing for clearly ambiguous turns
- rule routing for clearly retrieval-heavy turns
- fallback to classifier for gray cases
- fallback to retrieval when classifier confidence is low
- graph branch execution for direct, retrieve, and clarify paths
- tool-reserved degradation behavior

At minimum, maintain a small route fixture set of around 20 representative Solana questions.

## Acceptance Criteria

This phase is complete when the following are true:

- retrieval no longer runs on every user turn
- clear thread-local follow-up questions can bypass retrieval
- ambiguous questions can return clarification instead of speculative answers
- documentation-oriented questions still return retrieval-backed answers with sources
- the graph contains an explicit reserved branch for future tools
- routing logic lives behind backend service/provider boundaries rather than inside routes or vendor calls

## Risks

- Overly broad rules may hide classifier value and become hard to maintain.
- An unstable classifier may oscillate between direct and retrieval paths for similar prompts.
- Weak clarification prompts may frustrate users if they are too generic.
- Premature exposure of route metadata to the frontend may create UI coupling before the behavior settles.

## Mitigations

- Keep initial rules narrow and high confidence only.
- Bias low-confidence cases toward retrieval.
- Start with a small fixed evaluation set and expand it from real failures.
- Keep route metadata internal until behavior stabilizes.

## Implementation Sequence

Recommended implementation order:

1. extend graph state with route fields
2. add `RouterService` interface and basic result schema
3. implement rule-based routing
4. add `RouteQuestionNode` and conditional graph edges
5. add `ClarifyQuestionNode`
6. make retrieval conditional
7. add model-based classifier provider and hybrid fallback
8. add debug visibility and route-focused tests
9. add `ToolStubNode` as a reserved branch if not included earlier

This sequence keeps the system working after each step while minimizing simultaneous moving parts.
