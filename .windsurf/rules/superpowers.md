---
trigger: always_on
description: Bootstraps the obra/superpowers skill framework for this workspace. Forces the agent to consult skills before responding.
---

# Superpowers (obra/superpowers) — Windsurf Adapter

The `obra/superpowers` skill library is installed locally at:

```
/home/igor/.superpowers/
```

Skills live in `/home/igor/.superpowers/skills/<skill-name>/SKILL.md`. Reference assets and sub-files may exist alongside each `SKILL.md`.

## Hard Rule (from using-superpowers)

If there is even a 1% chance a skill applies to the current task, you MUST load and follow that skill BEFORE producing any response, including clarifying questions. This overrides default behavior, but the user's explicit instructions and the workspace `AGENTS.md` always take precedence.

## How to "invoke" a skill in Windsurf

Windsurf has no native `Skill` tool, so emulate it as follows:

1. Decide which skill(s) might apply by name (see catalog below).
2. Use the `read_file` tool to read `/home/igor/.superpowers/skills/<name>/SKILL.md` — and any referenced sub-files.
3. Announce in chat: `Using <skill> to <purpose>`.
4. If the skill contains a checklist, create a `todo_list` with one item per checklist entry and keep exactly one `in_progress` at a time.
5. Follow the skill's instructions exactly. Rigid skills (TDD, debugging) are non-negotiable; flexible ones may be adapted.

Never paraphrase a skill from memory — always re-read the current `SKILL.md` since they evolve.

## Skill Priority

1. Process skills first: `brainstorming`, `systematic-debugging`, `test-driven-development`.
2. Implementation/workflow skills second: everything else.
3. "Let's build X" → start with `brainstorming`. "Fix this bug" → start with `systematic-debugging`.

## Skill Catalog (local copy)

Process / methodology:
- `brainstorming` — required before planning any new feature.
- `systematic-debugging` — required before attempting any fix.
- `test-driven-development` — required when writing/changing logic.
- `verification-before-completion` — required before declaring a task done.
- `writing-plans` — for multi-step work.
- `executing-plans` — when working through a written plan.

Code review / collaboration:
- `requesting-code-review`
- `receiving-code-review`
- `finishing-a-development-branch`

Multi-agent / advanced:
- `subagent-driven-development`
- `dispatching-parallel-agents`
- `using-git-worktrees`
- `writing-skills`

Bootstrap:
- `using-superpowers` — read this if confused about how the framework operates.

## Red-flag thoughts that mean STOP and check skills

"This is just a simple question", "let me explore the codebase first", "I'll just do this one thing first", "the skill is overkill", "I remember this skill". Any of these → load the relevant `SKILL.md` from disk before acting.

## Updating

To pull the latest skills:

```bash
wsl -d Ubuntu -- bash -lc "git -C ~/.superpowers pull --ff-only"
```
