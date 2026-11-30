# Security and Org Policy

Trust model, organization controls, secrets handling, fail-open hook behavior, supply-chain practice, and review pointers.

Docs: https://code.claude.com/docs/en/plugins/security , https://code.claude.com/docs/en/plugins/org , https://code.claude.com/docs/en/plugins/mods/admin , https://code.claude.com/docs/en/hooks , https://code.claude.com/docs/en/plugins/troubleshooting

Verified against Claude Code 2.1.292 (2026-10-07). Mod behavior traces to the mods digest (`plugin.register`, `engine.create`, tiers). Items marked "(verify)" were uncertain.

## 1. Trust model

| Fact | Detail |
|---|---|
| A plugin runs code as the user | Hooks (shell), mods (in-process JS, unsandboxed), MCP stdio servers, LSP servers, `bin/` on the Bash tool PATH, plus skills, commands, and agents that steer Claude. |
| Sandbox does not cover it | Permission rules and the sandbox cover Claude's tool calls only. Hooks, server processes, and mod-started processes run outside the sandbox. |
| Updates change reviewed code | With auto-update on, files you reviewed can change. Pin versions or SHAs for anything sensitive. |
| Installing enables | Unless `defaultEnabled: false`. |
| Workspace trust | Interactive sessions hold ALL settings hooks until workspace trust is accepted. `-p` and the SDK treat the folder as trusted, so a repo's `.claude/settings.json` hooks run. Use `--bare` or `--settings '{"disableAllHooks": true}'` for untrusted repos. A trust prompt must also be accepted before any mod loads in a new directory. |
| Mods cannot alter permission prompts | A user mod cannot approve a call a `deny` rule refuses (unless `allowModsToOverrideDenyRules`). A managed PreToolUse block is final for Claude's tool calls. |

Marketplace trust tiers:

| Tier | Names | Rule |
|---|---|---|
| Official | Reserved official names | Accepted only from `github.com/anthropics/`. Others fail with `Marketplace is registered from an untrusted source`. |
| Community | `claude-community`, `claude-plugins-community`, `healthcare` | The `claude-community` catalog pins commit SHAs and Claude Code refuses a different commit. |
| Third-party | Everything else | Review before install. |

## 2. Org controls

Delivery order: server-managed settings (claude.ai admin console, Owner role) > MDM (plist keys / Windows registry JSON) > `managed-settings.json` (+ `managed-settings.d/` drop-ins). By default only the FIRST source that delivers any key applies. `managedSourcesBehavior: "merge"` applies all. An invalid managed JSON file refuses to start. `/status` shows `Enterprise managed settings`.

### 2.1 Control matrix

| Goal | Setting (managed) |
|---|---|
| Require plugins | `extraKnownMarketplaces` + `enabledPlugins: {"p@m": true}`. User cannot disable. |
| Block a plugin | `enabledPlugins: {"p@m": false}` (hidden at all scopes). |
| Allowlist marketplaces | `strictKnownMarketplaces` (`[]` locks everything out including official). Alias `allowedMarketplaces`. |
| Blocklist marketplaces | `blockedMarketplaces`. Checked first. Wider canonicalized matching. |
| Entry types in lists | `github`, `git`, `url`, `file`, `directory`, `hostPattern`, `pathPattern`, `{"source":"skills-dir"}` (needed in an allowlist to keep skills-directory plugins loading). |
| No sideloading | `disableSideloadFlags: true` rejects `--plugin-dir`, `--plugin-url`, `--agents`, SDK `plugins`, `--mcp-config`, `CLAUDE_CODE_PLUGIN_DIRS`, and Claude-written session mods. |
| No command-source plugins | `disableCommandPluginSources` (defaults to the value of `allowManagedHooksOnly` when unset). |
| Customization only via plugins | `strictPluginOnlyCustomization: true` or an array of `skills`, `agents`, `hooks`, `mcp`. |
| Org text in trust warning | `pluginTrustMessage`. |
| Stop claude.ai plugin sync | `syncClaudeAiPlugins: false`. |
| Channels | `allowedChannelPlugins` (needs `channelsEnabled: true`). |
| Suggestions | `pluginSuggestionMarketplaces`. |
| Official marketplace autoinstall off | env `CLAUDE_CODE_DISABLE_OFFICIAL_MARKETPLACE_AUTOINSTALL=1`. |
| Update policy | `autoUpdate` on a managed marketplace entry. Fleet-off with managed `env {"DISABLE_AUTOUPDATER":"1"}` plus `FORCE_AUTOUPDATE_PLUGINS:"1"` to keep plugin updates. |

Match rule for list entries: repo or url, ref, and path must all match, or be absent on both sides. Lists apply before download, on every install/update/refresh/auto-update, and at session start. While any allowlist is set, plugins whose marketplace is unknown do not load.

Canonical lockdown:

```json
{
  "strictKnownMarketplaces": [
    { "source": "github", "repo": "anthropics/claude-plugins-official" },
    { "source": "github", "repo": "your-org/*" },
    { "source": "skills-dir" }
  ],
  "extraKnownMarketplaces": {
    "your-marketplace": { "source": { "source": "github", "repo": "your-org/your-marketplace" }, "autoUpdate": true }
  },
  "enabledPlugins": { "code-formatter@your-marketplace": true },
  "disableSideloadFlags": true
}
```

Not enforceable: per-user targeting with one managed policy, restricting entries inside an allowed marketplace (use `enabledPlugins: false` per plugin), hiding `/plugin`.

### 2.2 Hook and mod switches

| Switch | Effect |
|---|---|
| `allowManagedHooksOnly` (managed) | Only org mods and built-ins load AND users' settings-file hooks are blocked. `/hooks` says `Only hooks from managed settings run here`. |
| `allowManagedModsOnly` | Set under `pluginConfigs` for `cc-plugin-sec-default@builtin` in MANAGED settings only. Blocks user mods, `--plugin-dir` mods, and Claude-written mods. Debug: `refused by cc-plugin-sec-default: mods are limited to your organization's by policy (allowManagedModsOnly)`. |
| `disableAllHooks: true` (managed) | Stops mods in every installed plugin including the org's, plus ALL settings hooks including managed PreToolUse, status lines, and /goal. |
| `allowModsToOverrideDenyRules` | Guard option letting a user mod approve calls a deny rule refuses. |
| `--safe-mode` | User flag. Disables all installed mods including the org's. |
| `prependPlugins` / `appendPlugins` | Managed plugin id lists (`name@marketplace`) that order mods. Setting `prependPlugins` REPLACES the default, so include `sec-default@builtin` to keep the guard. |
| `CLAUDE_CODE_ENABLE_FUNCTION_HOOKS` | Ignored since 2.1.287. |

```json
{ "pluginConfigs": { "cc-plugin-sec-default@builtin": { "options": { "allowManagedModsOnly": true } } } }
```

Option id is `cc-plugin-sec-default@builtin` in `pluginConfigs` but `sec-default@builtin` in `prependPlugins`. The same entry in user, project, local, or `--settings` does nothing. The guard fails closed if it cannot read managed settings.

Built-in guard `sec-default@builtin` loads ahead of every user mod when the machine has managed settings OR the user is on a Team/Enterprise plan. Users cannot turn it off. It protects managed hooks' inputs and decisions, the system prompt, managed CLAUDE.md, what mods read as settings, and managed MCP tools.

| Want | Use |
|---|---|
| Keep hooks, no installed mods | `allowManagedModsOnly` |
| Nothing at all | `disableAllHooks` |
| Only org mods | `allowManagedModsOnly` + install org mods |
| Approved marketplaces only | marketplace allowlist + `disableSideloadFlags` |
| Any mod with an org checker | org mod plus `sec-default@builtin` in `prependPlugins` |

### 2.3 What counts as an org mod

All must hold:

1. Managed `enabledPlugins` is true for it.
2. Managed settings name its marketplace as a LOCAL absolute DIRECTORY source.
3. The marketplace lists it by RELATIVE path (so it loads in place).

Plugins copied into the cache (github, git, url, npm sources) count as USER mods, are skipped by `prependPlugins`/`appendPlugins`, and do not load under `allowManagedModsOnly` or `allowManagedHooksOnly`. The directory must be writable by admins only.

```json
{
  "extraKnownMarketplaces": {
    "acme-tools": { "source": { "source": "directory", "path": "/opt/acme/claude-plugins" } }
  },
  "enabledPlugins": { "acme-guard@acme-tools": true },
  "prependPlugins": ["acme-guard@acme-tools", "sec-default@builtin"],
  "pluginConfigs": { "cc-plugin-sec-default@builtin": { "options": { "allowManagedModsOnly": true } } },
  "disableSideloadFlags": true
}
```

Verify in the debug log: `hooks module acme-guard@acme-tools loaded ... tier prepend`. `tier user` with `prependPlugins names ..., which is not an enabled managed plugin with a hooks module; skipped` means it failed the criteria.

## 3. `plugin.register` refusal by org plugins

An org policy mod hooks `plugin.register` and sees each hooks module about to join (on load and on reload). It returns `{ allow: true }` or `{ refuse }`. A refusal means none of that module's hooks, nouns, or tools load.

| Event field | Meaning |
|---|---|
| `name`, `root`, `version?`, `provenance` | Identity of the module. |
| `tier` | `prepend`, `user`, `append`, `builtin`. |
| `uses` | `{events, calls, env?, state?}` from static analysis. |

```js
export function register(on) {
  on('plugin.register', async ($, e, next) => {
    if (e.tier === 'user' && e.uses.calls.includes('process.run')) {
      return { refuse: 'process.run is not allowed for user mods' }
    }
    return next(e)
  }).catch(async ($, e, next) =>
    e.tier === 'user' ? { refuse: 'policy check failed' } : next(e),
  )
}
```

The result type is `{ allow: true } | { refuse: string }`; `next(e)` resolves the former when nothing beneath refuses. Checked on 2.1.292: validate prints `gating hook with .catch: plugin.register`, and a `claude plugin test` with `tier('prepend')` plus an inline user mod calling `$.process.run` rejects with `HooksError: runner: refused by acme-guard: process.run is not allowed for user mods` ([test template Shape 5](../assets/templates/mod.test.ts.md)).

| Fact | Detail |
|---|---|
| Fail closed | Add `.catch` returning `{refuse}` when `e.tier === 'user'`. Without it a crashing policy hook is skipped (fail-open). |
| Any API event | A policy mod may also hook `fs.write`, `process.run`, `http.fetch`, and others by name, and read `next.origin.plugin`. `{deny}` makes the caller's promise reject. |
| Org plugin is outermost | Managed and org plugins sit in the `prepend` tier. |
| Audit | `$.ui.log(..., {to:'debug'})` or `$.http.fetch`. Network policy covers `$.http.fetch`, not programs a mod spawns. |
| Worker crash caveat | If the shared hooks worker crashes 3 times Claude Code unloads every non-built-in mod (the org's too) until `/reload-plugins` or a new session. |
| Authors beware | `plugin.register` hooks can refuse your module. `engine.create` outside the `user` tier can withhold nouns. A refused mod loads nothing. |

Mod equivalents of classic controls: see [mods-event-catalog.md](mods-event-catalog.md) and [mods-overview.md](mods-overview.md).

## 4. Secrets handling

| Rule | Detail |
|---|---|
| Never in manifests | No tokens in `plugin.json`, `marketplace.json`, `.mcp.json`, hook files, skills, or eval prompts. |
| Use `userConfig` | `sensitive: true` stores the value in the secure credential store. See [plugin-anatomy.md](plugin-anatomy.md). |
| Reference by variable | `${user_config.KEY}` in MCP/LSP config and exec-form hook `args`. `CLAUDE_PLUGIN_OPTION_<KEY>` env in hooks. |
| Sensitive in prose | Sensitive values become placeholders in skills and agents. They are never substituted into text. |
| Rejected locations | `${user_config.*}` is rejected in shell-form hook commands, monitor commands, and MCP `headersHelper`. |
| Env for MCP | Pass secrets through `env` using `${user_config.KEY}`, not literals. |
| URLs | Do not put credentials in marketplace URLs. Messages and logs redact them since v2.1.275. |
| `headersHelper` | Credential-looking env vars are stripped when it is defined in project or marketplace files. Requires explicit user acceptance. |
| State | Persist in `${CLAUDE_PLUGIN_DATA}`, never in `${CLAUDE_PLUGIN_ROOT}`. |
| Non-interactive | `claude plugin install --config KEY=VALUE`, `claude plugin configure <id> --values-stdin` (stdin keeps values out of shell history). |
| HTTP hooks | Headers interpolate `$VAR` only for names listed in `allowedEnvVars`. |
| Telemetry | Non-official plugin and marketplace names are redacted to `third-party` unless `OTEL_LOG_TOOL_DETAILS=1`. |

## 5. Fail-open caveat for hooks

| Hook kind | What happens on failure |
|---|---|
| Classic command hook | Exit 0 or any non-2 code is non-blocking. A crash, missing script, or timeout does not block the tool. Only exit 2 (or valid deny JSON) blocks. Exception: a PreModelSwitch timeout blocks the switch. |
| Misplaced JSON fields | Silently ignored. A `permissionDecision` at the top level does nothing. |
| Shell profile output | `echo` in a profile before the JSON turns stdout into plain text and drops the decision. |
| Parallel PreToolUse | All matching hooks run to completion. A deny does not stop siblings' side effects. |
| Async hooks | Cannot block at all. |
| Mod hook | A failing guard is skipped unless `.catch` denies. Always pair gating hooks (`tool.call`, `tool.check`, `prompt.submit`, `config.set`, `plugin.register`, `command.run`) with `.catch`. `claude plugin validate` lists gating hooks as `with .catch:` or `without .catch:`. |
| Hook worker crash | After 3 crashes all non-built-in mods unload. A guard mod is then absent. |

Design rules:

1. Treat hooks as guardrails that fail open, not as a security boundary. Back them with permission `deny` rules.
2. Make the blocking path simple: exit 2 plus a stderr reason, or minimal JSON.
3. Test the deny path with a piped fixture and check the exit code.
4. Do not mix exit 2 and JSON.
5. Validate input, quote variables, block `..`, avoid absolute paths from input, skip `.env`, `.git`, and key files.

## 6. Supply chain

| Practice | Why |
|---|---|
| Pin SHAs | Use `sha` (40-char) on `github`, `url`, and `git-subdir` sources. It wins over `ref`. |
| Archive hash | `archive` sources need `sha256`. A mismatch fails with `Plugin archive integrity check failed`. |
| npm | Fetched with `npm pack --ignore-scripts`, integrity verified, registry packages only. Plugin npm deps install with `--ignore-scripts` and only with lockfiles (`package-lock.json` v2/3, `npm-shrinkwrap.json`, `bun.lock`). yarn and pnpm lockfiles are skipped. Install into `${CLAUDE_PLUGIN_DATA}` from a SessionStart hook if needed. |
| Version pinning | A pinned `version` stops silent drift. Omit it only when you intend to track commits and accept the updates. |
| Tags | `claude plugin tag --push` records `<name>--v<version>` for dependency ranges. |
| Auto-update | Off by default for non-official marketplaces. Keep it off for sensitive fleets, or run your own marketplace with pinned SHAs. |
| Command-source plugins | Require explicit acceptance (`--accept-command <sha256>`) and are refused in bulk install. Disable with `disableCommandPluginSources`. |
| Git LFS | Plugin files in LFS are not fetched. |
| Dependencies | Only declare dependencies you reviewed. `allowCrossMarketplaceDependenciesOn` gates cross-marketplace ones. |
| Removal | `claude plugin uninstall --scope S`. Cached files linger 14 days under `~/.claude/plugins/cache/`. |

## 7. Review procedure for a third-party plugin

1. `claude plugin marketplace list` to confirm the source.
2. Open the `/plugin` details pane. "Will install" lists components.
3. Read `hooks/hooks.json`, `.mcp.json`, `.lsp.json`, `monitors/`, `bin/`, and every referenced script.
4. `claude --plugin-dir <dir> plugin details <name>` for the inventory without a session.
5. For a mod: `claude plugin validate ./mod`. It prints `hooks:`, `calls:`, `env reads:`, `env writes:`, `state reads/writes:`. Risky calls: `fs.read`, `fs.write`, `process.run`, `process.spawn`, `http.fetch`, `env.get`, `settings.read`, `env.set`, `mcp.call`, `model.complete`, `prompt.submit`, `session.send`. Hooks of note: `tool.call`, `prompt.submit`, `session.append`, `tool.check`, `ui.render{component=AskUserQuestion}`. Claude Code refuses modules whose API usage static analysis cannot read.
6. Install at project or local scope first. Disable auto-update.
7. After install: `claude plugin details <name>`.

Use the author-side list in [../assets/plugin-review-checklist.md](../assets/plugin-review-checklist.md) before you publish.

## 8. Pointers

| Topic | File |
|---|---|
| Manifest and `userConfig` | [plugin-anatomy.md](plugin-anatomy.md) |
| Hook exit codes and JSON | [classic-hooks-reference.md](classic-hooks-reference.md) |
| Sources, SHAs, allowlists | [marketplaces-and-distribution.md](marketplaces-and-distribution.md) |
| `validate`, `eval`, `test` | [cli-and-evals.md](cli-and-evals.md) |
| Mod sandbox constraints | [mods-overview.md](mods-overview.md) |
