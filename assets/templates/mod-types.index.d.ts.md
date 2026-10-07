# Template: `types/index.d.ts` (the plugin contract)

> Verified against Claude Code 2.1.292 (2026-10-07); source of truth is `<mod>/.claude-plugin/types/claude-code/index.d.ts` after first load.

Copy to `<mod>/types/index.d.ts` and add `"types": "./types/index.d.ts"` to `plugin.json`. Needed only when the mod uses `$.state` or adds a noun to `$`. It must be **self-contained: no `import`, no `/// <reference>`**. `claude plugin validate` holds every `$.state` key the module names to it. Reference: [mods-state-and-config](../../references/mods-state-and-config.md).

## A. State contract (the common case)

Pattern verbatim from the shipped `examples/pane-state.d.ts`:

```ts
// Exported types come first; a top-level export makes this file a module.
export type Item = { id: string; label: string; isDone: boolean }

declare module 'claude-code' {
  interface PluginState {
    // The key is the PLUGIN NAME (plugin.json "name"). Its properties are the state keys.
    'my-mod': {
      items: Item[]                    // read with: atom({ plugin: 'my-mod', key: 'items' } as const, [])
      isHidden: boolean
      // One value per drawn row or worker: a family. Its ref must carry an id.
      // isOpen: StateFamily<boolean>
      // A value whose atom names a shape:
      // board: Shaped<Item[]>
    }
  }
}
```

The hooks module imports types from this file: `import type { Item } from '../types'`.

Rules:

| Rule | Detail |
|---|---|
| Outer key | Exactly the plugin `name` |
| Refs | `{ plugin: 'my-mod', key: 'items' } as const` literals |
| Writers | Only this plugin writes its values (others may only hook `state.set`) |
| No self-import | Do not `import` anything in this file |
| Nothing exported | Allowed: on 2.1.292 a contract with no top-level `export` passes validate and `tsc` |

## B. Noun contract (adds `$.topo` via an `engine.create` hook)

```ts
export type Topo = { run(id: string): Promise<TopoRun> }     // exported names are led by the noun's PascalCase name
export type TopoRun = { ok: boolean; ms: number }

declare module 'claude-code' {
  interface EngineInterface { topo: Topo }
}
```

A dependent plugin lists this plugin under `dependencies` in its own `plugin.json`; the engine then lays the contract at `.claude-plugin/types/<plugin>/index.d.ts` on every load. Never copy the file.
