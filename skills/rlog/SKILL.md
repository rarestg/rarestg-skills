---
name: rlog
description: Log work to the configured rlog team in Linear. Use for “rlog”, “log this”, “put up a ticket/card”, recording an eval, campaign, review, investigation, decision or ad hoc ask, or finding and updating a work-log ticket. Exclude edits to tickets outside the configured team.
---

# rlog

If the CLI is missing, see [CLI setup](references/cli.md#setup). If unconfigured, get the workspace slug and team key from the user and run `rlog init`. Check visibility before logging sensitive work.

**Hand off once to a subagent** if available and allowed. Give the writer the task, rationale, result and paths to relevant evidence. Say which facts you checked yourself and which you are repeating from someone else. The writer follows the steps below directly. For a logging request, write without a preview, verify the saved ticket and return `KEY-N <url>`. For a lookup, stop after the search and report the matches.

**Review the ticket yourself before you report it.** When the writer returns, run `rlog body KEY-N` and read all of it. The writer knows only what you handed over, so a wrong or overstated claim in the handoff is copied into the ticket, and the writer's own check cannot catch it. Check every claim against the evidence you have, and rerun a check when a claim rests on memory. Check that verified facts and repeated claims are labeled correctly. Fix problems on the same ticket with a [guarded body replacement](references/cli.md#markdown), then tell the user that you reviewed it and what you changed. Do the same read-through when you write the ticket without a subagent.

1. **Search first.** Update or append to an open ticket for the same work. Use one ticket per problem or decision someone would look up.
2. **Size it to the task.** A PR review can be one line, such as “Reviewed `app#42` and approved”, unless comments merit detail. Use the full shape below for an eval, fix or decision.
3. **Read `rlog labels`.** Reuse exact labels. Only create a label when nothing fits and you have permission. Report any new label. Pick one Area and one Work, plus relevant context such as model, harness or org. Use `-` for a missing role group. Use a plain title under eight words.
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

**Commands** — Substitute verified labels and explicit IDs. Use quoted heredocs to preserve Markdown. See [the CLI guide](references/cli.md) for grouped labels, guarded body replacements and optional reminders.

```sh
rlog labels --brief
rlog labels Org
rlog query --search routing --label Fix --state started --state unstarted
rlog Tooling 'PR review' 'Review routing' 'Approved `app#42` without comments.' --done Approved
rlog Product Eval 'Check routing accuracy' - Replay --done Improved <<'EOF'
...Markdown body...
EOF
rlog body KEY-12
rlog note KEY-12 - <<'EOF'
...new evidence...
EOF
rlog update KEY-12 --add-label Improved --state completed
```

**Rules**

- Exclude secrets, patient details and @mentions from handoffs and tickets. Never edit or comment outside the configured team. Linear links can create relations.
- Use bare GitHub PR URLs. Never associate PRs through the integration. Keep work-log IDs out of branches, commits and PR text.
- Read or search before retrying an uncertain write. Fix formatting on the existing ticket.
