---
name: merge-stack
description: >-
  Merge a linear stack of GitHub PRs into main one at a time, bottom-up,
  retargeting each next PR to main. Invoke only when the user explicitly asks
  to merge a stack ("merge the stack", "merge my stacked PRs"); merging to main
  is shared and hard to undo.
disable-model-invocation: true
allowed-tools: Bash, Read, Glob, Grep
argument-hint: '[branch-prefix]'
---

# Merge Stacked PRs

Merge a linear chain of stacked PRs into `main` one at a time, retargeting each
next PR to `main` before merging it.

## 1. Discover and Confirm the Stack

```bash
gh pr list --state open --limit 200 \
  --json number,title,headRefName,baseRefName,additions,deletions \
  --jq '.[] | "#\(.number) \(.headRefName) → \(.baseRefName) (+\(.additions) -\(.deletions))"'
```

If a branch prefix was given, keep only PRs whose branch names match it. Build
the chain by following base refs, not by branch-name pattern, and check that it
is one linear chain ending at `main`.

Show the stack, bottom to top, and get confirmation before merging anything:
merges to `main` are visible to everyone and can only be undone with a revert.
If another agent invoked you (a subagent, or a headless `claude -p`,
`codex exec`, or `agy` run), that agent confirms: make the stack and the
question your final message, ending with a `QUESTIONS:` block, and it answers
by resuming your thread. If nobody can confirm, report the stack and stop
without merging.

## 2. Merge Bottom-Up

Starting with the PR that targets `main`, for each PR in the chain:

1. If it doesn't target `main` yet (GitHub may already have retargeted it),
   retarget it with the REST API, which works on any gh version:

   ```bash
   repo=$(gh repo view --json nameWithOwner --jq .nameWithOwner)
   gh api -X PATCH "repos/${repo}/pulls/<number>" -f base=main \
     --jq '"#\(.number) \(.head.ref) → \(.base.ref)"'
   ```

   If `GH_HOST` points at a different host than the PR's, prefix both commands
   with `env -u GH_HOST`. If retargeting fails, stop and report the GitHub
   error; fine-grained tokens need pull-request write access.

2. Merge it with `gh pr merge <number> --merge`, then check that
   `gh pr view <number> --json state` shows `MERGED` before moving on. With a
   merge queue or auto-merge, the command can succeed by only enqueuing the PR,
   and retargeting the next PR before this one lands puts its unmerged commits
   into the next PR's diff. If it's queued, wait until it shows `MERGED`; if it
   leaves the queue unmerged, stop and report.

Use `--merge`. Squash and rebase merges rewrite the merged commits, so the next
PR's diff against `main` would show them again and may conflict. If the user
wants squash, rebase each next branch with `git rebase --onto main <old-base>`
and push it before retargeting.

Don't pass `--delete-branch`. Deleting the base branch from the CLI before
GitHub retargets the next PR closes that PR instead. If the repo deletes merged
branches, let GitHub do it server-side.

Retargeting can mark review comments outdated; that's expected.

If a merge fails, stop and report it rather than continuing. If it failed
because required checks haven't passed (common right after retargeting),
suggest `gh pr merge <number> --merge --auto`, then wait for `MERGED` as above.

## Done When

Every PR in the confirmed stack shows `MERGED`, and each one's merge commit is
on `main`: read `gh pr view <number> --json state,mergeCommit`, run
`git fetch origin`, and check that
`git merge-base --is-ancestor <mergeCommit.oid> origin/main` exits 0. This works
for squash merges too, where the PR's own commits never reach `main`. Report
the merged PRs, in order.
