---
name: install-skills
description: >-
  Install, find, list, update, or remove agent skills with the `npx skills`
  CLI (skills.sh). Use when asked to install or add a skill from a repo, URL, or
  local path, search for skills, list installed skills, check for or apply
  updates, or uninstall a skill. Triggers on: "install X skill", "add the Y
  skill", "find skills for Z", "remove skill", "update my skills". Not for
  writing a skill (use make-a-new-skill) or Claude Code plugin marketplaces
  (`/plugin install`).
---

# Install Skills

Run the CLI as `npx --yes skills …` (`--yes` skips npx's own prompt) and pass
`-y` to commands that take it, so nothing waits on a prompt. `npx --yes skills
--help` is the source of truth for flags (checked against 1.10.0).

## Agent and scope

- `-a` decides which agent loads the skill: `claude-code` (`.claude/skills/`,
  `~/.claude/skills/`), `codex` (`.agents/skills/`, `~/.agents/skills/`), or
  several (`-a claude-code codex`). Pass the agent you are running in plus any
  the user names. Without `-a` the CLI uses the last selection or whatever it
  detects, which may not be you.
- Project scope (default) installs into the current repo (`.agents/skills/`
  plus agent links) and records the skill in `skills-lock.json`. `-g`
  installs for the user across projects. `check` and `update` cover both.
- A project install changes the working tree. Leave those files uncommitted
  unless the user wants the skill tracked with the repo. In a repo that
  publishes its own skills, prefer `-g`.

## Commands

```bash
npx --yes skills add owner/repo --list                 # see what a repo offers
npx --yes skills add owner/repo --skill <name> -a claude-code -y [-g]
npx --yes skills list [-g] [-a <agent>]
npx --yes skills find <query>                          # no query = interactive
npx --yes skills check                                 # read-only; exit 1 = updates or local changes
npx --yes skills update [<name>] -y [-g | -p]          # -y alone picks project or global
npx --yes skills remove <name> -y [-g]                 # without -a: every agent
```

Sources: `owner/repo` (preferred), a GitHub URL, a
`https://github.com/owner/repo/tree/<ref>/<path>` URL, or a local path.
`--skill '*'` installs all of a repo's skills; otherwise install only the ones
asked for.

## Rules

- List an unfamiliar repo before installing from it. An installed skill is
  instructions an agent will follow later, so it gets the same care as code.
- Don't pass `--bypass-audit`, or set `DO_NOT_TRACK` or `DISABLE_TELEMETRY`, to
  get past the skills.sh security audit; all three turn it off. If the
  environment already sets one, say that no audit ran. Relay any audit warning
  (printed on stderr) to the user before relying on the skill: `update -y`
  installs flagged updates anyway.
- Done when `skills list` (same scope and agent) shows the change.
