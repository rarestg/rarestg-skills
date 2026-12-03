# Graphify Review Templates

Load this when writing the review docs, briefing investigators, or writing and
reviewing plans. The evidence standard and verdicts are in `SKILL.md`.

## Review docs

- `index.md`: read order, generated graph artifacts, and what each doc covers.
- `overview.md`: run snapshot, graph size, filter rules, useful commands, top
  findings, and immediate interpretation.
- `god-nodes.md`: high-degree nodes, source paths, why each is central, and
  whether it is healthy, risky, fixture noise, or artifact.
- `surprising-connections.md`: each surprising edge, why it exists, how it is
  wired today, verdict, and possible fix.
- `question-answers.md`: concise answers to generated questions, grouped by
  subsystem when useful.
- `graph-shape-findings.md`: topology anomalies, bridge nodes, stragglers,
  artifacts, and watchpoints.

Each finding records graph evidence, source evidence, current behavior, why the
connection exists, verdict, and recommended action. Name or link generated
artifacts instead of pasting large graph output.

## Investigator brief

```text
Read the graph review docs and inspect source for the assigned finding.
Answer in concise terms. Explain why the graph connected these nodes, how the
code is wired today, whether the connection is good, neutral, bad, artifact, or
watchpoint, and what long-term change is warranted if any. Use source evidence.
Return: concise answer, source paths and symbols, verdict, risk or opportunity,
and recommended action.
```

## Synthesis brief

```text
Read the curated graph review docs. Return the top 3 architecture cleanup
opportunities. For each, explain the signal, whether it is source-validated or
graph noise, expected code impact, deletion test, smallest durable refactor,
and verification commands. Prefer high-leverage changes over broad rewrites.
```

When more than one independent synthesis exists, compare the overlap. Prefer
opportunities that:

- remove duplicate policy
- deepen an existing good boundary
- reduce drift between similar flows
- simplify overloaded implementations
- delete code or consolidate behavior
- reduce cross-boundary ownership confusion
- make future features easier to add
- keep public APIs stable
- make tests more clearly express product contracts
- have clear verification

Do not create plans for graph artifacts, purely visual topology oddities,
one-off fixture noise, or speculative rewrites without source evidence.

## Plan template

```markdown
# Title

## Purpose

One paragraph describing the intended improvement.

## Current State

Short bullets naming the current modules, flows, and tests.

## Problem

Explain the architectural risk, not just code size.

## Plan

Small ordered steps. Preserve good public seams unless the evidence says
otherwise.

## Acceptance

Observable end state and deletion tests.

## Verification

Commands and source-search checks.
```

## Plan-review brief

```text
Review this refactor plan against the graph review docs and source. Find
ambiguity, missing acceptance criteria, overreach, and verification gaps.
Suggest concise edits only when they materially improve execution.
```

Accept review feedback only when it tightens scope, prevents ambiguity, or
catches missing validation.

## Failure modes

- Generic nodes create false cross-community bridges.
- Method labels lose receiver/type identity.
- Test setup helpers become god nodes.
- Archived plans look like current architecture.
- Docs/tooling metadata gets mistaken for product coupling.
- Visual layout physics creates fake stragglers.
- Semantic search over-ranks docs because the query is too broad.
- Investigators return unsupported speculation.
- Refactor plans optimize graph aesthetics instead of codebase maintainability.
