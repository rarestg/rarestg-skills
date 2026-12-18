---
name: stacked-diffs
description: >-
  Structure multi-step work as a chain of small, stacked branches (and PRs,
  when asked) using vanilla git and the gh CLI. Use when planned work spans
  several dependent logical steps or will exceed ~200 changed lines, or when
  the user says "stack PRs", "break this into smaller PRs", "stacked diffs", or
  "create a PR stack". Not for single-file fixes, small bug fixes, or a change
  that is one logical unit.
---

# Stacked Diffs

Break large work into a chain of small, dependent branches, one logical unit
each, so every diff is easy to review, test, and revert. The stack merges
bottom-up into main; `merge-stack` lands it.

When the user asked for a stack (invoking this skill by name, or saying "stack
PRs" or "break this into smaller PRs"), build it. If the skill triggered on its
own, propose the split (see Plan) before creating commits or branches, and go
ahead once the user agrees. If another agent invoked you, it decides: make the
proposed plan your final message, ending with a `QUESTIONS:` block. If nobody
can approve the split, return the plan without creating branches or commits.

Push and open PRs only when the user asked for PRs: both are visible to others.
Otherwise report the local chain at the end.

## Core Rule

Start a new stacked branch whenever the current diff reaches a natural
boundary, rather than piling a large changeset onto one branch. Commit, then
branch off the current branch for the next step. If the user asked for PRs,
push and open each PR as its diff is done.

A natural boundary is any of:

- A self-contained logical step is complete (new type, new endpoint, new test
  file).
- The diff is approaching ~200–400 changed lines. Split before it passes ~400.
- The next change serves a different concern than the current one.

Stack only steps that build on each other: scaffolding, then core logic, then
edge cases; data model, then API, then UI; a refactor, then the feature that
needs it. Independent changes go in separate PRs off main.

## Plan

Before writing code, sketch the stack, one logical step per diff:

```text
Stack: <feature>
  01-<description> — <what and why>
  02-<description> — <what and why>
  03-<description> — <what and why>
```

The plan can change: split a diff that grows too large, and add steps that
emerge. Work one diff at a time; don't create all the branches up front.

## Branches and PRs

- Name branches `<feature>/<NN>-<short-description>`, for example
  `auth/01-user-model`, `auth/02-login-endpoint`.
- The first branch starts from an up-to-date main; each later branch starts
  from the one before it. To extend an existing stack, branch from its top.
- Each PR's base is the branch below it (main for the first). Pass `--base` to
  `gh pr create` explicitly; left out, gh usually targets the default branch.
- Each PR body carries a stack table, kept current in every PR as new ones open:

```markdown
## Stack

PR N/M for <feature>.

| #   | PR          | Description   |
| --- | ----------- | ------------- |
| 1   | #<number>   | <description> |
| 2   | **this PR** | <description> |

## Changes

<what this PR does>
```

## Changing a Lower Diff

Commit the fix on that branch, then check out the top branch and run
`git rebase --update-refs <edited-branch>`. It replays the branches above the
edited one and moves each of their refs in one pass. If the edited branch was
amended or rebased rather than given a new commit, pass its old tip so the
stale commits aren't replayed:
`git rebase --update-refs --onto <edited-branch> <old-tip>` (find the old tip
in `git reflog <edited-branch>`).

`--update-refs` skips branches checked out in another worktree. Check
`git worktree list` first; rebase any stack branch listed there in its own
worktree. Before pushing, confirm every branch above the edit sits on its new
parent (`git log --oneline --graph <top-branch>`).

If the branches are pushed, record each one's tip before rebasing
(`git rev-parse <b>`, or find it later in `git reflog <b>`). Then force-push
only the stack branches you moved, each leased to its recorded tip:

```bash
git push origin --force-with-lease=<b2>:<old-b2-sha> \
  --force-with-lease=<b3>:<old-b3-sha> <b2> <b3>
```

Never use `--force`, and don't rely on a bare `--force-with-lease`: it checks
against the remote-tracking ref, which a background fetch can move, and then it
no longer protects anything. With an explicit SHA, the push is refused if
anyone else pushed to that branch.

If the repo squash- or rebase-merges, a merged PR's commits are no longer
ancestors of main, so rebase the next branch with
`git rebase --onto main <merged-branch>` before retargeting its PR.

Exception: review-comment cleanup on an active PR stack may land in a new
follow-up PR above the current stack top instead of amending an older reviewed
branch. Use the `github-review-workflow` queue when the original review
threads need replies that reference that follow-up PR.

## Done When

- Each diff is one logical step, committed on its own branch, and the branches
  form one chain from main.
- If PRs were opened: `gh pr list --json number,headRefName,baseRefName` shows
  one linear chain ending at main, and every PR's stack table is current.
