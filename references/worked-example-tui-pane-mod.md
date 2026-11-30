# Worked example: a live "test status" pane mod

> Verified against Claude Code 2.1.292 (2026-10-07); source of truth is `<mod>/.claude-plugin/types/claude-code/index.d.ts` after first load.
> Early access. This example is **composed** from the shipped examples (`pane.tsx`, `band.tsx`, `tool-call.ts`) and the declared API. **Executed on 2.1.292 (2026-10-07):** `claude plugin validate --strict` passes, `tsc -p` (header tsconfig, outside the mod) passes, and `claude plugin test` passes 3 of 3. It has not been loaded in an interactive session (step 4).

Back: [overview](mods-overview.md) | Patterns used: [recipes 1, 3, 7, 10](mods-recipes.md) | Checks: [testing](mods-testing-and-validation.md) | Publishing: [marketplaces](marketplaces-and-distribution.md)

## What it builds

| Piece | Behavior |
|---|---|
| `/tests` command | Registers at session start; opens a pane (asked, so it seats at any width) |
| Pane | Lists recent test runs from an atom, newest last, with a summary line and a Clear button |
| `tool.call` hook on Bash | When the command looks like a test run, `await next(e)`, parse pass and fail counts from the result text, push a run into the atom |
| `$.ui.status` | Shows `tests: 12 passed, 1 failed` under the prompt after each run |
| `$.state` atom | `runs`, declared in `types/index.d.ts`, so the pane redraws on every update and survives reloads |
| Test | Mounts the pane on terminal and desktop, feeds a Bash call, asserts the drawing |

Hook flow:

```mermaid
flowchart LR
  A[Bash tool.call] -->|"command matches test regex"| B[await next e]
  B --> C[parse counts from ran.text]
  C --> D[update runs atom]
  D --> E[Pane redraws via read]
  C --> F["$.ui.status summary"]
  G["/tests"] --> H["$.ui.open pane"]
```

## Folder

```
test-status/
  .claude-plugin/plugin.json
  .claude-plugin/marketplace.json
  hooks/hooks.json
  hooks/register.tsx
  types/index.d.ts
  tests/register.test.ts
  README.md
```

## `.claude-plugin/plugin.json`

```json
{
  "name": "test-status",
  "version": "0.1.0",
  "description": "A live pane and status line for test runs the model starts with Bash.",
  "author": { "name": "Your Name" },
  "types": "./types/index.d.ts"
}
```

(The name must not start with `claude-`, `anthropic-`, `anthropics-` or `cc-plugin-`. `author` is optional, but without it `--strict` fails on the warning `author: No author information provided`.)

## `hooks/hooks.json`

```json
{ "modules": ["./register.tsx"] }
```

## `types/index.d.ts`

The contract: the outer key is the plugin name, the properties are the state keys. Follows the shipped `pane-state.d.ts` pattern.

```ts
export type TestRun = {
  id: string
  command: string
  passed: number
  failed: number
  isError: boolean
  at: number
}

declare module 'claude-code' {
  interface PluginState {
    'test-status': { runs: TestRun[] }
  }
}
```

## `hooks/register.tsx`

```tsx
import { atom, read, update } from 'claude-code'
import type { Register } from 'claude-code'

import type { TestRun } from '../types'

const PANE = 'test-status'
const MAX_RUNS = 30

// Commands that look like a test run. Extend for your stack.
const TEST_CMD =
  /\b(npm|pnpm|yarn|bun)\s+(run\s+)?test\b|\bvitest\b|\bjest\b|\bpytest\b|\bmix\s+test\b|\bcargo\s+test\b|\bgo\s+test\b/

const runs = atom({ plugin: 'test-status', key: 'runs' } as const, [])

const count = (text: string, word: string): number => {
  const m = new RegExp(`(\\d+)\\s+${word}`, 'i').exec(text)
  return m ? Number(m[1]) : 0
}

const summary = (list: readonly TestRun[]): string => {
  const last = list[list.length - 1]
  return last === undefined ? 'tests: no runs yet' : `tests: ${last.passed} passed, ${last.failed} failed`
}

export const register: Register = on => {
  on('session.start', async ($, e, next) => {
    await $.command.register({
      name: 'tests',
      description: 'Open the test status pane',
    })

    return next(e)
  })

  // User-initiated, so the pane seats at any width.
  on('command.run', { command: 'tests' }, async $ => {
    await $.ui.open({ id: PANE, title: 'Tests' })

    return { text: 'Test status pane opened.' }
  })

  // React to the result of a Bash test run. Not a gate, so no .catch needed:
  // if this hook throws it is skipped and the Bash call still runs.
  on('tool.call', { tool: 'Bash' }, async ($, e, next) => {
    if (!TEST_CMD.test(e.command)) {
      return next(e)
    }

    const ran = await next(e)

    if (ran.deny !== undefined) {
      return ran
    }

    const text = ran.text ?? ''
    const run: TestRun = {
      id: e.tool_use_id,
      command: e.command.slice(0, 80),
      passed: count(text, 'passed'),
      failed: count(text, 'failed'),
      isError: ran.isError === true,
      at: await $.clock.now(),
    }

    const list = await update($, runs, old => [...old, run].slice(-MAX_RUNS))
    $.ui.status(summary(list))

    return ran
  })

  on('ui.render', { component: 'Pane', requestId: PANE }, async ($, e) => {
    const { Box, Button, Text } = $.ui.resolve(e)
    const list = await read($, runs)
    const room = Math.max(1, (e.viewport?.rows ?? 24) - 6)

    return (
      <Box flexDirection="column" gap={1}>
        <Text bold>{summary(list)}</Text>
        <Box flexDirection="column">
          {list.length === 0 && <Text dimColor>Run your tests with Bash and they show here.</Text>}
          {list.slice(-room).map(r => (
            <Text color={r.failed > 0 || r.isError ? 'red' : 'green'}>
              {r.failed > 0 || r.isError ? 'FAIL' : 'ok  '} {r.passed}p {r.failed}f  {r.command}
            </Text>
          ))}
        </Box>
        <Button
          key="clear"
          label="Clear"
          hotkey="c"
          onPress={() => update($, runs, () => [])}
        />
      </Box>
    )
  })
}
```

Notes on what to expect from the types:

| Item | Detail |
|---|---|
| `update` return | Declared `Promise<T>`: it resolves the value it wrote (used above for `list`). `change` takes the current value and returns the next. Under the hood it calls `$.state.get` and `$.state.set`, which is why validate lists those in `calls:` |
| `ran.text` | Core sets `text` (the result as the model reads it) on what `next(e)` resolves; a hook's own `{ result }` has none unless it adds one (the test stub below does) |
| `Text color` | Type `Color = ThemeKey \| string`: a theme key (`success`, `error`, `warning`, `subtle`, `claude`, ...) follows the person's theme; any other string is a raw color name (`'red'`) or hex. Prefer `success`/`error` for themed output |
| `Text` keys | The test finds rows by text, not key |

## `tests/register.test.ts`

Composed from the official test API (the test `$` acts as Claude Code; stubs answer API calls with `{ value }` or `{ deny }` and events with their own result; every stub is registered before the first `$` call; `session.start` does not run on its own) and the header example in the `.d.ts`. No `*.test.ts` ships with the bundled examples.

```ts
import { test, expect, mock } from 'claude-code/testing'

// Test-owned constant: the props the engine passes a Pane (all read-only there).
// Declared types: placement 'dock' | 'inline'; scroll { offset, bodyRows }; view { agentId? }.
const PANE = {
  title: 'Tests',
  isFocused: false,
  bodyColumns: 80,
  placement: 'inline',
  scroll: { offset: 0, bodyRows: 20 },
  view: {},
} as const

test('a failing test run shows up in the pane on every surface', async ($, on) => {
  // Stand-ins for Claude Code, all registered before the first call on $.
  mock.clock(on, { now: 0 })                       // the hook calls $.clock.now()
  on('ui.status', () => ({ value: undefined }))    // and $.ui.status(...)
  on('tool.call', () => ({ result: 'ran', text: 'Tests: 3 passed, 1 failed' }) as never)

  for (const surface of ['terminal', 'desktop'] as const) {
    // One run per surface: the Clear press below empties the atom.
    await $.tool.call({
      tool: 'Bash',
      tool_use_id: `t-${surface}`,
      command: 'npm test',
    } as never)

    const ui = await $.ui.mount({
      plugin: 'test-status',
      surface,
      component: 'Pane',
      requestId: 'test-status',
      props: PANE,
    })

    expect(await ui.find({ type: 'Text', text: /3 passed, 1 failed/ })).toBeDefined()

    await ui.press({ key: 'clear' })
    expect(await ui.find({ type: 'Text', text: /no runs yet/ })).toBeDefined()

    await ui.unmount()
  }
})

test('/tests registers and opens the pane', async ($, on) => {
  // Stand-ins for Claude Code, all registered before the first call on $.
  on('session.start', () => ({ cwd: '/work' }))
  on('command.register', () => ({ value: { command: 'tests' } }))   // declared value: { command }
  on('ui.open', () => ({ value: { isPlaced: true as const } }))   // declared value: UiOpenResult

  // session.start does not run automatically: fire it so the command gets registered.
  await $.session.start({ surface: 'terminal', isInteractive: true, cwd: '/work' } as never)
  const r = await $.command.run({ command: 'tests', args: '' } as never)

  expect(r.text).toMatch(/pane opened/)
})

test('a non-test command leaves the pane empty', async ($, on) => {
  mock.clock(on, { now: 0 })
  on('tool.call', () => ({ result: 'ran', text: 'file1 file2' }) as never)

  await $.tool.call({ tool: 'Bash', tool_use_id: 't2', command: 'ls' } as never)

  const ui = await $.ui.mount({
    plugin: 'test-status',
    surface: 'terminal',
    component: 'Pane',
    requestId: 'test-status',
    props: PANE,
  })

  expect(await ui.find({ type: 'Text', text: /no runs yet/ })).toBeDefined()
  await ui.unmount()
})
```

Notes: the test's `on` hooks sit beneath every plugin and stand for Claude Code, so register every stub **before** the first `$` call (a late one throws `on("ui.render") after the test first called $`). Every mods API call the hook makes needs an answer beneath it: without `mock.clock` the run fails with `no implementation for clock.now` (the hook is skipped), and without the `ui.status` stub the engine reports `$.ui.status dropped: HooksError: no implementation for ui.status`. Acts resolve after the chain and the handler settle: assert right after the `await`. `$.state` and `$.ui.invalidate` are answered by the kit. The remaining `as never` casts cover engine-set fields of the raised events (`ref`, `isReadOnly`) and the stub's extra `text`. The Clear step exercises the `ui.press` path and, with the atom, proves the drawing re-reads state; because Clear empties the shared atom, each surface pass raises its own run.

To see what a pane drew while debugging a test, log `JSON.stringify(await ui.drawn())`.

## `.claude-plugin/marketplace.json`

Makes the repo its own marketplace (the shortest possible):

```json
{
  "name": "test-status-marketplace",
  "owner": { "name": "Your Name" },
  "description": "Test status pane mod.",
  "plugins": [{ "name": "test-status", "source": "./" }]
}
```

`plugins[].name` must equal `plugin.json` `name`, or install says `Plugin "test-status" not found in marketplace "test-status-marketplace"`.

## `README.md` install section

````markdown
## Install

In a terminal Claude Code session:

```
/plugin install test-status --marketplace <owner>/<repo>
```

Answer `y` to add the marketplace, then pick a scope (user first). When it says `Installed test-status. Plugin is now active.`, type `/tests`.
````

## Step by step

### 1. Validate

```
claude plugin validate ./test-status --strict
```

Captured output on 2.1.292 (paths shortened):

```
Validating marketplace manifest: .../test-status/.claude-plugin/marketplace.json
Validating plugin: .../test-status/.claude-plugin/plugin.json
  ❯ types ./types/index.d.ts declares on $: nothing (no EngineInterface member)
  ❯ types ./types/index.d.ts declares state: test-status.runs
Validating hooks: .../test-status/hooks/hooks.json
  ❯ ./register.tsx hooks: session.start, command.run{command=tests}, tool.call{tool=Bash}, ui.render{component=Pane, requestId=test-status}
  ❯ ./register.tsx answers its own command: command.run{command=tests}
  ❯ ./register.tsx gating hook without .catch: tool.call{tool=Bash}
  ❯ ./register.tsx calls: $.clock.now, $.command.register, $.state.get, $.state.set, $.ui.open, $.ui.resolve, $.ui.status
  ❯ ./register.tsx state writes: test-status.runs
  ❯ ./register.tsx state reads: test-status.runs
✔ Validation passed
```

Every `tool.call` hook is listed as a gating site, and this one shows `gating hook without .catch`. That is a fact, not a warning: this hook only observes, so failing open is correct. `command.run` shows `answers its own command:` because the matcher names `tests`, which the module registers literally. `atom`/`read`/`update` appear as `$.state.get`/`$.state.set`. Without `author` in `plugin.json` and `description` in `marketplace.json`, `--strict` fails on those two warnings.

### 2. Type-check

`tsc -p` needs the engine-laid types (`.claude-plugin/types/`), written at the first load. Two ways:

| Way | How |
|---|---|
| Load once, then `tsc` | Do step 4 once (start `claude --plugin-dir ./test-status`, then exit), then `tsc -p ./test-status` |
| Header tsconfig before any load | Keep a tsconfig **outside** the mod folder with the header's compiler options and `include` pointing at the mod's `hooks`, `types`, `tests` and at a copy of `claude-code.d.ts` (from the `plugin-authoring` skill's `types/` or any prior load) |

The external setup that passed on 2.1.292 (copy the `.d.ts` to `check/types/claude-code/index.d.ts`, absolute paths in `include`):

```json
{
  "compilerOptions": {
    "target": "es2023", "lib": ["es2023"], "types": [],
    "module": "esnext", "moduleResolution": "bundler",
    "strict": true, "noUncheckedIndexedAccess": true,
    "noEmit": true, "skipLibCheck": true,
    "jsx": "react", "jsxFactory": "h", "jsxFragmentFactory": "Fragment"
  },
  "include": ["./types", "/abs/test-status/hooks", "/abs/test-status/types", "/abs/test-status/tests"]
}
```

```
npx -y -p typescript tsc -p check/tsconfig.json
```

It exits 0 with no output. A misspelled field such as `e.file_pathx` on an Edit call fails with `TS2551 ... Did you mean 'file_path'?`, so the check is live.

### 3. Test

```
claude plugin test ./test-status
```

Captured output on 2.1.292:

```
tests/register.test.ts:
(pass) a failing test run shows up in the pane on every surface
(pass) /tests registers and opens the pane
(pass) a non-test command leaves the pane empty

 3 pass
 0 fail
Ran 3 tests across 1 file.
```

A failure prints `the engine reported:` with each hook the engine skipped and why. Failures actually hit while building this example: `test-status's tool.call hook was skipped: test-status: no implementation for clock.now` (fixed with `mock.clock(on)`), `$.ui.status dropped: HooksError: no implementation for ui.status` (fixed with a `ui.status` stub), and a desktop-pass assertion failing because the terminal pass had pressed Clear on the shared atom. Other common ones: `returned neither { value } nor { deny }`, a stub registered after the first `$` call, a missing `"types"` in the manifest.

### 4. Load it

```
claude --plugin-dir ./test-status
```

Inside the session:

1. Type `/tests`: the pane opens (any width, because you asked).
2. Ask the model to run `npm test` (or any command matching the regex): the status line under the prompt updates and the pane lists the run.
3. Edit `register.tsx` and save: the module reloads at the end of the turn (or after the folder is quiet). The pane keeps its runs (they live in `$.state`); module variables would have reset.
4. Run `claude --debug-file /tmp/ts.log` (add `CLAUDE_CODE_DEBUG_LOG_LEVEL=verbose` for matcher counts) if the pane does not draw: look for `ui.render (Pane): a hook returned a tree that does not validate <reason>` ([troubleshooting](mods-testing-and-validation.md#troubleshooting)).

For a desktop-hosted session set `CLAUDE_CODE_PLUGIN_DIRS=/abs/path/to/test-status` instead of the flag.

### 5. Publish

1. Put `test-status/` in its own git repository and push it to GitHub.
2. Run `claude plugin validate ./test-status --strict` again (it also reads `.claude-plugin/marketplace.json`).
3. Test the install path locally:

```
claude plugin marketplace add ./test-status
claude plugin install test-status@test-status-marketplace
```

4. Give users the install line from the README: `/plugin install test-status --marketplace <owner>/<repo>`.
5. Release hygiene: bump `version` in `plugin.json` on every release (a pinned version with unbumped commits means users never get them). More: [marketplaces-and-distribution](marketplaces-and-distribution.md).

## Known limits and gaps of this example

| Limit | Why |
|---|---|
| Not loaded interactively | Validate, tsc and test pass; step 4 (a live `--plugin-dir` session, real pane seating, hot reload) was not run while authoring |
| Regex-based parsing | Test runners print counts differently; extend `count` per runner |
| Counts come from `ran.text` | A runner that prints nothing numeric records `0p 0f` and flags `isError` from the tool result |
| Not a gate | A failing parse skips this hook and the Bash call still runs: correct for an observer |
| Unasked open | No `session.start` auto-open on purpose; below 144 columns it would wait undrawn |
