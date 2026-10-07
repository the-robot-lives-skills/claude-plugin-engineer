# Plugin Review Checklist (pre-publish)

Run top to bottom before `claude plugin tag --push` or sharing a marketplace. Tick each box or record why it does not apply. Verified against Claude Code 2.1.292 (2026-10-07).

Plugin: ______________________  Version: __________  Reviewer: ____________  Date: __________

## 1. Structure

- [ ] Components (`skills/`, `agents/`, `commands/`, `hooks/`, `.mcp.json`, `.lsp.json`, `output-styles/`) are at the plugin root, not inside `.claude-plugin/`.
- [ ] `.claude-plugin/` contains only `plugin.json` (and `marketplace.json` in a marketplace repo).
- [ ] No `CLAUDE.md` at the plugin root expecting to load. Instructions live in a skill.
- [ ] Every skill dir has a `SKILL.md`. Supporting files sit beside it.
- [ ] No top-level `bin/` if the plugin must install on claude.ai or Cowork.
- [ ] Manifest keys that REPLACE defaults (`commands`, `agents`, `outputStyles`, `workflows`) are intentional and list defaults explicitly.
- [ ] No files needed at runtime live outside the plugin dir (cache copy would break `../shared`).
- [ ] Large assets are not in Git LFS.

## 2. Naming

- [ ] Plugin `name` is kebab-case, has no spaces, `@`, `:`, or path separators.
- [ ] Name does not start with `claude-`, `anthropic-`, `anthropics-`, `cc-plugin-` and is not `claude`, `anthropic`, `anthropics`, `claude-code`, `claude-mods`.
- [ ] Name is permanent. Labels use `displayName`.
- [ ] Marketplace entry `name` equals the manifest `name`.
- [ ] Marketplace `name` is not reserved (see marketplaces reference section 3) and has no `claudeai-` prefix.
- [ ] Skill and agent names are unambiguous inside the `plugin:name` namespace.

## 3. Paths and variables

- [ ] Every manifest component path starts with `./` and resolves inside the plugin root.
- [ ] Forward slashes only. No `..`. No symlinks escaping the plugin dir.
- [ ] Scripts use `${CLAUDE_PLUGIN_ROOT}`. State goes to `${CLAUDE_PLUGIN_DATA}`, never to ROOT.
- [ ] Shell-form hook commands wrap `"${CLAUDE_PLUGIN_ROOT}/..."` in double quotes, or use exec form `args`.
- [ ] No `${user_config.*}` in shell-form hook commands, monitor commands, or `headersHelper`.
- [ ] Scripts are executable (`chmod +x`) and have a shebang.

## 4. Hooks safety

- [ ] `hooks/hooks.json` has the top-level `"hooks"` wrapper.
- [ ] Matchers are as narrow as possible. MCP matchers use `mcp__plugin_<plugin>_<server>__<tool>`.
- [ ] Blocking paths use exit 2 with a stderr reason, or minimal JSON. Exit 2 and JSON are not mixed.
- [ ] `additionalContext` is nested in `hookSpecificOutput`, with `hookEventName`.
- [ ] Hooks exit 0 quickly on irrelevant input. Timeouts are explicit and small.
- [ ] Deny path tested with a piped fixture and exit code checked. Allow path tested too.
- [ ] Hook does not print profile noise before JSON.
- [ ] Hook is understood to be fail-open. A permission `deny` rule backs any security-critical block.
- [ ] Stop hooks check `stop_hook_active` to avoid loops.
- [ ] Hook is not also configured in user settings (it would run twice).
- [ ] Input is validated. Variables are quoted. `.env`, `.git`, and key files are skipped.
- [ ] Mods: every gating hook has a `.catch`. `claude plugin validate` shows no `without .catch:` surprises.

## 5. Components

- [ ] Skill `description` states what it does and when to trigger. Combined `description` + `when_to_use` is under 1,536 chars.
- [ ] Side-effect skills set `disable-model-invocation: true`.
- [ ] Agents use only supported plugin keys. `hooks`, `mcpServers`, `permissionMode`, `initialPrompt` are not relied on.
- [ ] MCP servers log to stderr only. Stdout is protocol only.
- [ ] LSP entries include `extensionToLanguage` and no unknown keys.
- [ ] `claude plugin details <name>` shows an acceptable always-on token cost.

## 6. Secrets

- [ ] No tokens, passwords, keys, or private URLs in `plugin.json`, `marketplace.json`, `.mcp.json`, hooks, skills, evals, or fixtures.
- [ ] Credentials use `userConfig` with `sensitive: true`.
- [ ] `userConfig` options have `type`, `title`, `description` and no unknown keys.
- [ ] No credentials embedded in marketplace or git URLs.
- [ ] `git log -p` and the working tree were grepped for secrets.

## 7. Tests

- [ ] `claude plugin validate . --strict` exits 0 for the plugin dir.
- [ ] `claude plugin validate <marketplace root> --strict` exits 0. The plugin dir was validated separately.
- [ ] Component dirs (`agents/`, `skills/`) validated.
- [ ] Loaded with `claude --plugin-dir`, then `/reload-plugins`. The `/plugin` Errors tab is empty. `/mcp` shows servers connected.
- [ ] Hooks confirmed in a `--debug-file` log.
- [ ] Installed through a local marketplace: `claude plugin marketplace add ./mkt`, `claude plugin install p@mkt`.
- [ ] Mods: `claude plugin test` passes. `tsc -p` is clean if types are shipped.

## 8. Evals

- [ ] `evals/` has at least one case per hook, skill trigger, and agent behavior that matters.
- [ ] Each case has deterministic graders (`regex`, `tool_used`, `file_exists`) before any `llm` grader.
- [ ] `arm: with-only` graders are used only as indicators. At least one grader measures the outcome in both arms.
- [ ] `claude plugin eval . --trust-plugin --threshold 0.8 --json results.json --no-publish --max-cost-usd <n>` passes.
- [ ] `evals/results/` is gitignored. No secrets in prompts or `env`.

## 9. Docs

- [ ] README states what the plugin does, install line (`/plugin install name@marketplace`), required `userConfig`, and Claude Code version tested.
- [ ] README lists every hook, MCP server, `bin/` entry, and network access it uses.
- [ ] CHANGELOG or release notes updated.
- [ ] `license`, `author`, `homepage`, `repository` set. `homepage` parses as a URL.

## 10. Versioning and release

- [ ] `version` is set in exactly one place (plugin.json or the entry), or omitted everywhere on purpose.
- [ ] If pinned: version bumped for this change.
- [ ] `claude plugin tag --dry-run` passes (clean tree, versions agree, tag unused). Then `--push`.
- [ ] Source pins: `sha` set for `github`/`url`/`git-subdir` sources. `sha256` set for `archive` sources.
- [ ] Renames recorded in `renames`. Removals use `forceRemoveDeletedPlugins` if users should be uninstalled.
- [ ] Org rollout: `extraKnownMarketplaces` and `enabledPlugins` snippet prepared and tested in a scratch repo.

## Sign-off

| Gate | Pass | Notes |
|---|---|---|
| Structure and naming | | |
| Paths and hooks | | |
| Secrets | | |
| Tests and evals | | |
| Docs and versioning | | |
