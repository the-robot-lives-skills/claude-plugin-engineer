# Mods testing and validation

> Verified against Claude Code 2.1.292 (2026-10-07); source of truth is `<mod>/.claude-plugin/types/claude-code/index.d.ts` after first load.
> Early access. Outputs below marked "captured" were produced by the 2.1.292 CLI on 2026-10-07.

Back: [overview](mods-overview.md) | CLI table: [cli-and-evals](cli-and-evals.md) | Walkthrough: [worked example](worked-example-tui-pane-mod.md)

## The check ladder

| Step | Command | Proves |
|---|---|---|
| 1 | `claude plugin validate <dir>` | Manifest, hooks module source, contract. What it hooks and calls, gating hooks, everything the engine would refuse |
| 2 | `tsc -p <dir>` | Types, once the engine has laid `.claude-plugin/types/` (after the first load). Before then use the header tsconfig |
| 3 | `claude plugin test <dir>` | `*.test.ts` run against the engine |
| 4 | `claude --plugin-dir <dir>` (+ `--debug`) | It really loads and draws |
| 5 | `/plugin install` from a marketplace | The install path works |

## `claude plugin validate`

```
claude plugin validate <path> [--strict] [--json]
```

| Aspect | Detail |
|---|---|
| Reads | `plugin.json`, `hooks/hooks.json`, the hooks module source (static analysis), `types/index.d.ts`, `.claude-plugin/marketplace.json` if present. A marketplace run does not open the listed plugins' component files: validate each plugin |
| Exit codes | `0` pass, `1` failure, `2` usage or other (classic digest: "validate also 2"). `--strict` makes warnings fail |
| `--json` | Fields `success, strict, target, manifest, contents[]` (2.1.259+); gating hooks appear as `gatingHooks` (2.1.290+) |
| Prints | `hooks:` (events it hooks, with matchers as `{field=value}`), `calls:` (`$` methods it calls; `atom`/`read`/`update` show as `$.state.get`/`$.state.set`), `env reads:`, `env writes:`, `state reads:`, `state writes:` lines, plus `types ... declares state:` for the contract |
| Strict warnings seen | `author: No author information provided` (plugin.json) and `description: No marketplace description provided` (marketplace.json) both fail `--strict`; add both |
| Gating sites | Sites whose answer can refuse (`tool.call`, `tool.check`, `prompt.submit`, `prompt.mention`, `config.set`, `plugin.register`, `command.run`, `$` calls, ...) are listed as `gating hook with .catch:` or `gating hook without .catch:`. A **fact, never a warning**: it is yours to decide. A `command.run` hook that answers only its own literally registered command and never reads `next` shows `answers its own command:` instead |
| Telemetry | Lists the streams (`collector`, `anthropic`) a module's telemetry hooks stand on |
| Contract | Ties every `$.state` key the module names to `types/index.d.ts`, and checks the contract itself |
| Name rules | Plugin names starting `claude-`, `anthropic-`, `anthropics-`, `cc-plugin-` are errors; `.mcp.json` entries are checked (2.1.281+) |

Static analysis rules (so the report is complete):

| Do | Do not |
|---|---|
| Literal event names in `on('tool.call', ...)` | Computed event names |
| Write `$.ui.status(...)`, `$.fs.read(...)` in full | Alias `const ui = $.ui` and call through it (it will not be listed) |
| Relative static `import` plus bare `claude-code` | `import()`, `require` |
| Keep `on` as the parameter name | Shadow `on`, declare `h` or `Fragment` |

Captured output (2.1.292, the [worked example](worked-example-tui-pane-mod.md), paths shortened):

```
$ claude plugin validate ./test-status --strict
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

A guard with `.catch` prints `gating hook with .catch: tool.call{tool=Edit}`; a module calling nothing prints `calls: nothing on $`. Failures print `✘ Found <n> errors:` followed by `❯ <field>: <message>` lines, then `✘ Validation failed`.

## Type-checking with `tsc`

After the first load the engine writes `<mod>/.claude-plugin/types/` and a `tsconfig.json` the mod's own extends:

```
tsc -p <mod folder>
```

TypeScript 5.4 or newer reads the declarations.

**Before first load**, use a header tsconfig kept **outside the mod folder** (so it is not mistaken for the engine's) and point it at the laid types or at the bundled `claude-code.d.ts`:

```json
{
  "compilerOptions": {
    "target": "es2023", "lib": ["es2023"], "types": [],
    "module": "esnext", "moduleResolution": "bundler",
    "strict": true, "noUncheckedIndexedAccess": true,
    "noEmit": true, "skipLibCheck": true,
    "jsx": "react", "jsxFactory": "h", "jsxFragmentFactory": "Fragment"
  },
  "include": [".claude-plugin/types", "hooks", "types", "tests"]
}
```

`lib` names no DOM deliberately ("its `Text` would shadow the element"). `include` paths are relative to the tsconfig. Setup that passed on 2.1.292: copy the bundled `claude-code.d.ts` to `<check>/types/claude-code/index.d.ts`, then `"include": ["./types", "/abs/mod/hooks", "/abs/mod/types", "/abs/mod/tests"]` with absolute paths to the mod. Run `npx -y -p typescript tsc -p <check>/tsconfig.json` if `tsc` is not on PATH. The check is live: a misspelled event field fails with `TS2551 ... Did you mean 'file_path'?`. A contract `types/index.d.ts` with no top-level `export` still passes both `tsc` and validate.

## `claude plugin test`

```
claude plugin test <dir>
```

Runs each `*.test.ts` and `*.test.tsx` against the engine itself, in an environment like a plugin's own (no fs, network or process), the plugin loaded from the folder by the engine's host. 2.1.288 made a failed `expect` inside a registered hook fail the test.

Source: official docs (mods test page, via the classic-docs digest 2). Files `*.test.ts` and `*.test.tsx` anywhere in the plugin. No session, sign-in or network is needed; exit 1 on failure; default 5 s per test (`timeoutMs` per test). A test file with no `test()` reports `declares no test(): nothing ran`.

Kit: `import { test, expect, mock, tier } from 'claude-code/testing'` (`describe` is also declared in the types).

**The test `$` acts as Claude Code.** You drive the plugin by raising events through `$`, and you stand in for the engine and the world with stubs registered on `on`.

| Raise with `$` | Meaning |
|---|---|
| `$.tool.call({ tool: 'Bash', command: 'ls' })` | A tool call (also raises `classic.PreToolUse` beneath plugins' `tool.call` hooks) |
| `$.command.run({ command, args })` | A slash command |
| `$.prompt.submit(...)` | A prompt |
| `$.session.start({ surface, isInteractive, cwd })` | **Does not run automatically.** Fire it yourself (and stub `command.register`, `tool.register`, ... it calls) when hooks depend on it |
| `$.session.receive`, `$.turn.step`, `$.turn.complete` | Other engine events |
| `$.classic.<Event>({...})` | A classic hook event (all but `PreToolUse`) |
| `$.ui.mount({ plugin, surface, component, props, requestId?, viewport? })` | Draw a component through the plugin; returns a handle |
| `$.ui.press / input / select({ plugin, key, ... })` | For trees drawn via `$.ui.render` |

Stubs (`on(name, stub)` registers hooks **beneath every plugin**, standing for Claude Code):

| Stub for | Return | Notes |
|---|---|---|
| A mod API call (`store.get`, `fs.read`, `command.register`, `ui.open`, ...) | `{ value }` or `{ deny: 'reason' }` | `deny` makes the caller's call reject. Example: `on('store.get', ($, e) => ({ value: map.get(e.key) }))` |
| An engine event | That event's result | `tool.call` returns `{ result }`; `session.start` returns `{ cwd }`; `prompt.submit` returns `{ text }`; `turn.complete` returns `{ text: '' }`; `session.send` returns `{ isDelivered: true }`; `ui.render` returns a plain element `{ type: 'Text', props: {}, children: [...] }` |
| `turn.step` | An async generator | The test reads the stream with `.next()` until `done` |

| Rule | Detail |
|---|---|
| Register **all** stubs before the first call on `$` | Plugins load at the first `$` call. Late registration throws: `on("ui.render") after the test first called $` |
| Missing stub | `no implementation for <name>` |
| Stub returns the wrong shape for an API call | `returned neither { value } nor { deny }` |
| `$.ui.invalidate` and `$.state` | Answered by the kit; no stub needed |
| A failed `expect` inside a registered hook | Fails the test (2.1.288) |
| Environment | No fs, network or process |

| Member | Meaning |
|---|---|
| `test(name, body)` / `test(name, { plugins?, timeoutMs?, options? }, body)` | `body = async ($, on) => ...`. `options` = `userConfig` values as stored |
| `mock.clock(on, { now? })` | `{ now, advance(ms), set(ms), settle(), sleep(ms) }`; `sleep` is for use inside stubs |
| `mock.store(on, { k: v })` | In-memory `$.store` |
| `mock.env(on, { K: 'v' })` | `$.env.get` from a set of variables |
| `tier('prepend' \| 'user' \| 'append' \| 'builtin')` | Once at the top of the file: the tier the mod under test loads in (policy-mod tests) |
| `test(name, { plugins: [{ name, register(on) {...}, tier? }] }, fn)` | Loads inline second mods beside the one under test. A refusal throws at the first `$` call, e.g. `runner: refused by acme-guard: <reason>` |
| `expect(x)` | `toBe`, `toEqual`, `toMatch`, `toMatchObject`, `toContain`, `toBeDefined`, `toBeUndefined`, `toThrow`, `.not`, `.rejects`; helpers `expect.any`, `anything`, `stringContaining`, `stringMatching`, `objectContaining`, `arrayContaining` |

Mount handle (tests the tree, **not** painting): `press({ key })`, `input({ key, text, kind?: 'change' })`, `select({ key, value })`, `find({ key } \| { type, text: string \| RegExp })` resolving `{ type, props, children }` or `undefined`, `unmount()`. The declared types add `key`, `pointer`, `post`, `advance`, `resize`, `redraw(props?)` for `Client` drawings, and `drawn`.

Acts resolve after the chain, the handler and unawaited work settle: **assert right after the `await`**. `surface` is never defaulted: loop the body over `['terminal', 'desktop'] as const`.

Can mods load here at all? Run `claude plugin test` in a directory that is not a mod: `no hooks module to load` means yes; `hooks modules are turned off here` means `disableAllHooks` or org policy; `hooks modules are turned off in this process` means the remote kill switch.

### Shipped example (verbatim, from the `.d.ts` header)

```ts
test('notes add up on every surface that takes input', async $ => {
  for (const surface of ['terminal', 'desktop'] as const) {
    const ui = await $.ui.mount({ plugin: 'notes', surface, ...BAND })
    await ui.input({ key: 'new', text: 'milk' })
    expect((await ui.find({ key: 'count' }))?.text).toBe('1 note')
    await ui.key({ key: 'down', in: 'list' })
    await ui.unmount()
  }
  for (const surface of ['terminal', 'desktop', 'vscode', 'mobile'] as const) {
    const ui = await $.ui.mount({ plugin: 'notes', surface, ...HINT })
    expect(await ui.find({ type: 'Text', text: /notes/ })).toBeDefined()
    await ui.press({ key: 'dismiss' })
  }
})
```

(`BAND` and `HINT` are the test's own `{ component, props }` constants. No `*.test.ts` file ships with the bundled examples. Where this header example and the official docs differ in detail, prefer the docs.)

### Guard test (run on 2.1.292 against [recipe 5](mods-recipes.md#recipe-5-block-a-tool-call-guard); passes)

```ts
import { test, expect } from 'claude-code/testing'

test('blocks .env edits', async ($, on) => {
  on('tool.call', () => ({ result: 'ran' }) as never)   // stands for the engine
  const r = await $.tool.call({ tool: 'Edit', tool_use_id: 't1', file_path: '.env', old_string: 'a', new_string: 'b' } as never)
  expect(r.deny).toMatch(/protected/)   // the test $ returns the plugin's { deny } as is; isError is undefined
})
```

Policy-mod test (run on 2.1.292; passes): with `tier('prepend')` at the top and `{ plugins: [runner] }` naming an inline mod whose `session.start` calls `$.process.run`, `$.session.start(...)` rejects with `HooksError: runner: refused by acme-guard: process.run is not allowed for user mods`. Full code: [template Shape 5](../assets/templates/mod.test.ts.md).

More shapes: [templates/mod.test.ts.md](../assets/templates/mod.test.ts.md), [worked example](worked-example-tui-pane-mod.md#testsregistertestts).

## Debug log and transcript line formats

Turn logging on: `claude --debug` (log at `~/.claude/debug/<session>.txt`; not printed to the terminal), `claude --debug-file <path>`, or `/debug` mid-session. `CLAUDE_CODE_DEBUG_LOG_LEVEL=verbose` adds matcher counts. (Earlier docs quoted `CLAUDE_CODE_DEBUG_LEVEL=2` and `.claude/.debug/hooks.log`; the `--debug-file` / verbose variable is the one to trust.) Ctrl+O shows the transcript with `<hook> hook error` notices. Every occurrence and every refused result gets a log line. A skipped hook's line carries the error's **name and message length**, not its text; the first one's text is on the transcript line while the session hot-reloads a plugin folder.

```
ui.render (<Component>): a hook returned a tree that does not validate <reason>          # debug log, always
<plugin>: ui.render (<Component>) refused: <reason>; the engine drew its own            # transcript while hot-reloading
<plugin>: ui.render (<Component>) threw while drawn: <reason>; the engine drew its own
<plugin>: ui.render (<Component>): <n> characters of text are drawn up to the first <m>
<plugin>: ui.render (<Component>): Box borderStyle "<style>" is not a border style (...); the Box is drawn with no border
<plugin>: ui.render (<Component>): Code <n> is drawn as plain code, its source not a unified diff: <reason>
<plugin>: <event> hook: a drop of <n> characters, kept up to its first 4096
<plugin>: $.audio.speak: a text (<n> characters) is spoken up to its first 4096
<plugin>: <line>                                                                         # non-hot-reload sessions: debug log only
<mod>: tool.call hook skipped: threw Error: boom                                          # one line per skipped hook
hooks module first-mod@inline loaded (worker, environment 2, tier user); events: session.start,tool.call,command.run,ui.render
reload failed, the previous version stays loaded: <reason>                                # a bad save keeps the old module
```

Refusal lines when a module will not load (`hooks module <name> not loaded: ...`):

| Reason text | Meaning |
|---|---|
| `hooks modules are turned off for installed plugins in this process` | Remote switch |
| `disableAllHooks in managed settings` | Org policy |
| `only managed plugins and built-in plugins run` | `allowManagedHooksOnly`, or non-managed `disableAllHooks` |
| `installed plugins that are not managed load no hooks module in this mode (--bare)` | `--bare` |
| `another plugin of that name loads first` | Name clash |
| `hooks module did not load: <reason>` | Source or manifest error |
| `options do not fit plugin.json userConfig` | Bad stored options |

Guard messages from the built-in guard: `tried to lift a deny rule in your settings`; `the deny rules in your settings could not be checked for this call, so it is refused`.

A pane whose tree is refused ends `... the pane was closed`; an empty band `... nothing was drawn`. `claude -p` prints an unloaded `--plugin-dir` module's reason once on stderr (text output).

## Troubleshooting

| Symptom | Likely cause | Fix |
|---|---|---|
| Mod seems to do nothing | Hook skipped (threw, timed out, wrong shape) | Run `claude --debug`; read the skipped-hook line; check the transcript line while hot-reloading |
| Module does not load | `import()` present, `require`, or a file with a non-listed suffix | Static `import` only; rename to `.ts`/`.tsx`/`.js`/`.mjs`... |
| Module does not load, `-p` run | The reason prints once on stderr | Read stderr |
| `hooks.json` ignored | `modules` has more than one path or the path is not relative to `hooks.json` | Exactly one path, e.g. `"./register.tsx"` |
| JSX renders nothing or `Client` not found | Local `h`/`Fragment` declared, or own `@jsx` pragma | Remove them; the engine supplies `h` |
| validate: `<file> does not parse: Unexpected token (<line>:<col>)` in a `.tsx` that looks fine | A comment anywhere in the module contains the `@jsx` token (even prose such as "never add a @jsx pragma"), which is read as a pragma | Reword the comment without the at-sign token. Found on 2.1.292 while checking the register template |
| `Box` etc. are undefined | Used as globals | `const { Box, Text } = $.ui.resolve(e)` |
| Pane never appears | Opened unasked below 144 columns (`isPlaced: false`) | Open from a `command.run` or Button hook; or check `reason` from `$.ui.open` |
| Pane or band vanished after you changed the tree | Tree refused: element missing on the surface, bad prop, child where none goes | Debug-log line `ui.render (<Component>): a hook returned a tree that does not validate <reason>` |
| Pane closes, band empty | Refused tree where the engine draws nothing | Same; fix the reason, save to reload |
| State resets to initial on each save | Held in a module variable | Move to `$.state` atom (or `$.store`) |
| State write rejected while drawing | `$.state.set` in `ui.render` | Write from `onPress` closures or events via `update($, atom, fn)` |
| Stale `$.state` in a button | Closure captured the value at draw time | `update($, atom, n => n + 1)` instead of `set(ref, captured + 1)` |
| `validate` complains about a `$.state` key | Key not in the contract, or `types` missing from `plugin.json` | Declare it in `types/index.d.ts` under `PluginState['<plugin>']`; add `"types"` |
| Guard let a bad call through | Guard threw and no `.catch` (fail-open) | Add `.catch(($, e, next) => next.called ? next(e) : { deny })` |
| Guard denies everything after an error | `.catch` always denies | Intended fail-closed; make the guard not throw |
| Hook never called for `Glob`/`Grep` | Not registered on native macOS/Linux builds | Compare `String(e.tool)` |
| `session.append` hook fails | Changed a pinned field (all but `message.content`) | Only rewrite `message.content` |
| `session.append` answered without `next` has no effect | Engine rows cannot be refused | Rewrite, do not drop; use `{ deny }` only on `$.session.append` calls |
| Registered tool "fails saying so" | No `tool.call` hook answers `mcp__<plugin>__<name>` | Add the hook |
| Slash command does nothing | Registered but no `command.run` hook, or the name is a built-in | Add the hook; rename |
| Timer stops after save | Reload drops timers | Start timers in `session.start` |
| `$.clock.sleep` times out the hook | Sleep counts against the 10 s budget | Use `$.clock.after`/`every` for long waits |
| `$.model.complete` result unused | It never rejects | Branch on `isAnswered` |
| Test hangs or throws naming an event | Nothing beneath answers it | Register `on(event, ...)` in the test before the first `$` call |
| Assertion fails and output says `the engine reported: ... hook was skipped: no implementation for clock.now` | The hook called a mods API nothing answers, so it was skipped | `mock.clock(on)`, `mock.store(on)`, `mock.env(on)`, or `on('<noun>.<method>', () => ({ value }))` |
| Test passes on terminal, fails on mobile | Element missing there (`Input`, `Select`, `Client`) | Loop over surfaces; guard by `e.surface` |
| `tsc` cannot find `claude-code` | Mod never loaded, so no `.claude-plugin/types` | Load once with `--plugin-dir`, or use the header tsconfig with the bundled `.d.ts` |
| Install says `Marketplace file not found at ...` | No `.claude-plugin/marketplace.json` | Add it ([marketplaces](marketplaces-and-distribution.md)) |
| Install says `Plugin "<mod>" not found in marketplace` | `plugins[].name` differs from `plugin.json` `name` | Match them |
| `"tool.calls" is not an event` from validate | Misspelled event name | Fix against the [event catalog](mods-event-catalog.md) |
| `<mod> registered /x but no command.run hook answered it` | Registered command has no `command.run` hook | Add `on('command.run', { command: 'x' }, ...)` |
| `it crashed the hooks worker` | Repeated crash; after 3 crashes every non-built-in mod unloads until `/reload-plugins` or a new session | Fix the throw; `--safe-mode` also skips mods |
| Nothing loads in a new directory | Trust prompt not accepted, or `--safe-mode` | Accept trust; drop the flag |
| Auto-mode denial `a hook changed this call's input after the model wrote it` | A `tool.call` rewrite after classifier review | Rewrite earlier or accept the denial |
| `$.ui.open` ran but no pane | Mod-initiated open on a narrow terminal | Check `isPlaced` and `reason`; open from a user action |
| Hotkeys do nothing | The pane lacks focus | Open with `focus: true` or tab to it |
| `$.state` reset | `/clear`, `/resume` or `/branch` reset it | Mirror to `$.store` |
| `on("ui.render") after the test first called $` | Stub registered late in a test | Register all stubs first |
| `no implementation for <name>` / `returned neither { value } nor { deny }` | Missing or wrong-shaped stub | Add `on(name, () => ({ value }))` |
| Hot-reload prompt never appeared | Mod not under `~/.claude/dev-mods/<session>/` or `-p` / org policy / untrusted workspace | Use `--plugin-dir` for normal folders |
| Installed copy does not update | Version pinned and not bumped, or non-folder source | Bump `version`, `claude plugin update`, `/reload-plugins` |
