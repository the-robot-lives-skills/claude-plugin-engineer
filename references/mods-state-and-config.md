# Mods state and config: `$.state`, `$.store`, contracts, dependencies, userConfig

> Verified against Claude Code 2.1.292 (2026-10-07); source of truth is `<mod>/.claude-plugin/types/claude-code/index.d.ts` after first load.
> Early access. `(verify)` marks schema details not spelled out in the sources read.

Back: [overview](mods-overview.md) | Reactive helpers in use: [UI rendering](mods-ui-rendering.md#reactive-state-atom-read-update)

## `$.state` vs `$.store` vs module variables

| | Module variable | `$.state` | `$.store` |
|---|---|---|---|
| Survives reload | **No** (fresh environment each load) | Yes | Yes |
| Survives session end | No | **No** (session-scoped) | Yes (across sessions) |
| Versioned | No | Yes (`{ value, version }`, `ifVersion`) | No |
| Subscribable by a drawing | No | **Yes** (`read($, atom)` in `ui.render`) | No |
| Typed by a contract | No | Yes (`PluginState` in `types/index.d.ts`) | Untyped JSON |
| Who may write | the module | **Owner plugin only** | the plugin (per plugin, not shared) |
| Use for | scratch inside one dispatch | anything a drawing reads; session counters | settings, history, caches that must outlive the session |

To both draw and persist, write `$.state` for the drawing and mirror to `$.store` on change; on `session.start` seed the atom from `$.store`.

```ts
on('session.start', async ($, e, next) => {
  const saved = await $.store.get('last-run')
  if (saved.value !== undefined) await update($, lastRun, () => saved.value as LastRun)
  return next(e)
})
```

(`$.store.get(key)` is declared `Promise<unknown>`: the stored JSON value itself, unwrapped, or `undefined` when unset. `set` stores `JSON.parse(JSON.stringify(value))`, so a Date reads back as its ISO string; it rejects functions, cycles, and a store over 4 MiB of JSON in all.)

## The PluginState contract

`types/index.d.ts` is the plugin's contract: a **self-contained** `.d.ts` (no `import` or `reference`) that declares its `PluginState` values and/or a noun. `claude plugin validate` holds every `$.state` key the module names to this contract and checks the contract itself.

Verbatim from the shipped `examples/pane-state.d.ts`:

```ts
export type ToolCall = { id: string; tool: string; isDone: boolean }

declare module 'claude-code' {
  interface PluginState {
    'tool-calls': { calls: ToolCall[] }
  }
}
```

and `examples/band-state.d.ts`:

```ts
export type Turn = { seconds: number; tools: number }

declare module 'claude-code' {
  interface PluginState {
    'turn-band': { last: Turn | null; isHidden: boolean }
  }
}
```

| Rule | Detail |
|---|---|
| Keys | `PluginState['<plugin-name>']` is an object whose properties are the state keys. The outer key **is the plugin name** |
| Refs | `{ plugin: '<plugin-name>', key: '<property>' } as const`. Literals only; used for `$.state` calls and the helpers (`atom`, `read`, `update`, `derive`, `memberOf`), and a spread adding a family member's `id` |
| Reference the plugin's types | `import type { ToolCall } from '../types'` from the hooks module (shipped examples do exactly this) |
| Manifest | `plugin.json` names it: `"types": "./types/index.d.ts"` |
| Families | `StateFamily<T> = { readonly byId: T }`: one value per `id` (per drawn row or worker). A ref to a family **must carry `id`**: `interface PluginState { notes: { isOpen: StateFamily<boolean> } }` |
| Shaped values | `Shaped<T> = { shape: string; value: T }`: for a key whose atom names a shape; a reload whose code names another shape tag reads the value as absent |
| Writes | Only the owner writes. Another plugin changes your value by hooking `state.set` with a `{ plugin, key }` matcher and passing a different `value` |
| While drawing | `$.state.set` is denied; use `update($, atom, fn)` from handlers |

`update` reads, applies and writes with `ifVersion`, retrying on a miss. Plain form:

```ts
const { value = 0 } = await $.state.get(count)          // subscribes when called while drawing
await $.state.set(count, value + 1, { ifVersion: version })   // result { isSet, version }
```

## Adding a noun to `$` (contract form)

A plugin that adds a noun to `$` (in an `engine.create` hook) ships that noun's types as a contract:

```ts
export type Topo = { run(id: string): Promise<TopoRun> }
export type TopoRun = { ok: boolean }

declare module 'claude-code' {
  interface EngineInterface { topo: Topo }
}
```

| Rule | Detail |
|---|---|
| Exported names | Led by the noun's PascalCase name (`Topo`, `TopoRun`) |
| Self-contained | No imports, no references |
| Hooks module | Imports these types from the contract file: the one place they are written |
| Events | A declared noun's methods are events `<noun>.<method>` with result `{ value } \| { deny }` |
| Adding it | Post-order fold: `on('engine.create', async ($, e, next) => { const built = await next(e); return { ...built, topo: { run: async id => ({ ok: true }) } } })`. `next(e)` resolves `$` as built so far; return it spread with your noun added (result type `EngineCreateResult = Partial<EngineInterface> & ...`). In `engine.create`, `$` is the empty table, so a hook that reads `$` tests `next.is("engine.create", e)` first. `e.plugins` lists the modules this fold builds. Outside the `user` tier a policy may withhold nouns |

## `dependencies` and reading another plugin's contract

```json
{ "name": "my-mod", "version": "0.1.0", "dependencies": ["topo"] }
```

At every load from a person-owned folder, the engine lays the dependency's contract into `.claude-plugin/types/<plugin>/index.d.ts`, so its noun is typed on this mod's `$`. **Never copy the file.** `claude plugin validate` checks the contract. To read another plugin's `PluginState` values, you need its contract in `dependencies` for typing; you may read (via `$.state.get`) but not write them. A classic plugin `dependencies` field also installs dependents (see [plugin-anatomy](plugin-anatomy.md)); semver-range syntax there is in that file.

Types laid beside a loaded mod (`<mod>/.claude-plugin/types/`):

| Path | Contents |
|---|---|
| `claude-code/index.d.ts` | The API |
| `claude-code-tools/index.d.ts` | This build's built-in tools (narrow `e.tool === 'Bash'`) |
| `claude-code-mcp/index.d.ts` | MCP tools connected at last reload (refreshed on save, never on restart) |
| `<plugin>/index.d.ts` | One per `dependencies` entry |
| `tsconfig.json` | The mod's own `tsconfig` extends it (engine supplies one if the mod has none) |

## `userConfig` and `options`

`plugin.json`:

```json
{
  "name": "my-mod",
  "version": "0.1.0",
  "userConfig": {
    "mode": {
      "type": "string",
      "title": "Mode",
      "description": "How loud the mod is.",
      "default": "gist",
      "options": ["gist", "turbo"]
    }
  }
}
```

Module:

```ts
export const register: Register = (on, options) => {
  const mode = String(options.mode)   // PluginOptions = Readonly<Record<string, string | number | boolean | readonly string[]>>
}
```

| Fact | Detail |
|---|---|
| Delivery | Values arrive as `register(on, options)`'s `options`, defaults filled in |
| Storage | settings.json `pluginConfigs[<plugin>].options`; `sensitive` fields in secure storage. `--plugin-dir` plugins keyed `<name>` or `<name>@inline` |
| Validation | Against the declared `type` before load. A **required** field with no value fails the load |
| Picker | A `string` field listing `options` is a picker in `/config`; a stored value outside them counts as unset (default applies). `options` needs Claude Code 2.1.271+ |
| `/config` | Each non-secret field is a `/config` row (`<plugin>.<field>`); changing it **reloads the module** with new `options` |
| Changing at runtime | `$.config.list()` lists rows; `$.config.set({ key, value })` raises `config.set` |
| Tests | `test(name, { options: { mode: 'turbo' } }, body)` gives the plugin those values as if stored; left out = manifest defaults |
| Other surfaces | `claude plugin configure <name@marketplace>` shows or sets values (`--values-stdin`, `--json`, 2.1.285+) |

Per-field keys from the classic docs digest (shared manifest schema): `type` (`string`, `number`, `boolean`, `directory`, `file`), `title`, `description` (both required there), `required`, `default`, `options` (string-only, 1-64 char labels), `multiple`, `sensitive`, `min`, `max`. Unknown keys inside a `userConfig` entry are load errors. A mod's `userConfig` needs them too: on 2.1.292 validate fails an entry without them with `userConfig.<key>.title: Invalid input: expected string, received undefined` (and the same for `description`). Full classic schema: [plugin-anatomy](plugin-anatomy.md).

## Choosing where a value lives

| Value | Home |
|---|---|
| Rows of a list the pane shows | `$.state` atom (family if per-row) |
| A boolean the band's Hide button flips | `$.state` atom |
| Last N results across sessions | `$.store`, mirrored into an atom on `session.start` |
| User-tunable thresholds | `userConfig` |
| A token or secret | `userConfig` with `sensitive: true` (never `$.store` plain) |
| A timer handle | Module variable, re-created from `session.start` on every reload |
