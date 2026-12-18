# CLI guide

## Setup

Use Python 3.9+ and the [Linear CLI](https://github.com/schpet/linear-cli) (tested with 3.1.0). From the root of this repository on macOS or Linux, link the skill for the agents you use. Skip skill links if already installed through a plugin. Check for an existing install before linking.

```sh
skill="$PWD/skills/rlog"
mkdir -p ~/.agents/skills ~/.claude/skills ~/.local/bin
[ -e ~/.agents/skills/rlog ] || ln -s "$skill" ~/.agents/skills/rlog
[ -e ~/.claude/skills/rlog ] || ln -s "$skill" ~/.claude/skills/rlog
[ -e ~/.local/bin/rlog ] || ln -s "$skill/scripts/rlog" ~/.local/bin/rlog
export PATH="$HOME/.local/bin:$PATH"
linear auth login
rlog init
rlog labels
```

Keep `~/.local/bin` on PATH in new shells. Agents can run `scripts/rlog` directly from the skill directory. Choose a workspace URL slug and a team you belong to. Prefer a private team for personal work. For noninteractive setup use `rlog init --workspace SLUG --team KEY`.

## Configuration

Run `rlog --help` for syntax. Setup checks the signed-in account and membership. The CLI uses the stored Linear login and ignores API keys from the environment and project dotenv files. It saves no credentials.

- `~/.config/rlog/config.json` holds the workspace slug, team key, UUID, viewer ID, visibility, solo membership and label group roles. Edit `roles` to map area, work and result to custom group names. Re-run `rlog init` to switch teams or confirm an account or visibility change.
- `~/.local/state/rlog/` holds the lock, timer files and a current ticket per team UUID. `XDG_CONFIG_HOME` and `XDG_STATE_HOME` override the respective base directories.
- `defaults.json` supplies initial roles, preferred workflow names and generic seed values. `rlog init --seed` adds missing starter groups and labels and refuses unrelated existing team labels. It makes no workflow changes. Review visibility first.

## Capture and review

Use exact label names from `rlog labels`. `--brief` skips groups with more than 50 values. `rlog labels Org` combines Org, Org 2 and later numbered groups. `org:42` matches a label such as `Example 42`. Use `GROUP:ID` with any group on create or update. For `query --label` use the full label name. Ambiguous or unknown labels fail. Use `-` in a role position only when the team has no labels for that role.

```sh
rlog query --state started --state unstarted
rlog Tooling Setup 'Check the installer' 'Verify a clean install' --dry-run
rlog - - 'Check the installer' 'Team without role labels' --dry-run
```

Creating started work or using `resume` sets the current issue across shells. Specify the ID for concurrent work. `--park` and `--done RESULT` leave the current issue alone. The CLI prefers Doing, Parked and Done, then uses the first state of the matching Linear type in workflow order. `update --state` also accepts exact state names.

## Markdown

Read `rlog body KEY-N` before replacing a description. Use a quoted heredoc for Markdown. The create, note and body dry runs write the exact proposed Markdown to stdout. Save the original to a file before hashing so the shell preserves trailing line breaks.

```sh
original=$(mktemp)
rlog body KEY-N > "$original" && cat "$original"
sha256=$(python3 -c 'import hashlib, sys; print(hashlib.sha256(sys.stdin.buffer.read()).hexdigest())' < "$original")
rm "$original"
rlog body KEY-N - --if-match "$sha256" --dry-run <<'BODY'
#### Background

Checked the `install` step.
BODY
```

Merge existing edits and remove `--dry-run` to save. The hash check and second read help catch concurrent edits but cannot lock Linear. Linear can normalize links or whitespace and relate linked issues. Check the saved text before retrying. The CLI blocks mentions and embeds and never calls the GitHub integration.

## Optional reminders

`rlog on` starts 15-minute reminders until 18:00 local time today. Use `rlog on 20:30` for another end time. Check `rlog status` and stop with `rlog off`. Reminders use macOS notifications or Linux `notify-send`. Missed intervals are skipped. Nothing starts at login or writes to Linear. Check `timer.log` in the state directory for errors.
