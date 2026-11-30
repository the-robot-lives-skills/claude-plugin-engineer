---
name: claude-plugin-engineer
description: >
  Build, validate, and publish Claude Code plugins and plugin collections: plugin.json,
  marketplace.json, hooks.json, bundled skills/commands/agents/MCP/LSP/output styles, classic
  hooks (PreToolUse, PostToolUse, SessionStart, all-events dispatcher), local stdio MCP server
  stubs, multi-plugin marketplaces, and the newer mods: function hooks, TUI plugins, panes, bands,
  status line, toasts, $.ui, register(on), hot reload, claude plugin validate/test/eval,
  /skill-doctor. Not generic plugin-system architecture (plugin-architect), MCP server authoring
  (mcp-engineer), standalone skill authoring (skill-engineer), or standalone TUI apps (tui-engineer).
extended_description: >
  Use this skill when the user wants to create or modify a Claude Code plugin, decide whether a behavior
  should be a skill, slash command, subagent, classic JSON hook, mod hook, mod UI, MCP server, LSP server,
  or output style, write or debug plugin.json / marketplace.json / hooks/hooks.json, bundle components
  into one installable unit, convert a settings hook into a mod (or decide not to), add a live pane,
  band above the prompt, status line or toast to Claude Code, block or rewrite tool calls from a plugin,
  run claude plugin validate --strict, claude plugin test, claude plugin eval, or /skill-doctor, set up a
  team or org marketplace, or publish and version a plugin — even if they don't say "plugin." Also
  trigger on --plugin-dir, CLAUDE_CODE_PLUGIN_DIRS, /reload-plugins, ${CLAUDE_PLUGIN_ROOT}, userConfig,
  extraKnownMarketplaces, enabledPlugins, Claude Mods, function hooks, hooks.json "modules",
  .claude-plugin/types, plugin-authoring, dev-mods hot reload. Not for generic host/plugin architecture
  (plugin-architect), writing an MCP server (mcp-engineer), a skill with no plugin packaging
  (skill-engineer), or a standalone terminal app (tui-engineer).
---

# Claude Plugin Engineer

Pick the right shape, scaffold it, validate it, and ship it as a Claude Code plugin, classic or mod.

## Overview

A Claude Code plugin is a folder that bundles components and installs as one unit. Since Claude Code 2.1.287 a plugin can also be a **mod**: a plugin whose `hooks/hooks.json` has a `modules` key and whose JavaScript or TypeScript function hooks change deeper behavior and draw UI. This skill covers both halves and, most importantly, the choice between them.

| Half | What it is | Typical components | Runs where | UI |
|---|---|---|---|---|
| **Classic** | Declarative components plus settings-style hooks | skills, commands, agents, `hooks.json` handlers (command/http/prompt/agent/mcp_tool), `.mcp.json`, `.lsp.json`, output styles, monitors, `bin/` | Any process the user's machine can start | None beyond text |
| **Mods** | In-process function hooks `($, e, next)` | `hooks/hooks.json` with `modules`, `register.tsx`, optional `types/index.d.ts` | Inside the Claude Code engine, restricted JS environment | Panes, bands, status line, toasts, restyled rows (terminal and desktop draw; others run hooks only) |

A plugin may hold both halves. The same `hooks/hooks.json` can carry `hooks` and `modules`.

Capabilities:
- Route a request to the smallest correct shape (decision guide).
- Scaffold, wire, and path-check a plugin (`plugin.json`, components, `${CLAUDE_PLUGIN_ROOT}`).
- Write a mod: events, `$` API, state, UI rendering, tests.
- Validate and test: `validate --strict`, `tsc -p`, `plugin test`, `plugin eval`, `/skill-doctor`.
- Publish: marketplace entry, version policy, tags, team and org distribution.

## Core Philosophy

1. **Smallest shape wins.** A skill beats a hook; a classic hook beats a mod; reach for a mod only when you need UI, in-process rewriting, or `$` state.
2. **Never invent API names.** Every event, `$` method, and manifest key must come from a reference file or the engine-written types. When unsure, read `.claude-plugin/types/claude-code/index.d.ts` after first load.
3. **Validate before you trust.** `claude plugin validate --strict` is the first gate; behavior gates (`test`, `eval`) follow.
4. **Fail-open is the default.** A throwing or timed-out mod hook is skipped. A guard needs a `.catch` that denies.
5. **Names and versions are public contracts.** A published `name` never changes; a pinned `version` blocks updates until bumped.

## When to Use This Skill

- **Shape decisions:** "Should this be a skill, hook, agent, MCP server, or mod?"
- **Plugin scaffolding:** new plugin, new marketplace, bundling existing `.claude/` assets into a plugin.
- **Classic hooks:** `hooks.json`, matchers, exit codes, JSON output, `if` filters, hook debugging; hooks on many or all events at once via the all-events dispatcher scaffold.
- **Mods and TUI plugins:** live pane, band, status line, toast, tool-call guard, prompt rewrite, registered command or tool.
- **Quality gates:** `validate`, `test`, `eval`, `/skill-doctor`, pre-publish audit.
- **Distribution:** `marketplace.json`, source types, versions, tags, `extraKnownMarketplaces`, managed settings.
- **Migration:** settings hook to plugin, classic hook to mod, commands to skills.

> For generic plugin-system architecture (extension points, registries, host contracts), see **plugin-architect**.
> For writing the MCP server a plugin bundles, see **mcp-engineer** (`references/forge/`).
> For authoring a standalone skill's content and triggers, see **skill-engineer**.
> For standalone terminal applications (ratatui, bubbletea, Ink), see **tui-engineer**.
> For scoring a finished skill or plugin's behavior beyond `plugin eval`, see **skill-evaluator**.

## Ask to Shape Router

Full tree and criteria: [references/decision-guide.md](references/decision-guide.md).

| The user wants | Shape | Half | Start at |
|---|---|---|---|
| Reusable instructions or a workflow Claude follows | Skill (`skills/<name>/SKILL.md`) | Classic | [classic-components.md](references/classic-components.md) |
| A `/plugin:name` shortcut with arguments | Skill with `argument-hint` (commands are legacy) | Classic | [classic-components.md](references/classic-components.md) |
| A specialized subagent | Agent (`agents/*.md`) or `$.agent.register` | Classic or mod | [classic-components.md](references/classic-components.md) |
| Run a script on an event, any language | Classic hook (`command`, `http`, `mcp_tool`, `prompt`, `agent`) | Classic | [classic-hooks-reference.md](references/classic-hooks-reference.md) |
| Hooks on many or all events from one script | Classic hooks via the `hookd` all-events dispatcher | Classic | [hook-dispatcher.md](references/hook-dispatcher.md) |
| Block or edit a tool call by simple rule | Classic `PreToolUse` (`permissionDecision`, `updatedInput`) | Classic | [classic-hooks-reference.md](references/classic-hooks-reference.md) |
| Block or rewrite with logic, state, or `$.model` | Mod `tool.call` hook plus `.catch` deny | Mod | [mods-recipes.md](references/mods-recipes.md) |
| Rewrite or drop the user's prompt | Mod `prompt.submit` (`next({...e, text})` or `{ drop }`) | Mod | [mods-event-catalog.md](references/mods-event-catalog.md) |
| Extend the system prompt | Mod `prompt.compose`, or classic `SessionStart` `additionalContext` | Mod or classic | [mods-recipes.md](references/mods-recipes.md) |
| Live pane or sidebar | Mod: `$.command.register` + `$.ui.open` + `ui.render` `Pane` | Mod | [mods-ui-rendering.md](references/mods-ui-rendering.md) |
| Band above the prompt | Mod `ui.render` `AbovePrompt` | Mod | [mods-ui-rendering.md](references/mods-ui-rendering.md) |
| Status line text or toast | Mod `$.ui.status` / `$.ui.toast` | Mod | [mods-engine-api.md](references/mods-engine-api.md) |
| Model-callable tool | MCP server (`.mcp.json`) or mod `$.tool.register` | Classic or mod | [decision-guide.md](references/decision-guide.md) |
| External API or database access | MCP server | Classic | [classic-components.md](references/classic-components.md) |
| Code intelligence for a language | LSP server (`.lsp.json`) | Classic | [classic-components.md](references/classic-components.md) |
| Change tone or response format | Output style (`output-styles/*.md`) | Classic | [classic-components.md](references/classic-components.md) |
| Background poller or notifier | Monitor (`experimental.monitors`) or mod `$.clock.every` | Either | [decision-guide.md](references/decision-guide.md) |
| Org-enforced behavior | Managed settings plus classic hooks; mods via `prependPlugins` | Either | [security-and-org-policy.md](references/security-and-org-policy.md) |

## Building a Collection

A plugin IS a collection: one installable bundle of skills, slash commands, agents, hooks, MCP servers, and output styles under a single `plugin.json`. When the request is "bundle our capabilities into a plugin" rather than "build one component":

1. Inventory every capability and route it to one shape — model-invoked → skill; user-typed → user-invoked skill; isolated judgment → agent; deterministic on an event → classic hook; needs state/IO → local MCP server; needs UI → mod. Methodology and decision table: [references/collection-builder.md](references/collection-builder.md).
2. Track the routes in [assets/templates/collection-manifest.md](assets/templates/collection-manifest.md) as you go.
3. Delegate authoring: skill content → **skill-engineer**; the MCP server → **mcp-engineer** (until then, prove the pipe with the stdio stub [assets/scaffolds/local-mcp/](assets/scaffolds/local-mcp/)); hook logic across many events → the all-events dispatcher ([references/hook-dispatcher.md](references/hook-dispatcher.md), runnable scaffold [assets/scaffolds/hook-dispatcher/](assets/scaffolds/hook-dispatcher/)).
4. Ship as one plugin — or list several plugins in one `marketplace.json` (multi-plugin marketplaces: [references/collection-builder.md](references/collection-builder.md) §7).

## A Mod in One Paragraph

A mod is three files written by hand: `.claude-plugin/plugin.json`, `hooks/hooks.json` containing `{ "modules": ["./register.tsx"] }` (exactly one path, relative to `hooks.json`), and `hooks/register.tsx` exporting `register(on, options)`; a fourth file, `types/index.d.ts`, appears only when the mod uses `$.state` or adds a `$` noun. `claude plugin init` scaffolds a classic plugin at `~/.claude/skills/<name>/` (its `--with hooks` means classic command hooks), not a mod. Each registration is `on(pattern, [matcher,] hook)` where the hook is `($, e, next)`: `$` is the engine API (`$.ui`, `$.fs`, `$.state`, `$.store`, `$.model`, `$.process`, and others), `e` is the deeply frozen event, and `next` continues the chain. Return without calling `next` to answer for yourself; call `next(e)` to pass through; call `next({ ...e, x })` to rewrite. Every `$` call is itself a hookable event.

```tsx
import type { Register } from 'claude-code'

export const register: Register = (on, options) => {
  on('tool.call', { tool: 'Edit' }, ($, e, next) =>
    /\.env$/.test(e.file_path)
      ? { deny: `${$.plugin.name}: ${e.file_path} is protected here.` }
      : next(e),
  ).catch(($, e, next) =>
    next.called ? next(e) : { deny: `${$.plugin.name}: its guard failed.` },
  )
}
```

**Environment facts** (details in [mods-overview.md](references/mods-overview.md)):

| Fact | Consequence |
|---|---|
| ES module, static `import` only | No `require`, no dynamic `import()` (the module will not load), no `eval`, no `WebAssembly` |
| No DOM, no Node, no timers | Use `$.clock.every/after/sleep`; run compiled code with `$.process.run` (no shell, 4 MiB cap) |
| JSX factory is global `h` | Never declare or import `h` or `Fragment`; never add an `@jsx` pragma, and never write the `@jsx` token in any comment of the module (it is read as a pragma: `does not parse: Unexpected token`) |
| Elements only from `$.ui.resolve(e)` | There are no intrinsic tags |
| Budget 10 s per hook per dispatch | `$.clock.sleep` counts, waits on `next` and `$` calls do not; `.catch` gets 1 s |
| Hook failure is fail-open | Pair every gating hook (`tool.call`, `prompt.submit`, `command.run`, ...) with `.catch` |
| Reload is a fresh load | Module variables reset; `$.state` (session) and `$.store` (cross-session) survive |
| Not a security sandbox | Mods run with the user's permissions and cannot change permission prompts; review before install |

## Lifecycle and Validation Flow

```
brief ──► shape (decision-guide) ──► scaffold ──► load locally ──► validate ──► test/eval ──► publish
                                                   │                │
                                  claude --plugin-dir ./p     claude plugin validate ./p --strict
                                  /reload-plugins             tsc -p ./p        (mods, after first load)
                                                              claude plugin test ./p      (mods)
                                                              claude plugin eval ./p      (behavior, real model calls)
```

| Gate | Command | Covers |
|---|---|---|
| 1 Manifest and source | `claude plugin validate <dir> --strict` (`--json` for CI) | `plugin.json`, `marketplace.json`, component paths, mod source: hooks, calls, env reads, state reads, gating hooks with and without `.catch`; exit 0, 1, or 2 |
| 2 Types (mods) | `tsc -p <mod folder>` | Engine-laid `.claude-plugin/types/` and tsconfig; before first load use the header tsconfig kept outside the mod folder |
| 3 Unit tests (mods) | `claude plugin test <dir>` | `*.test.ts(x)` using `claude-code/testing`; no fs, network, or process |
| 4 Behavior | `claude plugin eval <dir> --trust-plugin` | `evals/<case>/prompt.md` plus graders; with-plugin vs without-plugin score |
| 5 Footprint | `/skill-doctor`, `claude plugin details <name>` | Per-skill context cost and usage; projected always-on token cost |
| 6 Live | `claude --plugin-dir ./p`, `/reload-plugins`, `/plugin` Errors tab, `claude --debug` | Real load, refusal lines, hook occurrences |

`validate` on a marketplace does not open the listed plugins' component files: validate each plugin too. Details: [mods-testing-and-validation.md](references/mods-testing-and-validation.md), [cli-and-evals.md](references/cli-and-evals.md).

**Hot-reload caution.** Writing the first file under `~/.claude/dev-mods/<session-id>/` makes the engine ask the person "Enable hot reloading for this session?". Only the person can answer; no permission mode, rule, or hook does. Agents should not write there unprompted. Prefer a normal folder plus `claude --plugin-dir <folder>`, which hot-reloads saves in interactive sessions.

## Version Pin

Verified against **Claude Code 2.1.292 (2026-10-07)**. Mods are early access; the engine states this surface may change between releases without notice. The types file the engine writes under `<mod>/.claude-plugin/types/` at every load is the source of truth. Where a reference marks a detail with "(verify against `.claude-plugin/types/claude-code/index.d.ts` after first load)", do that before relying on it.

## Top Traps

| Trap | Fix |
|---|---|
| Plugin name starts with `claude-`, `anthropic-`, `anthropics-`, or `cc-plugin-` | Validate error; pick another kebab-case name |
| Components inside `.claude-plugin/` | Only `plugin.json` (and `marketplace.json`) belong there; `skills/`, `hooks/` sit at plugin root |
| Manifest path without `./` prefix, or escaping the plugin root | Every component path starts `./` and resolves inside the root |
| Classic `hooks/hooks.json` missing the top-level `"hooks"` wrapper | File form needs the wrapper; only the inline manifest value is a bare event map. A mod-only file is just `{ "modules": [...] }` |
| `version` set and commits pushed without a bump | Users never update; bump every release or omit `version` everywhere |
| Replacing keys (`commands`, `agents`, `outputStyles`, `workflows`) hide the default folder | List the default folder explicitly |
| Plugin agent frontmatter with `hooks`, `mcpServers`, `permissionMode` | Ignored in plugin agents; ship them at plugin level |
| Mod guard without `.catch` | Fail-open silently allows the call |
| Writing `$.state` inside `ui.render` | Denied; use `update()` from handlers |
| Pointing `--plugin-dir` at a marketplace root | Loads nothing; point at one plugin directory |

## Quick Start Guides

### Path A: "Which shape do I need?"
1. Fill [assets/plugin-brief-worksheet.md](assets/plugin-brief-worksheet.md) Parts 1 and 2.
2. Walk [references/decision-guide.md](references/decision-guide.md); record the shape and the rejected alternatives.
3. Continue to Path B (classic) or Path C (mod).

### Path B: Classic plugin
1. Playbook workflow A in [references/agent-playbook.claude-code.md](references/agent-playbook.claude-code.md).
2. Manifest and layout: [plugin-anatomy.md](references/plugin-anatomy.md); components: [classic-components.md](references/classic-components.md); hooks: [classic-hooks-reference.md](references/classic-hooks-reference.md).
3. Follow [worked-example-classic-plugin.md](references/worked-example-classic-plugin.md).
4. `claude --plugin-dir ./p`, then `claude plugin validate ./p --strict`.

### Path C: Mod or TUI plugin
1. Playbook workflow B. Read [mods-overview.md](references/mods-overview.md) and [mods-recipes.md](references/mods-recipes.md).
2. Copy skeletons from [assets/templates/mod-register.tsx.md](assets/templates/mod-register.tsx.md) and [assets/templates/mod-types.index.d.ts.md](assets/templates/mod-types.index.d.ts.md).
3. Follow [worked-example-tui-pane-mod.md](references/worked-example-tui-pane-mod.md).
4. `validate`, `tsc -p`, `plugin test`, then load with `--plugin-dir`.

### Path D: Publish
1. Playbook workflow D (audit) then E (publish); use [assets/plugin-review-checklist.md](assets/plugin-review-checklist.md).
2. Marketplace entry and version policy: [marketplaces-and-distribution.md](references/marketplaces-and-distribution.md).
3. Org rollout and trust: [security-and-org-policy.md](references/security-and-org-policy.md).

### Path E: Plugin collection
1. Playbook workflow F (build-collection) in [references/agent-playbook.claude-code.md](references/agent-playbook.claude-code.md).
2. Methodology, layout, and the `devops-kit` example: [references/collection-builder.md](references/collection-builder.md).
3. Wire MCP with [assets/templates/mcp.json.md](assets/templates/mcp.json.md); hooks via the dispatcher scaffold [assets/scaffolds/hook-dispatcher/](assets/scaffolds/hook-dispatcher/); MCP pipe proof via [assets/scaffolds/local-mcp/](assets/scaffolds/local-mcp/).
4. `claude plugin validate` per plugin AND per marketplace; footprint with `claude plugin details`.

## Reference Guide

| Task | Read |
|---|---|
| Route a request to a shape | [decision-guide.md](references/decision-guide.md) |
| Design a plugin as a collection of components | [collection-builder.md](references/collection-builder.md) |
| Run a scripted workflow (scaffold, convert, audit, publish, build a collection) | [agent-playbook.claude-code.md](references/agent-playbook.claude-code.md) |
| Directory layout, `plugin.json`, paths, userConfig, naming | [plugin-anatomy.md](references/plugin-anatomy.md) |
| Skills, commands, agents, output styles, LSP, MCP | [classic-components.md](references/classic-components.md) |
| Classic hook events, matchers, stdin, exit codes, JSON output | [classic-hooks-reference.md](references/classic-hooks-reference.md) |
| All-events hook dispatcher (`hookd`, handlers, install) | [hook-dispatcher.md](references/hook-dispatcher.md) |
| What a mod is, layout, `register`, hook triple, reload flow | [mods-overview.md](references/mods-overview.md) |
| Which `on()` event to hook and what it returns | [mods-event-catalog.md](references/mods-event-catalog.md) |
| `$` nouns and method signatures, budgets | [mods-engine-api.md](references/mods-engine-api.md) |
| Panes, bands, elements, per-surface tables, atoms | [mods-ui-rendering.md](references/mods-ui-rendering.md) |
| `$.state` vs `$.store`, contracts, `userConfig` | [mods-state-and-config.md](references/mods-state-and-config.md) |
| `validate`, `tsc`, `plugin test`, debug lines | [mods-testing-and-validation.md](references/mods-testing-and-validation.md) |
| Ready-made mod patterns | [mods-recipes.md](references/mods-recipes.md) |
| Marketplaces, sources, versions, team install | [marketplaces-and-distribution.md](references/marketplaces-and-distribution.md) |
| CLI subcommands, eval suites, `/skill-doctor` | [cli-and-evals.md](references/cli-and-evals.md) |
| Trust model, org policy, secrets | [security-and-org-policy.md](references/security-and-org-policy.md) |
| End-to-end classic example | [worked-example-classic-plugin.md](references/worked-example-classic-plugin.md) |
| End-to-end pane mod example | [worked-example-tui-pane-mod.md](references/worked-example-tui-pane-mod.md) |

## Related Skills

| Skill | Relationship |
|---|---|
| **plugin-architect** | Generic plugin-system design; this skill targets Claude Code's own plugin format |
| **mcp-engineer** | Builds the MCP server that a plugin bundles in `.mcp.json` |
| **skill-engineer** | Authors the skills a plugin ships; this skill packages them |
| **skill-evaluator** | Deeper scenario and regression evaluation of skills beyond `plugin eval` |
| **tui-engineer** | Standalone terminal apps; a mod pane is not a TUI app |
| **devops-engineer** | CI wiring for `validate`, `test`, and `eval` gates |
| **threat-modeler** | Deeper review of a plugin that holds secrets or broad hooks |

## Bundled Resources

### Root
- [INTRODUCTION.md](references/INTRODUCTION.md)

### References
- [agent-playbook.claude-code.md](references/agent-playbook.claude-code.md)
- [collection-builder.md](references/collection-builder.md)
- [decision-guide.md](references/decision-guide.md)
- [plugin-anatomy.md](references/plugin-anatomy.md)
- [classic-components.md](references/classic-components.md)
- [classic-hooks-reference.md](references/classic-hooks-reference.md)
- [hook-dispatcher.md](references/hook-dispatcher.md)
- [mods-overview.md](references/mods-overview.md)
- [mods-event-catalog.md](references/mods-event-catalog.md)
- [mods-engine-api.md](references/mods-engine-api.md)
- [mods-ui-rendering.md](references/mods-ui-rendering.md)
- [mods-state-and-config.md](references/mods-state-and-config.md)
- [mods-testing-and-validation.md](references/mods-testing-and-validation.md)
- [mods-recipes.md](references/mods-recipes.md)
- [marketplaces-and-distribution.md](references/marketplaces-and-distribution.md)
- [cli-and-evals.md](references/cli-and-evals.md)
- [security-and-org-policy.md](references/security-and-org-policy.md)
- [worked-example-classic-plugin.md](references/worked-example-classic-plugin.md)
- [worked-example-tui-pane-mod.md](references/worked-example-tui-pane-mod.md)

### Assets
- [plugin-brief-worksheet.md](assets/plugin-brief-worksheet.md)
- [plugin-review-checklist.md](assets/plugin-review-checklist.md)
- [project-tracker.md](assets/project-tracker.md)
- [templates/plugin.json.md](assets/templates/plugin.json.md)
- [templates/marketplace.json.md](assets/templates/marketplace.json.md)
- [templates/hooks.classic.json.md](assets/templates/hooks.classic.json.md)
- [templates/mcp.json.md](assets/templates/mcp.json.md)
- [templates/collection-manifest.md](assets/templates/collection-manifest.md)
- [templates/mod-register.tsx.md](assets/templates/mod-register.tsx.md)
- [templates/mod-types.index.d.ts.md](assets/templates/mod-types.index.d.ts.md)
- [templates/mod.test.ts.md](assets/templates/mod.test.ts.md)
- [templates/eval-case.md](assets/templates/eval-case.md)

### Scaffolds
- [scaffolds/local-mcp/](assets/scaffolds/local-mcp/) — minimal stdio MCP server stub (stdlib Python: initialize, tools/list, tools/call) with a unittest pipe test
- [scaffolds/hook-dispatcher/](assets/scaffolds/hook-dispatcher/) — runnable all-events hook dispatcher plugin (`bin/hookd`, `handlers/<Event>.py`)

### Scripts
- `scripts/.gitkeep` (reserved)
