---
name: export-traces-transcript
description: Use this skill when you have a Traces/Codex thread ID and need the latest durable Markdown transcript for article source material, review handoff, or later mining. Not for searching traces or reading a few events; use `traces search` or `traces show` directly for that.
---

# Export Traces Transcript

Turn a Traces/Codex thread ID into a readable Markdown transcript that keeps
the real conversation, subagent and tool instructions, and late turns after
runtime reloads, with exact turn boundaries marked.

## Run

Set `SKILL_DIR` to this skill's installed or repo-local path, then run:

```sh
node "$SKILL_DIR/scripts/export-traces-transcript.mjs" \
  019eae90-31e4-7e91-9589-60ec2c96e6d0 \
  --must-contain "A PHRASE FROM NEAR THE END OF THE THREAD"
```

`--must-contain` takes a phrase near the end of the conversation body, not the
trace title or metadata, and fails the export if it is missing. If the user
didn't give one, run without it and quote the last agent turn in your report so
they can confirm the export reached the end.

The wrapper needs Node and network access: it runs the Traces CLI through
`npx --yes @traces-sh/traces@latest`. It re-indexes Traces, exports the trace
as JSON, renders turn-fenced Markdown, and fails if the transcript is
truncated, the event window was capped, or a `--must-contain` phrase is
missing.

Each run first deletes local Traces data (`traces reset --force`, which the
CLI describes as "Remove local data") so long threads re-index in full instead
of coming from a stale cache. Local sessions are re-indexed from their source
files; traces pulled with `traces sync` may need pulling again. Pass
`--no-reset` to keep that data, at the risk of missing late turns.

Output goes to `./.tmp/traces/<trace-id>.source.md` under the current
directory unless `--out-dir` is set. Outside a repo that ignores `.tmp/`,
choose an `--out-dir` that won't end up in a commit.

## Options

- `--must-contain <text>`: require text to appear in the rendered transcript's
  conversation events. Repeat this flag for multiple checks.
- `--include-tool-results`: also create `.full.md` with raw tool outputs.
- `--include-timestamps`: include timestamp attributes on turn fences.
- `--keep-json`: also keep `.source.json`, `.source.pretty.json`, and
  `traces-list.json` for debugging. With `--include-tool-results`, also keeps
  `.full.json` and `.full.pretty.json`. Kept JSON is copied immediately after
  export, so it remains available even if rendering or verification fails.
- `--out-dir <path>`: write somewhere other than `.tmp/traces`.
- `--no-reset`: skip the Traces data reset (see above).
- `--limit <number>` and `--max-event-chars <number>`: override the wrapper's
  conservative Traces export caps.

## Reading The Output

`.source.md` is the transcript to read and mine. It wraps each real user/agent
exchange in explicit turn fences:

```md
<user-turn-12>
### User

...
</user-turn-12>

<agent-turn-12>
### Agent

...
</agent-turn-12>
```

The fences mark the real boundaries: user-authored text can itself contain
`### User` or `### Agent`. When boundaries matter for automation, rerun with
`--keep-json` and use `.source.json`, the source of truth for event
boundaries. Rendered Markdown leaves out Traces event IDs, event numbers, and
(unless `--include-timestamps`) timestamps.

If the wrapper reports `runtime_like_skipped`, inspect the rendered Markdown and
JSON. That means a user event looked like runtime setup but had real text after
`</environment_context>`, so the renderer preserved it instead of risking
content loss.

Runtime reload markers do not always mean compaction. To confirm a compaction,
look in the source JSONL for `compacted` or `context_compacted` records.

If the wrapper fails, or you need to run the renderer directly, call Traces by
hand, or run the skill's tests, read
[references/debugging.md](references/debugging.md).

## Final Response

Report:

- the rendered Markdown path
- any JSON paths if `--keep-json` was used
- renderer stats, especially user turns, agent turns, runtime blocks removed,
  reload markers, and skipped runtime-like blocks
- whether the required `--must-contain` text was found, or the last agent
  turn quoted if none was given
- whether a full evidence export was also created
