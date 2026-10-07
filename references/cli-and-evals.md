# CLI and Evals

Every `claude plugin` subcommand, session-only loading flags, the plugin eval suite format, and `/skill-doctor`.

Docs: https://code.claude.com/docs/en/plugins/cli-reference , https://code.claude.com/docs/en/plugin-evals , https://code.claude.com/docs/en/skills , https://code.claude.com/docs/en/plugins/measure (not fetched)

Verified against Claude Code 2.1.292 (2026-10-07). Eval option defaults below were confirmed against local `claude plugin eval --help` and `claude plugin validate --help`.

## 1. `claude plugin` subcommands

Alias: `claude plugins`. `<plugin>` means `name` or `name@marketplace`. `--scope user|project|local` (`update` also accepts `managed`).

Exit codes: 0 success, 1 failure. `validate` also returns 2. `eval` also returns 2, 130, 143 (section 5).

| Command | Key flags and behavior |
|---|---|
| `init <name>` (alias `new`) | Scaffolds `~/.claude/skills/<name>/`, which loads as `name@skills-dir`. Flags: `--description`, `--author`, `--author-email`, `--with skills hooks mcp lsp agents output-style channel`, `-f`. Refuses reserved names. |
| `install <plugin>` (alias `i`) | `-s/--scope` (default user), `--config k=v`, `-y/--yes` (accept command-source prompt; ignored inside a Claude session), `--accept-command <sha256>`, `--json` (v2.1.268+; last stdout line is a JSON object `{command, outcome, message, pluginId?, scope?, failureCode?}`). Shell installs never prompt for userConfig. |
| `uninstall <plugin>` (`remove`, `rm`) | `-s`, `--keep-data`, `--prune`, `-y`, `--json`. Deletes plugin data unless `--keep-data`. |
| `enable` / `disable [plugin]` | `-s` (auto-detects local > project > user), `disable -a/--all`, `--json`. Refuses to disable a plugin another enabled plugin depends on. |
| `update <plugin>` | `-s`, `-y`, `--accept-command`, `--json`. Bare name ok (v2.1.246+). Retries unfinished dependency install (v2.1.287+). Defaults to the most specific scope (v2.1.281+). |
| `list` | `--json`, `--available` (with `--json`), `--data-size [plugin]`. Groups: Installed, Session-only (needs `claude --plugin-dir X plugin list`), Skills-directory, Synced. |
| `details <name>` | Component inventory plus projected always-on token cost. |
| `configure <name@marketplace>` | Show or set `userConfig`. `--values-stdin`, `--json` (v2.1.285+). |
| `prune` (`autoremove`) | Remove orphaned auto-installed dependencies. `--dry-run`, `-y`, `-s`. |
| `tag [path]` | Creates `<name>--v<version>`. `--push`, `--dry-run`, `-f`, `-m`, `--remote`. Checks plugin.json vs marketplace entry version, clean tree, existing tag. |
| `validate <path>` | Validates a manifest, marketplace.json, or component dirs (`skills`, `agents`, `commands`, `.claude`). `--strict` (warnings fail), `--json` (v2.1.259+; fields `success, strict, target, manifest, contents[]`; mods add `gatingHooks`). Exit 0 ok, 1 error or (with `--strict`) warnings, 2 per the docs (verify when). A nonexistent path exits 1. |
| `test [dir]` | Runs `*.test.ts(x)` files of a MOD. No session or network. Exit 1 on failure. |
| `eval [target]` | Runs the eval suite (v2.1.269+). Section 4. |
| `eval init [name]` | Interactive authoring interview. `--bare` writes a blank single case (`prompt.md` + `graders/criteria.md`). `-i`. `--eval-dir`. |
| `marketplace add <source>` | `--scope`, `--sparse <paths>`, `--claudeai` (v2.1.273+). |
| `marketplace list [--json]` | |
| `marketplace update [name]` | |
| `marketplace remove\|rm <name>` | Uninstalls the marketplace's plugins and deletes their data. |

`validate` limits: does NOT read `.lsp.json` or a root SKILL.md. For a marketplace it does not open the listed plugins' component files, so validate each plugin. Checks `.mcp.json` entries since v2.1.281. Catches missing or escaping `outputStyles`, `themes`, `monitors`, `lspServers` paths since v2.1.284. Rejects uninstallable names since v2.1.283.

## 2. In-session commands

| Command | Purpose |
|---|---|
| `/plugin` | Tabs: Discover, Installed, Marketplaces, Errors, Stats. Unavailable in `claude -p`. |
| `/plugin install\|enable\|disable\|uninstall\|configure\|validate\|tag\|list\|manage\|stats` | Mirror the CLI. |
| `/plugin marketplace add\|list\|update\|remove` | Mirror the CLI. |
| `/plugins`, `/marketplace`, `/plugin market` | Aliases. |
| `/reload-plugins [--force]` | Summary line `Reloaded: N plugins · N skills · N agents · N hooks · N plugin MCP servers · N plugin LSP servers`. Needs `--force` if it would add or remove an MCP/LSP server (invalidates the prompt cache). Also runs in `-p`/SDK/desktop when typed by the user (v2.1.260+). |
| `/skill-doctor` | Section 6. |

## 3. Session-only loading

| Mechanism | Detail |
|---|---|
| `claude --plugin-dir <dir\|zip\|folder-of-plugins>` | Repeatable. Folder of plugins since v2.1.265. A folder with marketplace.json but no plugin.json since v2.1.281. Pointing at a marketplace root without those loads nothing; point at one plugin dir. |
| `claude --plugin-url <zip-url>` | |
| `CLAUDE_CODE_PLUGIN_DIRS` | Absolute paths, `:` separated (`;` on Windows). v2.1.280+. Cannot be set by project or local settings. |
| `CLAUDE_CODE_PLUGIN_DIR_WATCH=1` | Non-interactive sessions reload mods on save. |
| `CLAUDE_CODE_PLUGIN_CACHE_DIR` | Plugins root. |
| Id | Loaded as `name@inline`. |
| Same-name precedence | managed-locked > `--plugin-dir`/url/env > installed marketplace > skills-dir > synced. |
| Shadowing | Disable a shadowing one with `"name@inline": false`. |
| Admin block | `disableSideloadFlags`. |
| Other flags | `--safe-mode` (disables customizations including mods), `--bare`. |
| Agent SDK | `plugins` option. |

## 4. Eval suite

Requirements: v2.1.269+, git 2.31+ (when git is installed), real model calls on your account. Target is a path, a plugin name, or a `plugin@marketplace` id. Installed and skills-dir plugins both resolve. Only evaluate plugins you trust: the sandbox limits what a malicious plugin can reach but is not a guarantee.

### 4.1 Layout

```
evals/                                  # or experimental.evals / --eval-dir
├── <case>/
│   ├── prompt.md                       # frontmatter = case/run fields; body = the prompt (sent verbatim)
│   ├── case.yaml                       # optional; needs schema_version "1.1" + name
│   ├── graders/<name>.md               # frontmatter type + options; body = rubric (llm)
│   └── mocks/, fixtures
├── mocks/<server>/<tool>.md, _server.md, _tools.json, fixtures/, .replay/
└── results/<timestamp>/                # aggregate-result.json, report.html, mock-recordings/  (gitignore)
```

### 4.2 prompt.md frontmatter

An unknown key is an error.

| Key | Notes |
|---|---|
| `schema_version`, `name`, `description`, `tags` | |
| `plugins` | e.g. `["../.."]` (path to the plugin under test, relative to the case). |
| `runs` | 1-50, default 3. |
| `expected_outcome` | |
| `model` | |
| `max_turns` | Default 10, max 200. |
| `timeout_seconds` | Default 300, max 3600. |
| `allowed_tools` | Read-only tools only unless granted. |
| `append_system_prompt` | |
| `env` | Keys must match `EVAL_[A-Z0-9_]*`. |

`case.yaml` extras: `context.scaffold_script` (needs `--scaffold`, 120 s), `context.history_file` (.jsonl), `context.add_dirs`, `execution.prompt`, `graders`.

### 4.3 Grader types

Grader frontmatter: `type`, `weight` (default 1), `arm` (`with-only` or `both`). There are six types and no custom-code graders.

| Type | Options | Checks |
|---|---|---|
| `regex` | `pattern`, `flags`, `match` (`contains`, `not_contains`, `count:N`), `target` | Pattern in the target text. |
| `tool_used` | `tool`, `input_match`, `min`, `max` | A tool was called (with matching input) a bounded number of times. |
| `tool_order` | `before`, `after` | One tool call came before another. |
| `file_exists` | `path`, `exists` | A file exists (or not) after the run. |
| `llm` | `criteria`, `focus` | Judge model with the body as rubric. PASS needs 2 of 3 votes. |
| `baseline` | `baseline_file`, `criteria` | Compares output with a stored baseline. |

Targets and focus values: `last_message` (default), `trace`, `files`, `{source: file, path}`, `mock_calls`.

### 4.4 Scoring and delta report

- Each case runs N times per arm. The with-arm loads the plugin. The without-arm loads nothing.
- The report prints `WITH`, `W/OUT`, and `Δ` per case. A positive delta means the plugin helped.
- `tool_used: Skill` graders and `arm: with-only` graders are excluded from the score in two-arm runs.
- A case passes at score >= `--threshold` (default 1.0).
- `--ablation with-without` (the default when a plugin resolves) gives the two-arm delta. `--ablation none` runs the plugin-only arm.
- Hook-only plugins score poorly under the delta view, because the baseline arm has no hook. Use `arm: with-only` graders as indicators and add at least one `both` grader that measures the outcome.

### 4.5 Options

Put the target BEFORE `--tag`, `--allow-tools`, `--json`.

| Option | Purpose |
|---|---|
| `--runs` | Runs per case. |
| `-j/--concurrency` | 1-8. |
| `--model`, `--judge-model` | Pin both in CI. Judge default is `haiku`. |
| `--ablation none\|with-without` | Default `with-without` whenever a plugin resolves (by name or from the target path); `none` otherwise. Under `with-without`, graders marked `with-only` (including `tool_used: Skill`) are a plugin-fired indicator, not part of the score. |
| `--threshold <0..1>` | Exit 1 if any case score is below it (default 1.0). |
| `--max-cost-usd` | Cost ceiling (partial result, exit 2). |
| `--allow-tools` | Grant tools beyond read-only. Plugin MCP tools use the full `mcp__plugin_<plugin>_<server>__<tool>` name. |
| `--scaffold` / `--no-scaffold` | Run (or explicitly skip) `context.scaffold_script`. Off by default; it runs author-supplied bash as you. |
| `--report <path>` | Write the self-contained HTML report (scores, prompts, grader verdicts) to `<path>` instead of the results dir. |
| `--trust-plugin` | Skip the trust prompt (CI). |
| `--mocks record\|off`, `--allow-real-servers` | MCP mocking from `<eval dir>/mocks/`. Default `record`: a plugin server with no mock is NOT started. `off`: every real server starts as you, outside the OS sandbox, gated by `--allow-tools`. `--allow-real-servers` with `record` starts only servers lacking a mock. |
| `--eval-dir`, `--case <glob>`, `--tag` | Selection. |
| `--json [path]`, `--output-dir` | Machine output. |
| `--no-publish`, `--publish-report` | Keep the HTML report local, or require publishing to claude.ai (publishing is already the default when the account supports it). |
| `--keep-temp`, `--verbose` | Debugging. |

### 4.6 Exit codes

| Code | Meaning |
|---|---|
| 0 | All cases pass. |
| 1 | A failing case, load error, untrusted dir, or invalid option. |
| 2 | Partial: cost ceiling hit or auth rejected. |
| 130 | Interrupted. |
| 143 | Terminated. |

### 4.7 Isolation and trust

Each run uses a fresh temp HOME and cwd with only the plugin loaded (no user settings, CLAUDE.md, or other plugins). Only read-only tools unless granted. Granting Bash runs under the OS sandbox (WSL2/bubblewrap needed). The first run on a path asks `Trust this plugin directory?`. CI passes `--trust-plugin`.

### 4.8 JSON result

`schemaVersion: 1` with `partial`, `partialReason`, `aggregates.{overallScore, casesPassed, casesTotal, meanDelta}`, `cases[].{name, aggregates.{score, delta}, arms.with[].{error, aborted, skippedPaidGraders}}`, `costUsd`, `durationSeconds`, `claudeVersion`.

### 4.9 CI recipe

```bash
claude plugin validate . --strict
claude plugin eval . --trust-plugin --json results.json --threshold 0.8 \
  --model <pinned> --judge-model <pinned> --no-publish --max-cost-usd 20
```

The skill-creator plugin has its own `evals/evals.json` format. The two formats do not read each other's files.

### 4.10 Writing good cases

| Do | Why |
|---|---|
| One behavior per case | Failures point at one cause. |
| Prefer `regex`, `tool_used`, `file_exists` over `llm` | Deterministic and free. |
| Add a `without` baseline expectation | The delta proves the plugin earns its context cost. |
| Keep `runs` >= 3 | Model output varies. |
| Never put secrets in `prompt.md` or `env` | Results and reports are artifacts. |

A complete case lives in [../assets/templates/eval-case.md](../assets/templates/eval-case.md) and the worked example.

## 5. `claude plugin init` scaffold

```bash
claude plugin init repo-conventions --description "Repo conventions" --with skills hooks mcp agents
```

Creates `~/.claude/skills/repo-conventions/` and loads it as `repo-conventions@skills-dir` with no install step. Move it to a repo for distribution. Use the `plugin-dev` plugin's `/plugin-dev:create-plugin` for guided scaffolding of components.

## 6. `/skill-doctor`

Added v2.1.261 (2026-09-04). Interactive terminal only (not over Remote Control).

| Reports | Use |
|---|---|
| Per-skill context cost | Find skills whose descriptions are too long. |
| Invocation frequency | Find skills never triggered. |
| Suggestions to turn off unused skills | Trim always-on cost. |
| Recent plugin usage | |

Related: `/plugin stats` (Stats tab), `/doctor` (skill listing budget), the Installed tab flag `Not used recently`, settings `skillListingBudgetFraction` (default 1% of context), `skillListingMaxDescChars`, env `SLASH_COMMAND_TOOL_CHAR_BUDGET`, and `claude plugin details <name>` for projected always-on token cost.

## 7. Local test ladder before publishing

| Step | Command | Proves |
|---|---|---|
| 1 | `claude plugin validate ./p --strict` | Manifest, paths, frontmatter. |
| 2 | `claude --plugin-dir ./p`, then `/reload-plugins`, `/plugin` Errors tab, `claude plugin list`, `/mcp` | It loads and components appear. |
| 3 | `claude --debug-file /tmp/h.log` and trigger the hook | Hooks fire. |
| 4 | `claude plugin marketplace add ./mkt`, then `claude plugin install p@mkt` | Install path and cache copy work. |
| 5 | `claude plugin eval .` | Behavior beats the no-plugin baseline. |
| 6 | `claude plugin details p` | Always-on token cost is acceptable. |

Develop against `--plugin-dir`, not an installed copy. The installed copy is cached by version.
