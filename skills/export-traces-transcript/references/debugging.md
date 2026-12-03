# Debugging and maintenance

Load this only when the wrapper fails or you are changing the skill. Paths
assume `SKILL_DIR` is set as in SKILL.md.

## Run the pieces directly

Render an existing JSON export (from `--keep-json`):

```sh
node "$SKILL_DIR/scripts/render-traces-json.mjs" \
  .tmp/traces/<trace-id>.source.json \
  --output .tmp/traces/<trace-id>.source.md
```

Clean an older raw Markdown export with the legacy cleaner (the wrapper no
longer produces `.raw.md` files):

```sh
node "$SKILL_DIR/scripts/clean-traces-markdown.mjs" \
  .tmp/traces/<trace-id>.raw.md \
  --output .tmp/traces/<trace-id>.source.md
```

## What the wrapper works around

Use direct Traces commands (`npx --yes @traces-sh/traces@latest ...`) only
when debugging the wrapper itself. It already handles these:

- Traces caches parsed rows in `~/.traces/traces.db`, so a fresh full export
  resets local data first (`traces reset --force`), then re-indexes with
  `traces list --json --all`.
- `traces show` has a small default event window, so the wrapper passes a high
  `--limit`.
- `--max-event-chars` is per event, not for the whole transcript.
- `--offset` is not part of the normal flow because the renderer removes
  runtime preambles without dropping real early conversation.
- The Traces CLI is unpinned (`@latest`), and the default tests use fakes, so a
  change in Traces' output shape shows up only in a live run.

## Tests

```sh
node --test "$SKILL_DIR"/tests/*.test.mjs
```

The default tests use fake Traces output, so they are deterministic. To also
run a live smoke test against local Traces/Codex state, set:

```sh
TRACES_TEST_TRACE_ID="<trace-id>" \
TRACES_TEST_MUST_CONTAIN="<phrase from the conversation body>" \
node --test "$SKILL_DIR"/tests/*.test.mjs
```
