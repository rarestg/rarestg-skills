---
name: github-review-workflow
description: >-
  Work through a GitHub PR's review feedback, including CodeRabbit outside-diff
  comments and nitpicks: export it to clean local queues, triage it on merit,
  fix accepted items (in a follow-up PR above the stack top for stacked PRs),
  and, when asked, post accurate thread replies through a durable reply queue.
  Use when given a PR URL and asked to handle its review comments.
disable-model-invocation: true
allowed-tools: Bash, Read, Write, Edit, Glob, Grep, Agent
argument-hint: '<pr-url>'
---

# GitHub Review Workflow

Turn a PR's review feedback into local queues, judge each item on merit, fix
what's worth fixing, and leave an accurate reply on every review thread as the
GitHub record of what was handled. The workflow exists to avoid:

- treating summary reviews as the action queue
- blindly implementing every bot suggestion
- pushing partial fixes that retrigger review automation again and again
- amending older PR branches in a stack and forcing downstream rebase churn
- losing track of deferred replies while waiting for a follow-up PR URL

Needs `gh` (authenticated) and `python3`, run from the project that owns the
PR. Set `SKILL_DIR` to this skill's directory and run the scripts by that path.

## Scope and Public Actions

"Handle the review comments" can mean triage only, local fixes, or the full
loop, so take public actions only as far as the request clearly goes. If it's
unclear, ask (see Questions); otherwise read it as local-only.

- Post thread replies only when the user asked for them ("reply to the
  threads", "work through the review and respond"). Otherwise queue the drafts,
  show them with `--dry-run`, and report them as ready to post.
- Committing the fixes, pushing, and opening a follow-up PR need the user's
  go-ahead unless they asked for follow-through ("fix it and open a PR").
- Resolve threads only when the user asks.
- Outside-diff and nitpick items get no public reply unless the user asks.

## Export

```bash
python3 "$SKILL_DIR/scripts/export_github_review_comments.py" <pr-url>
```

`--include-resolved` reprocesses resolved threads, `--include-ai-prompts`
keeps embedded AI-agent prompt sections (stripped by default), and
`--out-root <path>` writes somewhere other than `.github-review-workflow/`.
Re-running keeps each item's folder and adds new items.

The bundle lands in `.github-review-workflow/pr-<number>-<slug>/`. Before
editing, read everything the export summary lists under "Next reads": the
README, the manifest, the CodeRabbit walkthrough if present, and every item
folder.

## Queues

- `todo/`: inline review threads, the main action queue.
- `outside-diff/`: CodeRabbit comments GitHub couldn't place inline;
  actionable, handled after `todo/`.
- `nitpicks/`: CodeRabbit nitpicks, lowest priority, handled last unless the
  user asks for them now.
- `done/` and `ignored/`: handled items. Folder placement is the status
  record, so never delete item files.

Summary review wrappers are context, not work items. Outside-diff and nitpick
items aren't review threads: never run them through the reply queue or the
follow-up script. Move them to `done/` or `ignored/` after local audit and
note the reason in the handoff. If the user wants a public record, prefer one
summary comment using the items' `Review URL`.

## Triage

Read the whole bundle first, then build one view: provisionally accepted and
ignored items, related groups to fix together, likely files, ordering
constraints, and what is worth delegating. Then work in bounded units (one item
or a small related group), reassessing merit against the code before changing
it.

Merit gate: take comments that improve correctness, safety, accessibility,
maintainability, or factual clarity with proportional complexity. Decline
stylistic churn, speculative abstractions, defensive code without local
evidence, renames that do not clarify, and tests that only restate the
implementation. When in doubt, prefer the simpler change or no change. Be
especially strict with nitpicks.

You own the queue. Make small, obvious fixes directly. Delegate a unit only when
it justifies the overhead (nontrivial investigation, several files, real test
design, a risky change, or several comments on one shared issue), and never the
whole queue. Give the worker its item files, the walkthrough if relevant, and
the constraints found in triage; it reassesses merit, makes the smallest
defensible fix, stays out of unrelated files, and leaves folder moves to you.
Audit its diff yourself.

## Where Fixes Go

For a stacked PR, fixes go on a new branch above the current stack top, not on
the branch that got the comment. Don't amend, rebase, or force-push older
reviewed branches for these fixes: that forces rebase churn on every branch
above. This is a deliberate exception to the `stacked-diffs` rule of updating
the lower diff. For a PR that isn't in a stack, fixes go on its own head
branch. Either way, until the user approves pushing, the fixes stay local
(local-first): their fixed drafts wait in the queue without a URL.

Find the stack top:

```bash
git fetch origin --prune
gh pr view <reviewed-pr> --json number,url,headRefName,baseRefName
gh pr list --state open --limit 100 --json number,url,headRefName,baseRefName \
  --jq '.[] | "#\(.number) \(.headRefName) -> \(.baseRefName) \(.url)"'
```

Start at the reviewed PR's `headRefName` and follow open PRs whose
`baseRefName` equals the current branch in the walk. Exactly one child:
continue to its `headRefName`. None: the current branch is the stack top, your
`fix_base`. Several: the stack is ambiguous; ask which branch should receive
the fix (see Questions). If the reviewed PR targets the default branch and has
no children, it isn't in a stack: work on its head branch instead of creating
`fix_branch`.

```bash
git switch -c "$fix_branch" "origin/$fix_base"
# fix, run focused checks; with the go-ahead, commit, then:
git push -u origin "$fix_branch"
gh pr create --base "$fix_base" --head "$fix_branch" --title '<title>' --body '<body>'
```

Pass `--base` and `--head` explicitly; don't let gh guess from the current
checkout. If the worktree has uncommitted changes, ask before switching
branches.

Audit twice:

- Before committing, stage only the review-fix files and read
  `git diff --cached` in full: it holds the accepted fixes and nothing else,
  and focused checks pass.
- Before posting fixed replies, read the patch GitHub shows in full: for a
  follow-up PR, `gh pr diff <fix-pr> --patch`, after checking its
  `baseRefName` and `headRefName` equal `fix_base` and `fix_branch`; for a
  push to the reviewed PR's own branch, `git diff <old-head>..origin/<head-branch>`.
  Each fix you're about to reply about must be visible there, with nothing
  unrelated beside it.

## Replies

Thread replies go through the durable queue. Fixed replies read
`Addressed in <pr-url>: <summary>` and name the PR where the fix is visible on
GitHub: the follow-up PR, or the reviewed PR itself once the fix is pushed to
its branch. A local-only fix gets no fixed reply yet; its draft waits without a
URL. Declined or obsolete items read `Not taking this change: <reason>` and
can post whenever replies are in scope. The queue moves the item file to
`done/` or `ignored/` only after the reply posts.

```bash
# fixed: queue now, post once the fix is visible in a PR
python3 "$SKILL_DIR/scripts/review_reply_queue.py" add-fixed <item-file> --summary '<summary>'
python3 "$SKILL_DIR/scripts/review_reply_queue.py" post-pending \
  --source-pr <reviewed-pr-number> --fix-pr-url <pr-url> --dry-run
python3 "$SKILL_DIR/scripts/review_reply_queue.py" post-pending \
  --source-pr <reviewed-pr-number> --fix-pr-url <pr-url>

# declined or obsolete: add-declined prints the draft ID
python3 "$SKILL_DIR/scripts/review_reply_queue.py" add-declined <item-file> --reason '<reason>'
python3 "$SKILL_DIR/scripts/review_reply_queue.py" post <draft-id> --dry-run
python3 "$SKILL_DIR/scripts/review_reply_queue.py" post <draft-id>
```

If a post fails, leave the item in `todo/` and report it. A draft left in
`posting` may have posted: check the thread on GitHub and run
`recover-posting` before retrying, or you risk a duplicate public reply. For
the other queue commands, the draft states, and the direct script (for a reply
the templates can't express, such as a partial fix), see
`references/reply-queue.md`.

## Questions

If another agent invoked you (a subagent, or a headless `claude -p`,
`codex exec`, or `agy` run), that agent answers your questions. When the
answer would change the approach, such as unclear reply scope, an ambiguous
stack top, or uncommitted changes in the way, stop and make the question your final message: numbered,
with options and your recommendation, ending with a `QUESTIONS:` block. The
invoker answers by resuming your thread. For minor calls, state the assumption
and continue. Only when nobody can answer, state the assumption, continue, and
flag it in the handoff; never push or open a PR on an assumption.

## Done When

- `todo/` is empty, or every remaining item is reported as blocked.
- `outside-diff/` and `nitpicks/` are triaged to the user's scope.
- `review_reply_queue.py list --source-pr <number>` shows no `pending`,
  `posting`, `failed`, `move_pending`, or `move_failed` drafts, except
  drafts knowingly held back: fixed drafts waiting on a push or PR the user
  hasn't approved, or any draft when replies weren't in scope.

Then hand off: fixes made, items declined and why, files changed, checks run,
item files moved, replies posted, skipped, or failed, any commit, push, PR, or
thread resolution done or held back, the current branch, the follow-up PR URL,
and drafts still queued and why.
