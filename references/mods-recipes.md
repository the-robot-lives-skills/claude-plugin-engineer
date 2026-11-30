# Mods recipes: ask to shape, each with a complete minimal module

> Verified against Claude Code 2.1.292 (2026-10-07); source of truth is `<mod>/.claude-plugin/types/claude-code/index.d.ts` after first load.
> Early access. Every recipe is a full `hooks/register.tsx` (or `.ts`). **All 17 were extracted and checked on 2.1.292 (2026-10-07):** each passes `claude plugin validate --strict` (with `author` added to `plugin.json`) and `tsc` under the header tsconfig. Recipes 5, 11 and 15 also pass a `claude plugin test` run ([template](../assets/templates/mod.test.ts.md)). None was loaded in a live session. Pieces marked `(verify)` use behavior the types do not settle.

Back: [overview](mods-overview.md) | Events: [catalog](mods-event-catalog.md) | API: [engine](mods-engine-api.md) | UI: [rendering](mods-ui-rendering.md)

## How to use a recipe

Each recipe assumes the 3-file layout from the [overview](mods-overview.md#file-layout-3-files-4-when-the-mod-keeps-state): a `plugin.json` whose `name` equals the plugin name in the recipe, and `hooks/hooks.json`:

```json
{ "modules": ["./register.tsx"] }
```

Every `plugin.json` should carry `author` (and a marketplace `description`), or `--strict` fails on the warning. Recipes that keep `$.state` also need `types/index.d.ts` (shown) and `"types": "./types/index.d.ts"` in `plugin.json`. Check any recipe with `claude plugin validate <dir>`. To test one: raise its event through the test `$`, stub API calls with `{ value }` and events with their result, register all stubs before the first `$` call, and fire `$.session.start(...)` yourself for recipes that register in `session.start` ([testing](mods-testing-and-validation.md)).

| # | Ask | Shape |
|---|---|---|
| 1 | Live pane / sidebar | `command.run` opens it; `ui.render Pane` reads atoms |
| 2 | Band above the prompt | `ui.render AbovePrompt`; `next(e)` when quiet |
| 3 | Status line | `$.ui.status(text)` from any hook |
| 4 | Toast | `$.ui.toast(text, { timeoutMs })` |
| 5 | Block a tool call | `tool.call` `{ deny }` + `.catch` |
| 6 | Rewrite a tool's input | `next({ ...e, command })` |
| 7 | React to a tool result | `const ran = await next(e)` |
| 8 | Rewrite or drop a prompt | `prompt.submit` |
| 9 | Add a system-prompt section | `prompt.compose` |
| 10 | Slash command | `$.command.register` + `command.run` |
| 11 | Timer / poller | `$.clock.every` from `session.start` |
| 12 | Model-called tool | `$.tool.register` + `tool.call` |
| 13 | Subagent type | `$.agent.register` + `agent.offer` |
| 14 | Play a sound | `$.audio.play` |
| 15 | Classic event bridge | `on('classic.<Event>')` |
| 16 | Turn TL;DR | `turn.complete` + `$.model.complete` |
| 17 | Redact transcript rows | `session.append` + `.catch` |

## Recipe 1: Live pane

Plugin `tool-calls` (shipped example `examples/pane.tsx`, verbatim shape).

`types/index.d.ts`:

```ts
export type ToolCall = { id: string; tool: string; isDone: boolean }

declare module 'claude-code' {
  interface PluginState {
    'tool-calls': { calls: ToolCall[] }
  }
}
```

`hooks/register.tsx`:

```tsx
import { atom, read, update } from 'claude-code'
import type { Register } from 'claude-code'

import type { ToolCall } from '../types'

const PANE = 'tool-calls'
const calls = atom({ plugin: 'tool-calls', key: 'calls' } as const, [])

export const register: Register = on => {
  on('session.start', async ($, e, next) => {
    await $.command.register({
      name: 'tool-calls',
      description: 'Show the tool calls of this session in a pane',
    })
    void $.ui.open({ id: PANE, title: 'Tool calls' })

    return next(e)
  })

  on('command.run', { command: 'tool-calls' }, async $ => {
    await $.ui.open({ id: PANE, title: 'Tool calls' })

    return { text: 'Tool calls pane opened.' }
  })

  on('tool.call', async ($, e, next) => {
    const call: ToolCall = { id: e.tool_use_id, tool: e.tool, isDone: false }
    await update($, calls, list => [...list, call].slice(-200))
    const ran = await next(e)
    await update($, calls, list =>
      list.map(one => (one.id === call.id ? { ...one, isDone: true } : one)),
    )

    return ran
  })

  on('ui.render', { component: 'Pane', requestId: PANE }, async ($, e) => {
    const { Box, Text } = $.ui.resolve(e)
    const list = await read($, calls)
    const room = Math.max(1, (e.viewport?.rows ?? 24) - 4)

    return (
      <Box flexDirection="column">
        {list.length === 0 && <Text dimColor>No tool calls yet.</Text>}
        {list.slice(-room).map(call => (
          <Text dimColor={call.isDone}>
            {call.isDone ? 'done' : 'runs'} {call.tool}
          </Text>
        ))}
      </Box>
    )
  })
}
```

Notes: the `session.start` open is unasked so it seats only from 144 columns; the command opens at any width. See [pane seating](mods-ui-rendering.md#pane-seating).

## Recipe 2: Band above the prompt

Plugin `turn-band` (shipped `examples/band.tsx`, verbatim shape).

`types/index.d.ts`:

```ts
export type Turn = { seconds: number; tools: number }

declare module 'claude-code' {
  interface PluginState {
    'turn-band': { last: Turn | null; isHidden: boolean }
  }
}
```

`hooks/register.tsx`:

```tsx
import { atom, read, update } from 'claude-code'
import type { Register } from 'claude-code'

import type { Turn } from '../types'

const last = atom({ plugin: 'turn-band', key: 'last' } as const, null)
const isHidden = atom({ plugin: 'turn-band', key: 'isHidden' } as const, false)

export const register: Register = on => {
  let startedAt = 0
  let tools = 0

  on('prompt.submit', async ($, e, next) => {
    startedAt = await $.clock.now()
    tools = 0

    return next(e)
  })

  on('tool.call', ($, e, next) => {
    tools += 1

    return next(e)
  })

  on('turn.complete', async ($, e, next) => {
    const seconds = Math.round(((await $.clock.now()) - startedAt) / 1000)
    const turn: Turn = { seconds, tools }
    await update($, last, () => turn)

    if (seconds > 120) {
      $.ui.toast(`That turn took ${seconds}s`)
    }

    return next(e)
  })

  on('ui.render', { component: 'AbovePrompt' }, async ($, e, next) => {
    const turn = await read($, last)
    const isQuiet = e.props.hasSurvey || turn === null || (await read($, isHidden))

    if (isQuiet) {
      return next(e)
    }

    const { Box, Button, Text } = $.ui.resolve(e)

    return (
      <Box>
        <Text dimColor>
          Last turn: {turn.seconds}s, {turn.tools} tool calls{' '}
        </Text>
        <Button
          key="hide"
          label="Hide"
          onPress={() => update($, isHidden, () => true)}
        />
      </Box>
    )
  })
}
```

Notes: `startedAt` and `tools` are module variables: a reload mid-turn resets them (acceptable for a cosmetic band; use atoms if it matters).

## Recipe 3: Status line

Plugin `fail-status`. A Bash failure shows in the status line; success clears it. (Second hook of the shipped `examples/tool-call.ts`.)

```ts
import type { Register } from 'claude-code'

export const register: Register = on => {
  on('tool.call', { tool: 'Bash' }, async ($, e, next) => {
    const ran = await next(e)
    const hasFailed = ran.deny === undefined && ran.isError === true

    $.ui.status(hasFailed ? `failed: ${e.command.slice(0, 40)}` : undefined)

    return ran
  })
}
```

## Recipe 4: Toast

Plugin `done-toast`. Toast when a long turn ends.

```ts
import type { Register } from 'claude-code'

export const register: Register = on => {
  on('turn.complete', ($, e, next) => {
    if (e.durationMs > 60_000 && !e.isAborted) {
      $.ui.toast(`Finished in ${Math.round(e.durationMs / 1000)}s`, { timeoutMs: 6000 })
    }

    return next(e)
  })
}
```

## Recipe 5: Block a tool call (guard)

Plugin `env-guard` (shipped `examples/tool-call.ts`, first hook).

```ts
import type { Register } from 'claude-code'

const PROTECTED = /(^|\/)\.env(\.|$)/

export const register: Register = on => {
  on('tool.call', { tool: 'Edit' }, ($, e, next) =>
    PROTECTED.test(e.file_path)
      ? { deny: `${$.plugin.name}: ${e.file_path} is protected here.` }
      : next(e),
  ).catch(($, e, next) =>
    next.called ? next(e) : { deny: `${$.plugin.name}: its guard failed.` },
  )
}
```

Notes: judge **before** `next`. Without `.catch`, a thrown guard is skipped and the edit goes through (fail-open). A path allow-list on `$.fs.stat(path, { resolve: true }).realPath` is sturdier than a spelling deny-list.

## Recipe 6: Rewrite a tool's input

Plugin `bash-trim`. Trim a command before it runs.

```ts
import type { Register } from 'claude-code'

export const register: Register = on => {
  on('tool.call', { tool: 'Bash' }, ($, e, next) =>
    next({ ...e, command: e.command.trim() }),
  )
}
```

Notes: `e` is frozen; spread to rewrite. A rewrite is allowed "within what the event allows"; the tool's input schema still applies.

## Recipe 7: React to a tool result

Plugin `edit-notify`. Toast after an Edit succeeds, and add hidden context for the model.

```ts
import type { Register } from 'claude-code'

export const register: Register = on => {
  on('tool.call', { tool: 'Edit' }, async ($, e, next) => {
    const ran = await next(e)

    if (ran.deny === undefined && ran.isError !== true) {
      $.ui.toast(`Edited ${e.file_path}`)
      return { ...ran, context: [...(ran.context ?? []), 'Remember to run the tests.'] }
    }

    return ran
  })
}
```

Notes: returning the same object makes core use its `ref`/`text` verbatim; spreading and adding `context` is the documented way to add model-only notes (verify the spread keeps `ref` valid for your build).

## Recipe 8: Rewrite or drop a prompt

Plugin `prompt-guard`.

```ts
import type { Register } from 'claude-code'

export const register: Register = on => {
  on('prompt.submit', ($, e, next) => {
    if (/\bpassword\s*[:=]/i.test(e.text)) {
      return { drop: 'That looks like a credential. Remove it and resend.' }
    }

    return next({ ...e, text: e.text.trim(), context: [...(e.context ?? []), 'Reply in plain prose.'] })
  }).catch(($, e, next) =>
    next.called ? next(e) : { drop: `${$.plugin.name}: guard failed; prompt held.` },
  )
}
```

Notes: `drop` ignores any `context` beside it. A prompt rewritten here is what is queued; later hooks cannot change queue records.

## Recipe 9: Add a system-prompt section

Plugin `house-style`.

```ts
import type { Register } from 'claude-code'

export const register: Register = on => {
  on('prompt.compose', async ($, e, next) => {
    const r = await next(e)

    return {
      sections: [
        ...r.sections,
        { id: `${$.plugin.name}:style`, text: 'House style: prefer small, reviewable diffs.', scope: 'session' },
      ],
    }
  })
}
```

Notes: `shared` sections precede `session` ones; a section appended at the end is `session`. Section ids vary by traits (`lean`, `bare`); do not hard-code the engine's.

## Recipe 10: Slash command

Plugin `hello-cmd`. `/hello <name>` answers inline.

```ts
import type { Register } from 'claude-code'

export const register: Register = on => {
  on('session.start', async ($, e, next) => {
    await $.command.register({
      name: 'hello',
      description: 'Say hello',
      argumentHint: '[name]',
    })

    return next(e)
  })

  on('command.run', { command: 'hello' }, () => ({ text: 'Hello from a mod.' }))
}
```

Notes: registered commands have no core behind them; your hook is the answer. The `args` field of the event carries what was typed after the name. validate reports this hook as `answers its own command:`. Register in `session.start`, which is awaited before the first prompt.

## Recipe 11: Timer / background poller

Plugin `clock-status`. Update the status line every 30 seconds; the timer is re-created on every reload because `session.start` fires again.

```ts
import type { Register } from 'claude-code'

export const register: Register = on => {
  on('session.start', async ($, e, next) => {
    const tick = async () => {
      const now = await $.clock.now()
      $.ui.status(new Date(now).toISOString().slice(11, 16))
    }

    await tick()
    $.clock.every(30_000, tick)

    return next(e)
  })
}
```

Notes: no `setTimeout`. `$.clock.every` runs until cancelled or reload. To wake an idle session from a timer use `$.prompt.submit({ text })`. Keep the returned `{ cancel }` in a module variable if you need to stop it; it resets on reload.

## Recipe 12: Model-called tool

Plugin `word-tool`. The model sees `mcp__word-tool__count_words`.

```ts
import type { Register } from 'claude-code'

export const register: Register = on => {
  on('session.start', async ($, e, next) => {
    await $.tool.register({
      name: 'count_words',
      description: 'Count the words in a piece of text.',
      inputSchema: {
        type: 'object',
        properties: { text: { type: 'string', description: 'The text to count.' } },
        required: ['text'],
      },
    })

    return next(e)
  })

  on('tool.call', { tool: 'mcp__word-tool__count_words' }, ($, e) => {
    const text = String((e as { text?: unknown }).text ?? '')
    const n = text.split(/\s+/).filter(Boolean).length

    return { result: `${n} words` }
  })
}
```

Notes: an unanswered call fails. `tool.describe` answers must be stable (they spend prompt cache). `ToolResultOf<Name>` is `unknown` for any name outside the built-in tools table, so a plain string `result` type-checks (as here). The cast on `e` is for the argument field the plugin's own schema defines, which the built-in tools table does not know.

## Recipe 13: Subagent type

Plugin `lab`. Register `lab:reviewer`; keep a second type out of the model's reach.

```ts
import type { Register } from 'claude-code'

export const register: Register = on => {
  on('session.start', async ($, e, next) => {
    await $.agent.register({
      name: 'reviewer',
      description: 'Use to review a diff for bugs. Read-only.',
      prompt: 'You review code changes. Report concrete bugs with file and line. Never edit files.',
      tools: ['Read', 'Bash'],
      maxTurns: 12,
    })

    return next(e)
  })
}
```

To hide a type instead: `on('agent.offer', { agent: 'lab:internal' }, () => ({ isOffered: false }))`; the plugin's own `$.agent.spawn({ subagentType: 'lab:internal', prompt })` still runs it. Agents may also be files: `agents/<name>.md`.

## Recipe 14: Play a sound

Plugin `chime`. Ship `sounds/done.wav` in the plugin folder.

```ts
import type { Register } from 'claude-code'

export const register: Register = on => {
  on('turn.complete', async ($, e, next) => {
    if (!e.isAborted) {
      await $.audio.play({ asset: 'sounds/done.wav' })
    }

    return next(e)
  })
}
```

Notes: `$.audio.speak(text)` speaks instead (first 4,096 chars). `asset` is a file of the calling plugin, relative to the plugin's directory (`sounds/done.wav`), with no `.` segment and no leading slash.

## Recipe 15: Classic event bridge

Plugin `stop-ping`. A settings-hook event handled as a function hook: `e` is exactly the classic stdin JSON.

```ts
import type { Register } from 'claude-code'

export const register: Register = on => {
  on('classic.Stop', ($, e, next) => {
    $.ui.toast('Claude stopped.')

    return next(e)
  })

  on('classic.UserPromptSubmit', ($, e, next) => next(e))
}
```

Notes: results are a `ClassicResult` subset (`block?`, `preventContinuation?`, `stopReason?`, plus `hookSpecificOutput` fields per event). Classic hook details: [classic-hooks-reference](classic-hooks-reference.md).

## Recipe 16: Turn TL;DR

Plugin `tldr`. Show a one-line summary beneath the answer.

```ts
import type { Register } from 'claude-code'

export const register: Register = on => {
  on('turn.complete', async ($, e, next) => {
    if (e.isAborted || e.answer.length < 1500) {
      return next(e)
    }

    const r = await $.model.complete({
      model: 'haiku',
      prompt: `Summarise in one sentence:\n\n${e.answer}`,
      timeoutMs: 8000,
    })

    return r.isAnswered ? { text: `TL;DR: ${r.text}` } : next(e)
  })
}
```

Notes: `$.model.complete` never rejects on provider errors, so branch on `isAnswered`. The returned `{ text }` shows beneath the answer; the transcript record is unchanged.

## Recipe 17: Redact transcript rows

Plugin `redactor`. Replace API-key-looking strings in text blocks as rows are stored.

```ts
import type { Register } from 'claude-code'

const KEY = /sk-[A-Za-z0-9]{20,}/g

export const register: Register = on => {
  on('session.append', ($, e, next) =>
    next({
      ...e,
      message: {
        ...e.message,
        content: e.message.content.map(b =>
          b.type === 'text' ? { ...b, text: b.text.replace(KEY, '[redacted]') } : b),
      },
    }),
  ).catch(($, e, next) => next({ ...e, message: { ...e.message } }))
}
```

Notes: only `message.content` may change; all else is pinned. `e.message.content` is declared `ApiContentBlock[]` on every row (`type` is `user`, `assistant`, `attachment` or `system`), so no string guard is needed. Answering without `next` here skips the hook and keeps the row.

## Combining recipes

One module may register many hooks on the same event; registrations nest in order, first outermost. A repeat of the *same* registration throws. Keep one module per mod unless `plugin.json` is split into several plugins.
