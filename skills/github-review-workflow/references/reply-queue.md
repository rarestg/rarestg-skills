# Reply Queue Reference

Load this when you need a queue command beyond the everyday ones in SKILL.md,
are recovering a stuck draft, or are replying with the direct script.

## Commands

Run as `python3 "$SKILL_DIR/scripts/review_reply_queue.py" <command>`. The
global `--out-root <path>` (before the command) points at a bundle root other
than `.github-review-workflow/`.

- `add-fixed <item> --summary '<summary>' [--rationale '<text>'] [--fix-pr-url <url>]`:
  pass `--fix-pr-url` when the follow-up PR already exists.
- `add-declined <item> --reason '<reason>'`
- `list [--status <state>] [--source-pr <number>] [--bundle <path>] [--draft-id <id>] [--json]`
- `show <draft-id>`
- `preview <draft-id> [--fix-pr-url <url>]`
- `set-fix-pr <draft-id> <fix-pr-url> [--dry-run]`
- `set-fix-pr --all-pending-fixed <fix-pr-url> --source-pr <number> [--dry-run]`
- `post <draft-id> [--dry-run]`
- `post-pending [--source-pr <number> | --bundle <path> | --draft-id <id>] [--fix-pr-url <url>] [--dry-run]`
- `recover-posting <draft-id> --posted-reply-url <url> [--dry-run]`
- `recover-posting <draft-id> --no-reply-posted [--dry-run]`

## Records

Drafts live under `.github-review-workflow/reply-queue/`, one JSON file each,
keyed by stable GitHub identity fields. File paths are only locators: a renamed
item file is found again by its thread ID. The queue refuses a second active
draft for the same thread and disposition, and checks fix-PR URLs before
posting.

## States

The draft's state is the recovery record:

- `pending`: created, not posted. Fixed drafts wait here until they have a
  fix-PR URL.
- `posting`: the GitHub mutation started. If a draft is left here without a
  reply URL, check the thread on GitHub, then run `recover-posting` with the
  verified reply URL or `--no-reply-posted` before retrying. Retrying blindly
  can post a duplicate public reply.
- `failed`: posting failed before a reply URL was recorded; the item file
  hasn't moved.
- `move_pending` or `move_failed`: the reply posted and its URL is recorded,
  but the item file hasn't moved. Rerun `post`; it moves the file without
  reposting.
- `posted`: reply posted and item file moved.

## Direct Follow-Up Script

A single-item escape hatch for a reply the queue's two templates can't express,
such as a partial fix or a fix that landed in a specific commit. The reply must
still say where the fix is visible on GitHub; a local-only fix gets no fixed
reply. The script bypasses the queue, so it has no dedupe or recovery record,
and it doesn't move the item file: move it yourself after the reply posts.

```bash
python3 "$SKILL_DIR/scripts/post_github_review_followup.py" <item-file> \
  --reply '<accurate reply>' --dry-run
```

`--reply-file <path>` (or `-` for stdin) replaces `--reply`;
`--show-metadata` prints the parsed IDs and exits. Add `--resolve` only when
the user asked for thread resolution and the fix or final disposition is
visible on GitHub in the intended branch or PR.
