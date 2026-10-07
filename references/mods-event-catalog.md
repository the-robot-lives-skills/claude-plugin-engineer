# Mods event catalog: every `on()` event

> Verified against Claude Code 2.1.292 (2026-10-07); source of truth is `<mod>/.claude-plugin/types/claude-code/index.d.ts` after first load.
> Early access: names and shapes may change between releases. Fields marked `(verify)` were not fully spelled out in the sources read.

Back: [overview](mods-overview.md) | Calls you make from inside a hook: [engine API](mods-engine-api.md) | UI events in depth: [UI rendering](mods-ui-rendering.md)

## Patterns and matchers

```ts
type Pattern = EventName | Glob | Negation   // 'tool.call' | 'classic.*' | '*' | '!tool.*'
on(pattern, hook)
on(pattern, matcher, hook)
```

| Rule | Detail |
|---|---|
| Matcher | A partial object over the input's known keys. Values: literal, `RegExp`, array (any-of), or a nested matcher. Matching narrows `e`'s type |
| Examples | `{ tool: 'Edit' }`, `{ component: 'Pane', requestId: PANE }`, `{ props: { origin: { kind: 'task-notification' } } }`, `{ path: /\.env$/ }` |
| One function, many events | `next.event` says which event raised; `next.is(pattern, e)` narrows |
| `telemetry.*` | Hooked by name only. `*` and negations do not select telemetry. The stream is picked in the matcher: `on('telemetry.log', { to: 'collector' }, hook)` (string literal or list) |
| `e` | `Frozen<Args<E>>`, deeply readonly. Rewrite with `next({ ...e, x })` |
| Built-in tool names | `e.tool === 'Bash'` narrows via `claude-code-tools/index.d.ts`. Glob and Grep are not registered on native macOS or Linux builds; compare `String(e.tool)` |

## Hook failure, `.catch` and re-entry

A hook that throws, times out or returns a wrong shape is skipped and the chain continues. `on(...).catch(handler)` is asked in its place; inside, `next.error` is a `HookFailure` (`kind: 'throw' | 'timeout' | 're-entry'`, `cause?: 'lent'`, `message?`, `budget`) and `next.called` says whether `next` was already called.

```ts
on('tool.call', { tool: 'Edit' }, ($, e, next) =>
  PROTECTED.test(e.file_path)
    ? { deny: `${$.plugin.name}: ${e.file_path} is protected here.` }
    : next(e),
).catch(($, e, next) =>
  next.called ? next(e) : { deny: `${$.plugin.name}: its guard failed.` })
```

| Case | Behavior |
|---|---|
| `next.called` true | `next(e)` in the handler **replays** the settled result; nothing runs twice. Hence: judge before calling `next` |
| Re-entry | A hook never runs under its own frame. When another hook beneath this hook's own `$` call re-raises the event, the handler is asked instead: `next.error.kind === 're-entry'`, `next.called` false, and `$` calls inside the handler reject. Decide from `e` and `next` alone |
| `cause: 'lent'` | The event was raised under a noun called beneath this hook |
| Re-entry-aware form | `.catch(($, e, next) => next.error.kind === 're-entry' ? (e.tool === 'Bash' ? { deny: 'why' } : next(e)) : next.called ? next(e) : { deny: 'why' })` |
| `tool.check` | `{ decision: 'deny' }` is the handler's refusal either way |
| Handler throws | The hook is left skipped too |

`claude plugin validate` lists gating sites as `gating hook with .catch:` or `gating hook without .catch:` (JSON `gatingHooks`). See [testing and validation](mods-testing-and-validation.md).

## Index of engine events

| Event | Group | Streams | One-line |
|---|---|---|---|
| `tool.call` | tools | | Run, deny or answer a tool call |
| `tool.check` | tools | | The permission verdict for a call |
| `tool.describe` | tools | | The description the model reads for a tool |
| `agent.offer` | agents | | Whether an agent type is offered to the model |
| `agent.spawn` | agents | | A subagent about to start |
| `prompt.submit` | prompt | | A prompt entering the session |
| `prompt.fill` | prompt | | Text placed into the prompt box |
| `prompt.suggest` | prompt | | Dim Tab-to-take suggestion |
| `prompt.edit` | prompt | | Each edit or paste in the box |
| `prompt.autocomplete` | prompt | | Autocomplete rows |
| `prompt.section` | prompt | | One system-prompt section |
| `prompt.context` | prompt | | First user message's context blocks |
| `prompt.compose` | prompt | | The whole system prompt as sections |
| `prompt.attachment` | prompt | | Injected reminder, mode or file message |
| `prompt.mention` | prompt | | An `@path` mention |
| `ui.render` | ui | | Draw a component |
| `ui.resolve` | ui | | Restyle a surface's element table |
| `ui.press` `ui.input` `ui.select` | ui | | Button, Input, Select actions |
| `ui.message` | ui | | A `Client` posted data |
| `ui.fault` | ui | | A `Client` failed |
| `ui.scroll` `ui.focus` | ui | | Pane or band scrolled or focus moved |
| `command.run` | commands | | A slash command ran |
| `command.describe` | commands | | A command's typeahead description |
| `config.set` `config.describe` | config | | `/config` row change or label |
| `skill.prompt` | misc | | The prompt a skill gives the model |
| `attribution.text` | misc | | Git attribution text |
| `telemetry.log` `telemetry.mark` | telemetry | | Analytics or collector entries |
| `session.start` | session | | Session ready |
| `session.receive` | session | | Relay, peer or Remote Control delivery |
| `session.append` | session | | Every transcript row |
| `session.send` | session | | SendMessage |
| `session.compact` | session | | Compaction |
| `session.attach` `session.detach` | session | | Remote client roster |
| `session.measure` | session | | Usage and rate-limit changes |
| `session.end` | session | | Session ending or clearing |
| `plugin.register` | plugins | | A hooks module about to join |
| `turn.start` | turn | | A turn begins |
| `turn.step` | turn | stream | Each model request |
| `turn.complete` | turn | | A turn ends |
| `engine.create` | plugins | | Add nouns to `$` |
| `process.spawn` | process | stream | A child process's output |
| `classic.<Event>` | classic | | Settings-hook events as function hooks |
| every `$` call | ops | | `fs.write`, `http.fetch`, `state.set`, `ui.toast`, ... |

## Tool events

### `tool.call`

| | |
|---|---|
| Matcher keys | `tool`, `tool_use_id`, and the tool's own arguments flattened (`command`, `file_path`, ...), `agentId?` |
| Result | `{ result, context? }` or `{ deny }`; core adds `ref`, `text`, `isReadOnly?`, or `{ isError: true, result, text? }` |
| Answer | Return `{ deny: 'reason' }` or `{ result }` without `next`: the model gets that. `deny` becomes an error result carrying the text |
| Rewrite | `next({ ...e, command: e.command.trim() })` |
| React | `const ran = await next(e)`; inspect `ran.deny`, `ran.isError`, `ran.result`, `ran.text` |
| `context` | `string[]` the model reads after the result; the user never sees it |
| Caveat | A `deny` returned after `next` resolved undoes nothing: the tool ran. Permission prompt and the tool itself run inside `next` |

```ts
on('tool.call', { tool: 'Bash' }, async ($, e, next) => {
  const ran = await next({ ...e, command: e.command.trim() })
  const hasFailed = ran.deny === undefined && ran.isError === true
  $.ui.status(hasFailed ? `failed: ${e.command.slice(0, 40)}` : undefined)
  return ran
})
```

Registered tools (`$.tool.register`) are served by a hook on `{ tool: 'mcp__<plugin>__<name>' }`; an unanswered call fails.

### `tool.check`

| | |
|---|---|
| Input | `tool`, `input`, `tool_use_id?`, `agentId?`, `ceiling?` |
| Result | `{ decision, reason?, rule?, hook?, ceiling? }` |
| Timing | After `tool.call` and PreToolUse hooks, before the permission mode settles an ask |
| Semantics | `next(e)` only reads the engine's verdict and runs nothing. A guard's refusal here is `{ decision: 'deny' }` |

### `tool.describe`

Input `tool`, `description`, `isDeferred?`, `provider`. Result `{ description, isDeferred? }`. Called once per tool per session; unstable answers spend prompt cache, so answer deterministically. Tool description reaches the model up to 2,048 characters.

## Agent events

| Event | Input | Result | Notes |
|---|---|---|---|
| `agent.offer` | `agent`, `description`, `source`, `provider` | `{ isOffered }` | `{ isOffered: false }` hides the type from the model and refuses its dispatch; the plugin's own `$.agent.spawn` still runs it. Registered types are named `<plugin>:<name>` |
| `agent.spawn` | `tool_use_id`, `prompt`, `description`, `subagentType`, `provider`, `model?`, `parentModel`, `parentAgentId?`, `permissionMode?`, `background`, `fork`, `isTeammate?`, `workflow?{runId,agentIndex}`, `name?`, `cwd?` | `{ model, agentId?, teammateId? }` or `{ deny }` | Runs before the model is resolved. For workflow `agent()` spawns only `deny` applies |

## Prompt events

### `prompt.submit`

| | |
|---|---|
| Input | `text`, `attachments?`, `context?`, `turnId?`, `wait`, `origin` (PromptOrigin) |
| Result | `{ text, context?, origin? }` or `{ drop: reason }` |
| Rewrite | `next({ ...e, text })`; the on-screen message follows. Hidden context: pass `context: [...]` |
| Drop | `{ drop: 'why' }` without `next`. A `context` beside a drop is ignored. Reason is kept to 4,096 characters |
| Note | `next` runs UserPromptSubmit settings hooks as well |

```ts
on('prompt.submit', ($, e, next) =>
  /\bpassword\b/i.test(e.text) ? { drop: 'Do not paste credentials.' } : next(e),
).catch(($, e, next) => next.called ? next(e) : { drop: `${$.plugin.name}: guard failed.` })
```

### Other prompt events

| Event | Input | Result | Notes |
|---|---|---|---|
| `prompt.fill` | `text`, `mode` (`replace`/`append`/`insert`), `origin`, `decorations?` | `{ isFilled }` | Draft placed into the prompt box |
| `prompt.suggest` | `text`, `origin` | `{ isShown }` | Dim Tab-to-take suggestion |
| `prompt.edit` | `origin`, `key?`, `text`, `cursor`, `start`, `end`, `inputText` | `{ text, cursor }` | Each edit or paste |
| `prompt.autocomplete` | `text`, `cursor`, `token`, `start` | `{ suggestions: { text, label?, description? }[] }` | Rows join beneath the engine's; nothing waits on it |
| `prompt.section` | `name` (e.g. `env_info_simple`, `memory`), `text` or `null` | `{ text }` (`null` drops) | Cached until `$.ui.invalidate('prompt.section')` |
| `prompt.context` | `blocks: { name, text }[]`, `instructionFiles?` | `{ blocks, instructionFiles? }` | Once per conversation: first user message's context blocks |
| `prompt.compose` | `model`, `promptModel`, `surfaces`, `tools`, `outputStyle`, `traits` | `{ sections: { id, text, scope }[] }` | Every `shared` section precedes every `session` one. Append yours with `scope: 'session'`; use ids `<plugin>:<name>`. Ids vary by traits (`lean`, `bare`); read them off `next(e)` |
| `prompt.attachment` | union per attachment kind | `{ text }` (`null` drops) | Per injected reminder, mode or mentioned-file message; answer held per attachment for the process |
| `prompt.mention` | `mention`, `path`, `offset?`, `limit?`, `agentId?` | `{ type, context? }` or `{ deny }` | Per `@path` (not directories) before the read. No `tool.call` is raised for it. Gating |

```ts
on('prompt.compose', async ($, e, next) => {
  const r = await next(e)
  return { sections: [...r.sections, { id: `${$.plugin.name}:house-style`, text: 'Prefer small diffs.', scope: 'session' }] }
})
```

## UI events (summary; props and surfaces in [UI rendering](mods-ui-rendering.md))

| Event | Input | Result | Semantics |
|---|---|---|---|
| `ui.render` | `surface`, `component`, `requestId`, `viewport?`, `props` | tree (`RenderElement`) | Raised once per input value, width, load or invalidate; a repaint reuses the answer. Return a tree, `next({ ...e, props })`, or `next(e)` |
| `ui.resolve` | `surface`, `component` (never props) | the surface's element table | At plugin load, once per surface x component x plugin; return a restyled table |
| `ui.press` | `plugin`, `element`, `component`, `requestId`, `surface`, `link?` | `{ element }` | `next` runs hooks beneath, then the element's own `onPress` |
| `ui.input` | as press plus `kind: 'change' \| 'submit'`, `value` | `{ element, value }` | `next` runs `onInput` or `onSubmit` with the value as the chain left it |
| `ui.select` | as press plus `value` | `{ element, value }` | `next` runs `onSelect` |
| `ui.message` | `surface`, `component`, `requestId`, `element`, `module`, `data` | `{ props? }` | Only this plugin's hooks; a `Client` called `surface.post(data)` |
| `ui.fault` | as press plus `phase`, `reason` | `{}` | A `Client` failed; observe only |
| `ui.scroll` | `component`, `requestId`, `offset`, `by`, `bodyRows`, `contentRows`, `origin`, `pointer?` | `{}` or `{ deny }` | Pane body or AbovePrompt window moved |
| `ui.focus` | `component`, `requestId`, `plugin?`, `element?`, `origin` | `{}` or `{ deny }` | Focus ring moved. `{ deny }` keeps it where it was |

## Command and config events

| Event | Input | Result | Notes |
|---|---|---|---|
| `command.run` | `command` (no slash), `args`, `origin`, `presentation { isFullscreen, columns }` | `{ text?, context?, exitCode?, ref? }` | Typed `/name args` or `$.command.run`. Registered commands have no core: **your hook answers**. `exitCode` (0-255) applies when the command was the whole prompt of `claude -p` |
| `command.describe` | `command`, `description`, `argumentHint?`, `isHidden`, `immediate`, `provider` | `{ description, argumentHint, isHidden }` | Typeahead and `/help`; cached until invalidate |
| `config.set` | `key`, `value`, `previous`, `provider`, `origin` | `{ value }` or `{ deny }` | A `/config` row change. Clamp with `next({ ...e, value })`. Gating |
| `config.describe` | `key`, `label`, `description?`, `isHidden`, `provider` | `{ label, description, isHidden }` | |

A `command.run` hook that answers only its own literally-registered command and does not read `next` is reported by validate as `answers its own command:` (not a gate). To draw the command's output row as a tree, hook `{ component: 'CommandOutput', props: { command: 'mine' } }` on `ui.render`.

## Misc events

| Event | Input | Result | Notes |
|---|---|---|---|
| `skill.prompt` | `skill`, `text` | `{ text }` | Rewrite the skill prompt the model reads |
| `attribution.text` | `kind: 'commit' \| 'pr' \| 'exemption' \| 'remedy'`, `text` | `{ text }` | Rewrite git attribution text |
| `telemetry.log` | `{ to: 'anthropic', event, props? }` or a record entry (`to: 'collector'`) | `{ value: undefined }` or `{ deny }` | `to` is pinned; only the payload can be rewritten |
| `telemetry.mark` | `feature`, `kind`, `reason?`, `props?` | same | Always `anthropic` |

## Session events

| Event | Input | Result | Notes |
|---|---|---|---|
| `session.start` | `cwd`, `surface`, `isInteractive` | `{ cwd }` | Once per process per plugin before the first prompt, **awaited** (so `$.tool.register` is listed on turn one). Again on each fresh load (reload). **Not** after `/clear`. The place to register commands, tools, agents, timers |
| `session.receive` | `origin`, `text`, `event?`, `agentId?` | `{ text }` or `{ consumed }` | Relay, peer or Remote Control delivery before queueing |
| `session.append` | `message { type, name, role, isMeta, content }`, `door`, `origin`, `uuid`, `agentId?` | `{ message, uuid }` | See below |
| `session.send` | `to`, `text`, `origin`, `agentId?` | `{ isDelivered: true }` or `{ isDelivered: false, reason }` | SendMessage and `$.session.send` |
| `session.compact` | `trigger`, `agentId?`, `instructions?`, `messages` | `{ messages, tokensBefore?, tokensAfter?, usage? }` or `{ skip }` | Rewrite instructions or messages, answer with your own summary, or veto |
| `session.attach` / `session.detach` | `surface`, `clientId`, `viewport?` (detach adds `reason`) | `{ clientId }` | Remote client roster; observe |
| `session.measure` | `context`, `rateLimits`, `cost?`, `changed` | `{ changed }` | Pushed usage changes |
| `session.end` | `reason` (`clear`, `resume`, `logout`, `prompt_input_exit`, `other`, ...), `sessionId`, `resume` | `{ sessionId }` | After SessionEnd settings hooks; one short bound for the whole chain. `/clear` gives `reason: 'clear'` and no new `session.start` |

### `session.append` (transcript rewrite)

Every row a conversation keeps passes through this event, once, in the main conversation and every subagent's (`agentId` names the loop).

| Field | Meaning |
|---|---|
| `door` | Route: `prompt`, `command`, `response`, `tool-result`, `tool-message`, `delivery`, `attachment`, `hook-context`, `note`, `compaction`, `notice` |
| `origin` | Who caused the row: a prompt's sender, `{ kind: 'model', model }`, `{ kind: 'tool', tool }`, the engine, a settings hook, a plugin |
| `message` | `type`, `name`, `role`, `isMeta`, `content` (blocks as the Messages API spells them) |
| Pinned | Everything except `message.content`. Changing a pinned field fails the hook (skipped) |

Rewrite `content` with `next({ ...e, message })`: text blocks may be edited, added, dropped, reordered; a `tool_result`'s `content` and `is_error` may change. Image or document blocks may be dropped or moved, not changed or added. The bottom restores `thinking`, `redacted_thinking`, `tool_use` blocks and every tool_result id. A row left empty is stored as `(no content)`. Answering without `next` skips the hook and keeps the row: **rows the engine appends cannot be refused**.

`$.session.append` is the same dispatch from a plugin and **really appends**. Via that call a plugin above can refuse with `{ deny: reason }` before `next`.

```ts
on('session.append', ($, e, next) => next({ ...e, message: redact(e.message) }))
  .catch(($, e, next) => next({ ...e, message: placeholderFor(e.message) }))
```

To change a prompt's words everywhere, rewrite at `prompt.submit`, before they are queued.

## Plugin and engine events

| Event | Input | Result | Notes |
|---|---|---|---|
| `plugin.register` | `name`, `tier`, `root`, `version?`, `provenance`, `uses { events, calls, env?, state? }` | `{ allow: true }` or `{ refuse }` | Per hooks module about to join (load and reload). Refusal means none of its hooks, nouns or tools. Org policy use; gating. Hook sees `e.uses.calls`, `e.tier`; return `{ refuse: reason }` or `next(e)`; see [overview](mods-overview.md#pluginregister-policy-mods) |
| `engine.create` | `plugins: string[]` | partial `$` | `$` here is `NoEngineInterface` (every property `never`). Add nouns by returning them. Runs before any other hook of the plugin. Outside the `user` tier, withhold nouns |

## Turn events

| Event | Input | Result | Notes |
|---|---|---|---|
| `turn.start` | `text`, `turnId` | `{ turnId }` | Observe |
| `turn.step` (stream) | `turnId`, `index`, `model`, `effort?`, `messageCount`, `agentId?` | `{ turnId, index, answer, toolUses, serverToolUses?, stopReason, usage }` | Per model request (main or subagent). `next({ ...e, model })` or `effort` resends the request; `turnId`, `index`, `messageCount` are pinned |
| `turn.complete` | `answer`, `durationMs`, `isAborted`, `turnId`, `agentId?`, `usage?`, `reason` (+`refusal` when `reason: 'refusal'`) | `{ text }` | Return a different `{ text }` to show beneath the answer (a TL;DR). The transcript record is unchanged |
| `process.spawn` (stream) | the spawn input (`argv`, `cwd?`, `env?`, `input?`) | `{ code, signal }` | A child's output chunk by chunk |

## Streaming events

Only `turn.step` and `process.spawn` stream. The hook **must be an async generator** (`async function* ($, e, next) {}`); no other form loads there.

| Part | Meaning |
|---|---|
| `next(e)` | The stream beneath: `HookStream<C, R> = AsyncGenerator<C, R> & { result: Promise<R> }` |
| `yield* next(e)` | Forward every chunk; evaluates to the final result |
| `for await (const c of next(e))` | Rewrite chunk by chunk |
| `yield chunk` without `next` | Answers alone |
| Mid-stream failure | The hook "is left where it stood" |
| Chunks | `TurnStepChunk = Text \| Thinking \| Tool \| Input \| Stop \| Engine` with fields `text {kind:'text', index, text}`, `thinking {kind:'thinking', index, text}`, `tool {kind:'tool', index, id, name, input}`, `input {kind:'input', index, json}`, `stop {kind:'stop', stopReason, usage}`, `engine {kind:'engine', ref}`; `ProcessSpawnChunk = { stream: 'stdout' \| 'stderr', text }` |
| Caller side | `$.process.spawn({ argv })` returns the stream; the loop's end is the child's end |
| Budget | `$.clock.sleep` in a generator pays every sleep from its one budget |

```ts
// Count stdout bytes of every child process without altering the stream.
on('process.spawn', async function* ($, e, next) {
  let bytes = 0
  const stream = next(e)
  for await (const chunk of stream) {
    if (chunk.stream === 'stdout') bytes += chunk.text.length
    yield chunk
  }
  const done = await stream.result
  $.ui.status(`child exited ${done.code}, ${bytes} bytes out`)
  return done
})
```

(The explicit `for await` + `stream.result` shape follows `HookStream` above; `yield* next(e)` is the shorter forward-only form. Verify the generator return form against the laid-down `.d.ts`.)

## Every `$` call is a hookable event

Calls on `$` are op events. Hooks reach them by name (`fs.write`, `http.fetch`, `state.set`, `ui.toast`, ...) and by `on('*')`.

| Rule | Detail |
|---|---|
| Result shape | `{ value } \| { deny }` |
| Above the caller | A hook may pass (`next(e)`), rewrite (`next({ ...e, x })`), answer `{ value }`, or refuse `{ deny }` (the caller's promise rejects) |
| Own calls | The calling plugin's own hook is skipped for its own call. `next.origin` names the caller |
| Plugin nouns | Declared plugin nouns' methods become events `<noun>.<method>` with result `{ value } \| { deny }` |
| Changing another plugin's state | Hook `state.set` with a matcher `{ plugin, key }` and pass a different `value` |

Op event names (`OpEventOf`):

| Noun | Events |
|---|---|
| model | `model.complete` `model.classify` `model.fork` |
| audio | `audio.play` `audio.speak` |
| mcp | `mcp.call` `mcp.connect` |
| session | `session.cwd` `session.root` `session.model` `session.turns` `session.id` `session.messages` `session.repo` `session.surface` `session.surfaces` `session.authorize` `session.usage` `session.version` |
| turn, prompt | `turn.abort` `prompt.read` |
| tool, command, config, agent | `tool.list` `tool.register` `command.list` `command.register` `config.list` `agent.list` `agent.register` |
| ui | `ui.toast` `ui.status` `ui.log` `ui.notice` `ui.invalidate` `ui.open` `ui.close` `ui.panes` `ui.selection` `ui.copy` `ui.blit` |
| fs | `fs.read` `fs.write` `fs.list` `fs.exists` `fs.stat` `fs.ancestors` |
| store, state | `store.get` `store.set` `store.delete` `store.keys` `state.get` `state.set` |
| clock | `clock.now` `clock.sleep` `clock.after` `clock.every` |
| network, process | `http.fetch` `process.run` `process.spawn` (stream) |
| settings, env | `settings.read` `env.get` `env.set` |

```ts
// Veto every file write outside the project, for any plugin but this one.
on('fs.write', async ($, e, next) => {
  const root = await $.session.root()
  return String(e.path).startsWith(root) ? next(e) : { deny: 'writes are confined to the project' }
}).catch(($, e, next) => next.called ? next(e) : { deny: 'fs guard failed' })
```

(The `fs.write` event input is declared `{ path, text }`; its value is `void`.)

## Classic bridge: `classic.<Event>`

Settings-hook events are hookable as function hooks. `e` is exactly what that settings hook receives on stdin (base fields including `transcript_path`).

| Names |
|---|
| `ConfigChange` `CwdChanged` `DirectoryAdded` `Elicitation` `ElicitationResult` `FileChanged` `InstructionsLoaded` `MessageDisplay` `Notification` `PermissionDenied` `PermissionRequest` `PostCompact` `PostModelSwitch` `PostToolBatch` `PostToolUse` `PostToolUseFailure` `PreCompact` `PreModelSwitch` `PreToolUse` `SessionEnd` `SessionStart` `Setup` `Stop` `StopFailure` `SubagentStart` `SubagentStop` `TaskCompleted` `TaskCreated` `TeammateIdle` `UserPromptExpansion` `UserPromptSubmit` `WorktreeCreate` `WorktreeRemove` |

Result is a `ClassicResult` subset: `block?`, `preventContinuation?`, `stopReason?` plus per-event `hookSpecificOutput` fields.

| Event | Notable result fields |
|---|---|
| `classic.UserPromptSubmit` | `additionalContext`, `sessionTitle`, `suppressOriginalPrompt` |
| `classic.SessionStart` | the above plus `initialUserMessage`, `watchPaths`, `reloadSkills` |
| `classic.PostToolUse` | `additionalContext`, `updatedToolOutput`, `updatedMCPToolOutput` |
| `classic.PermissionRequest` | `decision` |
| `classic.MessageDisplay` | `displayContent` |
| `classic.WorktreeCreate` | `worktreePath` |
| `classic.PreToolUse` | uses the tool-call envelope and returns `PreToolUseResult` (decision, `updatedInput?`, `additionalContext?`) |

```ts
on('classic.Stop', ($, e, next) => {
  $.ui.toast('Claude finished.')
  return next(e)
})
```

Classic settings hooks themselves (command/prompt types, exit codes) are covered in [classic-hooks-reference](classic-hooks-reference.md).
