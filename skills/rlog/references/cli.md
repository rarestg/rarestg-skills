# CLI guide

Run `rlog --help` for syntax. Setup checks the signed-in account and membership. The CLI uses the stored Linear login and ignores API keys from the environment and project dotenv files. It saves no credentials.

- `~/.config/rlog/config.json` holds the workspace slug, team key, UUID, viewer ID, visibility, solo membership and label group roles. Edit `roles` to map area, work and result to custom group names. Re-run `rlog init` to switch teams or confirm an account or visibility change.
- `~/.local/state/rlog/` holds the lock, timer files and a current ticket per team UUID. `XDG_CONFIG_HOME` and `XDG_STATE_HOME` override the respective base directories.
- `defaults.json` supplies initial roles, preferred workflow names and generic seed values. `rlog init --seed` adds missing starter groups and labels and refuses unrelated existing team labels. It makes no workflow changes. Review visibility first.

## Capture and review

Use exact label names from `rlog labels`. `--brief` skips groups with more than 50 values. `rlog labels Org` combines Org, Org 2 and later numbered groups. `org:333` matches the label ending in the token 333. The same syntax works for any group, including quoted names with spaces. Ambiguous or unknown labels fail. Use `-` in a role position only when the team has no labels for that role.

```sh
rlog query --state started --state unstarted
rlog Tooling Setup 'Check the installer' 'Verify a clean install' --dry-run
rlog - - 'Check the installer' 'Team without role labels' --dry-run
```

Creating started work or using `resume` sets the current issue across shells. Specify the ID for concurrent work. `--park` and `--done RESULT` leave the current issue alone. The CLI prefers Doing, Parked and Done, then uses the first state of the matching Linear type in workflow order. `update --state` also accepts exact state names.

## Markdown

Read `rlog body KEY-N` before replacing a description. Use a quoted heredoc for Markdown. The create, note and body dry runs write the exact proposed Markdown to stdout. Save the original to a file before hashing so the shell preserves trailing line breaks.

```sh
rlog body KEY-N - --if-match "$sha256" --dry-run <<'BODY'
#### Background

Checked the `install` step.
BODY
```

The hash check and second read help catch concurrent edits but cannot lock Linear. Linear can normalize links or whitespace and relate linked issues. Check the saved text before retrying. The CLI blocks mentions and embeds and never calls the GitHub integration.

## Optional reminders

`rlog on` starts 15-minute reminders until 18:00 local time today. Use `rlog on 20:30` for another end time. Check `rlog status` and stop with `rlog off`. Reminders use macOS notifications or Linux `notify-send`. Missed intervals are skipped. Nothing starts at login or writes to Linear. Check `timer.log` in the state directory for errors.
