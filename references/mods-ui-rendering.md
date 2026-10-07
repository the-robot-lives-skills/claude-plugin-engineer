# Mods UI rendering: `ui.render`, panes, bands, elements, reactive state

> Verified against Claude Code 2.1.292 (2026-10-07); source of truth is `<mod>/.claude-plugin/types/claude-code/index.d.ts` after first load.
> Early access. `(verify)` marks details not spelled out in the sources read.

Back: [overview](mods-overview.md) | State contract: [state and config](mods-state-and-config.md) | Tests that mount trees: [testing](mods-testing-and-validation.md)

## How drawing works

A `ui.render` hook receives one component instance and returns a tree, or `next({ ...e, props })` to change what the engine draws, or `next(e)` to leave it.

```tsx
on('ui.render', { component: 'Pane', requestId: 'my-pane' }, async ($, e) => {
  const { Box, Text } = $.ui.resolve(e)
  return <Box><Text>hello</Text></Box>
})
```

| `e` field | Meaning |
|---|---|
| `surface` | `terminal`, `desktop`, `vscode`, `mobile` |
| `component` | Which component (table below) |
| `requestId` | `tool_use_id` for tool rows and dialogs, message id for messages and command output, agent id for a spinner, the pane `id` for `Pane` |
| `props` | The component's plain-data props |
| `viewport` | `{ columns, rows, isFullscreen? }` when the surface has measured, else absent |

| Rule | Detail |
|---|---|
| When it runs | Once per input value, width, load or invalidate. A repaint reuses the answer |
| Width change | Re-runs every hooked site after the resize settles. Height-only change redraws nothing |
| `Pane` / `AbovePrompt` size | Size to `e.props.bodyColumns`, **not** the viewport |
| `onScreen` | Transcript message props say which rows are visible `{ first, last, of }` (or `null`); the hook re-runs per message when it changes |
| No intrinsic tags | Elements come only from `$.ui.resolve(e)`. A module has no element globals |
| Text limit | First 100,000 chars of a tree's text are drawn; the cut text ends with a note of how much is left out |

## Renderable components and their `e.props`

| Component | Props |
|---|---|
| `AskUserQuestion` | `tool`, `questions`, `metadataSource?` |
| `UserMessage` | `text`, `origin`, `isExpanded`, `task?`, `from?`, `onScreen?` |
| `AssistantMessage` | `text`, `isFirstOfReply`, `isSummary?`, `onScreen?` |
| `ToolUse` | `tool_use_id`, `tool`, `input`, `isRunning`, `isErrored`, `isInterrupted`, `output?`, `onScreen?` |
| `ToolResult` | `tool_use_id`, `tool`, `output`, `isErrored` |
| `ToolGroup` | `calls`, `isActive`, `isExpanded` |
| `ToolProgress` | `tool_use_id`, `kind: 'background_hint'`, `hint` |
| `CommandOutput` | `command`, `args`, `text`, `isErrored` |
| `Spinner` | `word`, `message`, `suffix`, `mode` |
| `TurnDuration` | `word`, `durationMs` |
| `InfoNotice` | `text`, `command` |
| `SessionMode` | `modes` |
| `PromptHint` | `isDraft`, `isWorking`, `hint`, `tail?` |
| **`AbovePrompt`** | `hasSurvey`, `isWorking`, `maxRows`, `bodyColumns`, `scroll`, `view` |
| **`Pane`** | `title`, `isFocused`, `bodyColumns`, `placement: 'dock' \| 'inline'`, `scroll`, `view` |

Rewrite tricks:

| Goal | How |
|---|---|
| Compact `UserMessage` | Return `next(e)` while `e.props.isExpanded` (ctrl+o) so the full row still shows |
| Rewriting `text` of a row | Changes the row only, never what the model read |
| Narrow on user-role origin | `{ props: { origin: { kind: 'task-notification' } } }`; `e.props.task` holds `id`, `status`, `durationMs`; `e.props.from.name` for messages from other agents or sessions |
| Draw your slash command's output | `command.run` returns `{ text }`; hook `{ component: 'CommandOutput', props: { command: 'mine' } }` and draw `e.props.text` as a tree |
| Band quiet | `next(e)` when `e.props.hasSurvey` or there is nothing to show; an empty band logs `... nothing was drawn` |

## Element tables per surface (`$.ui.resolve(e)`)

| Element | terminal | desktop | vscode | mobile |
|---|---|---|---|---|
| `Box`, `Text`, `Button`, `Link`, `Code`, `Markdown` | yes | yes | yes | yes |
| `Input`, `Select` | yes | yes | yes | **no** |
| `Svg` | **no** | yes | yes | yes |
| `Client` (surface module) | yes | yes | **no** | **no** |
| `Raster`, `Image` | **yes (only)** | no | no | no |

Narrowing `e.surface` narrows the table at the type level. Test on every surface the mod claims ([testing](mods-testing-and-validation.md)). A tree using an element the surface lacks is refused.

`$.ui.resolve(e)` is sync. A `ui.resolve` hook (at plugin load, once per surface x component x plugin) may restyle the table itself.

## Element props

| Element | Props |
|---|---|
| `Box` | Ink/flex: `flexDirection`, `flexGrow`, `flexShrink`, `flexWrap`, `alignItems`, `alignSelf`, `justifyContent`, `gap`, `columnGap`, `rowGap`, `width`, `height`, `min*`, `margin*`, `padding*`, `borderStyle`, `borderColor`, `borderDimColor`, `backgroundColor`, `overflow`, `display: 'flex' \| 'none'`; plus `key` (hover scope), `hover`, `position: 'relative' \| 'absolute'` with `top/left/right/bottom` cell offsets (paints over without moving anything) |
| `Text` | `color`, `backgroundColor`, `dimColor`, `bold`, `italic`, `underline`, `strikethrough`, `inverse`, `wrap`, `hover` |
| `Button` | `key?`, `label?`, `hotkey?` (one digit or lowercase letter), `action?` (engine keybinding, e.g. `"app:cycleDiffBase"`), `plain?`, `dimColor?`, `variant?: 'primary' \| 'secondary'`, `role?: 'dismiss'`, `autoFocus?`, `hover?`, `onPress(e)` |
| `Input` | `key`, `label?`, `placeholder?`, `value?`, `submitLabel?`, `autoFocus?`, `onInput?(value, e)`, `onSubmit(value, e)` |
| `Select` | `key`, `label?`, `options: { value, label? }[]`, `value?`, `autoFocus?`, `onSelect(value, e)` |
| `Link` | `href` (at most 2,048 chars), `label?`. Only `https:`, `http:`, `file:` open; others draw as text |
| `Code` | `source`, `language?`, `path?`, `startLine?`, `format?: 'source' \| 'diff'`, `wrap?`. A `diff` that does not parse as hunks draws as plain code with a log line |
| `Markdown` | `key?`, `text`, `dimColor?`, `onLinkPress?`, `pressableLinks?`. With `key` + `onLinkPress`, a plain click on a link raises `ui.press` carrying `link` |
| `Svg` | `source` (at most 131,072 chars), `alt`, `width?`, `height?`, `isInteractive?` |
| `Raster` | `key`, `columns` (1-512), `rows` (1-256), `cells` (row-major). One Raster for a sparkline or heat map, **never a Box per cell**. Repaint with `$.ui.blit` |
| `Image` | `key?`, `source` (`{ png }`, `{ rgba, w, h }`, `{ file, format }`, `{ shm, ... }`), `columns`, `rows`, `alt`. Kitty graphics protocol on kitty and Ghostty; else `alt` |
| `Client` | `key`, `module` (string literal path relative to the file), `props?` (JSON), `width?`, `height?`, `flexGrow?`. `ClientModule = (props, surface) => RenderElement`; surface modules have `surface.every`, a `console`, and `surface.post(data)` (raises `ui.message`) |

Terminal border styles: `single`, `double`, `round`, `bold`, `singleDouble`, `doubleSingle`, `classic`, `arrow`, `dashed`, `quote`. Any other value draws borderless and logs a line.

Button rendering: terminal draws `[ label ]`; `plain` draws `1: label` beside its `hotkey`. `role="dismiss"` is a drawing hint (terminal: as without; desktop: native close control). Keys reach a Button, Input or Select only while it has focus; Esc returns to the prompt; a Button's `hotkey` presses it while its site holds the keyboard (band after ctrl+x tab or click; a pane opened with `focus`).

Hard limits that refuse the tree: 10,000 chars on a `Code`'s `language` or `path`, a `Client`'s `key` or `module`, an `Image`'s, `Raster`'s or `Markdown`'s `key`, a `Select`'s or an option's `value`; 2,048 on a `Link` address; 131,072 on `Svg` source.

## `$.ui.open`, `status`, `toast`

```ts
await $.ui.open({ id: 'my-pane', title: 'My pane', focus: true, closeOnEscape: true, holdToasts: true, rows: 12, columns: 80 })
$.ui.status('3 passed, 1 failed')   // one per plugin, under the prompt; undefined clears
$.ui.status(undefined)
$.ui.toast('Done', { timeoutMs: 4000 })
await $.ui.close({ id: 'my-pane' })
```

| Call | Notes |
|---|---|
| `open` | Resolves `{ isPlaced: true }` or `{ isPlaced: false, reason }`. Reopening an id retitles it, never a second instance. `id` is 1-64 chars of `[A-Za-z0-9_-]` |
| `status` | First 2,000 chars on the terminal, 10,000 remote |
| `toast` | Replaces only your own plugin's toast. A pane with `holdToasts` makes every toast wait; leave it off persistent panes |
| `$.ui.log` | Dim transcript line |
| `$.ui.notice(tool_use_id, text)` | Line under the open dialog for that call |

### Pane seating

| Case | Seated at |
|---|---|
| **Asked**: the hook is of a command the person typed, a prompt they entered, a Button/Input/Select they worked (never a timer, `session.start`, a queued prompt or `focus`) | Any width. Docked beside a fullscreen transcript from **110** columns, else inline above the prompt |
| **Unasked** (timer, `session.start`, background) | From **144** terminal columns (110 for an id the person opened before and has not closed by hand). Below that it waits undrawn: `isPlaced: false, reason`, no `ui.render` raised, until opened or the terminal widens |
| `claude -p` | Places all |
| `focus` + `closeOnEscape` + `holdToasts` | Dialog manners: takes keys, Tab and arrows walk Buttons, Esc closes, all toasts wait |
| `rows` | Sizes the inline pane height (up to what layout spares); the dock ignores it |
| `e.viewport.isFullscreen` | Tells whether a pane would be a sidebar. Open unasked only there |

Design rule: open from a `command.run` hook (user-initiated) so it seats at any width; use `session.start` + `$.ui.open` only as a courtesy that may wait.

## Reactive state: `atom`, `read`, `update`

`atom`, `derive`, `memberOf`, `read`, `update` are real exports of `'claude-code'`.

| Helper | Use |
|---|---|
| `atom(ref, initial)` | A typed handle on one `$.state` value. `read` never yields `undefined` |
| `read($, source)` | Inside `ui.render`: reads **and subscribes** the drawing. A later write redraws exactly the readers |
| `update($, atom, fn)` | From handlers or other events: read, apply `fn`, write with `ifVersion`, retry on a miss, so two quick presses both land. Resolves `Promise<T>`, the value written |
| `derive([sources], fn)` | Cached by source versions |
| `memberOf(family, e)` | Family member keyed by `e.requestId` (per drawn row or worker) |

Rules:

- A `ref` is `{ plugin: '<mod-name>', key: '<k>' } as const`: literals only (validate scans them).
- `$.state.set` while drawing is **denied**. Write from handler closures (`onPress`) or other events. Never write from a value captured at draw time; use `update`.
- A `$.state` write redraws exactly its readers; no `$.ui.invalidate` needed. `$.ui.invalidate('ui.render')` is for state that is **not** in `$.state`.
- Module variables reset on reload; draw state belongs in `$.state`.

### Complete example: a counter pane that survives reload

`types/index.d.ts`:

```ts
export type ClickCount = number

declare module 'claude-code' {
  interface PluginState {
    'click-counter': { count: ClickCount }
  }
}
```

(A top-level `export` makes the file a module, as in the shipped `pane-state.d.ts`; a contract exporting nothing passes validate and `tsc` on 2.1.292 without `export {}`.)

`hooks/register.tsx`:

```tsx
import { atom, read, update } from 'claude-code'
import type { Register } from 'claude-code'

const PANE = 'click-counter'
const count = atom({ plugin: 'click-counter', key: 'count' } as const, 0)

export const register: Register = on => {
  on('session.start', async ($, e, next) => {
    await $.command.register({ name: 'clicks', description: 'Open the click counter pane' })
    return next(e)
  })

  on('command.run', { command: 'clicks' }, async $ => {
    await $.ui.open({ id: PANE, title: 'Clicks' })
    return { text: 'Click counter opened.' }
  })

  on('ui.render', { component: 'Pane', requestId: PANE }, async ($, e) => {
    const { Box, Button, Text } = $.ui.resolve(e)
    const n = await read($, count)
    return (
      <Box flexDirection="column" gap={1}>
        <Text bold>Count: {n}</Text>
        <Box gap={1}>
          <Button key="inc" label="+1" hotkey="i" onPress={() => update($, count, c => c + 1)} />
          <Button key="reset" label="Reset" hotkey="r" onPress={() => update($, count, () => 0)} />
        </Box>
      </Box>
    )
  })
}
```

A press on `+1` runs `update`, the state version moves, the pane redraws because `read` subscribed it. Nobody calls `$.ui.invalidate`.

Shipped example (verbatim shape): `examples/pane.tsx` draws `calls` from an `atom({ plugin: 'tool-calls', key: 'calls' } as const, [])` and sizes its list from `e.viewport?.rows`. Its `tool.call` hook records `update($, calls, ...)` before and after `await next(e)`. See [recipes](mods-recipes.md#recipe-1-live-pane).

Shipped band example: `examples/band.tsx` keeps `last` and `isHidden` atoms, writes `last` from `turn.complete`, and its `AbovePrompt` hook returns `next(e)` when `e.props.hasSurvey || turn === null || await read($, isHidden)`.

## Refused-tree debug line formats

A tree that does not validate (element the surface lacks, a prop it does not take, a child where none goes) is **not drawn**; the engine draws its own. Where the engine draws nothing: a band stays empty (`nothing was drawn`), a pane is closed (`the pane was closed`).

```
ui.render (<Component>): a hook returned a tree that does not validate <reason>          # debug log, always
<plugin>: ui.render (<Component>) refused: <reason>; the engine drew its own            # transcript, hot-reload sessions
<plugin>: ui.render (<Component>) threw while drawn: <reason>; the engine drew its own
<plugin>: ui.render (<Component>): <n> characters of text are drawn up to the first <m>
<plugin>: ui.render (<Component>): Box borderStyle "<style>" is not a border style (...); the Box is drawn with no border
<plugin>: ui.render (<Component>): Code <n> is drawn as plain code, its source not a unified diff: <reason>
<plugin>: ui.render (<Component>): props.<name> rewritten with more than 100000 characters of keys and short strings, or nested past 32 deep; the engine's own is drawn
```

In sessions that do not hot-reload a plugin folder, the `<plugin>: <line>` form goes to the debug log only. `<plugin>` is the one plugin whose hook could have drawn the tree, or `hooks` when several are involved. A refused answer is not retried until new props, an invalidate or a reload. Debugging steps: [testing and troubleshooting](mods-testing-and-validation.md#troubleshooting).

## Checklist before returning a tree

| Check | Why |
|---|---|
| Elements from `$.ui.resolve(e)`, none from the table's missing entries | Surface table refuses otherwise |
| `Input`/`Select`/`Client` guarded by surface | Mobile has no Input/Select; vscode and mobile have no Client |
| `Raster`/`Image` only on `terminal` | Other surfaces lack them |
| `Svg` not on `terminal` | Terminal lacks it |
| No `$.state.set` in the render path | Denied while drawing |
| Pane tree sized to `e.props.bodyColumns` | Viewport is wider than the dock |
| No local `h` or `Fragment` | Breaks the JSX factory |
