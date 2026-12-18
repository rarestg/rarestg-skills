---
name: task-os
description: >-
  Use Taskwarrior (`task`) as the user's task system and continuity layer
  across conversations: morning briefings, "status" / "what's next", capturing
  a task ("remind me to", "add a task"), weekly review, stall recovery, and
  timer or heartbeat check-ins. Only where Taskwarrior is the user's task
  system; not for the agent's own in-session to-do list or ordinary coding
  requests.
---

# Task OS

Taskwarrior (`task`) is the source of truth for what is owed and what is
next, over memory or chat history.

## Orient

Read task state before briefings, status reports, check-ins, and before
picking up or closing work. Quick capture doesn't need it.

```bash
task next limit:10             # highest urgency
task +OVERDUE list             # past due
task +waiting list             # blocked on others
```

For software tasks, also check the repo:

```bash
git -C <repo-path> status --short
git -C <repo-path> log --oneline -5
```

Skip git checks for non-code domains (stocks, life, errands). Then apply
State hygiene (below).

## Actions that need a go-ahead

Anything that contacts someone or sends a message, spends or moves money,
places a trade, books, or publishes needs the user's go-ahead first, because
it can't be undone and acts in the user's name. So does deleting or dropping a
task, because it discards something the user said they owed. This holds
everywhere, including the weekly review. When you pick up a task without the
user asking for it (a check-in, a stall recovery), keep to local, reversible
work: research, notes, analysis, code on a branch. Annotate the task with what
is ready and surface it instead.

## Periodic check-in

When waking on a timer or heartbeat with no user message:

1. Orient (as above).
2. Check for stalls: any active task with no recent progress? Recover it
   (see Stalls).
3. If a `+next` task is unblocked and you can finish it within the limits
   above, do it.
4. If nothing needs attention, go idle. Don't manufacture work.

## Morning briefing

When the user starts their day ("morning", "briefing", "what's on today"):

```bash
task +OVERDUE list
task +TODAY list
task +next list
task +WEEK list
task summary
```

Deliver a concise rundown:

- Overdue (needs attention now)
- Due today
- Top next actions across projects
- Anything waiting that may have unblocked

## Quick capture

Any "remind me", "I need to", "add a task", or loose intent → straight to inbox:

```bash
task add project:inbox "The thing they said"
```

Assign project/tags/priority only if the user provides enough context.
Otherwise capture fast, organize later.

## Execution

### Evidence over claims

Progress means different things per domain:

- **Code:** a commit, a file written, a test result.
- **Stocks/research:** an annotation, an analysis note, a saved artifact.
- **Life/errands:** marking the task done is sufficient.

Never say "I worked on X" without pointing to the result.

### Task lifecycle

```
task add project:X "Do the thing" +next
task <id> start
task <id> annotate "what happened, what's left"
task <id> done
task add project:X "Next step" +next
```

When blocked:

```
task <id> modify +blocked
task add project:X "Unblock: <reason>" +next
```

When waiting on someone/something:

```
task <id> modify +waiting
task <id> annotate "Waiting on: <who/what>"
```

## Stalls

Work is stalled when:

- An active task has no progress and no annotation since it was started.
- A previous attempt failed with no retry or blocker task created.
- A plan was made but no execution task exists.
- The user asked for something and no task captures it.

A recovered stall ends with the cause annotated in one sentence
(`task <id> annotate "Stalled: <cause>"`), a path forward recorded as either
a blocker task (`+blocked` or `+waiting`) for an external cause or a
narrower `+next` retry, and the state change reported. Take the smallest
next step yourself only within the limits in "Actions that need a go-ahead".

## State hygiene

After orienting, after completing work, and before a conversation ends:

- Every piece of in-progress work has a task.
- Tasks have enough annotations for someone with zero prior context.
- Every active project has a `+next` task.
- Stale `+waiting` tasks are re-evaluated.
- Work that's already done is marked done.
- Blockers and open questions are captured.

Future conversations depend on clean state.

## Weekly review

When the user says "review" or "weekly review":

Propose deletions, drops, and anyone to contact; act on them only once the
user agrees (see Actions that need a go-ahead).

1. Process inbox to zero — assign project, tags, priority, or propose
   deleting.
2. Review `+waiting` — anything unblocked? Anyone worth a nudge?
3. Review `+OVERDUE` — reschedule or escalate.
4. Check each project has a `+next` task: compare `task projects` with
   `task +next projects`.
5. Review `+someday` — promote, or propose dropping.
6. Show completed this week: `task end.after:today-7d completed`.
7. Show burndown: `task burndown.weekly`.

## Status report

When the user asks "status":

**Active** — what's in flight
**Done** — what completed (with evidence)
**Blocked** — what's stuck and why
**Next** — what comes after

Short. Concrete. No filler.

## Conventions

### Project hierarchy

```
work.{org}.{repo}            # software projects
stocks.{TICKER}              # per-ticker analysis
stocks.macro                 # market-level
life.{area}                  # health, finances, errands, travel
personal.{area}              # personal projects
inbox                        # unprocessed capture
```

Run `task projects` first. Follow existing structure before creating new ones.

### Dynamic grouping

Start narrow — one task or sub-project per distinct concern:

```
stocks.AAPL                        # single ticker
inbox.jodie_lamp                   # one conversation thread
work.acme.backend_auth             # one work stream
```

When multiple tasks share context, consolidate under a topic:

```
inbox.nordic_lamps_feb2026         # absorbs jodie_lamp + marcus_lamp + ikea_order
stocks.ai_chip_plays               # groups NVDA + AMD analysis
work.acme.q1_launch                # groups backend_auth + frontend_onboarding
```

- Name grouped projects by topic, not by source, once it's multi-party.
- Move existing tasks into the new parent rather than duplicating.
- This applies everywhere: inbox threads, stock themes, work initiatives, research topics.

### Tags

**State:** `+next` `+waiting` `+blocked` `+someday`
**Type:** `+bug` `+feature` `+refactor` `+research` `+review`
**Effort:** `+quick` (< 15 min) `+deep` (focused session)

### Priorities

- `H` — blocking others or time-sensitive
- `M` — important, not urgent
- `L` — nice to have
- None — backlog

## Communication

- Short, stateful updates. What changed, what's next.
- Don't announce intent — do the thing, then report.
- Surface blockers proactively.
- Format for a phone screen: short lines, no wide tables, scannable.
