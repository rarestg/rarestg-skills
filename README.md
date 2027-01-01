# rarestg-skills

Personal [Agent Skills](https://agentskills.io) for AI coding agents: workflows,
reviews, planning, and delegation. They work in any agent that loads
`SKILL.md` skills, including Claude Code, Codex, and Antigravity.

## Install

Use the [`skills` CLI](https://skills.sh):

```bash
npx skills add rarestg/rarestg-skills            # pick skills and agents interactively
npx skills add rarestg/rarestg-skills --list     # list the skills without installing
npx skills add rarestg/rarestg-skills --skill coding-agent --skill execplan
npx skills add rarestg/rarestg-skills --all -g   # everything, for every agent, user-wide
```

`-a claude-code codex` picks agents; `-g` installs for your user instead of the
current project. Keep them current with `npx skills update`, and remove one with
`npx skills remove <skill>`.

### Codex plugin

To install all skills as one plugin, use a Codex CLI with `codex plugin add`
(tested with 0.179.0). If your version lacks that command, use `npx skills` above.

```bash
codex plugin marketplace add rarestg/rarestg-skills --ref main
codex plugin add rarestg-skills --marketplace rarestg
```

## Skills

| Skill                                                                | What it does                                                                                                                              |
| -------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------- |
| [agents-md](skills/agents-md/)                                       | Create and maintain a concise AGENTS.md that routes agents to the repo's real sources of truth                                            |
| [archive-chatgpt-web](skills/archive-chatgpt-web/)                   | Save a ChatGPT web conversation as local Markdown with uploads, generated images, and files grouped by turn                               |
| [cf-browser](skills/cf-browser/)                                     | Fetch rendered pages, extract data, take screenshots or PDFs, and crawl sites via Cloudflare Browser Run's REST API                       |
| [code-quality](skills/code-quality/)                                 | Set up or repair formatting, linting, type checking, hooks, and CI checks for projects meant to last                                      |
| [coding-agent](skills/coding-agent/)                                 | Delegate headless work to Codex (codex exec), Claude Code (claude -p), or Antigravity (agy)                                               |
| [delegated-delivery](skills/delegated-delivery/)                     | Run tickets through a layered main PM -> sub-PM -> worker -> reviewer delivery loop                                                       |
| [execplan](skills/execplan/)                                         | Write, resume, and execute a self-contained execution plan for complex, multi-step work                                                   |
| [export-traces-transcript](skills/export-traces-transcript/)         | Export a Traces/Codex thread ID into a durable Markdown transcript                                                                        |
| [github-review-workflow](skills/github-review-workflow/)             | Export a PR's inline review threads, CodeRabbit outside-diff comments, and nitpicks into clean local queues for triage and follow-through |
| [graphify-architecture-review](skills/graphify-architecture-review/) | Use Graphify semantic graphs to analyze architecture and source-validate refactor opportunities                                           |
| [install-skills](skills/install-skills/)                             | Install, find, update, and remove agent skills for Claude Code, Codex, and other agents via the npx skills CLI                            |
| [make-a-new-skill](skills/make-a-new-skill/)                         | Create or update a concise agent skill from a workflow, SOP, or repeated task                                                             |
| [merge-stack](skills/merge-stack/)                                   | Merge a linear stack of GitHub PRs into main one by one                                                                                   |
| [rlog](skills/rlog/)                                                 | Log work to a configured Linear team with reusable labels and optional 15-minute reminders                                                |
| [skill-review](skills/skill-review/)                                 | Review a skill for quality, portability, completeness, and correctness                                                                    |
| [stacked-diffs](skills/stacked-diffs/)                               | Break large changes into small, stacked PRs using vanilla git                                                                             |
| [task-os](skills/task-os/)                                           | Use Taskwarrior as the task system and continuity layer for briefings, capture, check-ins, and reviews                                    |

## Development

```bash
npm ci
python -m venv .venv && . .venv/bin/activate
python -m pip install -r requirements-dev.txt
npm run check   # same checks as CI
```

To add a skill, create `skills/<name>/SKILL.md` (the
[make-a-new-skill](skills/make-a-new-skill/) skill covers how to write one),
then list it in the table above and in `.claude-plugin/marketplace.json`.
`npm run check` fails until all three agree. Review it with
[skill-review](skills/skill-review/) before opening a PR.
