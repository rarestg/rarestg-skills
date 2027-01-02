---
name: coding-agent
description: >-
  Delegate work headlessly to another coding agent: Codex (`codex exec`),
  Claude Code (`claude -p`), or Antigravity (`agy`). Use for second-opinion
  reviews, brainstorms, research, implementation, or parallel work, and for
  resuming the same agent thread across follow-ups.
allowed-tools: Bash, Read
argument-hint: '<task description>'
---

# Coding Agent

Run another agent non-interactively: one prompt in, one answer out, and one
thread per task that you resume by explicit ID. Use the agent the user asked
for. Parallel writers need separate checkouts or git worktrees.

Scale it to the task: skip delegation for trivial work unless asked; for medium
work, get a change review; for complex work, brainstorm before the plan, then
review the plan and the change, all on one resumed thread. If another agent
assigned you this work, call other agents only when your brief says you may.

## Brief

The delegate sees only the prompt and the repo, not your conversation, and it
loads its own instructions and config (AGENTS.md, CLAUDE.md, settings). Put in
the prompt:

- That it is delegated work running headless (no one can answer mid-run), who
  gets the result, and whether it may spawn further agents.
- Goal, trigger, relevant files, constraints, and expected output, framed as
  context rather than conclusion. "No change needed" is a valid answer.
- For review-only work: "Do not edit files." The full-access flags below let it.
- Questions exec-style: numbered, with an explicit verdict ask, and an
  invitation to verify claims against the repo. Separate verified from inferred.
- That only its final message comes back: it must not finish until everything
  it launched has returned, and while waiting it says only that it is waiting.
- How to ask: for a decision that would change the approach, stop and end with
  a `QUESTIONS:` block (numbered, with options and a recommendation); for
  minor calls, state the assumption and continue.
- A fixed last line, such as `VERDICT: <one line>` or `DONE`. All three CLIs
  report success on an interim "I'm checking first..." answer.

Read the ending before acting. `QUESTIONS:` means answer them in a resume of
the same thread. No marker means interim, blocked, or malformed output: read
the answer, then resume with "continue and deliver the verdict".

Sift a reviewer's feedback before acting on it or passing it on.

## Common Shape

```bash
# template: the per-CLI sections below fill in the agent command
d=$(mktemp -d) && echo "d=$d"   # record it: shell vars don't survive tool calls
cat > "$d/prompt.md" <<'EOF'
<the brief>
EOF
cd /path/to/stable/checkout && pwd   # cwd is what the agent sees
rm -f "$d/out.md" "$d/turns.jsonl" "$d/err.log"   # before EVERY call
timeout 1800 <agent command> < "$d/prompt.md" > "$d/turns.jsonl" 2> "$d/err.log"
```

- Size the `timeout` to your harness (see Waiting).
- Prompt from a file on stdin: no argv quoting, no stdin hang.
- Keep stderr in its own file; mixed into JSON it breaks `jq`.
- `rm -f` old outputs before every call, initial and resume alike: a stale
  answer reads as a fresh one.
- Use a stable directory, never an auto-cleaned agent worktree; resume from the
  same directory.
- After every call, finished or expired, append the thread ID to `$d/ids` (only
  if non-empty) and restore `d` and the ID by value in later shell calls. If a
  call died before any ID appeared, check for partial edits, then start fresh.
  Resume by that ID only. Never `--last`, `--continue` or `-c`: "most
  recent" is ambiguous with parallel agents. Don't resume one ID from two
  processes at once; fork it.
- Don't use `--ephemeral` (Codex) or `--no-session-persistence` (Claude) on a
  multi-turn task; they make the run unresumable.
- `timeout` is GNU coreutils. On stock macOS use `gtimeout`
  (`brew install coreutils`) or `perl -e 'alarm shift; exec @ARGV' 1800 cmd`
  (expiry exit 142). Exit 124 or 142 (the timeout fired) or 143 (the harness killed the call) means the window expired, not that the
  agent failed: the thread and its edits survive, so resume it.
- Clean up temporary servers you started once the work is done.

Permissions: the examples use full access because the sandboxed failure is
silent. Codex in a restricted environment reviews from priors and still
claims "verified"; Claude reports `is_error: false` with tools denied; Antigravity
exits 0 with `SUCCESS` after denied or sandboxed actions. Use full access only
in a trusted repo and environment. If you opt into a sandbox, the success check
must catch those signals.

## Waiting

Let delegates work. Rely on completion notifications and let delegates flag
blockers when messaging is available. Don't poll or ask for updates. Message
a working delegate only to unblock it, share urgent information, or change
course. If completion won't wake you, use the longest blocking wait on the
same task and renew it on expiry.

Claude and agy can stay silent until the final JSON arrives. Keep the process
tracked. Detaching it with `nohup`, `setsid`, or `&` risks losing the result.

### If You Are Claude Code

- **Main interactive session:** run the call with Bash `run_in_background`,
  wrapped in `timeout 1800`. Completion re-invokes you; don't sleep-poll. On
  wake: an answer means done, exit 124 means the window expired (resume the
  thread), and anything else means read `err.log`.
- **Subagent:** run in the foreground. Set the Bash tool's `timeout` to its
  maximum, 600000 ms (10 minutes; the default is about 2), and put an inner
  `timeout 590` on the command. Background tasks in a subagent can be reaped
  when it yields, and their completion wakes can be lost. On expiry, resume the
  same thread in a fresh foreground call ("continue and deliver the verdict");
  each call buys another 10 minutes.
- **Headless (`claude -p`):** prefer the foreground, as in a subagent. In
  2.1.335, print mode stays open while your background tasks and subagents run
  and re-invokes you as each finishes, but only your last turn's text is
  returned, so say only that you're waiting until everything is back. It stops
  waiting on subagents after 10 idle minutes (see the Claude section). Some
  older builds killed background tasks at turn end.

### If You Are Codex

- Start the call with `exec_command` in the foreground with the longest yield
  window it allows. The delegate's `timeout` is its own deadline (for example
  `timeout 1800`), independent of the yield window.
- If the call yields a handle for a still-running process (labeled
  `session_id`; that is not the delegate's thread ID), keep waiting on it with
  `write_stdin` and empty input, using the longest window each time, until the
  process exits. A yield is
  not a timeout: don't resume while the process is alive, and don't start an
  untracked background process.
- Resume only after the process has exited: your `timeout` fired (exit 124),
  or the harness killed it.
- Each shell call starts fresh: `cd`, variables, and `set` options don't carry
  over.

## At a Glance

|              | Codex                        | Claude Code                      | Antigravity                                   |
| ------------ | ---------------------------- | -------------------------------- | --------------------------------------------- |
| Prompt stdin | `codex exec … - < f`         | `claude -p … < f`                | `agy … < f`, **no** `-p` (argv: `agy -p '…'`) |
| Thread ID    | `thread.started`, early      | you mint it before the run       | first `stream-json` line, early               |
| Resume       | `codex exec … resume "$TID"` | `--resume "$SID"`                | `--conversation "$CID"`                       |
| Full access  | `--yolo`                     | `--dangerously-skip-permissions` | `--dangerously-skip-permissions`              |
| Success      | `out.md` + clean `err.log`   | `is_error`, `permission_denials` | exit 0, `status`, `denied_actions`            |
| Time limit   | wrap in `timeout`            | wrap in `timeout`                | `--print-timeout` (+ outer `timeout`)         |

## Codex: `codex exec`

```bash
timeout 1800 codex exec --yolo \
  -c 'model_reasoning_effort="high"' -c 'service_tier="fast"' \
  --json -o "$d/out.md" - < "$d/prompt.md" > "$d/turns.jsonl" 2> "$d/err.log"
rc=$?; echo "exit=$rc"
TID=$(grep '^{' "$d/turns.jsonl" | jq -r 'select(.type=="thread.started").thread_id' | tail -1)
[ -n "$TID" ] && echo "TID=$TID" >> "$d/ids"
grep '^{' "$d/turns.jsonl" | jq -c 'select(.item.type? == "error" or .type == "turn.failed")'
[ "$rc" -eq 0 ] && [ -s "$d/out.md" ] && cat "$d/out.md"

# follow-up: rm -f the three files, then the same flags with `resume` before the prompt:
# … codex exec --yolo -m … -c … --json -o "$d/out.md" resume "$TID" - < "$d/next.md" …
```

Model, reasoning effort, and speed, set on every call (resume included) so
the run doesn't depend on the caller's `~/.codex/config.toml`:

- Leave the model to the CLI default; add `-m MODEL` only when the user names
  one.
- `-c 'model_reasoning_effort="high"'` sets reasoning: `low`, `medium`, `high`,
  or `xhigh`. An unknown value silently falls back to `medium`.
- `-c 'service_tier="fast"'` runs on the Fast tier (sent to the API as
  `priority`); `-c 'service_tier="default"'` runs at normal speed. Omit it and
  the config file decides. An unknown tier is dropped, with an `error` item in
  the `--json` stream; the run still goes ahead.

- The final answer lands in `-o`; `--json` streams events as they happen, with
  the thread ID first. `grep '^{'` before parsing in case anything else got in.
- `--yolo` is an undocumented alias of
  `--dangerously-bypass-approvals-and-sandbox`; spell that out if `--yolo` stops
  working. Opt-in sandbox: `--sandbox read-only|workspace-write`, placed
  before `resume` (`resume` rejects it after).
- Needs a git repo or `--skip-git-repo-check`. `-C DIR` sets the working root.
- With the prompt in argv instead, end with `</dev/null`: Codex waits on an
  attached stdin and appends it to the prompt.
- Codex can hang after writing its answer (a child process stays alive). The
  `timeout` handles that; a non-empty `out.md` is the answer.
- `ENOENT` or "failed to create unified exec process" in `err.log` means it
  couldn't run commands: distrust any "verified" claim.
- `codex exec fork "$TID"` branches a thread for a parallel agent.

## Claude Code: `claude -p`

```bash
SID=$(uuidgen) && echo "SID=$SID" >> "$d/ids"   # mint fresh right before the first call
CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS=1800000 \
timeout 1800 claude -p --session-id "$SID" --model opus --effort high \
  --dangerously-skip-permissions --output-format json \
  < "$d/prompt.md" > "$d/out.json" 2> "$d/err.log"
jq -e '.is_error == false and (.result | type == "string" and test("\\S"))
  and ((.permission_denials // []) | length == 0)
  and ((.subagent_stats.killed.system // 0) == 0)' "$d/out.json" > /dev/null \
  && jq -r '.result' "$d/out.json"

# follow-up: same command with --resume "$SID" in place of --session-id "$SID"
```

- Mint the session ID up front because the JSON, and any ID in it, arrives only
  at the end; a run killed by `timeout` is still resumable. Never handwrite or
  reuse an ID. If the first call says the ID exists, or `--resume` says
  `No conversation found`, mint a new one and redo the first call.
- Print mode stops waiting on the delegate's own subagents after 10 idle
  minutes and still exits 0 with an interim result; the env var raises that
  ceiling to 30. Keep it finite: `0` lets one hung subagent hold the run open
  forever. If `killed.system` is nonzero or the result reads as unfinished,
  resume the same session (`subagent_stats` resets on each resumed run).
  Verified on 2.1.335; recheck after upgrades.
- A nonzero exit may leave error JSON (read `subtype`, `errors`) or plain text
  in `err.log`.
- To branch a thread for a parallel agent: `--resume "$SID" --fork-session`
  gives a new session ID.
- Opt-in scoping: `--tools "Read,Grep,Glob"` limits which tools exist;
  `--allowedTools "Read,Bash(git diff *)"` only auto-approves;
  `--permission-mode acceptEdits`.
- `--effort low|medium|high|xhigh|max` sets reasoning depth.
- Avoid `--bare` unless the run uses `ANTHROPIC_API_KEY`, `apiKeyHelper`, or a
  third-party provider: it never reads OAuth/keychain, and it skips CLAUDE.md,
  hooks, and plugins.

## Antigravity: `agy`

A short prompt goes right after `-p`; a real brief goes on stdin with no `-p`:

```bash
agy -p 'Which file defines the CLI entry point? Do not edit files.' \
  --model gemini-helium-high --output-format json   # the answer is in .response
```

```bash
M=gemini-helium-high
timeout 1800 agy --model "$M" --output-format stream-json --dangerously-skip-permissions \
  < "$d/prompt.md" > "$d/turns.jsonl" 2> "$d/err.log"
rc=$?; echo "exit=$rc"; cat "$d/err.log" >&2
CID=$(head -1 "$d/turns.jsonl" | jq -r '.conversation_id // empty')
[ -n "$CID" ] && echo "CID=$CID M=$M" >> "$d/ids"
[ "$rc" -eq 0 ] && jq -er 'select(.event == "result").result
  | select(.status == "SUCCESS" and ((.denied_actions // []) | length == 0))
  | .response | select(test("\\S"))' "$d/turns.jsonl"

# follow-up: rm -f the files, then the same command, --model included, plus
# --conversation "$CID" and < "$d/next.md"
```

- With `-p`, `agy` ignores stdin without a warning, so a diff piped into
  `agy -p 'review this'` never arrives. `agy -p --model …` exits 2 (it takes
  `--model` as the prompt), and `agy -p -` sends a literal "-".
- `stream-json` puts `conversation_id` on its first line, so a killed or timed-out
  run is resumable. `json` gives the ID only at the end.
- `SUCCESS` can still be an interim answer or a plan; check the done marker.
- In the brief, ask for the full answer in the final message, not in an artifact,
  with plain paths. Otherwise a long report sometimes goes to a file under
  `~/.gemini` and only a summary comes back, and paths arrive as `file://` links.
- `agy` loads `AGENTS.md`, `GEMINI.md`, and `.agents/rules/` from the directory it
  starts in, not `CLAUDE.md`. Start it at the repo root, and name any other rules
  file in the brief.
- Omitting `--dangerously-skip-permissions` is not read-only: edits can still land,
  while sandboxed shell commands can fail (network, writes outside the directory)
  with `denied_actions` empty. Adding `--sandbox` to full access did not block
  outside writes.
- For review-only work, say "do not edit files". `--mode plan` stops at a plan
  awaiting approval, even with full access, and still reports `SUCCESS`.
- There is no built-in time limit. `--print-timeout 25m` ends the run with exit 3
  and `finished_reason: "print_timeout"`; resume it by ID.
- `--json-schema FILE` (root must be an object) puts the parsed answer in
  `.structured_output` of the result.
- `agy models` lists the slugs; pass one with the effort built in, on every call.
  Without `--model`, even a resume uses the model saved in the user's settings. A
  different `--effort` on top of the slug is an error.
- Start with `gemini-helium-high`. On one small review and one two-file change it
  matched Neon, Hydrogen, and Carbon and finished first; Carbon took 4 to 6
  minutes. Harder tasks weren't compared.
- Gemini models share one quota, and Claude and GPT models another, each with a
  weekly and a five-hour limit. `agy usage` prints what is left.
- Headless uses cached credentials: `agy login --status` exits 0 when signed in.

Verified on 1.6.7; recheck after upgrades.
