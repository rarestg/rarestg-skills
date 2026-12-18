# Setup

rlog needs Python 3.9+ and the [`linear` CLI](https://github.com/schpet/linear-cli) (tested with 3.1.0), signed in to the workspace.

Clone this repo, then link the skill and its CLI. Adjust `REPO` to your clone.

```sh
REPO=~/code/rarestg/rarestg-skills
mkdir -p ~/.agents/skills ~/.claude/skills ~/.local/bin
ln -s "$REPO/skills/rlog" ~/.agents/skills/rlog       # Codex
ln -s "$REPO/skills/rlog" ~/.claude/skills/rlog       # Claude Code
ln -s "$REPO/skills/rlog/scripts/rlog" ~/.local/bin/rlog
linear auth login
rlog init --workspace SLUG --team KEY
rlog labels
```

Keep `~/.local/bin` on PATH. `rlog init` reports the team's visibility; use a private team for a personal log. `rlog init --seed` creates starter label groups on a fresh team only.

See [cli.md](cli.md) for configuration, labels, Markdown and the optional reminder timer.
