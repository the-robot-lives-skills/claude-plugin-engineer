# Mods overview: what a mod is and how it loads

> Verified against Claude Code 2.1.292 (2026-10-07); source of truth is `<mod>/.claude-plugin/types/claude-code/index.d.ts` after first load.
> The surface is EARLY ACCESS and may change between releases without notice. When this file and the laid-down `.d.ts` disagree, the `.d.ts` wins.

Siblings: [event catalog](mods-event-catalog.md) | [engine API](mods-engine-api.md) | [UI rendering](mods-ui-rendering.md) | [state and config](mods-state-and-config.md) | [testing and validation](mods-testing-and-validation.md) | [recipes](mods-recipes.md) | [worked example](worked-example-tui-pane-mod.md)

## Definition

A **mod** is a Claude Code plugin whose behavior is written as **function hooks** in one TypeScript or JavaScript module. The module runs inside Claude Code in a sandbox of its own and is reached through three things: `on` (register a hook), `$` (the engine interface) and `next` (continue the chain). A mod can draw live UI (panes, a band above the prompt, a status line, toasts), gate or rewrite tool calls and prompts, register slash commands, model-callable tools and subagent types, and call a model, all with no build step.

A mod is a plugin. It shares the manifest, marketplace and `claude plugin` CLI with classic plugins (see [plugin-anatomy](plugin-anatomy.md)). `claude plugin init` scaffolds a different kind of plugin (command hooks); a mod is written by hand.

## When to choose a mod

| You need | Choose |
|---|---|
| Live UI inside the TUI or desktop Code tab (pane, band, status line, toast, restyled rows) | Mod |
| Programmatic gate or rewrite of tool input, prompts, system-prompt sections, transcript rows | Mod |
| Slash command, model-callable tool, or subagent type whose logic is code | Mod |
| Timers, background pollers, reacting to a tool result in-process | Mod |
| Run an external command or script on an event, any language, stdin/stdout JSON | Classic hook (see [classic-hooks-reference](classic-hooks-reference.md)) |
| Reusable instructions or a workflow the model follows | Skill (see [classic-components](classic-components.md)) |
| Connect an external service with its own process | MCP server |
| Works in `claude -p` with no UI | Either; a mod's UI calls simply draw nowhere |

Router across all shapes: [decision-guide](decision-guide.md).

## File layout (3 files, 4 when the mod keeps state)

```
<mod-name>/
  .claude-plugin/plugin.json      # manifest
  hooks/hooks.json                # { "modules": ["./register.tsx"] }
  hooks/register.tsx              # exports register(on, options)
  types/index.d.ts                # only if the mod uses $.state or adds a $ noun
  tests/*.test.ts                 # optional, run by `claude plugin test`
  .claude-plugin/marketplace.json # optional, makes the repo its own marketplace
```

### `.claude-plugin/plugin.json`

```json
{
  "name": "my-mod",
  "version": "0.1.0",
  "description": "One line on what it does.",
  "types": "./types/index.d.ts"
}
```

Optional fields used by mods: `dependencies` (other plugins whose contracts are laid beside this one), `userConfig` (becomes `options`). Details: [mods-state-and-config](mods-state-and-config.md). Names starting `claude-`, `anthropic-`, `anthropics-`, `cc-plugin-` are validate errors for plugins.

### `hooks/hooks.json`

```json
{ "modules": ["./register.tsx"] }
```

Exactly one path, relative to `hooks.json`. `hooks.json` may also carry classic `hooks` entries beside `modules`.

### `hooks/register.tsx`

```tsx
import type { Register } from 'claude-code'

export const register: Register = (on, options) => {
  on('session.start', async ($, e, next) => {
    $.ui.status('my-mod loaded')
    return next(e)
  })
}
```

JavaScript form:

```js
/** @type {import('claude-code').Register} */
export const register = (on, options) => { /* ... */ }
```

| Rule | Detail |
|---|---|
| Suffixes | `.ts .tsx .jsx .js .mjs .cjs .mts .cts`; any other name is not loaded |
| Module kind | Always an ES module, whatever the suffix. No `require` |
| Imports | Static `import` of plugin files (relative) and `claude-code`. A module holding `import()` does not load |
| `claude-code` import | Type-only at runtime ("the import is empty"), except the state helpers `atom`, `derive`, `memberOf`, `read`, `update`, which are real exports |
| Signature | `Register = (on: On, options: PluginOptions) => unknown` |

## The hook triple `($, e, next)`

```ts
on(pattern, hook)
on(pattern, matcher, hook)
// hook = ($, e, next) => result | Promise<result>
```

| Part | Meaning |
|---|---|
| `$` | The engine interface (`$.ui`, `$.model`, `$.fs`, ... see [engine API](mods-engine-api.md)). `$.plugin.name` is this mod's name |
| `e` | The event input, **deeply frozen**. Spread to rewrite: `{ ...e, x }` |
| `next` | Continue to the hooks beneath, then the engine. Also carries `next.signal`, `next.is`, `next.event`, `next.origin`, `next.trace`, `next.budget`, `next.to(e, tier)` |

Three shapes of hook:

```ts
// 1. Answer without next: this hook is the answer; nothing beneath runs.
on('tool.call', { tool: 'Edit' }, () => ({ deny: 'edits are off' }))

// 2. Rewrite: pass a changed event down, within what the event allows.
on('tool.call', { tool: 'Bash' }, ($, e, next) =>
  next({ ...e, command: e.command.trim() }))

// 3. React: let it run, then look at the result and return it.
on('tool.call', async ($, e, next) => {
  const ran = await next(e)
  if (ran.deny === undefined && ran.isError === true) $.ui.toast(`${e.tool} failed`)
  return ran
})
```

Rules:

- Returning without calling `next` answers for itself. Returning `next(e)` continues the chain unchanged.
- A hook that throws, times out or returns a wrong shape is **skipped** (fail-open). The chain continues without it.
- A hook that **refuses** something (`tool.call`, `tool.check`, `prompt.submit`, `prompt.mention`, `config.set`, `plugin.register`, `command.run`, `$` calls) must be paired with `.catch`, otherwise a thrown guard lets the action through:

```ts
on('tool.call', { tool: 'Edit' }, ($, e, next) =>
  PROTECTED.test(e.file_path) ? { deny: `${$.plugin.name}: protected` } : next(e),
).catch(($, e, next) =>
  next.called ? next(e) : { deny: `${$.plugin.name}: its guard failed.` })
```

A guard judges **before** it calls `next`. Full semantics (re-entry, `cause: 'lent'`): [event catalog](mods-event-catalog.md#hook-failure-catch-and-re-entry).

- Registrations of one plugin nest in order, first outermost. A repeated registration throws.
- Tiers, outermost first: `prepend`, `user`, `append`, `builtin`, `core`. Managed or org plugins sit in `prepend`.

### Middleware order (first = outermost: sees the event first and the result last)

| # | Who |
|---|---|
| 1 | Built-in guard `sec-default@builtin` (listed `cc-plugin-sec-default`), mods in `prependPlugins`, then any other mod that counts as the org's and is not in `appendPlugins` |
| 2 | User-installed mods. Among them a mod runs **before its `dependencies`** |
| 3 | Mods in `appendPlugins` |
| 4 | Other built-in mods |

Within one module the order is the order of its `on` calls. Managed-settings `PreToolUse` settings hooks run before the first mod; other settings hooks and plugin `hooks.json` `PreToolUse` hooks run after the last mod calls `next` (a mod that answers without `next` suppresses them).

### `plugin.register`: policy mods

A hook on `plugin.register` sees each module about to load. `e.uses` lists what the module uses (`e.uses.calls` such as `process.run`, plus events, env, state), `e.tier` is `prepend`, `user`, `append` or `builtin`. Return `{ refuse: reason }` or `next(e)`. Fail closed with a `.catch` that returns `{ refuse }` when `e.tier === 'user'`. Any `$` call is also hookable by name (`fs.write`); `next.origin.plugin` names the caller. Org controls and the guard's options: [security-and-org-policy](security-and-org-policy.md).

### Budgets (fail open)

| Budget | Default | Meaning |
|---|---|---|
| `ms` | 10,000 | Per hook per dispatch. Waits on `next` or `$` calls do not count. `$.clock.sleep` **does** |
| `catchMs` | 1,000 | Grace for the `.catch` handler |
| `lingerMs` | 5,000 | How long a hook may keep running after `next.signal` aborted |

`session.end` runs under one short wall-clock bound for the whole chain.

## Sandbox constraints

| Not available | Use instead |
|---|---|
| DOM, Node APIs, `require`, `import()`, `eval`, `new Function`, `WebAssembly` | `$.fs`, `$.process.run`, `$.http.fetch` |
| `setTimeout`, `setInterval` | `$.clock.after`, `$.clock.every`, `$.clock.sleep` |
| Element globals (`Box`, `Text`) | `const { Box, Text } = $.ui.resolve(e)` |
| Module variables that survive reload | `$.state` (session) or `$.store` (cross-session) |
| Compiled or native code | `$.process.run(argv)` |

Available globals: `h`, `Fragment`, the JSX namespace, `AbortController`/`AbortSignal`, `TextEncoder`/`TextDecoder`, `URL`/`URLSearchParams`, `atob`/`btoa`, `structuredClone`, `crypto.subtle.digest`, `crypto.randomUUID`, `crypto.getRandomValues`, `performance.now`.

**JSX factory is the global `h`** (classic runtime; the engine prepends the pragma). Never declare, import or name a parameter `h` or `Fragment`, and never add your own `@jsx` pragma: it silently redirects JSX and breaks `Client` discovery. `<>...</>` draws a column Box. The token counts even inside a prose comment: on 2.1.292 a comment reading "never add a @jsx pragma" made validate report `does not parse: Unexpected token`.

## Load and reload semantics

| Event | What happens |
|---|---|
| First load | `register` runs; `engine.create` first, then `session.start` fires (awaited before the first prompt) |
| Reload (edit saved, `/reload-plugins`, config change) | `register` runs again in a **fresh environment**; `session.start` fires again; previous timers are dropped |
| After reload | Module-level variables are reset. `$.state` (session) and `$.store` (cross-session) survive |
| `/clear` | `session.end` with `reason: 'clear'`; **no** new `session.start` |
| Worker lost | The hook re-runs in a fresh copy; same-input `$.prompt.submit`, `$.command.run`, `$.agent.spawn` made during the still-running hook are deduped |

Design rule: anything a drawing depends on lives in `$.state` atoms, anything that must outlive the session in `$.store`. Timers and pollers start from `session.start` and are re-created on every reload.

## Running a mod during development

| Method | Use |
|---|---|
| `claude --plugin-dir <folder>` (repeatable) | Load from disk for that session. Interactive sessions watch the folder and reload on save |
| `CLAUDE_CODE_PLUGIN_DIRS` | Same, where no flag can be given (desktop app, SDK host). Absolute paths (`~` allowed), platform path-list separator, from the process env or the `env` block of `~/.claude/settings.json` (never project settings) |
| `CLAUDE_CODE_PLUGIN_DIR_WATCH=1` | Long-lived headless sessions (SDK, desktop) also watch; reload lines arrive as `ui_log` messages and in the debug log |
| `claude -p` | Always loads fresh. A module that did not load prints its reason once on stderr (text output); json or stream-json keep it in the debug log |
| Skills-folder plugins `~/.claude/skills/<name>`, `.claude/skills/<name>` | Auto-loaded and watched like a plugin dir |
| `/reload-plugins` | Re-read installed plugins. Folder marketplace + relative `source` is read from the folder itself; other sources need `claude plugin update` first |

Reload timing: saves made during the session's own turn reload once when the turn ends (or sooner when a tool or command the plugin registered is about to run). External saves reload after quiet: about a quarter second for a lone save, after the run stops for a burst.

Options for a plugin loaded this way come from settings `pluginConfigs`, keyed by `<name>` or `<name>@inline`.

## Session mods and the hot-reload prompt

A mod made *inside a session* by the `plugin-authoring` bundled skill goes in `~/.claude/dev-mods/<session-id>/`. The **first file written there** makes the engine ask the person once: "Enable hot reloading for this session?" with `How does this work?`, `Enable for this session`, `Not now`. Only the person can answer; no permission mode, rule or hook does. If enabled, the mod loads when the turn ends and each edit reloads at the end of the turn that made it. The outcome reaches the model as a notice next turn:

| Notice | Meaning |
|---|---|
| enabled | Hot reload is on; the mod loaded |
| declined | The person said `Not now`; the mod loads at the next session start |
| still open | The question is unanswered |
| off | Not available: `claude -p`, org policy, or an untrusted workspace |

This skill does not write into `~/.claude/dev-mods`; develop in a normal folder and use `--plugin-dir`. A session mod must be copied out of `dev-mods` to a kept folder before publishing.

## Where to go next

- Which events exist: [mods-event-catalog](mods-event-catalog.md)
- Which `$` calls exist: [mods-engine-api](mods-engine-api.md)
- Drawing: [mods-ui-rendering](mods-ui-rendering.md)
- Check it works: [mods-testing-and-validation](mods-testing-and-validation.md)
- Copy a pattern: [mods-recipes](mods-recipes.md)
- Ship it: [marketplaces-and-distribution](marketplaces-and-distribution.md)
