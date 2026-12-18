# JavaScript/TypeScript: Biome + tsc + optional Knip + lefthook

Examples use `npm`. Use the detected package manager's install, exec, and run
equivalents in commands, package scripts, hooks, and CI.

## Biome

Biome handles formatting, linting, and import sorting for JS, TS, JSX, TSX, CSS,
JSON, HTML, and GraphQL.

### Install Biome

```bash
npm install --save-dev --save-exact @biomejs/biome
npx biome init
```

### Configure Biome

Start from the `biome.json` that `biome init` writes for the installed version,
then change these keys (merge into the generated file rather than pasting over
it):

```json
{
  "vcs": { "enabled": true, "clientKind": "git", "useIgnoreFile": true },
  "files": { "ignoreUnknown": true },
  "formatter": { "indentStyle": "space", "indentWidth": 2, "lineWidth": 100 },
  "linter": {
    "rules": {
      "complexity": {
        "noUselessFragments": "warn",
        "noUselessTypeConstraint": "error"
      },
      "correctness": {
        "noUnusedImports": "error",
        "noUnusedVariables": "warn"
      },
      "style": {
        "noNonNullAssertion": "warn",
        "useConst": "error",
        "useImportType": "error"
      }
    }
  }
}
```

Keep the generated `linter.rules.preset` (current Biome, 2.6, deprecates the older
`"recommended": true` in favor of `"preset": "recommended"`) and `assist.actions.source.organizeImports`. If
Biome reports deprecated config keys, run `npx biome migrate --write`.

### Use Biome

```bash
npx biome ci .                  # CI/read-only: format + lint + import checks
npx biome check . --write       # local autofix: format + lint + imports
npx biome format . --write      # format only
npx biome lint .                # lint only
```

## TypeScript type checking

Biome's linter catches many issues but does not replace `tsc` for full type
checking. For TypeScript projects, install TypeScript locally if the project
does not already depend on it:

```bash
npm install --save-dev typescript
```

For new TypeScript projects, enable strict mode:

```json
{
  "compilerOptions": {
    "strict": true,
    "noUncheckedIndexedAccess": true,
    "noUnusedLocals": true,
    "noUnusedParameters": true
  }
}
```

## Knip

Knip detects unused files, exports, dependencies, and dev dependencies. Treat it
as recommended when the JS/TS project shape is clear, not mandatory for every
repo. It can need project-specific configuration in unusual frameworks.

### Install Knip

```bash
npm init @knip/config
```

Or install manually:

```bash
npm install --save-dev knip
```

For TypeScript projects, ensure `typescript` is installed locally. Many projects
also need `@types/node`.

### Configure Knip

Knip works zero-config for many projects. For custom setups, add `knip.json`:

```json
{
  "entry": ["src/index.ts"],
  "project": ["src/**/*.ts", "src/**/*.test.ts"]
}
```

Do not ignore tests by default. Tests often prove files, exports, and
dependencies are used. Add ignores only after confirming they are real false
positives.

### Use Knip

```bash
npx knip        # full report
npx knip --fix  # auto-remove supported unused exports/dependencies; review diff
```

Do not put `knip --fix` in pre-commit hooks. Run it intentionally and inspect
the VCS diff.

## Standard commands

Add scripts to `package.json` to expose the standard command contract. Omit
`test`, `typecheck`, or `unused` when they do not fit the repo. If tests already
exist, include them in `check`:

```json
{
  "scripts": {
    "format": "biome check . --write",
    "lint": "biome ci .",
    "typecheck": "tsc --noEmit",
    "unused": "knip",
    "test": "<project test command>",
    "check": "npm run lint && npm run typecheck && npm run unused && npm test",
    "check:fix": "npm run format && npm run check"
  }
}
```

## Lefthook

Lefthook runs checks automatically before each commit.

### Install Lefthook

```bash
npm install --save-dev lefthook
npx lefthook install
```

### Configure Lefthook

Create `lefthook.yml` in the project root:

```yaml
pre-commit:
  parallel: true
  commands:
    biome:
      glob: '*.{js,jsx,ts,tsx,mjs,cjs,mts,cts,json,jsonc,css,html,graphql,gql}'
      run: >
        npx biome check --write --no-errors-on-unmatched
        --files-ignore-unknown=true {staged_files}
      stage_fixed: true
```

Use pre-push for slower full-project checks when desired:

```yaml
pre-push:
  commands:
    check:
      run: npm run check
```

## CI

CI should run non-writing checks:

```bash
npm run check
```

If there is no `check` script yet, run the underlying commands directly:

```bash
npx biome ci .
npx tsc --noEmit
npx knip
npm test
```

Run only commands that exist. In GitHub Actions, enable `setup-node`'s
package-manager cache only for the detected package manager.
