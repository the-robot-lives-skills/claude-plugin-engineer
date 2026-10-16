# Collection Builder — Designing a Plugin as a Collection

A plugin IS a collection: one installable folder bundling skills, slash commands, agents, hooks, MCP servers, LSP servers, and output styles under a single `plugin.json`. This file is the methodology for designing that bundle when the deliverable is more than one component: how to inventory capabilities, route each to the right component type, lay out the directory, delegate authoring, pin versions, list several plugins in one marketplace, and validate the whole thing.

Ground rules inherited from this skill: every manifest key and path rule comes from [plugin-anatomy.md](plugin-anatomy.md); component behavior from [classic-components.md](classic-components.md); shape routing from [decision-guide.md](decision-guide.md). Verified against Claude Code 2.1.292 (2026-10-07).

## 1. Inventory: one capability, one shape

Before scaffolding anything, list every capability the collection should deliver and route each to exactly one component. The four questions that decide most routes:

| Question | If yes | Component |
|---|---|---|
| Is it knowledge or a workflow the **model** invokes when relevant? | Model-invoked, judgment | Skill (`skills/<name>/SKILL.md`) |
| Is it a shortcut the **user types** (`/plugin:name`) with arguments? | User-invoked, deterministic prompt | Skill with `disable-model-invocation: true` + `argument-hint` (`commands/*.md` is legacy — see §4) |
| Does it need **isolation** — its own context window, tool set, or model? | Judgment, delegated | Agent (`agents/*.md`) |
| Must it **run deterministically on an event** (tool call, prompt, session start/stop)? | Deterministic, event-driven | Classic hook (`hooks/hooks.json`) |
| Must it run on **many or all hook events** from one codebase? | Same, at scale | Classic hooks via the all-events dispatcher — [hook-dispatcher.md](hook-dispatcher.md) and [../assets/scaffolds/hook-dispatcher/](../assets/scaffolds/hook-dispatcher/) |
| Does it need **state, IO, or an external service** (DB, API, long-lived process)? | Stateful or external | MCP server (`.mcp.json`); local stdio stub — [../assets/scaffolds/local-mcp/](../assets/scaffolds/local-mcp/) |
| Does it need **UI** (pane, band, status, toast) or in-process rewrite? | Engine-internals | Mod — [decision-guide.md](decision-guide.md), mods references |
| Does it change **tone or response format** only? | Presentation | Output style (`output-styles/*.md`) |
| Is it **language intelligence** for a file type? | LSP | LSP server (`.lsp.json`) |

Routing heuristics, with the failure mode each avoids:

- **Model-invoked vs user-invoked.** Something Claude should do whenever relevant is a skill with a trigger-grade description. Something only a human types is a user-invoked skill (`disable-model-invocation: true`) — it stays out of the model's decision surface. Note the context cost either way: every enabled skill, agent, and command description sits in context every turn (`claude plugin details <name>`, `/skill-doctor`).
- **Deterministic vs judgment.** If the behavior can be decided by a script from stdin JSON, it is a hook. If it needs the model's judgment, it is a skill, agent, or `prompt`-type hook. A skill that "tries to enforce" a rule is advisory only; enforcement belongs in a hook ([decision-guide.md](decision-guide.md) anti-patterns).
- **Needs state/IO → MCP.** Databases, network services, credential-holding clients, or anything long-lived belong in an MCP server, not in hook scripts re-executed per event. Tool names become `mcp__plugin_<plugin>_<server>__<tool>` ([classic-components.md](classic-components.md) §4).
- **Must run on every event → hook dispatcher.** A plugin that observes many events (audit log, metrics, policy checkpoints) should not hand-write one handler per event in `hooks.json`. Register one executable for every event you care about and route on the `hook_event_name` stdin field — the dispatcher scaffold does exactly this: [hook-dispatcher.md](hook-dispatcher.md).
- **One capability, one component.** If two components must stay in lockstep (a skill teaching a procedure and the MCP server serving its data), that is fine — but the capability itself gets one owner in the manifest worksheet, so updates have one place to land.

Full five-question routing (including when a mod is justified) stays in [decision-guide.md](decision-guide.md). Record each capability's chosen shape and the rejected alternative — that record is the "Shape decision" output of this skill.

## 2. Directory layout of a multi-component plugin

One plugin root, one `.claude-plugin/plugin.json`, components at the root ([plugin-anatomy.md](plugin-anatomy.md) §1). Merge semantics decide whether a manifest key is needed at all ([plugin-anatomy.md](plugin-anatomy.md) §5):

| Key behavior | Keys | Consequence |
|---|---|---|
| ADD to default folder | `skills` | Omit the key and `skills/` loads by default; use the key only to add extra dirs |
| REPLACE default folder | `commands`, `agents`, `outputStyles`, `workflows`, themes, monitors | Setting the key hides the default folder; list the default explicitly to avoid the warning |
| MERGE with default file | `hooks` (with `hooks/hooks.json`), `mcpServers` (with `.mcp.json`), `lspServers` (with `.lsp.json`) | Later name wins for MCP |

```
<plugin>/
├── .claude-plugin/
│   └── plugin.json          # ONLY plugin.json (and marketplace.json in a marketplace repo) here
├── skills/<name>/SKILL.md   # model- and user-invoked skills; supporting files alongside
├── commands/*.md            # legacy flat commands (prefer skills/; keep for migration)
├── agents/*.md              # subagents; subfolders -> plugin:sub:name
├── hooks/hooks.json         # classic hooks, top-level "hooks" wrapper REQUIRED
├── .mcp.json                # MCP servers (stdio local, or remote url)
├── .lsp.json                # LSP servers, map with no wrapper
├── output-styles/*.md
├── bin/                     # on the Bash tool PATH while enabled (claude.ai/Cowork refuse top-level bin/)
├── scripts/                 # anything hooks or the dispatcher call, via ${CLAUDE_PLUGIN_ROOT}
└── evals/<case>/prompt.md   # behavior evals
```

Path rules that bite collections hardest ([plugin-anatomy.md](plugin-anatomy.md) §3-4):

- Every manifest component path starts `./` and resolves inside the plugin root. No `..`, no files outside the dir (marketplace installs are COPIED to the plugin cache, so `../shared` breaks).
- `${CLAUDE_PLUGIN_ROOT}` = installed version dir, changes on update — code and data your components read live there; mutable state goes in `${CLAUDE_PLUGIN_DATA}`.
- Plugin hooks have no namespace prefix and merge with user settings — the same hook in both runs twice.

## 3. Naming and namespacing

The plugin `name` namespaces every component; choose it once, kebab-case, never renamed after publish:

| Surface | Namespaced as |
|---|---|
| Skill / command invocation | `/<plugin>:<name>` (short `/<name>` if unambiguous) |
| Agent | `@agent-<plugin>:<name>` |
| MCP server display / tool | `plugin:<plugin>:<server>` / `mcp__plugin_<plugin>_<server>__<tool>` |
| Output style | `<plugin>:<name>` |

Rules ([plugin-anatomy.md](plugin-anatomy.md) §2, §6): no `claude-`, `anthropic-`, `anthropics-`, `cc-plugin-` prefixes; no `@`, `:`, spaces, or path separators in the plugin name; the marketplace entry `name` must equal the manifest `name`. Inside a collection, prefix component names with the capability, not the plugin (`deploy-checklist`, not `devops-kit-deploy-checklist`) — the namespace already carries the plugin.

## 4. Worked example: the `devops-kit` collection

Goal: one plugin delivering a team's devops practice — two skills, three typed shortcuts, one reviewer agent, one local stdio MCP server for cluster facts, and hooks on many events via the dispatcher.

| Component | Type | Why this shape |
|---|---|---|
| `incident-runbook` | Skill (model-invoked) | Procedure Claude follows when the user describes an outage |
| `deploy-checklist` | Skill (model-invoked) | Checklist applied when Claude is asked to ship |
| `/devops-kit:rollout`, `/devops-kit:rollback`, `/devops-kit:status` | Legacy commands (user-invoked) | Typed shortcuts with arguments; `commands/` is legacy — greenfield collections express these as skills with `disable-model-invocation: true` (kept here to show the REPLACE semantics) |
| `cluster-reviewer` | Agent | Read-only diff/log review needing its own context and tool set |
| `cluster-facts` | Local stdio MCP server | Deterministic queries against cluster state; needs IO, not judgment — stub from [../assets/scaffolds/local-mcp/](../assets/scaffolds/local-mcp/) |
| audit + guard hooks | Classic hooks via `hookd` | Deterministic, must fire on events; many events, one dispatcher ([hook-dispatcher.md](hook-dispatcher.md)) |

```
devops-kit/
├── .claude-plugin/
│   └── plugin.json
├── skills/
│   ├── incident-runbook/SKILL.md
│   │   └── RUNBOOK.md
│   └── deploy-checklist/SKILL.md
├── commands/
│   ├── rollout.md
│   ├── rollback.md
│   └── status.md
├── agents/
│   └── cluster-reviewer.md
├── hooks/
│   └── hooks.json            # every event -> bin/hookd (see hook-dispatcher scaffold)
├── .mcp.json                 # cluster-facts stdio server
├── servers/
│   └── cluster-facts.py      # local-mcp stub, fleshed out
├── scripts/                  # helper scripts hooks call
└── evals/
    └── push-guard/prompt.md
```

`plugin.json` (only `name` is required; everything else deliberate):

```json
{
  "name": "devops-kit",
  "displayName": "DevOps Kit",
  "description": "Incident runbook, deploy checklist, cluster reviewer, cluster-facts MCP, and event hooks",
  "author": { "name": "Platform Team" },
  "license": "MIT",
  "keywords": ["devops", "runbook", "kubernetes"]
}
```

Notes on the example:

- `commands` and `agents` keys are OMITTED, so the default `commands/` and `agents/` folders load. Adding a manifest `"agents": ["./agents/"]` would be harmless; adding `"commands": ["./commands/extra/"]` would REPLACE and hide the three files above.
- The skill bodies may reference the MCP tool by its full name `mcp__plugin_devops-kit_cluster-facts__<tool>` in permission rules and eval `--allow-tools`; a matcher on the bare server name never fires ([classic-components.md](classic-components.md) §4).
- Secrets reach the MCP server and hooks only via `userConfig` with `sensitive: true` and `${user_config.KEY}` substitution — never literals in `.mcp.json` ([classic-components.md](classic-components.md) §4, [security-and-org-policy.md](security-and-org-policy.md)).

## 5. Delegating authoring

A collection is usually written by more than one skill. The plugin engineer owns the manifest, the layout, the wiring, and the gates; component internals are delegated:

| Piece | Owner | Handoff artifact |
|---|---|---|
| Individual skills (triggers, content, structure) | **skill-engineer** | SKILL.md per skill, trigger-grade descriptions; plugin engineer packages them unchanged |
| MCP server internals (tools, transport, SDK choice) | **mcp-engineer** | Working server; plugin engineer wraps it in `.mcp.json` with `${CLAUDE_PLUGIN_ROOT}` paths |
| Local stdio stub (placeholder before mcp-engineer engagement) | This skill | [../assets/scaffolds/local-mcp/](../assets/scaffolds/local-mcp/) — echo-tool stub proving the pipe |
| Hook logic across many events | This skill's scaffold | [../assets/scaffolds/hook-dispatcher/](../assets/scaffolds/hook-dispatcher/) — `bin/hookd` routes on `hook_event_name`; handlers live in `handlers/<Event>.py` |
| Deep behavior evaluation of bundled skills | **skill-evaluator** | Plugin directory after gates pass |
| Generic plugin-system design questions | **plugin-architect** | N/A — this skill owns Claude Code packaging |

Delegate early: a skill authored by skill-engineer drops into `skills/` with no rework, while a retro-fitted one usually needs its triggers rewritten for the plugin namespace.

## 6. Dependencies and version pinning

Within one plugin, `dependencies` (string, `"name@marketplace"`, or `{name, marketplace?, version?}`) pulls in other plugins ([plugin-anatomy.md](plugin-anatomy.md) §2). Semver ranges resolve against git tags `<plugin>--v<version>` in the hosting repo — created with `claude plugin tag [--push]`.

Version policy is collection-wide and set in ONE place ([plugin-anatomy.md](plugin-anatomy.md) §7):

| Strategy | How | Consequence |
|---|---|---|
| Pinned | `version` in plugin.json (or the marketplace entry) | Users update ONLY on a bump; pushed commits without a bump yield "already at the latest version" |
| Commit-tracked | Omit `version` everywhere | Every commit is a new version; nothing to bump |

Never set `version` in both plugin.json and the marketplace entry — plugin.json wins silently. For a multi-plugin marketplace, apply the same policy to every plugin in the catalog and record it once (the worksheet in [../assets/templates/collection-manifest.md](../assets/templates/collection-manifest.md) has a row for it).

## 7. Multi-plugin marketplaces

When the collection grows past one plugin, the marketplace root holds ONE `marketplace.json` listing several plugins ([marketplaces-and-distribution.md](marketplaces-and-distribution.md)):

```
team-plugins/                          # marketplace root
├── .claude-plugin/
│   └── marketplace.json               # name, owner, plugins[]
└── plugins/
    ├── devops-kit/                    # plugin 1 (as in §4)
    └── review-kit/                    # plugin 2
```

```json
{
  "name": "team-plugins",
  "owner": { "name": "Platform Team" },
  "metadata": { "pluginRoot": "./plugins" },
  "plugins": [
    { "name": "devops-kit",  "source": "./plugins/devops-kit",  "description": "Runbooks, checklists, cluster facts" },
    { "name": "review-kit",  "source": "./plugins/review-kit",  "description": "Review conventions and guards" }
  ]
}
```

Collection-specific rules:

- Entry `name` equals each plugin's manifest `name`, or the install fails with `Plugin "<manifest-name>" not found in marketplace`.
- `metadata.pluginRoot` lets bare source names resolve under one directory — handy when every plugin lives in `plugins/`.
- Relative-path sources fail if the marketplace is hosted as a bare URL; git-hosted and github sources carry `sha`/`ref` ([marketplaces-and-distribution.md](marketplaces-and-distribution.md) §2).
- Split plugins when their audiences, release cadences, or risk profiles differ — not for tidiness. Every enabled plugin's descriptions cost context every turn.

## 8. Test and validate pipeline

Same gates as any plugin, applied per plugin and to the marketplace root ([cli-and-evals.md](cli-and-evals.md) §7):

| Step | Command | Covers |
|---|---|---|
| 1 Manifest and paths | `claude plugin validate ./plugins/devops-kit --strict` | plugin.json, component paths, `.mcp.json` entries (v2.1.281+) |
| 2 Marketplace | `claude plugin validate . --strict` | marketplace.json only — it does NOT open the listed plugins' files, so run step 1 per plugin |
| 3 Load | `claude --plugin-dir ./plugins/devops-kit`, `/reload-plugins`, `/plugin` Errors tab, `/mcp` | Components appear; MCP connects |
| 4 Hook paths | Pipe sample stdin JSON into the dispatcher / handlers | Deny and allow paths, before loading ([classic-hooks-reference.md](classic-hooks-reference.md) §5) |
| 5 MCP stub | Drive the server over its stdio pipe (see the local-mcp tests) | initialize / tools/list / tools/call round trip |
| 6 Behavior | `claude plugin eval ./plugins/devops-kit --trust-plugin --max-cost-usd <ceiling>` | With-plugin vs without-plugin delta |
| 7 Footprint | `claude plugin details devops-kit`, `/skill-doctor` | Always-on token cost across ALL bundled skills/agents/commands |

A dispatcher plugin gets one extra check: `hooks/hooks.json` must list every event the dispatcher claims, and each entry must be a handler type that event supports ([classic-hooks-reference.md](classic-hooks-reference.md) §3 — e.g. SessionStart accepts only `command` and `mcp_tool`).

## 9. Worksheet and outputs

Fill [../assets/templates/collection-manifest.md](../assets/templates/collection-manifest.md) as the inventory in §1 is routed; it doubles as the change ledger when components are added later. The collection build produces the same outputs as workflow A (shape decision, plugin directory, validation record, marketplace entry) — see the output templates in [agent-playbook.claude-code.md](agent-playbook.claude-code.md), workflow F.

## 10. Cross-references

- Shape routing and mods: [decision-guide.md](decision-guide.md)
- Manifest schema and path rules: [plugin-anatomy.md](plugin-anatomy.md)
- Component behavior: [classic-components.md](classic-components.md)
- Hook events and handler types: [classic-hooks-reference.md](classic-hooks-reference.md)
- All-events dispatcher: [hook-dispatcher.md](hook-dispatcher.md) · scaffold [../assets/scaffolds/hook-dispatcher/](../assets/scaffolds/hook-dispatcher/)
- Local MCP stub: [../assets/scaffolds/local-mcp/](../assets/scaffolds/local-mcp/) (production servers: **mcp-engineer**)
- Marketplace schema: [marketplaces-and-distribution.md](marketplaces-and-distribution.md)
- Gates and evals: [cli-and-evals.md](cli-and-evals.md)
