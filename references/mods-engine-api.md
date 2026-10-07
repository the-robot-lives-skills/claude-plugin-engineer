# Mods engine API: the `$` interface

> Verified against Claude Code 2.1.292 (2026-10-07); source of truth is `<mod>/.claude-plugin/types/claude-code/index.d.ts` after first load.
> Early access. Signatures below are from the `CoreEngineInterface` declaration as digested; `(verify)` marks details to confirm in the laid-down `.d.ts`.

Back: [overview](mods-overview.md) | Events: [event catalog](mods-event-catalog.md) | Drawing: [UI rendering](mods-ui-rendering.md)

## Ground rules

| Rule | Detail |
|---|---|
| Every `$` call is an event | Hookable by name (`fs.write`, `ui.toast`, ...) and by `on('*')`. A hook above the caller may rewrite, answer `{ value }` or refuse `{ deny }` (the caller's promise rejects). Your own hooks are skipped for your own calls |
| Budget | A hook has 10 s (`ms`). Time waiting on `$` calls and `next` does not count. **`$.clock.sleep` does count** |
| Abort | `next.signal` aborts on user interrupt, a hook above settled first, or budget out. Tie long calls to it (`$.model.complete(..., { signal })`) |
| Fail open | A hook that throws is skipped. Pair gating hooks with `.catch` ([event catalog](mods-event-catalog.md#hook-failure-catch-and-re-entry)) |
| Re-entry | Inside a `.catch` handler for a re-entry, `$` calls reject |
| Typing | `$` is `EngineInterface`: the core nouns below plus any noun a plugin contract declares ([state and config](mods-state-and-config.md)) |
| In `engine.create` | `$` is `NoEngineInterface`: every property is `never`; you only return nouns |
| Write `$.ns.method(...)` in full | `claude plugin validate` finds calls by static analysis of that form. Do not alias `$.ui` into a variable if you want it listed |

## Nouns at a glance

| Noun | Purpose |
|---|---|
| `$.plugin` | This plugin's identity |
| `$.ui` | Draw, open panes, status, toast, log, notice, ask, copy, selection, blit |
| `$.model` | One-shot model calls: `complete`, `fork`, `classify` |
| `$.audio` | `play`, `speak` |
| `$.mcp` | `call`, `connect` |
| `$.session` | Transcript, cwd, model, usage, compaction, appending rows |
| `$.turn` | `abort` |
| `$.prompt` | `submit`, `read`, `fill`, `suggest`, `compose` |
| `$.tool` | `list`, `call`, `check`, `register` |
| `$.command` | `list`, `run`, `register` |
| `$.config` | `list`, `set` |
| `$.telemetry` | `log`, `mark` |
| `$.agent` | `spawn`, `list`, `register` |
| `$.fs` | `read`, `write`, `list`, `exists`, `stat`, `ancestors` |
| `$.store` | Cross-session JSON per plugin: `get`, `set`, `delete`, `keys` |
| `$.state` | Session reactive state: `get`, `set` |
| `$.clock` | `now`, `sleep`, `after`, `every` |
| `$.http` | `fetch` through the host |
| `$.process` | `run`, `spawn` |
| `$.settings` | `read` |
| `$.env` | `get`, `set` |

Not present in this build: `$.audio.record`, and any sharing of `$.store` across plugins.

## `$.plugin`

```ts
$.plugin: { name: string; root: string }
```

## `$.ui`

| Method | Signature | Doc |
|---|---|---|
| `notice` | `(tool_use_id, text \| undefined): void` | Line under the open dialog for that call; first 2,000 chars |
| `invalidate` | `(event: 'ui.render' \| 'prompt.section' \| 'prompt.context' \| 'prompt.attachment' \| 'tool.describe' \| 'command.describe' \| 'config.describe'): void` | Re-ask hooks for state **not** in `$.state`. `$.state` writes redraw readers on their own |
| `blit` | `(RasterBlitArgs \| { requestId, key, source, columns?, rows? }): Promise<UiBlitResult>` | Repaint a mounted `Raster` or `Image` without a render pass |
| `resolve` | `(e): Elements[e.surface]` (sync) | The element table (`Box`, `Text`, ...) for the surface. Only way to get elements |
| `log` | `(text, { to?: UiLogSink }?): void` | Dim transcript line. First 2,000 chars terminal, 10,000 remote |
| `ask` | `(question, string[] \| { options?, header?, multiSelect? }?): Promise<string>` | An AskUserQuestion dialog |
| `toast` | `(text, { timeoutMs? }?): void` | Transient line. Default 4000 ms. Replaces only your own toast; stack holds 50 |
| `status` | `(text \| undefined): void` | One status line per plugin under the prompt. `undefined` clears |
| `open` | `({ id, title?, focus?, closeOnEscape?, holdToasts?, rows?, columns? }): Promise<{ isPlaced: true } \| { isPlaced: false, reason }>` | Open or retitle a pane. Seating rules: [UI rendering](mods-ui-rendering.md#pane-seating) |
| `close` | `({ id }): Promise<void>` | Close a pane |
| `panes` | `(): Promise<{ id, title, isShown, isFocused, isPlaced }[]>` | List panes |
| `scroll` | `({ to, in?, block? }): Promise<UiScrollResult>` | Scroll a pane or the band |
| `focus` | `({ requestId, key }): Promise<UiFocusResult>` | Move the focus ring while the site holds the keys |
| `copy` | `({ text, surface? }): Promise<{ isCopied: true } \| { isCopied: false, reason }>` | Clipboard of the named surface (`reason`: `no-clipboard`, `no-surface`) |
| `selection` | `(): Promise<{ text, requestId? } \| undefined>` | What the person last selected with the mouse (fullscreen terminal) |

PaneOpenArgs field notes: `id` is 1-64 of `[A-Za-z0-9_-]`; `focus: true` is a request; `closeOnEscape: true`; `holdToasts: true` holds every toast while shown (dialogs only); `rows` sets inline height; `columns` sets docked width.

## `$.model`

```ts
complete({ model, prompt, system?, maxTokens?, effort?, timeoutMs? }, { signal? }?): Promise<ModelCompleteResult>
fork({ prompt }): Promise<ModelCompleteResult | { isAnswered: false, reason: 'nothing-to-fork' }>
classify(text, labels, { model? }?): Promise<string | undefined>
```

| Point | Detail |
|---|---|
| `model` | An alias (`haiku`) or a full model id, resolved and allowlist-checked like a `--model` value |
| `prompt`, `system` | `string` or `{ text, cache?: true }[]`. `cache: true` marks the end of a cached prefix. Put fixed text first |
| Result | **Never rejects on provider outcome.** `{ isAnswered: true, text, usage }` or `{ isAnswered: false, reason: 'api-error' \| 'empty-reply' \| 'aborted', usage, ... }`. `api-error` carries `status` and `error` kind, never the error text |
| Rejects only | When the engine refuses to send (blocked model, bad `maxTokens`) |
| `usage` | `ModelUsage`: four token counts (`cache_creation_input_tokens`, `cache_read_input_tokens`, ...) |
| `fork` | One tool-less question over the session's own transcript, same model and system prompt, so the API serves the prefix from cache. `nothing-to-fork` in a new session or right after `/clear` |
| Cache marks | At most the API's limit; one more returns `api-error` 400. On Bedrock, Vertex, Foundry or a gateway lead `prompt` with the fixed text and do not mark `system` |
| Hooks | A `model.complete` hook sees `prompt` and `system` as joined strings, plus `promptBlocks` and `systemBlocks` |

Always check `isAnswered`:

```ts
const r = await $.model.complete({ model: 'haiku', prompt: `One sentence: ${e.answer}`, timeoutMs: 8000 })
if (r.isAnswered) return { text: r.text }
```

## `$.audio`

| Method | Signature | Doc |
|---|---|---|
| `play` | `({ asset } \| { url } \| { base64, mime }, opts?): Promise<void>` | `asset` is a path in the plugin, e.g. `'sounds/done.wav'` |
| `speak` | `(text, { voice? }?): Promise<SpeakResult>` | Spoken up to the first 4,096 characters |

## `$.mcp`

| Method | Signature | Doc |
|---|---|---|
| `call` | `(server, tool, args?): Promise<McpToolResult>` | Call an MCP tool |
| `connect` | `(server): Promise<McpConnectResult>` | Connects one of the MCP servers **this plugin's own manifest** lists |

## `$.session`

| Method | Signature | Doc |
|---|---|---|
| `messages` | `(): Promise<{ role, text, toolUses, toolResults?, handle? }[]>` | Engine shape, **not** Messages API `content` blocks. Overloads with args return API messages or agent transcripts |
| `cwd`, `root`, `model`, `id` | `(): Promise<string>` | |
| `turns` | `(): Promise<number>` | |
| `repo` | `(): Promise<SessionRepo \| null>` | |
| `surfaces`, `surface` | `()` | Attached surfaces; this session's |
| `usage` | `(args?)` | Context and cost |
| `version` | `(): Promise<{ version, base, builtAt }>` | |
| `compact` | `({ instructions? }?)` | Compact the transcript |
| `send` | `({ to, text })` | As SendMessage |
| `append` | `({ message: { type: 'user' \| 'system', content: textBlocks }, agentId? })` | **Really appends.** `user` rows are stored `isMeta` and the model reads them; `system` is a notice the model never reads. Text blocks only. Origin `{ kind: 'plugin', name }`, door `note`. Rejects an unknown `agentId` or a run no plugin may shape |
| `authorize` | `(): Promise<SessionAuthorization>` | Opaque credential handle; the secret never reaches the plugin |

## `$.turn`, `$.prompt`

| Method | Signature | Doc |
|---|---|---|
| `$.turn.abort` | `(input): Promise<void>` | Abort the running turn |
| `$.prompt.submit` | `({ text, attachments?, asUser? })` | Queues a new turn once the session is idle. **Never folds into a running turn.** Resolves when that turn **starts**, not ends |
| `$.prompt.read` | `(): Promise<{ text, cursor }>` | The prompt box draft |
| `$.prompt.fill` | `({ text, mode?, decorations? })` | `mode`: `replace`, `append`, `insert` |
| `$.prompt.suggest` | `({ text })` | Dim Tab-to-take suggestion |
| `$.prompt.compose` | `(args?)` | Compose the system prompt sections |

## `$.tool`

| Method | Signature | Doc |
|---|---|---|
| `list` | `()` | Tools the session has |
| `call` | `(input)` typed per tool | Run a tool as this plugin. Raises `tool.call` and `classic.PreToolUse`. A plugin deny rejects or resolves errored |
| `check` | `({ tool, input })` | Ask the permission verdict |
| `register` | `({ name, description, inputSchema? })` | `name`: letters, digits, `_`, `-`, up to 64. Listed to the model as `mcp__<plugin>__<name>`. Serve it with `on('tool.call', { tool: 'mcp__<plugin>__<name>' }, ...)`; unanswered calls fail. `inputSchema` is a JSON schema object (default `{ type: 'object' }`); re-registering a name replaces it. Do it in `session.start` |

## `$.command`

| Method | Signature | Doc |
|---|---|---|
| `list` | `()` | Commands and their source (`builtin`, `plugin`, `user`, `mcp`) |
| `run` | `({ command, args? })` | Run a slash command |
| `register` | `({ name, description, argumentHint?, immediate? })` | `name` without slash (letters, digits, `_`, `-`, up to 64). `immediate: true` runs while a turn streams. Serve with `on('command.run', { command: name }, ...)`. Registering a built-in's name is refused |

## `$.config`, `$.telemetry`, `$.settings`, `$.env`

| Method | Signature | Doc |
|---|---|---|
| `$.config.list` | `(): ConfigRow[]` | Rows including `<plugin>.<field>` for `userConfig` fields |
| `$.config.set` | `({ key, value })` | Change a row (raises `config.set`) |
| `$.telemetry.log` | `(entry)` | Collector or analytics entry |
| `$.telemetry.mark` | `({ feature, kind, reason?, props? })` | |
| `$.settings.read` | `({ source? }?)` | Read settings |
| `$.env.get` | `(name)` | |
| `$.env.set` | `(name, value \| undefined)` | Affects this process and every child started after |

## `$.agent`

| Method | Signature | Doc |
|---|---|---|
| `spawn` | `({ prompt, description?, subagentType?, model?, name?, cwd? })` | Run a subagent; its answer is its `turn.complete`. Same-input calls during a still-running hook are deduped on worker replay |
| `list` | `(): AgentInfo[]` | |
| `register` | `(AgentSpec)` | Declares `<plugin>:<name>`. Do it in `session.start` |

`AgentSpec` fields: `name`, `description`, `prompt` (required); `tools?`, `disallowedTools?`, `model?`, `effort?`, `permissionMode?`, `mcpServers?`, `hooks?`, `maxTurns?`, `skills?`, `initialPrompt?`, `memory?`, `background?`, `omitClaudeMd?`, `isolation?`. A plugin's `agents/*.md` also declares types. Hide a type from the model with `agent.offer` returning `{ isOffered: false }`.

## `$.fs`

| Method | Signature | Doc |
|---|---|---|
| `read` | `(path)` or `(path, { as: 'bytes' })` | Text, or `{ base64 }` |
| `write` | `(path, text)` | |
| `list` | `(path?): FsEntry[]` | |
| `exists` | `(path)` | |
| `stat` | `(path, { resolve: true }?) => { kind, size, mtimeMs, isLink, realPath? }` | `resolve: true` resolves every link and `..`. **Build path guards on `realPath` with an allow-list**; a deny-list on spellings is best effort |
| `ancestors` | `({ names, of?, below? })` | Walk up for files such as `package.json` |

## `$.store` and `$.state`

| Call | Signature | Doc |
|---|---|---|
| `$.store.get` / `set` / `delete` / `keys` | `get(key)`, `set(key, json)`, `delete(key)`, `keys()` | Per plugin, across sessions and reloads |
| `$.state.get` | `(ref) => { value, version }` | Session-scoped, versioned. In `ui.render` a `get` subscribes the drawing |
| `$.state.set` | `(ref, value, { ifVersion? }?) => { isSet, version }` | Owner-only writes. **Denied while drawing.** Prefer `update($, atom, fn)` from handlers |

Refs are `{ plugin, key } as const` literals; families add `id`. Full contract: [state and config](mods-state-and-config.md).

## `$.clock`

| Method | Signature | Doc |
|---|---|---|
| `now` | `()` | Milliseconds |
| `sleep` | `(ms, { signal? }?)` | Counts against the hook's 10 s budget |
| `after` | `(ms, fn) => { cancel }` | Runs until cancelled or reload |
| `every` | `(ms, fn) => { cancel }` | Runs until cancelled or reload. Start from `session.start` |

## `$.http`

```ts
fetch(url, { method?, headers?, body?, auth?, socketPath? }?): Promise<{ status, ok, headers, text }>
```

Goes through the host (the mod has no network of its own). Hookable as `http.fetch`.

## `$.process`

| Method | Signature | Doc |
|---|---|---|
| `run` | `(argv, { cwd?, env?, stdin?, timeoutMs? }?) => { exitCode, stdout, stderr, isStdoutTruncated, isStderrTruncated }` | No shell (argv array). 4 MiB output cap. How a mod runs compiled code or CLIs |
| `spawn` | `({ argv, cwd?, env?, input? }) => HookStream<{ stream, text }, { code, signal }>` | Streaming child output; `for await` the stream |

## Length and rate limits worth remembering

| Limit | Value |
|---|---|
| `$.ui.log`, `$.ui.toast`, `$.ui.status` text | 2,000 chars terminal, 10,000 remote |
| Tree text drawn | first 100,000 chars |
| Command or agent `description`, `argumentHint`, pane `title` | 4,096 |
| Tool `description` as sent to the model | 2,048 |
| Tool `inputSchema` | whole; a line is logged past 65,536 chars |
| Toast stack | 50 in all, 50 per plugin queued |
| `$.process.run` output | 4 MiB |
| `$.audio.speak` text | 4,096 |
