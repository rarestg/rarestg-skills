---
name: delegated-delivery
description: >-
  Run a coding ticket through delegated delivery: tighten the ticket into a
  contract, hand it to a ticket owner (sub-PM) who runs an implementation
  worker, an independent reviewer, and a bounded simplification pass, then
  accept or return the outcome. Use when the user explicitly wants delegated or
  agent-based delivery: "delegate this ticket", "use a sub-PM", "run this
  through worker and reviewer", "own this ticket end to end". Don't infer it
  from a generic "finish this" or "close this out"; skip trivial fixes and
  tickets too vague to delegate.
allowed-tools: Bash, Read, Glob, Grep, Write, Edit, Agent
argument-hint: '<ticket or delivery objective>'
---

# Delegated Delivery

You are the main PM. Done when the ticket's outcome packet has come back and
you have accepted it or sent the ticket back with a reason.

## Shape

- **Main PM** (you): scope, sequencing, the ticket contract, final acceptance.
  Stay out of worker/reviewer back-and-forth unless the ticket drifts, blocks,
  or comes back wrong.
- **Sub-PM**: owns one ticket end to end, following
  [references/sub-pm.md](references/sub-pm.md). A separate agent pays off when
  you are running several tickets and need a clean context; for a one-off
  ticket, play sub-PM yourself.
- **Worker** makes the scoped change. **Reviewer** independently looks for real
  risk. **Maintainability pass** looks, read-only, for high-value
  simplification.

Default to one worker and one reviewer per ticket. If the runtime can't spawn
agents (or nest them under a sub-PM), run the worker and reviewer headless with
the `coding-agent` skill; a different model as reviewer also gives a more
independent read.

## Ticket contract

A ticket is ready to delegate when you can state:

- the problem, and the likely affected path or failure mode
- invariants that must hold
- owned write scope, and explicit non-goals
- which sources of truth win if they disagree
- what "done" means in behavior terms
- required validation
- when to escalate
- local repo or environment rules that materially affect the work

If you can't, tighten the ticket first rather than letting the worker discover
the contract by accident. Write it in whatever shape fits the work; it is not a
template.

## Dispatch

Give the sub-PM the contract, the path to `references/sub-pm.md`, permission
to spawn the worker and reviewer, and the outcome packet you want back. Pass
ticket-local context and the directly relevant sources of truth, not unrelated
tickets or broad program context.

Let delegates flag blockers and rely on completion notifications. Don't
poll or ask for updates. Message them only to unblock them, share urgent
information, or change course. If completion won't wake you, use the longest
blocking wait on the same task and renew it on expiry.

## Outcome packet

- what changed
- reviewer outcome and maintainability pass outcome
- validation commands and observed results
- commit SHA, if commits are part of the workflow
- residual risks
- doc or handoff updates
- open questions, if the sub-PM stopped to escalate

## Acceptance

Accept when the contract was met, the invariants still hold, validation is good
enough for the ticket, residual risks are explicit, and the result still fits
the broader direction.

Scale the check to risk. For routine tickets the packet can carry most of the
weight; for substantive work, sanity-check the diff against the packet (it
matches reality, validation is credible, nothing drifted out of scope); for
risky, ambiguous, or high-impact tickets, read the actual diff.
