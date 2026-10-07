# Classic Plugin Components

Skills, legacy commands, agents, output styles, LSP servers, MCP servers, and other components a plugin can ship.

Docs: https://code.claude.com/docs/en/plugins/components , https://code.claude.com/docs/en/skills , https://code.claude.com/docs/en/sub-agents , https://code.claude.com/docs/en/plugins/manifest-reference

Verified against Claude Code 2.1.292 (2026-10-07). Hooks are covered in [classic-hooks-reference.md](classic-hooks-reference.md). Paths and variables are covered in [plugin-anatomy.md](plugin-anatomy.md).

## 1. Skills and legacy commands

### 1.1 SKILL.md frontmatter

All fields are optional. Booleans accept yes/no/on/off/1/0/true/false.

| Field | Notes |
|---|---|
| `name` | Defaults to the directory name. |
| `description` | What it does and when to use it. |
| `when_to_use` | Extra trigger text. `description` + `when_to_use` are truncated at 1,536 chars in the listing. |
| `argument-hint` | Autocomplete hint, e.g. `[file]`. |
| `arguments` | Named positional arguments. |
| `disable-model-invocation` | `true` = user-invocable only (use for side-effect skills). |
| `user-invocable` | `false` = Claude only. |
| `allowed-tools` | Space- or comma-separated list. Grants for the skill's turn. |
| `disallowed-tools` | Tools denied during the skill. |
| `model` | Model override. |
| `effort` | `low` .. `max`. |
| `context` | `fork` runs the skill in a forked context. |
| `agent` | Subagent type for `context: fork`: `Explore`, `Plan`, `general-purpose`, or a custom agent. |
| `background` | Run in the background. |
| `hooks` | Hooks active for the rest of the session once the skill is invoked. |
| `paths` | Glob activation. |
| `shell` | `bash` or `powershell`. |
| `metadata`, `license`, `compatibility` | Informational. |

Substitutions available in the body:

| Token | Meaning |
|---|---|
| `$ARGUMENTS`, `$0`.., `$ARGUMENTS[N]`, `$name` | Invocation arguments. |
| `${CLAUDE_SESSION_ID}`, `${CLAUDE_EFFORT}` | Session values. |
| `${CLAUDE_SKILL_DIR}`, `${CLAUDE_PROJECT_DIR}` | Directories. |
| `${CLAUDE_PLUGIN_ROOT}`, `${CLAUDE_PLUGIN_DATA}` | Plugin directories. |
| ``!`cmd` `` or a ```` ```! ```` fenced block | Dynamic injection. 2 minute timeout. Failure aborts the invocation. Not run for claude.ai-synced skills. |

### 1.2 Plugin skill naming and control

| Aspect | Detail |
|---|---|
| Command name | `/<plugin>:<dir-or-name>`. The short `/<name>` also works if unambiguous. |
| Double prefix | If frontmatter `name` already carries the plugin prefix it is not doubled (v2.1.246+). |
| Settings override | `skillOverrides` per skill: `on`, `name-only`, `user-invocable-only`, `off`. |
| claude.ai upload subset | name, description, license, compatibility, metadata, allowed-tools only. |
| Live reload | Skill directory edits are detected in-session. Hooks, `.mcp.json`, agents need `/reload-plugins`. |
| Context cost | Every enabled skill/agent/command description is in context every turn. Check with `claude plugin details <plugin>` and `/skill-doctor`. |

```markdown
---
name: review-conventions
description: Reviews a diff against this repo's conventions. Use when the user asks to review, lint, or check changes against house style.
allowed-tools: Read Grep Glob
---

Check the diff against ${CLAUDE_PLUGIN_ROOT}/skills/review-conventions/RULES.md.
```

### 1.3 Legacy commands

| Aspect | Detail |
|---|---|
| Location | `commands/<file>.md` becomes `/plugin:file`. A subdirectory adds a segment: `/plugin:db:migrate`. |
| Frontmatter | Same as skills EXCEPT no `name` and no `paths`. |
| Supporting files | Not supported. |
| Manifest | `commands` key REPLACES `commands/`. Map form entries: `{source \| content, description, argumentHint, model, allowedTools}`. |
| Guidance | Legacy. Keep for migration only. Prefer `skills/`. |
| URL note | `/docs/en/slash-commands` now serves the skills page. |

## 2. Agents (subagents)

Location: `agents/*.md` (subfolders allowed). Manifest `agents` key REPLACES the folder and accepts `.md` files only.

### 2.1 Frontmatter

| Field | Plugin agents |
|---|---|
| `name` (required) | Supported. No leading `-`, no `:`. |
| `description` (required) | Supported. |
| `model` | Supported: `sonnet`, `opus`, `haiku`, `fable`, a full id, or `inherit`. |
| `effort` | Supported. |
| `maxTurns` | Supported. |
| `tools` | Supported. |
| `disallowedTools` | Supported. |
| `skills` | Supported. |
| `memory` | Supported: `user`, `project`, `local`. |
| `background` | Supported. |
| `omitClaudeMd` | Supported. |
| `isolation` | Supported; only `worktree`. |
| `color` | Supported: red, blue, green, yellow, purple, orange, pink, cyan. |
| `experimental.cacheTtl` | Supported. |
| `permissionMode` | **IGNORED** for plugin agents. |
| `hooks` | **IGNORED** for plugin agents. |
| `mcpServers` | **IGNORED** for plugin agents. |
| `initialPrompt` | **IGNORED** for plugin agents. |

If you need the ignored keys, ship hooks and MCP servers at plugin level, or copy the agent into `.claude/agents/`.

| Aspect | Detail |
|---|---|
| Scoped name | `<plugin>:<name>` or `<plugin>:<subdir>:<name>`. Invoke with `@agent-plugin:name`. |
| Bad frontmatter | An unparseable plugin agent still loads under its filename with description `Agent from <plugin> plugin`. |
| Precedence | managed > `--agents` CLI > project `.claude/agents` > user `~/.claude/agents` > plugin. |
| Validation | `claude plugin validate <dir-named-agents>` checks frontmatter (v2.1.233+). |

```markdown
---
name: convention-reviewer
description: Reviews diffs for repo convention violations. Use proactively after code changes.
model: sonnet
tools: Read, Grep, Glob
maxTurns: 12
color: cyan
---

You review diffs against the repo conventions. Report file:line and the rule broken. Do not edit files.
```

## 3. Hooks

Plugin hooks live in `hooks/hooks.json` or the manifest `hooks` key and are merged. See [classic-hooks-reference.md](classic-hooks-reference.md). Skills and subagents may carry `hooks` in frontmatter; plugin-shipped agents cannot.

## 4. MCP servers

| Aspect | Detail |
|---|---|
| Location | `.mcp.json` at plugin root (with or without the `mcpServers` wrapper), or manifest `mcpServers` (path, inline map, array, or `.mcpb`/`.dxt` bundle). |
| Merge | Manifest and `.mcp.json` are merged; later name wins. |
| Display name | `plugin:<plugin>:<server>` in `/mcp`. |
| Tool name | `mcp__plugin_<plugin>_<server>__<tool>`. Use this in permission rules, hook matchers, and eval `--allow-tools`. A matcher on the server name alone never fires. |
| Reload | Unchanged servers keep their connection across `/reload-plugins`. Adding or removing one needs `/reload-plugins --force` (it invalidates the prompt cache). |
| Hosting | Stdio servers run on Claude Code and desktop Cowork but not claude.ai. Use an https URL for connector reach. |
| Validation | `claude plugin validate` checks `.mcp.json` entries (v2.1.281+). |
| Variables | `${CLAUDE_PLUGIN_ROOT}`, `${CLAUDE_PLUGIN_DATA}`, `${user_config.KEY}` substitute in `command`, `args`, `env`, `url`, `headers`. `${user_config.*}` is rejected in `headersHelper`. |

```json
{
  "mcpServers": {
    "repo-facts": {
      "command": "node",
      "args": ["${CLAUDE_PLUGIN_ROOT}/servers/repo-facts.js"],
      "env": {
        "FACTS_DIR": "${CLAUDE_PLUGIN_DATA}",
        "API_TOKEN": "${user_config.api_token}"
      }
    }
  }
}
```

Never hardcode secrets in `.mcp.json`. Use `userConfig` with `sensitive: true` (see [security-and-org-policy.md](security-and-org-policy.md)).

## 5. Output styles

| Aspect | Detail |
|---|---|
| Location | `output-styles/<name>.md`. Manifest `outputStyles` REPLACES the folder. |
| Frontmatter | `name`, `description`. |
| Display | Appears in `/output-style` as `<plugin>:<name>`. |

```markdown
---
name: terse
description: Short answers, no preamble.
---

Answer in as few words as possible.
```

## 6. LSP servers

Location: `.lsp.json` at plugin root, a map of name to config with no wrapper. Manifest `lspServers` merges with it. The plugin does not install the language server binary. Log to stderr only.

| Key | Required | Notes |
|---|---|---|
| `command` | yes | |
| `args` | no | |
| `extensionToLanguage` | **yes** | Map of file extension to language id. |
| `transport` | no | `stdio` or `socket`. |
| `env`, `initializationOptions`, `settings`, `workspaceFolder` | no | |
| `startupTimeout`, `shutdownTimeout`, `requestTimeout` | no | `requestTimeout` default 60000 (v2.1.288). |
| `restartOnCrash`, `maxRestarts`, `diagnostics` | no | |

An invalid entry skips the whole file. Unknown keys are errors. `claude plugin validate` does NOT read `.lsp.json` (it does check manifest-referenced `lspServers` paths since 2.1.284).

```json
{
  "go": {
    "command": "gopls",
    "args": ["serve"],
    "extensionToLanguage": { ".go": "go" },
    "restartOnCrash": true,
    "maxRestarts": 3
  }
}
```

## 7. Other components

| Component | Location | Notes |
|---|---|---|
| Themes | `themes/<slug>.json` | `{"name":"Dracula","base":"dark","overrides":{"claude":"#bd93f9"}}`. Read-only; edits copy to the user dir. Manifest key `experimental.themes`. |
| Workflows | `workflows/*.js` | Manifest `workflows` REPLACES the folder. |
| Monitors | `monitors/monitors.json` | Array of `{name, command, description, when?}`. Interactive sessions only. `${user_config.*}` rejected in monitor commands. |
| Channels | manifest `channels` | `{server, displayName?, userConfig?}` bound to one of the plugin's MCP servers. |
| `bin/` | plugin root | Executables on the Bash tool PATH while enabled. claude.ai and Cowork refuse such plugins. |
| `settings.json` | plugin root | Only `agent` and `subagentStatusLine` take effect. |
| Mod modules | `hooks/hooks.json` `"modules"` | Function-hook mods. See [mods-overview.md](mods-overview.md). |

## 8. Component quick chooser

| Need | Component |
|---|---|
| Teach Claude a procedure or knowledge | Skill |
| User-typed shortcut with arguments | Skill with `disable-model-invocation: true` |
| Isolated worker with its own tools and context | Agent |
| Deterministic guard or automation on events | Hook |
| External tools or data | MCP server |
| Language intelligence | LSP server |
| Change tone or format | Output style |
| Deep behavior change, live UI | Mod (see [decision-guide.md](decision-guide.md)) |
