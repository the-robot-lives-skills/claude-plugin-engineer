# Template: `tests/<name>.test.ts`

> Verified against Claude Code 2.1.292 (2026-10-07); source of truth is `<mod>/.claude-plugin/types/claude-code/index.d.ts` after first load.

Run with `claude plugin test <mod-dir>`. Files named `*.test.ts` or `*.test.tsx` are picked up. Tests run in an environment like a plugin's own (no fs, network or process). Reference: [mods-testing-and-validation](../../references/mods-testing-and-validation.md).

Model: the test `$` **acts as Claude Code** (`$.tool.call`, `$.command.run`, `$.session.start`, `$.ui.mount`, ...); `on(name, stub)` stands in for Claude Code beneath the plugin. Stubs for API calls return `{ value }` or `{ deny }`; stubs for events return the event's own result. Register **every** stub before the first call on `$`. `session.start` does **not** run automatically. Every mods API call the plugin makes needs an answer beneath it (`mock.clock`, `mock.store`, `mock.env`, or `on('ui.status', () => ({ value: undefined }))` and the like); `$.state` and `$.ui.invalidate` are answered by the kit. Labelling: **Shape 1** follows the shipped example in the `.d.ts` header. **Shapes 2, 3 and 5** were run with `claude plugin test` on 2.1.292 against the matching [recipes](../../references/mods-recipes.md) (5, 11) and a policy mod, and pass. **Shape 4** is composed and not run.

```ts
import { test, describe, expect, mock, tier } from 'claude-code/testing'

// Optional, once at the top: the tier the plugin loads in ('prepend' | 'user' | 'append' | 'builtin'; default 'user').
// tier('user')

// Test-owned constants: the props the engine passes a Pane (declared in RenderPropsOf['Pane']).
const PANE = {
  title: 'My mod', isFocused: false, bodyColumns: 80,
  placement: 'inline',                      // 'dock' | 'inline'
  scroll: { offset: 0, bodyRows: 20 },       // SiteScroll
  view: {},                                  // SiteView: { agentId? }
} as const

// ---- Shape 1 (shipped pattern): mount on every surface, act by key, assert right after the await.
test('the pane draws and a button works on every surface', async $ => {
  for (const surface of ['terminal', 'desktop', 'vscode', 'mobile'] as const) {   // surface is never defaulted
    const ui = await $.ui.mount({ plugin: 'my-mod', surface, component: 'Pane', requestId: 'my-mod', props: PANE })
    expect(await ui.find({ type: 'Text', text: /Nothing yet/ })).toBeDefined()
    await ui.press({ key: 'clear' })                       // ui.input({ key, text }) / ui.select({ key, value }) only on surfaces with Input/Select
    await ui.unmount()
  }
})

// ---- Shape 2 (run against recipe 5): the test's `on` stands for the engine beneath the plugin. Register BEFORE the first $ call.
test('a guard denies a protected edit', async ($, on) => {
  on('tool.call', () => ({ result: 'ran' }) as never)
  const r = await $.tool.call({ tool: 'Edit', tool_use_id: 't1', file_path: '.env', old_string: 'a', new_string: 'b' } as never)
  expect(r.deny).toMatch(/protected/)                       // the test sees the plugin's { deny } as returned, not isError
})

// ---- Shape 3 (run against recipe 11): time with mock.clock, storage with mock.store, env with mock.env.
test('a timer fires once the clock advances', async ($, on) => {
  const clock = mock.clock(on, { now: 0 })
  mock.store(on, { seen: 0 })
  mock.env(on, { MY_FLAG: '1' })
  const statuses: unknown[] = []
  on('ui.status', ($, e) => { statuses.push(e); return { value: undefined } })   // capture what the mod showed
  on('session.start', () => ({ cwd: '/' }))                // stubs first, before any call on $
  await $.session.start({ surface: 'terminal', isInteractive: true, cwd: '/' } as never)   // NOT automatic: fire it so the mod starts its timer
  await clock.advance(30_000)                               // resolves every wait due on the way
  expect(statuses.length).toBe(2)                           // one at start, one after 30 s
})

// ---- Shape 4 (composed): userConfig values as if stored in settings; classic events; describe groups.
describe('options', () => {
  test('turbo mode', { options: { mode: 'turbo' }, timeoutMs: 8000 }, async $ => {
    // $.classic.Stop({ ... }) raises a classic hook event (all but PreToolUse; reach that via $.tool.call)
    await $.classic.Stop({} as never)
  })
})

// ---- Shape 5 (run against a policy mod): a plugin.register policy loaded as an org mod refuses an inline user mod.
// Put tier('prepend') once at the top of the file (see above).
const runner = {
  name: 'runner',
  register(on: any) {
    on('session.start', async ($: any, e: any, next: any) => {
      await $.process.run(['ls'])
      return next(e)
    })
  },
}

test('refuses a user mod that runs processes', { plugins: [runner] }, async ($, on) => {
  on('session.start', () => ({ cwd: '/w' }))
  let err = ''
  try {
    await $.session.start({ surface: 'terminal', isInteractive: true, cwd: '/w' } as never)
  } catch (x) {
    err = String(x)   // HooksError: runner: refused by acme-guard: process.run is not allowed for user mods
  }
  expect(err).toMatch(/refused by acme-guard/)
})
```

Checklist:

| Check | Why |
|---|---|
| Register every stub with `on` before the first `$` call | Plugins load at the first call; late ones throw `on("...") after the test first called $` |
| API-call stubs return `{ value }` or `{ deny }` | Else `returned neither { value } nor { deny }`; missing = `no implementation for <name>` |
| Fire `$.session.start(...)` yourself | It does not run automatically |
| `tier('prepend')` + `{ plugins: [...] }` | Policy-mod tests load the mod under test in a tier and inline second mods |
| Assert immediately after the `await` | Acts resolve after the chain, handler and unawaited work settle |
| Loop the surfaces | Catches elements a surface lacks (`Input`, `Select`, `Client`, `Svg`) |
| Default timeout 5000 ms | Raise with `{ timeoutMs }` |
| Stub every API call the mod makes | A missing one skips the hook: `no implementation for clock.now`, or `$.ui.status dropped: HooksError: no implementation for ui.status` |
| Debug a drawing | `JSON.stringify(await ui.drawn())` shows the validated tree |
| Keep `as never` only on raised events | They stand in for engine-set fields (`ref`, `isReadOnly`); Pane props type-check without a cast |
