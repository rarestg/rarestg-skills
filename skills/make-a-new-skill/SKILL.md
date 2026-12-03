---
name: make-a-new-skill
description: >-
  Write or update a concise portable agent skill from a repeated workflow,
  lesson learned, SOP, tool pattern, or source notes. Use when asked to create a
  skill, write a SKILL.md, turn instructions into a skill, capture a reusable
  workflow, or rework an existing skill. Not for one-off facts, generic advice,
  or workflows that need no local guidance. To review a skill without editing
  it, use skill-review.
---

# Make a New Skill

A skill is a short, reusable SOP that helps an AI agent repeat a task well next
time. Make one when you finish something and think: "I learned a process here
that I will probably need again."

The goal is not to document everything. The goal is to capture the useful
decisions, shortcuts, tools, and gotchas so the next attempt is faster and
better.

## When to Make One

Make or update a skill when the work is:

- repeated or likely to recur
- multi-step enough that sequence matters
- easy to drift on in tone, format, or quality
- dependent on local conventions, tools, schemas, or examples
- valuable because of lessons learned during the last attempt

Do not make a skill for one-off facts, generic advice, or a workflow the agent
can already do reliably without local guidance.

## Before Writing

Collect two or three concrete user requests, source notes, or likely examples
of how the skill will be used. If there is only one, infer adjacent ones.

Ask only when the answer would change the skill's scope or safety; for minor
calls, state the assumption and continue. If another agent invoked you (a
subagent, or a headless `claude -p`, `codex exec`, or `agy` run), it is the
one who answers: stop and make the question your final message, numbered, with
options and your recommendation, ending with a `QUESTIONS:` block. It answers
by resuming your thread. Only when nobody at all can answer, state the
assumption, continue, and flag it in the result.

## What to Write

**Name:** short lowercase hyphen-case, matching the directory, ideally a verb
phrase (`write-client-proposals`, `clean-survey-data`).

**Description:** the trigger surface, the only part an agent sees before it
picks the skill. Say what task it handles, when to use it, phrases a user might
say, and when not to use it if misuse or overlap with another skill is likely.

Keep frontmatter portable: `name` and `description`. Treat behavior controls as
runtime-specific. Invocation policy, tool permissions, argument hints,
subagents, hooks, shell injection, and UI visibility vary between agents. Add
those fields only when the skill intentionally targets a runtime that documents
them.

For destructive workflows, use the target runtime's explicit-invocation,
permission, or policy mechanism. Do not treat a generic `SKILL.md` body as a
safety boundary.

**Body:** what done looks like, required inputs, decisions the agent must make
the same way each time, lessons and gotchas (often the most valuable part:
common mistakes, assumptions to check, local conventions, edge cases), and how
to check the result. Number steps only where order matters. Use only the
sections that help; no fixed template.

Match specificity to fragility: use prose when many approaches are valid, and
exact commands or scripts when the task is repetitive, fragile, or easy to get
wrong.

## Writing for Current Agents

- Say what done looks like and how to check it (a command, test, or validator);
  let the agent choose the path.
- Spend lines on local conventions and gotchas, not on what the agent knows.
- Mark the few hard rules (destructive or shared actions, data loss,
  review-only boundaries) and give each its reason. State everything else
  plainly; MUST/NEVER/CRITICAL emphasis makes current models apply a rule too
  literally or too cautiously.
- Don't make the agent ask before routine local work: reading, running tests,
  linters, formatters. Outward actions (commit, push, send, publish) happen only
  when the user asked or the repo's rules say so.
- Use examples to show output format. For process, describe the goal or ship a
  script with clear parameters; process examples narrow what the agent tries.

## Resources

Use one `SKILL.md` by default. Add bundled files only when they earn their
cost:

- `references/` for longer guidance, schemas, rules, or examples the agent
  should read on demand. Say in `SKILL.md` when to load each one, and don't
  restate its content there.
- `scripts/` for deterministic code the agent should run instead of rewriting.
- `assets/` for templates, images, logos, starter files, or output materials.

Use wrapper scripts when exact command construction is fragile: many flags,
tricky quoting, repeated CLI/API calls, pagination, retries, response parsing,
or format conversion. Prefer a wrapper over asking the agent to reconstruct the
same brittle command each time.

Every nontrivial wrapper should include a short contract comment explaining its
purpose, inputs, outputs, external dependencies, tested fixtures, and likely
breakage points. Add skill-local tests under `tests/` that prove representative
fixture behavior. Keep default tests offline; make live network or service tests
opt-in.

If the skill has variants, keep selection guidance in `SKILL.md` and move
variant-specific detail into directly linked `references/` files.

Do not add auxiliary docs such as `README.md`, installation guides, quick
references, changelogs, or notes about how the skill was created.

## Done When

- Tried on a real request or source note, it triggered for the right situation
  and the result matched the end state, with nothing important missing and
  nothing wordy left in.
- Bundled scripts' tests pass. A wrapper without tests is trivial enough to say
  why.
- In a skills repo, its add-a-skill steps are done and its checks pass. In
  rarestg-skills that means a row in the `README.md` table, an entry in
  `.claude-plugin/marketplace.json`, and a passing `npm run check`.
- skill-review was run on it, or its checklist applied.

Deliver the complete `SKILL.md` (or a patch-level description when the user
asked for a proposal rather than an implementation).

A good skill is not a manual. It is a reusable shortcut from experience.
