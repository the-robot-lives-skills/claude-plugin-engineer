# Decision Guide: Which Plugin Shape?

Routes a request to the smallest correct component, across both halves of the plugin system. Verified against Claude Code 2.1.292 (2026-10-07). Mod details are early access; confirm against `<mod>/.claude-plugin/types/claude-code/index.d.ts` after first load.

## Five Questions That Decide

| # | Question | If yes, lean toward |
|---|---|---|
| 1 | Does it need to draw UI (pane, band, status text, toast, restyled row)? | Mod. No classic component draws UI. |
| 2 | Does it need to deny, rewrite, or answer a tool call or prompt with logic, state, or a model call? | Mod hook. A simple allow/deny/edit rule can stay a classic `PreToolUse` hook. |
| 3 | Does it need state that survives across sessions? | Mod `$.store` (per plugin, survives reloads), or a file under `${CLAUDE_PLUGIN_DATA}` from a classic hook or MCP server. |
| 4 | Must it be enforced by an organization? | Managed settings. Classic hooks work with `allowManagedHooksOnly`; mods use `allowManagedModsOnly`, `prependPlugins`, and `plugin.register` refusal. See [security-and-org-policy.md](security-and-org-policy.md). |
| 5 | Does it need a non-JavaScript process, a long-lived server, or a language toolchain? | Classic: command hook, MCP server, LSP server, monitor, or `bin/`. A mod can only call `$.process.run` (argv, no shell) or `$.mcp.call`. |

If every answer is no, the answer is a **skill**.

## Decision Tree

```
Start: what is the behavior?
│
├─ Instructions or a workflow Claude should follow when relevant?
│    ├─ Only when the user types it ............. skill with disable-model-invocation: true
│    ├─ Claude decides when to apply ............ skill (good description)
│    └─ Needs its own context window / tool set . agent (agents/*.md) or skill with context: fork
│
├─ A shortcut the user types (/plugin:name)?
│    ├─ Prompt template with arguments .......... skill (argument-hint); commands/*.md is legacy
│    └─ Must run code and render output ......... mod: $.command.register + on('command.run')
│
├─ Reacts to an event (tool use, prompt, session start/stop)?
│    ├─ Can a script decide from stdin JSON? ..... classic hook (command / http / mcp_tool / prompt / agent)
│    ├─ Needs `$` (state, model, fs, ui) or rewrites what runs next? ... mod hook
│    └─ Org must enforce it ..................... classic hook in managed settings, or mod in prepend tier
│
├─ Shows something on screen?
│    ├─ Persistent panel ........................ mod: Pane
│    ├─ Strip above the prompt .................. mod: AbovePrompt
│    ├─ One line under the prompt ............... mod: $.ui.status
│    ├─ Transient message ....................... mod: $.ui.toast
│    └─ Only text in the reply .................. output style, or classic hook systemMessage
│
├─ Gives the model new capabilities?
│    ├─ External API / DB / service ............. MCP server (.mcp.json)
│    ├─ Tiny in-process tool .................... mod: $.tool.register + on('tool.call')
│    └─ Language intelligence ................... LSP server (.lsp.json)
│
└─ Changes tone or format of replies? .......... output style (output-styles/*.md)
```

## Router Table (Ask to Shape)

| Ask | Shape | Half | Needs UI | Can deny/rewrite | Cross-session state | Non-JS process |
|---|---|---|---|---|---|---|
| Reusable know-how or workflow | Skill | Classic | no | no | no | no |
| `/plugin:name` prompt shortcut | Skill (`argument-hint`) | Classic | no | no | no | no |
| Specialist with own tools/context | Agent (`agents/*.md`) | Classic | no | no | `memory` field | no |
| Run script on event | Classic JSON hook | Classic | no (text only) | yes (exit 2, JSON) | file in `${CLAUDE_PLUGIN_DATA}` | yes |
| Guard or rewrite tool call with logic | Mod `tool.call` hook | Mod | no | yes (`{ deny }`, `next({...e})`) | `$.store` | `$.process.run` |
| Rewrite or drop prompt | Mod `prompt.submit` | Mod | no | yes | `$.store` | `$.process.run` |
| Live pane or sidebar | Mod `ui.render` Pane | Mod | yes | n/a | `$.state`, `$.store` | `$.process.run` |
| Band above the prompt | Mod `ui.render` AbovePrompt | Mod | yes | n/a | `$.state` | `$.process.run` |
| Status line text | Mod `$.ui.status` | Mod | yes | n/a | n/a | n/a |
| Toast | Mod `$.ui.toast` | Mod | yes | n/a | n/a | n/a |
| External service for the model | MCP server | Classic | no | no | server-defined | yes |
| Language server | LSP (`.lsp.json`) | Classic | no | no | no | yes |
| Tone/format of replies | Output style | Classic | no | no | no | no |

## Skill vs Command vs Agent

| Criterion | Skill | Command (`commands/*.md`) | Agent |
|---|---|---|---|
| Status | Current | Legacy; migration only | Current |
| Frontmatter | `name`, `description`, `when_to_use`, `argument-hint`, `allowed-tools`, `context`, `model`, ... | Same as skill except no `name`, no `paths` | `name`, `description`, `tools`, `model`, `skills`, `memory`, ... |
| Supporting files | Yes | No | No |
| Invoked by | Model or user (`/plugin:skill`) | User (`/plugin:file`) | Model delegation or `@agent-plugin:name` |
| Plugin limits | none | none | `permissionMode`, `hooks`, `mcpServers`, `initialPrompt` are ignored; ship them at plugin level |

Rule: new work uses skills. Use an agent when the work needs isolation (its own context, model, or tool set).

## Classic Hook vs Mod Hook

| Criterion | Classic JSON hook | Mod hook |
|---|---|---|
| Language | Any executable, URL, MCP tool, prompt, or agent | JavaScript or TypeScript in the engine |
| Input | stdin JSON (`tool_name`, `tool_input`, ...) | Frozen event `e` (tool args flattened) |
| Block a tool | exit 2 with stderr, or `permissionDecision: "deny"` | return `{ deny }` without `next` |
| Edit tool input | `updatedInput` (PreToolUse) | `next({ ...e, command: ... })` |
| Failure behavior | Non-blocking exit codes continue | Hook skipped (fail-open) unless `.catch` denies |
| State | Files, env | `$.state`, `$.store` |
| UI | `systemMessage` text | Panes, bands, status, toasts |
| Time limit | `timeout` per handler (default 600 s) | 10 s per hook per dispatch |
| Portability | Same format in settings.json, plugins, skill frontmatter | Claude Code engine only; hooks run in terminal, desktop Code tab, VS Code panel, `-p`, Remote Control, cloud; drawing only in terminal and desktop |
| Org enforcement | `allowManagedHooksOnly` | `allowManagedModsOnly`, `prependPlugins`, `plugin.register` |

Mods can also listen to classic events as `classic.<Event>` (for example `classic.PreToolUse`), receiving the same payload a settings hook gets on stdin. This is the bridge for incremental conversion; see playbook workflow C.

**Keep it classic when:** a shell script already works, the logic is stateless, a non-JS toolchain is required, the same hook must also live in `settings.json`, or portability to other Claude surfaces matters.

**Go mod when:** you need UI, need to rewrite an event classic hooks cannot touch (`prompt.compose`, `session.append`, `turn.complete`, `ui.render`), need `$.model` or `$.state` inside the hook, or need to register commands, tools, or agents programmatically.

## MCP vs Mod-Registered Tool

| Need | Choose |
|---|---|
| Tool talks to a network service, database, or long-lived process | MCP server; tools appear as `mcp__plugin_<plugin>_<server>__<tool>` |
| Tool is tiny and in-process (reads session state, formats text) | Mod `$.tool.register`; appears as `mcp__<plugin>__<name>`; you must answer it in `on('tool.call', { tool: 'mcp__<plugin>__<name>' }, ...)` or calls fail |
| Other harnesses must use it too | MCP server |

## Mod Recipe Table (ask, mod shape, classic equivalent)

| Ask | Mod shape | Classic equivalent |
|---|---|---|
| Live pane or sidebar | `session.start`: `$.command.register({name})`; `command.run`: `await $.ui.open({ id, title })`, return `{ text }`; `ui.render { component: 'Pane', requestId: id }` reads atoms, returns a tree sized to `e.props.bodyColumns` | None |
| Band above prompt | `ui.render { component: 'AbovePrompt' }`; return `next(e)` when `e.props.hasSurvey` or nothing to show | None |
| Status line | `$.ui.status(text)` from any hook; `undefined` clears | None in a plugin (outside plugin scope: user status line setting; verify) |
| Toast | `$.ui.toast(text, { timeoutMs })` | Hook JSON `systemMessage` (text only) |
| Block or rewrite a tool call | `on('tool.call', { tool: 'Edit' }, ...)` returning `{ deny }` or `next({ ...e, command: e.command.trim() })`, with `.catch` deny | `PreToolUse` hook: `permissionDecision`, `updatedInput` |
| React to tool results | `const ran = await next(e)`; inspect `ran.isError`, `ran.deny`, `ran.result` | `PostToolUse` / `PostToolUseFailure`: `additionalContext`, `updatedToolOutput` |
| Rewrite or drop a prompt | `on('prompt.submit', ...)` returning `next({ ...e, text })` or `{ drop: 'why' }`; hidden context via `context: [...]` | `UserPromptSubmit`: `decision: "block"`, `additionalContext` (no text rewrite) |
| Add to system prompt | `on('prompt.compose', async ($, e, next) => { const r = await next(e); return { sections: [...r.sections, { id: 'mine', text, scope: 'session' }] } })` | `SessionStart` `additionalContext`, or a skill |
| Slash command | `$.command.register` in `session.start` + `on('command.run', { command: 'x' }, async $ => ({ text }))`; draw output via a `CommandOutput` hook | Skill with `argument-hint` |
| Model-callable tool | `$.tool.register({ name, description, inputSchema })` in `session.start` + `on('tool.call', { tool: 'mcp__<plugin>__<name>' }, () => ({ result }))` | MCP server |
| Custom subagent type | `$.agent.register(AgentSpec)` (named `<plugin>:<name>`) or `agents/*.md`; hide from the model via `agent.offer` returning `{ isOffered: false }` | `agents/*.md` |
| Background poller | `session.start`: `$.clock.every(ms, fn)`; wake an idle session with `$.prompt.submit` | `experimental.monitors` (interactive sessions only) |
| Turn TL;DR | `turn.complete`: `$.model.complete({ model: 'haiku', prompt: e.answer })`, return `{ text }` | `Stop` hook `additionalContext` or `systemMessage` (approximate) |
| Redact transcript rows | `on('session.append', ($, e, next) => next({ ...e, message: redact(e.message) }))` + `.catch` placeholder | `MessageDisplay` hook `displayContent` (display only; approximate) |
| Quote mouse selection | `$.ui.selection()` then `$.prompt.fill({ text, mode: 'insert' })` | None |
| Sound on event | `$.audio.play({ asset: 'fx/done.wav' })` or `$.audio.speak(text)` | Command hook that calls a platform player (`Notification` or `Stop`) |

## Environment Checks Before Choosing a Mod

| Check | Why |
|---|---|
| Does the target surface draw? | Terminal and desktop draw; VS Code and mobile have fewer elements (mobile lacks Input, Select, Client; vscode lacks Client; only terminal has Raster and Image; terminal lacks Svg) |
| Is terminal width an issue? | Unasked panes seat from 144 columns (110 for a pane id the person opened before and has not closed by hand); panes opened from a user action seat at any width |
| Is `claude -p` or SDK in scope? | Hooks run; drawing does not; hot reload is off unless `CLAUDE_CODE_PLUGIN_DIR_WATCH=1` |
| Will an org policy refuse it? | `plugin.register` hooks and `allowManagedModsOnly` can block the module |

## Anti-Patterns

| Smell | Better |
|---|---|
| Mod written to run one shell command on `Stop` | Classic `Stop` command hook |
| Skill that tries to enforce a rule ("never edit .env") | `PreToolUse` hook; skills are advisory |
| MCP server for three pure functions | Skill with a script, or mod `$.tool.register` |
| Agent just to hold a prompt | Skill |
| `commands/` for new work | Skill |
| Mod pane for data that fits one line | `$.ui.status` |
