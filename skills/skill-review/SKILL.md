---
name: skill-review
description: >-
  Review or audit an agent skill for quality, portability, completeness, and
  correctness: whether it captures a repeatable workflow, has clear name and
  description metadata, stays lean, uses current instruction style, and places
  scripts, references, and assets only where useful. Use when asked to review,
  check, or audit a skill, or as the final check after writing one. Not for
  writing or editing a skill (use make-a-new-skill).
---

# Skill Review

Review a skill for practical usefulness, portability, and clarity. Propose
improvements only if genuinely needed. Bias toward leaving things alone. A
short, focused skill is better than a comprehensive one that wastes tokens.

## Portable Baseline

A portable skill is a directory with:

- `SKILL.md` containing YAML frontmatter and Markdown instructions
- `name` and `description` in frontmatter
- optional `scripts/`, `references/`, and `assets/` when they earn their cost

Treat behavior-controlling frontmatter beyond `name` and `description` as
runtime-specific unless the target platform or open skill spec documents it.
Do not require platform-specific fields for a generic skill.

## Process

### 1. Read, state the intent, and check first principles

Read all files in the skill directory: `SKILL.md`, scripts, references, assets,
and platform metadata if present. Note the intended runtime only if the skill or
repo declares one; do not assume Claude, Codex, or another agent by default.
State in one sentence what problem the skill solves and for whom, and ground
the rest of the review in it. Then ask:

- Is this a repeatable workflow, lesson learned, tool pattern, or local rule?
- Is a skill the simplest useful way to preserve it?
- Does the skill add value beyond what an AI agent already knows?
- Could the same value be delivered with fewer instructions or files?

### 2. Review checklist

**Portable frontmatter:**

- Does `name` match the skill directory and use short lowercase hyphen-case?
- Is `description` specific about when to use the skill?
- Does `description` front-load key trigger words and scope boundaries?
- If extra frontmatter exists, is it documented for the target runtime or used
  only as portable metadata?
- Are platform-specific behavior fields intentional rather than cargo-culted?

**Body:**

- Is `SKILL.md` short enough to stay useful when loaded into context? As a rough
  ceiling, move detail to reference files before it approaches 500 lines.
- Does every paragraph justify its token cost?
- Are instructions concrete and actionable?
- Does it capture inputs, repeatable steps, decisions, gotchas, and expected
  output where those matter?
- Does it avoid generic advice an agent already knows?
- If files are referenced, is it clear when to load or use them?

**Instruction style:**

- Does it define the end state and a check to rerun (validator, test,
  command), rather than a step recipe where order doesn't matter?
- Are the few hard rules (destructive or shared actions, data loss, safety,
  review-only) marked and given a reason? Is the rest plain guidance, without
  MUST/NEVER/CRITICAL emphasis that current models apply too literally?
- Does it make the agent ask before routine local work (reading, tests,
  linters), or commit, push, or publish without being asked? Remove that.
- Does a blocking question step assume a human is there? When another agent
  invoked the run, that agent answers; minor calls should be stated
  assumptions.
- Do examples show output format rather than prescribe a process?
- Does `SKILL.md` summarize a reference file and then require reading it
  anyway?
- Could it clash with common host instructions (system prompt, `AGENTS.md`,
  `CLAUDE.md`)?
- Are CLI flags, model names, tool names, URLs, and versions current? Check
  with `--help` or the source when cheap, and label what was verified.

**Progressive disclosure:**

- Is `SKILL.md` doing too much?
- Should long schemas, examples, policies, or variant-specific details move to
  directly linked files under `references/`?
- Would a bundled script be more reliable than prose instructions? Use scripts
  when the agent would otherwise regenerate the same fragile code each time.

**Resources:**

- Scripts: are they necessary, and do they run? Run their tests or `--help`
  rather than judging from the source. Run the repo's skill validator if it has
  one.
- References: are they discoverable from `SKILL.md`, non-duplicative, and loaded
  only when useful?
- Assets: are they output materials or templates rather than prose docs?
- Are there auxiliary files that add clutter, such as extra READMEs, changelogs,
  quick references, or notes about how the skill was created?

**Wrapper scripts:**

- Is a script justified by fragility, repetition, parsing, side effects, or
  complex CLI/API usage?
- Would a wrapper reduce errors compared with prose instructions?
- Does the wrapper have a clear entry point, `--help`, input validation, stable
  output, and useful errors?
- Does it avoid hard-coded local paths, secrets, and hidden destructive
  behavior?
- Does it document its contract well enough to debug future upstream changes?

**Tests:**

- Do nontrivial wrappers have skill-local tests?
- Do tests use fixtures to preserve the input/output shape that once worked?
- Are default tests offline and deterministic?
- Are live integration tests gated behind an explicit opt-in?
- If a repo-level test command exists, can it discover and run the skill-local
  tests?

**Portability:**

- Does the skill avoid confusing skills with repo instructions such as
  `AGENTS.md`, custom prompts, slash commands, or plugin packaging?
- If the skill intentionally targets one runtime, does it say so clearly?
- If the skill is meant to be generic, can another agent use the core workflow
  from `SKILL.md` without relying on vendor-only fields?

### 3. Ask clarifying questions

Ask only when ambiguity would change the review: target runtime, intended users,
side effects, required outputs, or whether supporting files are available. For
minor calls, state the assumption and continue. If another agent invoked you (a
subagent, or a headless `claude -p`, `codex exec`, or `agy` run), it is the
one who answers: stop and make the question your final message, numbered, with
options and your recommendation, ending with a `QUESTIONS:` block. It answers
by resuming your thread. Only when nobody at all can answer, state the
assumption, continue, and flag it in the findings.

### 4. Present findings

Summarize:

1. The skill's purpose in one sentence.
2. What is working well.
3. Specific issues found, if any.
4. Proposed changes with rationale for each.

For issues, use severity labels:

- Must fix: portability, correctness, safety, or broken-file issues
- Should fix: clarity, trigger quality, or maintainability issues
- Optional: small wording or organization improvements

If no changes are needed, say "No changes recommended" and stop. Do not
manufacture improvements.

### 5. Apply changes only when asked

Do not edit, stage, commit, or push from a review request unless the user
explicitly asks for implementation.
