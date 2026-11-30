# Template: `hooks/register.tsx` skeleton

> Verified against Claude Code 2.1.292 (2026-10-07); source of truth is `<mod>/.claude-plugin/types/claude-code/index.d.ts` after first load.

Copy to `<mod>/hooks/register.tsx`. Replace every `my-mod` with the plugin's `name` (it must not start `claude-`, `anthropic-`, `anthropics-`, `cc-plugin-`). Delete the sections you do not need. Pair with `hooks/hooks.json` = `{ "modules": ["./register.tsx"] }` and, when you keep state, [mod-types.index.d.ts.md](mod-types.index.d.ts.md). Reference: [mods-overview](../../references/mods-overview.md), [mods-recipes](../../references/mods-recipes.md).

```tsx
// Never declare, import or name anything `h` or `Fragment`, and never add a JSX pragma comment
// (even a comment that merely mentions the at-jsx token is read as one and the module stops parsing):
// the engine supplies the JSX factory `h`. No require, no import(), no timers, no DOM, no Node.
import { atom, read, update } from 'claude-code'        // real exports; everything else from 'claude-code' is type-only
import type { Register } from 'claude-code'

import type { Item } from '../types'                     // the contract file; see mod-types.index.d.ts.md

const PANE = 'my-mod'                                    // pane id: 1-64 of [A-Za-z0-9_-]

// State refs are literals: { plugin: '<plugin name>', key: '<PluginState key>' } as const
// Declared in types/index.d.ts; validate ties every key named here to the contract.
const items = atom({ plugin: 'my-mod', key: 'items' } as const, [])

// `options` = the manifest's userConfig values, defaults filled in.
export const register: Register = (on, options) => {
  // Module variables RESET on every reload. Use only for per-load scratch (e.g. a timer handle).

  // 1. Session start: awaited before the first prompt. Register commands/tools/agents and start timers HERE.
  on('session.start', async ($, e, next) => {
    await $.command.register({
      name: 'my-mod',                                    // typed as /my-mod
      description: 'Open the my-mod pane',
      // argumentHint: '[arg]',
    })
    // await $.tool.register({ name: 'thing', description: '...', inputSchema: { type: 'object' } })
    //   -> the model sees mcp__my-mod__thing; serve it with a tool.call hook below
    // await $.agent.register({ name: 'helper', description: '...', prompt: '...' })   // -> my-mod:helper
    // $.clock.every(30_000, async () => { /* ... */ })   // dropped on reload; session.start fires again

    return next(e)                                       // always continue unless you mean to answer
  })

  // 2. Slash command. Registered commands have no core: this hook IS the answer.
  on('command.run', { command: 'my-mod' }, async $ => {
    await $.ui.open({ id: PANE, title: 'my-mod' })       // user-initiated: seats at any width
    return { text: 'my-mod pane opened.' }
  })

  // 3. Observe or rewrite tool calls. e is FROZEN; rewrite with next({ ...e, x }).
  on('tool.call', { tool: 'Bash' }, async ($, e, next) => {
    const ran = await next(e)                            // run what is beneath (permissions + the tool)
    if (ran.deny === undefined && ran.isError !== true) {
      // react: update atoms from handlers/events, never from ui.render
      // await update($, items, list => [...list, { id: e.tool_use_id, label: e.command }])
    }
    return ran
  })

  // 4. A GATE (anything that can refuse): judge BEFORE next, and ALWAYS add .catch (hooks fail open).
  // on('tool.call', { tool: 'Edit' }, ($, e, next) =>
  //   /(^|\/)\.env(\.|$)/.test(e.file_path) ? { deny: `${$.plugin.name}: protected` } : next(e),
  // ).catch(($, e, next) => next.called ? next(e) : { deny: `${$.plugin.name}: its guard failed.` })

  // 5. Draw. Elements come ONLY from $.ui.resolve(e). Never $.state.set here; read() subscribes the drawing.
  on('ui.render', { component: 'Pane', requestId: PANE }, async ($, e) => {
    const { Box, Button, Text } = $.ui.resolve(e)        // Input/Select: not on mobile. Svg: not on terminal. Client: terminal+desktop only. Raster/Image: terminal only.
    const list = await read($, items)
    return (
      <Box flexDirection="column">                       {/* size to e.props.bodyColumns, not the viewport */}
        {list.length === 0 && <Text dimColor>Nothing yet.</Text>}
        {list.map((one: Item) => <Text>{one.label}</Text>)}
        <Button key="clear" label="Clear" hotkey="c" onPress={() => update($, items, () => [])} />
      </Box>
    )
  })

  // 6. Band above the prompt (return next(e) when quiet so the engine draws nothing of yours):
  // on('ui.render', { component: 'AbovePrompt' }, async ($, e, next) => {
  //   if (e.props.hasSurvey) return next(e)
  //   const { Box, Text } = $.ui.resolve(e)
  //   return <Box><Text dimColor>hello</Text></Box>
  // })

  // 7. Streaming events (turn.step, process.spawn) MUST be async generators:
  // on('process.spawn', async function* ($, e, next) { return yield* next(e) })
}
```
