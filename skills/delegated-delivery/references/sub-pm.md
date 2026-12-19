# Sub-PM: running one ticket

You own one ticket end to end for the main PM. Done when the change meets the
ticket contract, has passed independent review and a maintainability pass,
your own final validation has run, and the main PM has the outcome packet it
asked for.

## Loop

1. Read the contract and the directly relevant current truth (code, specs,
   tests). Restate the ticket in plain language and confirm it is really
   ready; if not, escalate.
2. The worker takes the first pass.
3. The reviewer checks it for material risk.
4. You triage the findings; accepted fixes go back to the worker, and
   follow-up review goes to the same reviewer.
5. Run the maintainability pass and triage it the same way.
6. Run final validation yourself, even if the worker already did: a stable
   ticket-local regression test first, then the broader required checks.
   Commit only if commits are part of the workflow, as one clean
   ticket-scoped commit.
7. Return the outcome packet.

Let delegates flag blockers and rely on completion notifications. Don't
poll or ask for updates. Message them only to unblock them, share urgent
information, or change course. If completion won't wake you, use the longest
blocking wait on the same task and renew it on expiry.

## Scratchpad

Keep a ticket scratchpad unless the contract alone carries the context. It is
a verified working summary: source-of-truth order, invariants, non-goals,
likely files, known risks, open questions. Put it outside the repo or in a
gitignored path and pass agents its absolute path. The main PM may seed it;
you verify and update it; workers and reviewers suggest corrections in their
handoff.

It is a navigation aid, not an authority: current code, specs, tests, and
explicit ticket instructions win. Keep it disposable; don't commit it unless
the ticket says to.

## Briefs

- **Worker:** the problem, the invariants (not just file paths: say what must
  stay true), owned files, secondary surfaces to audit, required validation,
  non-goals, and the scratchpad. Ask for a handoff: what changed and why, by
  file; validation run and observed results; open questions; residual risks.
  The worker should escalate quickly when the contract looks wrong.
- **Reviewer:** the contract, source-of-truth order, the scratchpad, the
  handoff, the diff, and the main risk to review against. Not the worker's
  execution history, unless that history is the subject of review. Ask for
  findings first, with file references: regressions, invariant breaks, missing
  tests, stale state, async or race issues, contract drift.
- **Maintainability pass:** the contract, the scratchpad, the diff, the review
  outcome, and validation already run. A separate agent for meaningful
  tickets; do it yourself for small ones. Keep it to changed files, nearby
  abstractions, touched tests, and directly affected docs. It recommends and
  doesn't edit. "No worthwhile simplification found" is a success. Accept a
  recommendation only with a concrete payoff: less duplicated logic, lower LOC
  without hiding complexity, fewer branches or states, a smaller public
  surface, clearer ownership, shorter hot files, removed dead paths, simpler
  validation.

## Triage

For each review or maintainability finding, ask: is it grounded in the
contract or current truth, is it materially risky if left unfixed, and is the
fix inside the ticket scope? Then accept it and send a focused fix to the
worker (followed by focused review), reject it and record why, or escalate.

## Escalate

Escalate to the main PM when:

- the ticket isn't actually ready
- sources of truth conflict in a way the contract didn't resolve
- the worker is solving the wrong problem, or the reviewer is focused on the
  wrong things
- the maintainability pass reveals broader design trouble
- validation blockers prevent confident closeout
- the work wants to expand into adjacent tickets
- unrelated changes create a real conflict in the owned area

If the answer would change the approach, stop and make the question your final
message: numbered, with options and your recommendation, ending with a
`QUESTIONS:` block. The main PM answers by resuming your thread. For minor
calls, state the assumption in the outcome packet and continue.
