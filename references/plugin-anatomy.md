# Plugin Anatomy

Directory layout, `plugin.json` schema, path rules, merge semantics, naming, versioning, and `userConfig`.

Docs: https://code.claude.com/docs/en/plugins/manifest-reference , https://code.claude.com/docs/en/plugins/overview , https://code.claude.com/docs/en/plugins/components , https://code.claude.com/docs/en/plugins/create

Verified against Claude Code 2.1.292 (2026-10-07). Items marked "(verify)" were uncertain in the research digest.

## 1. Directory layout

```
my-plugin/
├── .claude-plugin/
│   └── plugin.json          # manifest (OPTIONAL). Only plugin.json (and marketplace.json in a marketplace repo) belongs here
├── skills/<name>/SKILL.md   # one dir per skill; supporting files alongside
├── commands/*.md            # legacy flat commands (prefer skills/)
├── agents/*.md              # subagents (subfolders allowed -> my-plugin:sub:name)
├── hooks/hooks.json         # {"hooks": {...}} and/or {"modules": ["./register.js"]} (mods)
├── .mcp.json                # MCP servers
├── .lsp.json                # LSP servers (map name -> config, no wrapper)
├── output-styles/*.md
├── themes/*.json
├── workflows/*.js
├── monitors/monitors.json   # background monitors array (interactive sessions only)
├── bin/                     # executables on the Bash tool PATH while enabled (after user PATH)
├── settings.json            # only `agent` and `subagentStatusLine` keys take effect
└── scripts/ ...             # anything your hooks call
```

| Rule | Detail |
|---|---|
| Manifest optional | Without it, components load from default locations. Name comes from the marketplace entry, or the directory name for `--plugin-dir`. |
| Root-only SKILL.md | A plugin with `SKILL.md` at root, no `skills/` dir and no `skills` key loads as one skill. Set `name` in its frontmatter. |
| `CLAUDE.md` at root | NOT loaded (validate warns). Put instructions in a skill. |
| Components in `.claude-plugin/` | Do not load. `skills/`, `commands/`, `hooks/` live at the plugin root. |
| `bin/` | claude.ai and Cowork refuse to install a plugin with a top-level `bin/`. |
| Official examples | https://github.com/anthropics/claude-code/tree/main/plugins (code-review, commit-commands, feature-dev, hookify, plugin-dev, pr-review-toolkit, ralph-wiggum, security-guidance, agent-sdk-dev). |

## 2. plugin.json schema

Only `name` is required.

| Field | Type | Required | Notes |
|---|---|---|---|
| `$schema` | string | no | Editor autocomplete only. |
| `name` | string | **yes** | Kebab-case. No spaces, `@`, `:`, or path separators. Namespaces every component (`deploy-tools:reviewer`). |
| `displayName` | string | no | UI label. The marketplace entry value wins. |
| `version` | string | no | Not checked as semver. Setting it PINS users until you change it (see section 7). |
| `description` | string | no | |
| `author` | object | no | `name` required inside; `email`, `url` optional. |
| `homepage` | string | no | Must parse as a URL or the plugin fails to load. |
| `repository` | string | no | Not validated. |
| `license` | string | no | SPDX id. |
| `keywords` | string[] | no | |
| `metadata` | object | no | Free-form, not read (v2.1.222+). |
| `icon`, `documentationUrl`, `supportUrl`, `privacyPolicyUrl`, `termsOfServiceUrl` | string | no | Read only by the Anthropic directory listing. Set in plugin.json only; unknown fields in marketplace entries. |
| `defaultEnabled` | boolean | no | Default true. The marketplace entry value overrides. Persists per user once written. |
| `dependencies` | (string \| object)[] | no | `"name"`, `"name@marketplace"`, or `{name, marketplace?, version?}`. Semver ranges resolve against git tags `<plugin>--v<ver>`. |
| `settings` | object | no | Only `agent` and `subagentStatusLine` apply. A root `settings.json` takes precedence. |
| `userConfig` | object | no | See section 8. |
| `types` | path | no | `.d.ts` declaring `$.state` / `$` nouns of a mod. |
| `channels` | object[] | no | `{server, displayName?, userConfig?}` bound to one of the plugin's MCP servers. |
| `skills` | path or path[] | no | Directories. ADDS to default `skills/`. `"."` or `"./"` = plugin root (`"."` needs v2.1.221+). |
| `commands` | path, path[], or object map | no | REPLACES `commands/`. Map entries: `{source \| content, description, argumentHint, model, allowedTools}` with exactly one of `source`/`content`. |
| `agents` | path or path[] | no | `.md` files only. REPLACES `agents/`. |
| `hooks` | path, object, or array | no | `.json` hook files (with top-level `"hooks"` wrapper) or an inline event map (no wrapper). MERGED with `hooks/hooks.json`. |
| `mcpServers` | path, object, array | no | `.json`, `.mcpb`/`.dxt` bundle (path or https URL), or inline map. Merged with `.mcp.json`; later name wins. |
| `lspServers` | path, object, array | no | Merged with `.lsp.json`. |
| `outputStyles` | path or path[] | no | REPLACES `output-styles/`. |
| `workflows` | path or path[] | no | REPLACES `workflows/`. |
| `experimental.themes` | path or path[] | no | Replaces `themes/`. Top-level `themes` still loads with a warning. |
| `experimental.monitors` | path or inline array | no | Default `monitors/monitors.json`. Entries `{name, command, description, when?: "always" \| "on-skill-invoke:<skill>"}`. |
| `experimental.evals` | path | no | Eval dir if not `evals/` (first array entry only). |

Minimal manifest:

```json
{
  "name": "repo-conventions",
  "description": "Enforces repo conventions",
  "author": { "name": "Your Name" }
}
```

## 3. Path rules

| Rule | Detail |
|---|---|
| Prefix | Every component path is relative to the plugin root and MUST start with `./` (`commands/foo.md` fails). Exceptions: `skills` accepts `"."`; `mcpServers` accepts an https bundle URL. |
| Containment | Must resolve inside the plugin root: no `..`, no escaping symlinks, no backslashes on macOS/Linux. |
| Existence | Must exist. Errors: `<component> path escapes plugin directory`, `<component> path not found`. |
| Cache copy | Marketplace-installed plugins are COPIED to `~/.claude/plugins/cache/<marketplace>/<plugin>/<version>/`. Files outside the plugin dir are not copied, so `../shared` breaks. Symlinks inside the same marketplace are dereferenced at copy. |
| Slashes | Use forward slashes only. On Windows, substituted paths use forward slashes. |

## 4. Path variables

| Variable | Value |
|---|---|
| `${CLAUDE_PLUGIN_ROOT}` | Installed version dir. CHANGES on update. Do not write state here. |
| `${CLAUDE_PLUGIN_DATA}` | `~/.claude/plugins/data/<id>/` (chars outside `[A-Za-z0-9_-]` become `-`). Survives updates. Deleted on last uninstall unless `--keep-data`. |
| `${CLAUDE_PROJECT_DIR}` | Project root. |

- Substituted in: hook `command`/`args`, monitor `command`, MCP stdio `command`/`args`/`env`, MCP http/sse/ws `url`/`headers`/`headersHelper`, LSP `command`/`args`/`env`/`workspaceFolder`, and skill/command/agent markdown bodies.
- Exported as env vars to hook, MCP, and LSP processes. NOT present in the env of Bash-tool commands Claude runs.
- Quote rule: shell-form hooks must wrap `"${CLAUDE_PLUGIN_ROOT}"` in double quotes. Exec form (`args`) needs none.

```json
{ "type": "command", "command": "\"${CLAUDE_PLUGIN_ROOT}/scripts/guard.sh\"" }
```

```json
{ "type": "command", "command": "node", "args": ["${CLAUDE_PLUGIN_ROOT}/scripts/guard.js"] }
```

## 5. Replace vs add vs merge

| Behavior | Keys |
|---|---|
| REPLACE the default folder | `commands`, `agents`, `outputStyles`, `workflows`, `themes` (via `experimental.themes`), `monitors` |
| ADD to the default folder | `skills` |
| MERGE with the default file | `hooks` (with `hooks/hooks.json`), `mcpServers` (with `.mcp.json`, later name wins), `lspServers` (with `.lsp.json`) |

- Setting a replacing key makes the default folder ignored. Warning: `Default <folder>/ folder is ignored because the manifest sets "<key>"`.
- To avoid the warning, list the default explicitly or point at a file inside the folder: `"commands": ["./commands/", "./extras/"]`.
- Hooks present in both `hooks/hooks.json` and the manifest are merged. If you also keep the original in user settings it runs twice. Plugin hooks have no namespace prefix.

## 6. Unknown keys and reserved names

| Situation | Result |
|---|---|
| Unknown top-level key in plugin.json | Stripped. `validate` warns. |
| Unknown key inside `userConfig` options, `channels`, `lspServers`, or `monitors` entries | ERROR. The plugin does not load. |
| Unknown key in a marketplace entry | Silently ignored at load. `validate` warns. Typos load silently. |
| Plugin name starts with `claude-`, `anthropic-`, `anthropics-`, `cc-plugin-` | `validate` error. `claude plugin init` and `tag` refuse. |
| Plugin name exactly `claude`, `anthropic`, `anthropics`, `claude-code`, `claude-mods` | Error. |
| `official` next to claude/anthropic | Error. |
| claude/anthropic as a whole word elsewhere (`mcp-for-claude`) | Warning. |

Never rename a published plugin `name`. Use `displayName` for labels, or `renames` in the marketplace (see [marketplaces-and-distribution.md](marketplaces-and-distribution.md)).

## 7. Version pinning vs commit-SHA tracking

Resolution order (all source types except `command`): manifest `version` > marketplace entry `version` > source-derived.

| Source | Derived version |
|---|---|
| git sources (`github`, `url`, `git-subdir`) | 12-char commit SHA |
| `archive` | 12-char sha256 |
| relative path in a git marketplace | commit SHA of the directory |
| `npm`, non-git local | `unknown` |

| Strategy | How | Consequence |
|---|---|---|
| Pin | Set `"version": "1.2.0"` in plugin.json (or the entry) | Users get an update ONLY when you bump it. Pushing commits without bumping yields `already at the latest version`. |
| Track | Omit `version` everywhere | Every new commit is a new version. |

Do not set `version` in both plugin.json and the entry (plugin.json wins silently; validate warns). Update is detected only when the computed version changes. Old versions get `.orphaned_at` and are deleted after 14 days. Release tags: `claude plugin tag [--push]` creates `<name>--v<version>`.

Plugins loaded in place (`--plugin-dir`, a relative-path plugin in a marketplace added from a local path, skills-dir) always reflect current files at the next session or `/reload-plugins`, version ignored.

## 8. userConfig

Keys: letters, digits, underscore; not starting with a digit.

| Option field | Type | Required | Notes |
|---|---|---|---|
| `type` | `string` \| `number` \| `boolean` \| `directory` \| `file` | yes | |
| `title` | string | yes | |
| `description` | string | yes | |
| `required` | boolean | no | |
| `default` | per type | no | |
| `options` | string[] | no | String-only picker, 1-64 char labels. Needs v2.1.271+. Not allowed with `multiple` or `sensitive`: validate errors `options is only for a field of type "string" that is neither multiple nor sensitive` (checked on 2.1.292). |
| `multiple` | boolean | no | Accepted by validate on `string`, `number` and `boolean` fields; cannot combine with `options` (checked on 2.1.292). |
| `sensitive` | boolean | no | Masked; stored in the secure credential store. |
| `min` / `max` | number | no | |

Unknown option keys are errors.

```json
{
  "userConfig": {
    "api_token": {
      "type": "string",
      "title": "API token",
      "description": "Token for the internal API",
      "sensitive": true,
      "required": true
    },
    "region": {
      "type": "string",
      "title": "Region",
      "description": "Deployment region",
      "options": ["us", "eu"],
      "default": "us"
    }
  }
}
```

| Aspect | Detail |
|---|---|
| Reference syntax | `${user_config.KEY}` in MCP/LSP config, exec-form hook `args`, skill/agent content. Sensitive values become placeholders in skills/agents. |
| Env export | Hooks get `CLAUDE_PLUGIN_OPTION_<KEY>` (uppercased). |
| REJECTED in | Shell-form hook commands, monitor commands, MCP `headersHelper` (error, not run). |
| Dialog | Opens on `/plugin`, `/plugin install`, or enabling in the Installed tab. `/plugin configure <plugin>` reopens it. `claude plugin install` from the shell and `--plugin-dir` never prompt. |
| Non-interactive | `claude plugin install --config KEY=VALUE` (also `<server>.<key>=<v>` for bundled .mcpb, v2.1.285+). `claude plugin configure <id> --values-stdin`. |
| Storage | Non-sensitive values under `pluginConfigs` in settings. Sensitive values in the secure store. |
| Mods | A mod's `register(on, options)` receives the userConfig values as `options`. |

## 9. Cross-references

- Components: [classic-components.md](classic-components.md)
- Hooks: [classic-hooks-reference.md](classic-hooks-reference.md)
- Publishing: [marketplaces-and-distribution.md](marketplaces-and-distribution.md)
- Secrets: [security-and-org-policy.md](security-and-org-policy.md)
