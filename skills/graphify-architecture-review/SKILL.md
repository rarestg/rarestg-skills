---
name: graphify-architecture-review
description: >-
  Run a full Graphify-led architecture review of a codebase: build a semantic
  graph, filter noise, validate graph claims against source, and turn the
  strongest findings into refactor plans. Use when asked to review repo
  architecture, god nodes, surprising edges, topology, module boundaries, or
  graph-derived refactor opportunities. Not for ad hoc "where/how is X"
  questions or for just building or querying a graph; Graphify's own skill
  covers those.
allowed-tools: Bash, Read, Glob, Grep, Write, Edit, Agent
argument-hint: '<repo path or scoped subtree>'
---

# Graphify-Led Architecture Review

Turn a codebase graph into source-validated architecture findings and a small
set of refactor plans. Graph output is a lead generator, not proof: every claim
you keep has been checked against source.

## Done when

- Every report finding (god nodes, surprising connections, hyperedges,
  ambiguous edges, suggested questions, topology anomalies) has a verdict or an
  explicit deferral.
- High-value questions are source-validated.
- Weak topology findings are downranked, or promoted with evidence.
- The strongest opportunities are captured as plans, and no new
  source-validated opportunity outranks the current plan set.
- The quality gates below pass.

## Evidence standard

A finding is source-validated only when it names the graph node, edge, or
community evidence, the source file and symbol, current behavior, why the
connection exists, a verdict, and an action.

Verdicts: `good` (intentional architecture worth preserving), `neutral` (real,
acceptable tradeoff), `bad` (drift, duplication, or misplaced policy),
`artifact` (graph, extraction, test, or doc noise), `watchpoint` (not worth
changing now; track if the area grows).

If graph and source disagree, trust source and mark the graph finding as an
artifact or ambiguity. Treat topology as triage: don't infer architecture from
visual position (HTML layout is physics-generated), filter `contains` edges and
generic labels before judging boundaries, and check stragglers, bridge nodes,
and community boundaries in source. Classify shape findings as real boundary,
watchpoint, fixture noise, file-node artifact, generic-label artifact, or not
actionable.

## Build the graph

Read repo guidance and architecture docs first. Record the snapshot the
findings belong to: repo path or subtree, branch, commit SHA, date, Graphify
version (`graph.graphify_version` in `graph.json`), included and excluded
paths, and whether tests, docs, archived plans, examples, and sample data are
in the corpus.

- Exclude generated, vendor, build, binary, and raw-log paths. Include tests by
  default, but classify fixture hubs apart from product architecture. Include
  historical docs only when they explain current architecture, labeled current,
  deferred, archived, or tooling-only.
- Build with Graphify's own entry point: its assistant skill (`/graphify <path>`
  in Claude Code, `$graphify` in Codex) or, headless, `graphify extract <path>`
  then `graphify cluster-only <path>` (extract alone writes only `graph.json`;
  cluster-only adds `GRAPH_REPORT.md` and `graph.html`). Scope with
  `.graphifyignore` or `--exclude` rather than hand-built extraction chunks.
- Keep `graphify-out/` and `.graphify_*` ignored by git and by semantic search
  unless the user wants the artifacts versioned.
- Stop and report if the graph is empty or extraction reports failures for more
  than half its units.

## Filter noise before interpreting

Use Graphify's filters first: `graphify god-nodes --exclude-hubs <percentile>`,
`graphify cluster-only <path> --exclude-hubs <percentile>`, and
`graphify query ... --no-tests --exclude '<regex>'`. When those aren't enough,
filter a copy of `graph.json` and rerun `graphify cluster-only` on it with
`--graph`.

- Default noise: `.new()`, `.default()`, `.drop()`, `.clone()`, `.from()`,
  `.into()`.
- Suspicious but not automatically noise: `main()`, `run()`, `.load()`,
  `.open()`, `.save()`, `.build()`, `.parse()`. They may be entrypoints or
  domain methods, depending on receiver and repo shape.
- Prefer normalizing to `Type::method()` or `receiver.method()` over deletion.
  Remove unresolved generic nodes and their inferred call edges; keep short
  domain-specific methods.
- Don't drop tests wholesale. Downweight fixture hubs, generated DTO leaves,
  file nodes, and setup helpers.
- Record every filter rule in the review docs so readers know what signal was
  removed.

## Investigate

Work through every section of `GRAPH_REPORT.md` and label communities in plain
domain language. Use Graphify for discovery:

```sh
graphify explain "<node>" --graph graphify-out/graph.json
graphify path "<node-a>" "<node-b>" --graph graphify-out/graph.json
graphify query "<question>" --graph graphify-out/graph.json --budget 2000
graphify query "<question>" --dfs --graph graphify-out/graph.json --budget 2000
```

Then rewrite each graph result as a behavioral source question ("where does
this behavior happen, and which module owns it?") and search the likely owner
path, with semantic search if available, otherwise `rg`. Open the source and
tests before accepting an edge, and prefer scoped searches over repo-wide ones.

Bounded questions (one god node, one surprising edge, one subsystem's
generated questions, synthesis of top opportunities, review of one plan) can go
to parallel investigators when you have them. Give each the exact files or
docs, one question, and the required output shape. You keep final acceptance:
you merge answers, discard claims that don't hold up in source, and decide
which findings become plans.

Where durable docs go and which plans to keep are minor calls: use the repo's
docs location or an ignored scratch folder, say which, and continue. If another
agent invoked you and a question would materially change the approach (scope,
target subtree), stop and make it your final message: numbered questions with
options and your recommendation, ending with a `QUESTIONS:` block. The invoker
answers by resuming your thread. Only when nobody can answer, assume, continue,
and flag the assumption in the result.

## Outputs

A concise review corpus, started early and used as input for planning:
`index.md`, `overview.md`, `god-nodes.md`, `surprising-connections.md`,
`question-answers.md`, `graph-shape-findings.md`, and one refactor plan per
source-validated opportunity. Use the repo's planning format if it has one.

Worth keeping: curated findings, decisions, plans, and graph-shape analysis
that holds source-validated findings or watchpoints. Generated graph artifacts
stay uncommitted unless the user asks. Commit only when the user asks or the
repo's rules say so.

Read [references/templates.md](references/templates.md) when writing the review
docs, briefing investigators, or writing and reviewing plans.

## Quality gates

- The graph has nonzero nodes and edges, and `graph.json`, `GRAPH_REPORT.md`,
  and `graph.html` exist; extraction failures are under half; community labels
  are readable.
- Generated artifacts are ignored or intentionally versioned.
- Every strong claim has graph and source evidence; every generic-node bridge is
  filtered or classified; every surprising edge has a verdict; every generated
  question has an answer or an explicit deferral; no topology claim rests on
  visual layout alone.
- Every plan has purpose, current state, problem, plan, acceptance, and
  verification, plus a deletion or simplification test, and plan-review
  feedback has been considered.
- Tracked docs pass the repo's lint.

```sh
jq -e '(.nodes | length) > 0 and (.links | length) > 0' graphify-out/graph.json
test -s graphify-out/GRAPH_REPORT.md && test -s graphify-out/graph.html
git check-ignore graphify-out/graph.json
```
