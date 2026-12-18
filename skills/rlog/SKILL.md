---
name: rlog
description: Log work to the configured rlog team in Linear. Use for “rlog”, “log this”, “put up a ticket/card”, recording an eval, campaign, review, investigation, decision or ad hoc ask, or finding and updating a work-log ticket. Exclude edits to tickets outside the configured team.
---

# rlog

**Hand this to a subagent** if available so the main thread keeps working. Pass along what happened, why, the result, and any paths, PRs, tickets, run IDs and transcripts it cannot see. The writer searches, writes and reads back the ticket, then replies with only `KEY-N <url>` and any new label it created. Skip the preview.

If rlog says it isn't configured, ask Rares for the team key and run `rlog init`. Confirm the workspace slug if unknown. Check visibility before logging sensitive work. If `rlog` isn't installed, follow [setup.md](references/setup.md); [cli.md](references/cli.md) covers configuration and the reminder timer.

1. **Search first.** Update or append to an open ticket for the same work. Use one ticket per problem or decision someone would look up.
2. **Size it to the task.** A PR review can be one line, such as “Reviewed `app#42` and approved”, unless comments merit detail. Use the full shape below for an eval, fix or decision.
3. **Read `rlog labels`.** Reuse exact labels. Add one only when nothing fits and report it. Pick one Area and one Work, plus relevant context such as model, harness or org. Use `-` for a missing group. Use a plain title under eight words.
4. **Choose the state.** Default to started. For parked work, say what it awaits. For completed work, include a Result label if available.

**Full shape.** Keep Background, What / why and Result visible. Fold supporting material. Omit sections without evidence.

````markdown
#### Background

What happened, where, why it mattered and the scale if known.

```
00:17  Caller   [short de-identified line]
00:20  Agent    [the part that shows the problem]
```

#### What / why

What changed and why. Include rejected approaches and why they failed.

+++ Prompt, tool, rule or decision

`file` · exact excerpt or clearly marked simplification

```diff
- old
+ new
```

+++

**Result** · Observed outcome with denominator and baseline. Distinguish tested, replayed, sampled, shipped and unverified.

#### References

+++ Find the example

- Repo-relative run path, scenario, attempt and timestamp, or production session ID and system

+++

+++ `app#42` `OPS-7`

https://github.com/example/app/pull/42

[OPS-7](https://linear.app/example/issue/OPS-7)

+++
````

**Evidence** — Read the transcript, diff, output or artifact before quoting. Label paraphrases and examples. Never invent an ID or report a prediction as observed.

**Commands** — Substitute real labels and IDs. Use `~/.local/bin/rlog` if the shell lacks `rlog` on PATH. `GROUP:ID` includes numbered overflow groups. Use explicit IDs and quoted heredocs. Put `+++` on separate lines.

```sh
rlog labels --brief
rlog labels Org
rlog query --search routing --label Fix --state started --state unstarted
rlog Tooling 'PR review' 'Review routing' 'Approved `app#42` without comments.' --done Approved
rlog Product Eval "$title" - org:333 Replay --done Improved <<'EOF'
...Markdown body...
EOF
original=$(mktemp)
rlog body KEY-12 > "$original" && cat "$original"
sha256=$(shasum -a 256 "$original" | cut -d' ' -f1)
rm "$original"
rlog body KEY-12 - --if-match "$sha256" <<'EOF'
...merged body preserving existing edits...
EOF
rlog note KEY-12 - <<'EOF'
...new evidence...
EOF
rlog update KEY-12 --add-label Improved --state completed
```

**Rules**

- No patient details or @mentions. Never edit or comment outside the configured team. Linear links can create relations.
- Use bare GitHub PR URLs. Never associate PRs through the integration. Keep work-log IDs out of branches, commits and PR text.
- Read or search before retrying an uncertain write. Fix formatting on the existing ticket.
