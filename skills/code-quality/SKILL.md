---
name: code-quality
description: >-
  Set up or repair formatting, linting, import sorting, type checking, tests,
  pre-commit hooks, and the CI check step. Use when scaffolding a project meant
  to last, or when asked to add or fix quality tooling ("set up linting", "add
  formatter", "pre-commit hooks", "configure biome/ruff", "add CI checks"). Not
  for one-off scripts, fixing individual lint errors in an already-configured
  repo, or deploy/release pipelines.
---

# Code Quality Setup

Set up formatting, linting, import sorting, type checking, tests, and local
hooks before much application code exists, so issues are caught one change at a
time instead of in a bulk cleanup later.

Keep this skill to local quality tooling and quality gates. Deployment, preview
environments, release automation, rollback flows, and feature flags belong to a
CI/CD-specific workflow.

## Done when

1. Formatter, linter, tests, and type checker are installed and configured where
   relevant.
2. Import sorting is on (Ruff's `I` rules or Biome's `organizeImports`).
3. The standard commands work for the repo shape: `format`, `lint`, `test`,
   `typecheck` when relevant, `check`, and `check:fix`.
4. Hooks are configured and run when requested (`pre-commit run --all-files`
   or the runner equivalent, for example `npx lefthook run pre-commit`).
5. CI runs the non-writing check command when CI is in scope.
6. The baseline autofix is applied and `check` passes. Run `check` yourself
   and quote the result; if a tool binary is missing, say which commands the
   user still needs to run.

## Detect the ecosystem

Determine the project type from existing files or the scaffolding context:

| Signal                                                        | Ecosystem                                                    |
| ------------------------------------------------------------- | ------------------------------------------------------------ |
| `pyproject.toml`, `setup.py`, `requirements.txt`, `.py` files | Python                                                       |
| `package.json`, `tsconfig.json`, `.ts`/`.js`/`.tsx` files     | JavaScript/TypeScript                                        |
| `SKILL.md`, many `.md` files, marketplace/plugin metadata     | Documentation or skill repo                                  |
| Multiple signals                                              | Monorepo or mixed repo - configure each ecosystem separately |

Also check for existing quality tooling (`.eslintrc`, `.prettierrc`,
`biome.json`, `[tool.black]` or `[tool.ruff]` in `pyproject.toml`,
`.pre-commit-config.yaml`, `lefthook.yml`, `Makefile`, CI workflows). Keep
what is there: migrate from ESLint/Prettier or Black to Biome/Ruff only when the
user asks. Don't add a second tool for the same job (ESLint + Biome, Black +
Ruff formatter, two hook managers) unless the project already does so on
purpose.

## Detect package managers and runners

Use the repo's existing toolchain instead of introducing a new one:

- JS/TS: detect `pnpm-lock.yaml`, `yarn.lock`, `bun.lock`/`bun.lockb`, or
  `package-lock.json`; use the matching package manager for installs and
  scripts.
- Python: prefer the existing project manager (`uv`, Poetry, Hatch, pip, etc.).
- Monorepos: run commands from the correct package or workspace root.

Do not create a second lockfile.

## Set up tooling

After detecting the ecosystem, follow the appropriate guide:

- **Python projects** - see [python.md](references/python.md) for Ruff, type
  checking, and pre-commit setup
- **JS/TS projects** - see [javascript.md](references/javascript.md) for Biome,
  TypeScript, optional Knip, and lefthook setup
- **Documentation or skill repos** - see [markdown.md](references/markdown.md)
  for Markdown linting, formatting policy, and skill-repo validation ideas

## Standard command contract

Expose a small, predictable command surface through `package.json` scripts,
`Makefile`, or the project's existing task runner:

| Command     | What it does                                                                            |
| ----------- | --------------------------------------------------------------------------------------- |
| `format`    | Auto-format and sort imports                                                            |
| `lint`      | Lint and format-check without writing                                                   |
| `typecheck` | Run type checker when the ecosystem supports it                                         |
| `test`      | Run deterministic tests                                                                 |
| `check`     | All non-writing checks: lint, typecheck, tests, and unused-code detection when relevant |
| `check:fix` | Run autofixers, then run `check`                                                        |

Do not invent fake commands for docs-only or tiny repos. If an ecosystem has no
meaningful type checker or unused-code detector, omit that command or make
`check` call only the commands that exist.

## Hook policy

Pre-commit hooks should be fast and should prefer staged-file autofixers. Full
project checks (`check`) should run before completion and in CI.

Avoid putting slow full-repo checks in pre-commit unless the project is small or
the user explicitly wants strict hooks. Type checking, unused-code detection,
and full test suites usually belong in CI or pre-push hooks.

## CI handoff

If CI already exists, ensure it runs the standard non-writing check command:

- JS/TS: the detected package manager's `check` script
- Python: `make check` or the project runner's equivalent
- Monorepo: each package/ecosystem check from the right workspace root

If CI does not exist and either the user asked for CI or the task is broad
project scaffolding/setup, add a minimal workflow that runs lint, typecheck,
tests, and build only when those commands exist. If the user asked only for
local linting/formatting, mention CI as a follow-up instead of adding it
automatically. For GitHub Actions, workflows live under `.github/workflows`;
check the current official action versions (`actions/checkout`,
`actions/setup-node`, `actions/setup-python`) before writing a new workflow.

When CI fails, read the exact failing command and output, reproduce that command
locally, fix the issue, and rerun the relevant check before claiming completion.

Mention branch protection or required status checks as a follow-up when useful.

## Existing code

Make the first formatter run a separate, mechanical change (its own commit if
the user is committing) so review diffs stay readable. Fix lint findings after
it, and wire hooks and CI last so they start green. Tighten strict lint rules
and type checking incrementally rather than flipping every option at once and
burying real errors under hundreds of unrelated ones.

## Guardrails

- **Don't broadly disable rules to force a green baseline.** Use narrow,
  targeted exceptions (`// biome-ignore`, `# noqa: XX`) with comments explaining
  why.
- **Don't run broad autofixers on generated files.** Preserve generated,
  vendored, build-output, snapshot, lockfile, and migration files unless the
  project already includes them in quality tooling.
- **If tooling binaries aren't available, scaffold configs anyway.** Write the
  configuration files and report the exact install/check commands the user
  still needs to run.
- **Don't copy package versions or config shapes from this skill blindly.** At
  setup time, install the current version with the detected package manager and
  let the project lockfile pin it. Start configs from the tool's own `init`
  output, and look up the current hook revision before writing
  `.pre-commit-config.yaml`.
