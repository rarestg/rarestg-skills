---
name: execplan
description: >-
  Write, or resume and execute, a self-contained execution plan (ExecPlan)
  checked into the repo for complex, multi-step work. Use when asked to plan a
  large feature, significant refactor, or multi-hour implementation ("write a
  plan", "create an execplan", "plan this out", "design before building"), or
  to continue an existing plan file. Skip for small, well-understood changes,
  and for the harness's own plan mode when the user doesn't want a plan file.
allowed-tools: Bash, Read, Glob, Grep, Write, Edit
argument-hint: '[task description or path to existing plan]'
---

# ExecPlan

An ExecPlan is a self-contained, living design document that guides a stateless
agent (or novice human) through a complex implementation end-to-end. It replaces
vague task descriptions with concrete, verifiable steps. The bar: a fresh agent
with zero prior context reads the plan top-to-bottom and produces a working,
observable result.

## When to use

Use an ExecPlan when work spans multiple files, requires research, has
significant unknowns, or would take more than a focused session to complete.
For small, well-understood changes, skip the plan and just do the work.

## File organization

One plan per file, in `plans/` at the repo root unless the repo already keeps
plans elsewhere (check AGENTS.md or CLAUDE.md). Name files descriptively:
`plans/add-webhook-support.md`, `plans/migrate-to-v2-api.md`.

Plans are independent. If one depends on another, reference it by path rather
than duplicating its content. Completed plans stay checked in as a record of
how the codebase reached its current state.

## Workflow

### 1. Research first

Read relevant code, docs, configs, tests, and CI before writing anything.
Understand the current state well enough to explain it to someone who knows
nothing about the repo.

When resuming an existing plan, read it in full, check Progress against the
actual repo state, and continue from the first unfinished item.

### 2. Write the plan

Follow the skeleton below. Start from it and flesh out sections as you
research. Every section exists for a reason.

Before presenting it, reread it as a fresh agent would: paths exist (or are
marked as new), commands are runnable, and every milestone has an observable
check.

### 3. Review before executing

If the user asked for a plan to review, or the work is risky or ambiguous,
present it and wait for approval. Without that approval, the plan is the
deliverable: stop there, even if nobody is around to answer. If they asked you
to plan and build, keep going.

If another agent invoked you (a subagent, or a headless `claude -p`,
`codex exec`, or `agy` run), that agent is the one who approves. When an open
decision would materially change the approach, or approval is needed and not
given, stop and make it your final message: numbered questions with options
and your recommendation, ending with a `QUESTIONS:` block; the invoker answers
by resuming your thread. Once execution is authorized, record minor calls as
assumptions in the Decision Log and continue; only when nobody at all can
answer, continue on stated assumptions and flag them in your result.

### 4. Execute from the plan

Work through milestones sequentially. At every stopping point:

- Update Progress with what was done and what remains
- Record surprises and decisions in their sections
- Keep the plan in the same change as the code it describes (include it in
  any commit you make)

### 5. Keep it alive

The plan is a living document. When you discover something, change course, or
finish a milestone, update the plan immediately. A stale plan misleads the
next agent that picks it up.

## Core principles

- **Self-contained**: A fresh agent with only the plan and the repo must be
  able to succeed. Reference in-repo files by path; embed what lives outside
  the repo or may disappear (chat decisions, web pages, ticket text). State
  the assumptions you rely on.
- **Outcome-focused**: State what someone can do after the change that they
  couldn't before, and how to verify it.
- **Intent over incidental how**: Explain the why, be concrete about the what,
  and leave incidental how to the implementer.
- **Novice-guiding**: Name files by full repo-relative path, define jargon on
  first use, show exact commands with working directory and expected output.
- **Verifiable**: Every milestone has observable acceptance criteria. Phrase as
  behavior ("GET /health returns 200 OK"), not internals ("added HealthCheck
  struct").
- **Idempotent**: Steps should be safe to re-run. If a step is risky, describe
  recovery.

## Skeleton

Use the following structure. Omit sections only if genuinely irrelevant.

    # <Short, action-oriented title>

    Living document. Progress, Surprises & Discoveries, Decision Log, and
    Outcomes must be kept current as work proceeds.

    ## Purpose

    What someone gains after this change and how they can see it working.
    A few sentences, user-perspective.

    ## Progress

    - [x] (2025-10-01 13:00Z) Completed step
    - [ ] Incomplete step
    - [ ] Partially done (completed: X; remaining: Y)

    Update at every stopping point. Use timestamps to track pace.

    ## Context and Orientation

    Current state as if the reader knows nothing. Key files and modules by
    full path. Define non-obvious terms. Do not reference prior plans unless
    they are checked into the repo.

    ## Plan of Work

    Sequence of edits in prose. For each: file path, location (function or
    module), and what changes. Concrete and minimal.

    ## Milestones

    Break work into independently verifiable chunks. For each milestone:
    scope, what exists at the end that didn't before, commands to run,
    expected results.

    When unknowns are significant, include prototyping milestones that
    validate feasibility before committing to a full implementation.
    Label these clearly and state criteria for promoting or discarding.

    ## Validation and Acceptance

    How to exercise the system and what to observe. Exact test commands
    and expected results. Show inputs and outputs so a novice can tell
    success from failure.

    ## Surprises & Discoveries

    Unexpected behaviors, bugs, performance tradeoffs, or insights found
    during implementation. Include concise evidence (test output is ideal).

    ## Decision Log

    - Decision: ...
      Rationale: ...
      Date: ...

    ## Outcomes & Retrospective

    What was achieved, what remains, lessons learned. Written at major
    milestones and at completion.
