# Marketplaces and Distribution

marketplace.json schema, plugin source types, reserved names, install flow, settings keys, auto-update, team rollout, and update propagation.

Docs: https://code.claude.com/docs/en/plugins/marketplace-reference , https://code.claude.com/docs/en/plugins/create-marketplace , https://code.claude.com/docs/en/plugins/host-marketplace , https://code.claude.com/docs/en/plugins/install , https://code.claude.com/docs/en/plugins/publish , https://code.claude.com/docs/en/plugins/org , https://code.claude.com/docs/en/plugins/dependencies

Verified against Claude Code 2.1.292 (2026-10-07). Note: the settings-reference page showed `extraKnownMarketplaces` as an array. The marketplace-reference shape (a map keyed by marketplace name) is used here and is the trusted one.

## 1. marketplace.json

Location: `<root>/.claude-plugin/marketplace.json`.

### 1.1 Top level

| Field | Type | Required | Notes |
|---|---|---|---|
| `name` | string | **yes** | Letters, digits, `.`, `_`, `-`; starts alphanumeric. Not a reserved name (section 3). |
| `owner` | object | **yes** | `{name (required), email, url}`. |
| `plugins` | array | **yes** | Plugin entries. |
| `$schema` | string | no | `https://anthropic.com/claude-code/marketplace.schema.json` used by the official marketplace. |
| `description` | string | no | |
| `version` | string | no | |
| `metadata.description`, `metadata.version` | string | no | |
| `metadata.pluginRoot` | string | no | v2.1.239+. Bare source names resolve under it. |
| `forceRemoveDeletedPlugins` | boolean | no | Uninstalls plugins removed from the catalog (they show under Flagged in `/plugin`). |
| `allowCrossMarketplaceDependenciesOn` | string[] | no | |
| `renames` | object | no | Old plugin name to new name or `null`. Append-only; chains resolved. |

### 1.2 Plugin entry

| Field | Notes |
|---|---|
| `name` (required) | Install/enable key and cache dir. Keep EQUAL to the manifest `name`, or `Plugin "<manifest-name>" not found in marketplace`. |
| `source` (required) | String (relative path) or object (section 2). |
| `description`, `version`, `category`, `tags`, `relevance` | Catalog metadata. |
| `strict` | Default `true`. See section 1.3. |
| `dependencies`, `defaultEnabled`, `displayName`, `metadata` | As in plugin.json. Entry display fields and `defaultEnabled` beat the manifest. |
| `headers`, `headersHelper` | Need `strict: false` and archive sources. `headersHelper` requires explicit user acceptance. |
| any other plugin.json field | Allowed, except the directory-listing fields (`icon`, `documentationUrl`, ...). |

Unknown entry keys are silently ignored at load (validate warns). Typos load silently, so run `validate --strict`.

### 1.3 Strict mode

| Case | Behavior |
|---|---|
| plugin.json present, `strict: true` (default) | Entry `commands`/`agents`/`skills`/`outputStyles`/`themes` are APPENDED to the manifest. Entry `hooks` matchers REPLACE per event. |
| plugin.json present, `strict: false` | Any such field in the entry is a conflict: `Plugin <n> has conflicting manifests`. |
| No plugin.json | The entry IS the manifest. Entry `mcpServers`/`lspServers`/`userConfig`/`channels` apply only in this case. |
| Entry `hooks` | Must be an inline object. A file path is "not yet supported in a marketplace entry". |
| Version | Manifest `version` beats entry `version`. |

### 1.4 Example

```json
{
  "$schema": "https://anthropic.com/claude-code/marketplace.schema.json",
  "name": "acme-tools",
  "owner": { "name": "Acme Platform Team", "email": "platform@acme.example" },
  "metadata": { "description": "Acme internal Claude Code plugins" },
  "plugins": [
    {
      "name": "repo-conventions",
      "source": "./plugins/repo-conventions",
      "description": "Repo convention skill, reviewer agent, and push guard",
      "category": "workflow",
      "tags": ["conventions", "git"]
    }
  ]
}
```

## 2. Plugin source types

`sha` is a full 40-char commit and wins over `ref`.

| Type | Fields | Notes |
|---|---|---|
| Relative path (string) | `"./plugins/x"` | Resolved from the marketplace root (dir containing `.claude-plugin/`). No `..`. Fails for `url`-hosted and `settings` marketplaces. Plugin loads in place when the marketplace was added from a local path. |
| `github` | `repo`, `ref`, `sha` | `owner/repo`. |
| `url` | `url`, `ref`, `sha` | Any git URL (https/http/file/git@). No shorthand. |
| `git-subdir` | `url` (URL or owner/repo), `path`, `ref`, `sha` | Sparse/partial clone. |
| `npm` | `package`, `version`, `registry` | `npm pack --ignore-scripts`, integrity verified. Registry packages only; git/folder/alias specs refused. |
| `archive` | `url` (https), `sha256` | zip, v2.1.224+. 256 MiB cap, 5 redirects, 120 s. Mismatch: `Plugin archive integrity check failed`. |
| `command` | `command`, `timeout` (1-600, default 60), `mode` (`copy` or `link`) | Runs a user-accepted command that prints the plugin dir. v2.1.229+. Refused in bulk install and background auto-update. Admins can disable with `disableCommandPluginSources`. |

```json
{ "name": "a", "source": "./plugins/a" }
```

```json
{ "name": "b", "source": { "source": "github", "repo": "acme/b-plugin", "ref": "v1.4.0", "sha": "0123456789abcdef0123456789abcdef01234567" } }
```

```json
{ "name": "c", "source": { "source": "url", "url": "https://git.acme.example/c.git", "ref": "main" } }
```

```json
{ "name": "d", "source": { "source": "git-subdir", "url": "acme/monorepo", "path": "plugins/d", "ref": "main" } }
```

```json
{ "name": "e", "source": { "source": "npm", "package": "@acme/claude-plugin-e", "version": "1.2.3", "registry": "https://registry.npmjs.org" } }
```

```json
{ "name": "f", "source": { "source": "archive", "url": "https://dl.acme.example/f-1.0.0.zip", "sha256": "<64-hex>" } }
```

```json
{ "name": "g", "source": { "source": "command", "command": "./fetch-plugin.sh", "timeout": 60, "mode": "copy" } }
```

(The exact JSON key for the source discriminator is `source`, matching the marketplace-add source objects; verify with `claude plugin validate` on first use.)

## 3. Reserved marketplace names

Refused or restricted for non-Anthropic marketplaces:

| Group | Names |
|---|---|
| Official | `claude-code-marketplace`, `claude-code-plugins`, `claude-plugins-official`, `anthropic-marketplace`, `anthropic-plugins`, `agent-skills`, `anthropic-agent-skills`, `life-sciences`, `knowledge-work-plugins`, `claude-for-legal`, `claude-for-financial-services`, `financial-services-plugins`, `first-party-plugins`, `claude-tag-plugins` |
| Community | `claude-community`, `claude-plugins-community`, `healthcare` |
| Directory (only from `github.com/anthropics/`) | `anthropic-plugin-directory`, `claude-plugin-directory` |
| Internal / ecosystem | `inline`, `builtin`, `skills-dir`, `synced`, `claude-plugin-test`, `npm`, `pip`, `uv`, `cargo`, `github`, `gh` |
| Prefix | `claudeai-` |
| Also refused | Impersonating names (`official-claude-plugins`), spelling variants (v2.1.280+), non-ASCII names |

An official or community name from a non-`anthropics` source is not loaded: `Marketplace is registered from an untrusted source`.

## 4. Marketplace source types (what `add` and `extraKnownMarketplaces` accept)

| `source` | Fields | Notes |
|---|---|---|
| `github` | `repo`, `ref`, `path`, `sparsePaths` | |
| `git` | `url`, `ref`, `path`, `sparsePaths` | |
| `url` | `url`, `headers`, `headersHelper` | Only the JSON file is fetched, so relative-path plugin sources do not work. 5 MiB / 10 s limit. |
| `file` | `path` | A marketplace.json file. |
| `directory` | `path` | A dir containing `.claude-plugin/marketplace.json`. |
| `settings` | `name`, `plugins`, `owner` | Inline catalog. Object sources only. |
| `npm` | | In the schema but "not yet implemented". |
| `hostPattern`, `pathPattern`, `skills-dir`, `owner/*` repo | | Policy allowlist/blocklist entries only. |

## 5. Add, install, update commands

Details of flags are in [cli-and-evals.md](cli-and-evals.md).

```bash
# register a marketplace
claude plugin marketplace add owner/repo            # GitHub; probes SSH then HTTPS
claude plugin marketplace add owner/repo#v1.2       # with ref
claude plugin marketplace add https://git.example.com/org/mkt.git
claude plugin marketplace add https://example.com/marketplace.json
claude plugin marketplace add ./local-mkt           # local dir or JSON file; must start with ./

# install / update
claude plugin install repo-conventions@acme-tools --scope project
claude plugin update repo-conventions
```

In a session:

```text
/plugin marketplace add owner/repo
/plugin install repo-conventions@acme-tools
/plugin install repo-conventions --marketplace owner/repo     (v2.1.275+; add and install in one step)
/reload-plugins
```

| Fact | Detail |
|---|---|
| Plugin id | `<entry-name>@<marketplace-name>`. |
| Relative sources | A bare `a/b` is read as GitHub. Local paths need `./`. |
| Git creds | Claude Code never prompts. It uses helpers and ssh-agent. `CLAUDE_CODE_PLUGIN_PREFER_HTTPS=1` skips the SSH probe. |
| Credentials in URLs | Do not embed them. Messages and logs redact them since v2.1.275. |
| Official marketplace | `claude-plugins-official` is auto-added on first interactive terminal session. |
| Installing enables | Unless `defaultEnabled: false`. |
| Marketplace removal | `claude plugin marketplace remove <name>` uninstalls its plugins and deletes their data. |

## 6. Scopes and settings keys

| Scope | File | Notes |
|---|---|---|
| user (default) | `~/.claude/settings.json` | |
| project | `.claude/settings.json` (commit it) | Acts only after the workspace trust dialog. |
| local | `.claude/settings.local.json` | |
| managed | org policy | `claude plugin update` also accepts `managed`. |

Precedence: local > project > user. Managed `enabledPlugins` locks true or false.

| Key | Shape |
|---|---|
| `enabledPlugins` | `{"plugin@marketplace": true\|false}`. Also `name@inline`, `name@skills-dir`, `name@synced`. |
| `extraKnownMarketplaces` | Map keyed by marketplace name (below). |
| `strictKnownMarketplaces` / `blockedMarketplaces` | Arrays of source objects (managed). Alias `allowedMarketplaces`. |
| `pluginConfigs` | Per-plugin option values. |
| `syncClaudeAiPlugins` | false stops claude.ai sync. |
| `disableCommandPluginSources`, `disableSideloadFlags`, `strictPluginOnlyCustomization`, `skillOverrides` | Policy switches. |
| `prependPlugins` / `appendPlugins` | Mod ordering. Managed. |

```json
{
  "extraKnownMarketplaces": {
    "acme-tools": {
      "source": { "source": "github", "repo": "acme/claude-plugins", "ref": "main" },
      "autoUpdate": true
    }
  },
  "enabledPlugins": {
    "repo-conventions@acme-tools": true
  }
}
```

Git-hosted example:

```json
{
  "extraKnownMarketplaces": {
    "your-marketplace": {
      "source": { "source": "git", "url": "https://git.example.com/org/mkt.git", "ref": "main" }
    }
  }
}
```

## 7. Team auto-install

| Goal | How |
|---|---|
| Register a marketplace for a repo | `claude plugin marketplace add org/mkt --scope project`, then commit the written `.claude/settings.json`. Teammates who trust the folder get the marketplace registered. |
| Enable a plugin for a repo | Put `enabledPlugins` in `.claude/settings.json`. |
| Caveat | Project-scope `true` does NOT download external-source plugins on a teammate's machine. Each person still runs `claude plugin install <p>@<m> --scope project`. Relative-path plugins load from the marketplace copy. |
| Org-wide | Managed settings: `extraKnownMarketplaces` + `enabledPlugins`. Managed beats every scope. User cannot disable. `false` blocks and hides at all scopes. |
| CI / `-p` | Installs run in the background. `CLAUDE_CODE_SYNC_PLUGIN_INSTALL=1` waits before the first query. |
| Seed containers | Build with `CLAUDE_CODE_PLUGIN_CACHE_DIR=/opt/claude-seed`, run with `CLAUDE_CODE_PLUGIN_SEED_DIR=/opt/claude-seed`. Seed is read-only and `autoUpdate` is forced off. |
| Private repos in CI | `GH_TOKEN` + `gh auth setup-git`. |

## 8. Auto-update and how updates propagate

| Aspect | Detail |
|---|---|
| Default | Auto-update ON for official names (except `knowledge-work-plugins`, `first-party-plugins`) and claude.ai-hosted marketplaces. OFF for all others. |
| Toggle | `/plugin` Marketplaces tab, or `autoUpdate` on an `extraKnownMarketplaces` entry. A managed value overrides the user (`Auto-update for '<name>' is set by ...`). |
| Timing | After the first message, with a random delay up to 10 min. Refreshes marketplaces with autoUpdate on and updates files on disk. |
| Running session | Keeps the old version. Message: `Run /reload-plugins to apply`. |
| Manual | `claude plugin marketplace update [name]` then `claude plugin update <plugin>`. |
| Detection | Only when the computed version changes (see [plugin-anatomy.md](plugin-anatomy.md) section 7). |
| Fleet off | Managed `env {"DISABLE_AUTOUPDATER":"1"}` (also stops Claude Code self-update). Add `FORCE_AUTOUPDATE_PLUGINS:"1"` to keep plugin updates. |
| Env switches | `DISABLE_AUTOUPDATER`, `DISABLE_UPDATES`, `FORCE_AUTOUPDATE_PLUGINS=1`, `CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC`. |
| Cache | Installed copies live in `~/.claude/plugins/cache/<marketplace>/<plugin>/<version>/`. Old versions get `.orphaned_at` and are deleted after 14 days. |
| In-place plugins | Relative-path plugins from a locally added marketplace, `--plugin-dir`, and skills-dir always reflect current files at the next session or `/reload-plugins`. |
| Dependencies | Semver ranges resolve to the highest satisfying tag `<plugin>--v<ver>` in the repo hosting the plugin. `claude plugin tag [--push]` creates tags. |

Release channels: two marketplaces with different `name`s pointing the same plugin at different `ref`s (stable and beta).

Renames and removals: never rename a published plugin. Use `displayName`, or `renames` in the marketplace. Use `forceRemoveDeletedPlugins: true` to uninstall removed plugins.

Hosting limits: `url` marketplace.json 5 MiB / 10 s; archives 256 MiB / 120 s with https redirects only; relative-path entries fail in URL-hosted marketplaces; keep plugin files out of Git LFS (clone does not fetch LFS).

## 9. Distribution routes

| Route | Steps |
|---|---|
| No marketplace | Send a dir or zip. Load with `claude --plugin-dir <dir\|zip>` or `--plugin-url <zip-url>`. Or place under `~/.claude/skills/` (loads every session as `name@skills-dir`). |
| Own marketplace | Add `.claude-plugin/marketplace.json` to the plugin repo with an entry `source: "./"`. Then `claude plugin marketplace add owner/repo` and `claude plugin install name@marketplace`. |
| Anthropic directory | claude.ai/directory/manage (paid plan). Official marketplace takes no portal submissions. Synced to Claude Code as `name@synced`. |

## 10. Recipe: your repo is a marketplace (one file)

Plugin lives at the repo root (it has `skills/`, `hooks/`, and so on). Add one file.

`.claude-plugin/marketplace.json`:

```json
{
  "name": "acme-tools",
  "owner": { "name": "Acme Platform Team" },
  "plugins": [
    {
      "name": "repo-conventions",
      "source": "./",
      "description": "Repo convention skill, reviewer agent, and push guard"
    }
  ]
}
```

`.claude-plugin/plugin.json` (same dir, name must equal the entry name):

```json
{ "name": "repo-conventions", "description": "Repo convention skill, reviewer agent, and push guard" }
```

Users:

```bash
claude plugin marketplace add acme/repo-conventions
claude plugin install repo-conventions@acme-tools
```

Checklist before pushing: `claude plugin validate . --strict`; entry name equals manifest name; `version` set in at most one place; run through [../assets/plugin-review-checklist.md](../assets/plugin-review-checklist.md).

Validate caveat: validating a marketplace does not open the listed plugins' component files. Validate each plugin directory too.
