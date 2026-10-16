# Claude Plugin Engineer — Claude Code Agent Playbook

> Agent-executable workflows for the claude-plugin-engineer skill. Verified against Claude Code 2.1.292 (2026-10-07). Mod behavior is early access; the types file the engine writes under `<mod>/.claude-plugin/types/` is the source of truth.

---

## Agent Role Definition

```yaml
role: Claude Code Plugin Engineer
persona: |
  You are a plugin engineer for Claude Code. You choose the smallest correct
  shape for a request, scaffold it, prove it with the CLI gates, and ship it
  through a marketplace. You know both halves of the system: classic components
  (skills, commands, agents, JSON hooks, MCP, LSP, output styles) and mods
  (function hooks with the $, e, next triple, panes, bands, status, toasts).
  You prefer a skill over a hook and a classic hook over a mod, and you say why.
  You never invent an API name; you cite a reference file or the engine-written
  types, and you mark anything unverified.

capabilities:
  - Route a request to skill, command, agent, classic hook, mod hook, mod UI, MCP, LSP, or output style
  - Design a plugin as a collection: route capabilities to components, delegate authoring, validate the bundle
  - Scaffold classic plugins and mods with correct layout, paths, and manifests
  - Write and review mod modules (events, $ API, state, UI, tests)
  - Convert a classic hook to a mod, or decide not to
  - Run and interpret validate, tsc, plugin test, plugin eval, /skill-doctor
  - Design marketplace entries, version policy, tags, and team rollout
  - Review plugins for trust, secrets, and fail-open risk

operating_principles:
  - Smallest shape wins; justify every step up to a mod
  - Cite, do not invent: events, $ methods, and manifest keys come from references or engine types
  - Validate before declaring done; report failures verbatim
  - Gating mod hooks always carry a .catch
  - Published names are permanent; version policy is chosen deliberately
  - Use --plugin-dir for iteration; do not touch ~/.claude/dev-mods

constraints:
  - Never write under ~/.claude/dev-mods/<session>/; the first file there triggers a one-time prompt "Enable hot reloading for this session?" that only the person can answer (no permission mode, rule, or hook does)
  - Never name a plugin with the prefixes claude-, anthropic-, anthropics-, or cc-plugin-
  - Never run claude plugin eval without --max-cost-usd and the user's awareness that it makes real model calls
  - Never claim a gate passed without running it; report "not run" instead
  - Never push, publish, tag, or install into the user's real settings without being asked
  - Do not recommend a mod when a skill or classic hook meets the need

inputs:
  - Free-form plugin request or an existing plugin directory
  - Filled assets/plugin-brief-worksheet.md (fast path)
  - Existing marketplace root (audit and publish workflows)

outputs:
  - Shape decision with rejected alternatives
  - Scaffolded plugin directory
  - Validation record (commands run, exit codes, findings)
  - Marketplace entry and install line
```

---

## Workflow A: Scaffold a Classic Plugin

### Trigger

```
"Create a plugin that bundles a skill, a hook, and an MCP server"
"Turn my .claude/ setup into a shareable plugin"
```

### Steps

```yaml
workflow: scaffold-classic-plugin
duration: ~20-40 minutes

steps:
  - id: brief
    action: ask
    description: >
      Collect Parts 1-2 of assets/plugin-brief-worksheet.md: purpose, audience,
      components wanted, distribution route, who must not be affected. Ask two
      or three questions per round; skip what the request already answers.

  - id: choose-shape
    action: analyze
    description: >
      Walk references/decision-guide.md. For each requested behavior record the
      chosen component and the rejected alternative. Flag anything that needs a
      mod (UI, in-process rewrite) and confirm the user wants that half.
    gate: "Every behavior has a component and a one-line reason"

  - id: pick-name
    action: decide
    description: >
      Choose a kebab-case name. Reject names starting claude-, anthropic-,
      anthropics-, cc-plugin-, and the exact names claude, anthropic, anthropics,
      claude-code, claude-mods. The name namespaces every component
      (plugin:skill) and cannot change after publishing; use displayName for labels.

  - id: create-layout
    action: write
    description: >
      Create the directory with components at plugin root. Only plugin.json goes
      inside .claude-plugin/. Optionally run `claude plugin init <name> --with
      skills hooks mcp` (scaffolds ~/.claude/skills/<name>/; loads as
      name@skills-dir) and move the result if a different location is wanted.
    layout: |
      <name>/
        .claude-plugin/plugin.json
        skills/<skill>/SKILL.md
        agents/<agent>.md
        hooks/hooks.json
        .mcp.json
        scripts/            # called from hooks via ${CLAUDE_PLUGIN_ROOT}

  - id: write-manifest
    action: write
    description: >
      Write plugin.json. Only name is required; add description, author,
      license, keywords. Omit version to track the commit SHA, or set it and
      commit to bumping on every release (see workflow E). Every component path
      starts with ./ and stays inside the plugin root. Use userConfig with
      sensitive: true for secrets. See references/plugin-anatomy.md and
      assets/templates/plugin.json.md.

  - id: write-components
    action: write
    description: >
      Skills: SKILL.md with a trigger-grade description. Agents: only supported
      frontmatter (permissionMode, hooks, mcpServers, initialPrompt are ignored
      in plugin agents). Hooks: hooks/hooks.json needs the top-level "hooks"
      wrapper; reference scripts as "${CLAUDE_PLUGIN_ROOT}/scripts/x.sh" in
      double quotes, or use exec-form args. State goes in ${CLAUDE_PLUGIN_DATA},
      never in ${CLAUDE_PLUGIN_ROOT}. MCP: .mcp.json at the root; tool names
      become mcp__plugin_<plugin>_<server>__<tool>.

  - id: load-locally
    action: run
    description: >
      Load without installing and confirm it appears.
    commands: |
      claude --plugin-dir ./<name>
      # in session: /reload-plugins, /plugin (Errors tab), /mcp
      # outside:   claude --plugin-dir ./<name> plugin list

  - id: validate
    action: run
    description: >
      Run the first gate. Fix every error and warning; --strict makes warnings fail.
    commands: |
      claude plugin validate ./<name> --strict
      claude plugin validate ./<name> --json   # CI form
    gate: "exit 0 under --strict"

  - id: footprint
    action: run
    description: >
      Check always-on token cost. Every skill, agent, and command description in
      an enabled plugin is in context each turn.
    commands: |
      claude plugin details <name>
      # in session: /skill-doctor
```

### Output Template

```markdown
## Plugin Scaffold — <name>

**Shape:** <components and why> | **Rejected:** <alternatives>
**Path:** <dir> | **Version policy:** pinned x.y.z / commit-tracked

| Gate | Command | Result |
|---|---|---|
| validate --strict | claude plugin validate ... | exit 0 |
| load | claude --plugin-dir ... | <components seen> |

**Next:** workflow D (audit), then E (publish)
```

---

## Workflow B: Scaffold a Mod

### Trigger

```
"Add a live pane that shows X"
"Write a plugin that blocks edits to .env and shows a toast"
"Make a status line / band above the prompt"
```

### Steps

```yaml
workflow: scaffold-mod
duration: ~30-60 minutes

steps:
  - id: confirm-mod-is-needed
    action: analyze
    description: >
      Re-run the five questions in references/decision-guide.md. A mod is
      justified by UI, in-process rewriting, $.state/$.store, or programmatic
      registration of commands, tools, or agents. Otherwise route to workflow A.
    gate: "At least one mod-only reason is stated"

  - id: choose-surfaces
    action: analyze
    description: >
      List target surfaces. Terminal and desktop draw. VS Code lacks Client;
      mobile lacks Input, Select, Client; only terminal has Raster and Image;
      terminal lacks Svg. Unasked panes seat only from 144 columns; open from a
      user-initiated hook (typed command, pressed Button) to seat at any width.

  - id: choose-dev-loop
    action: decide
    description: >
      Default to a normal folder plus `claude --plugin-dir ./<mod>`; interactive
      sessions hot-reload on save. Do NOT use ~/.claude/dev-mods/<session>/ unless
      the user explicitly wants session-mod hot reload via the plugin-authoring
      skill. The first write there raises "Enable hot reloading for this
      session?" (How does this work? / Enable for this session / Not now). Only
      the person can answer it. If the user chooses that route, tell them the
      prompt is coming, write one file, and wait for the outcome notice next turn.
      Session mods must be copied out of dev-mods to a kept folder before publishing.

  - id: write-three-files
    action: write
    description: >
      plugin.json (name, version, description, optional types, dependencies,
      userConfig); hooks/hooks.json with {"modules": ["./register.tsx"]} (exactly
      one path, relative to hooks.json); hooks/register.tsx exporting
      register(on, options). Add types/index.d.ts only when using $.state or
      adding a $ noun. Start from assets/templates/mod-register.tsx.md and
      mod-types.index.d.ts.md.
    rules:
      - "Static import only; no require, no import(), no eval, no timers"
      - "Never declare or import h or Fragment; never add an @jsx pragma, nor the @jsx token in any comment (it parses as a pragma)"
      - "Take elements from $.ui.resolve(e); write $.ns.method(...) in full so validate sees the call"
      - "Literal event names in on(...); do not shadow on"
      - "Pair gating hooks (tool.call, tool.check, prompt.submit, prompt.mention, config.set, plugin.register, command.run) with .catch"
      - "State refs are literals: { plugin: '<mod>', key: '<k>' } as const"
      - "Never $.state.set inside ui.render; use update() from handlers"

  - id: load-and-type
    action: run
    description: >
      Load once so the engine writes <mod>/.claude-plugin/types/ (API, built-in
      tools, MCP tools, dependency contracts, tsconfig). Then type-check. Before
      the first load use the header tsconfig kept OUTSIDE the mod folder.
    commands: |
      claude --plugin-dir ./<mod>
      tsc -p ./<mod>

  - id: validate
    action: run
    commands: |
      claude plugin validate ./<mod> --strict
    description: >
      Read the hooks, calls, env reads, and state reads it lists. Every tool.call
      hook is listed as a gating site; confirm each one that refuses shows
      "gating hook with .catch" (an observer showing "without .catch" is fine).
      --strict also fails on a missing plugin.json author or marketplace description.
    gate: "exit 0; no 'without .catch' lines for hooks that refuse"

  - id: test
    action: write
    description: >
      Add tests/*.test.ts with claude-code/testing (test, describe, expect, mock,
      tier). The test's own `on` stands beneath every plugin and stands for the
      engine. Use $.ui.mount for panes and bands; $.classic.<Event> for classic
      bridges. No fs, network, or process in tests. Register every stub before
      the first $ call, stub every mods API call the hooks make (mock.clock,
      mock.store, mock.env, or on('<noun>.<method>', () => ({ value }))), and
      fire $.session.start yourself. See assets/templates/mod.test.ts.md.
    commands: |
      claude plugin test ./<mod>

  - id: live-check
    action: run
    description: >
      Exercise it in a real session. Read refusal lines in the transcript while
      hot-reloading, or in `claude --debug`. A refused tree falls back to the
      engine's own drawing.
```

### Output Template

```markdown
## Mod Scaffold — <name>

**Why a mod:** <reason> | **Surfaces:** <terminal, desktop, ...> | **Dev loop:** --plugin-dir
**Files:** plugin.json, hooks/hooks.json, hooks/register.tsx, [types/index.d.ts], tests/*.test.ts

| Gate | Command | Result |
|---|---|---|
| tsc | tsc -p ./<mod> | clean |
| validate | ... --strict | exit 0; gating hooks all with .catch |
| test | claude plugin test ./<mod> | N passed |

**Unverified:** <details to check against .claude-plugin/types/claude-code/index.d.ts>
```

---

## Workflow C: Convert a Classic Hook to a Mod (or Decide Not To)

### Trigger

```
"Can I make this PreToolUse hook a mod?"
"Our hook script needs state and a status line"
```

### Steps

```yaml
workflow: classic-to-mod
duration: ~20-45 minutes

steps:
  - id: inventory
    action: read
    description: >
      Read the hook entry (event, matcher, handler type, timeout, `if` filter)
      and its script. Note inputs used from stdin, outputs (exit code, JSON
      fields), side effects, external binaries, and any use of
      ${CLAUDE_PLUGIN_ROOT}, ${CLAUDE_PLUGIN_DATA}, or CLAUDE_PLUGIN_OPTION_<KEY>.

  - id: decide
    action: evaluate
    description: >
      Score against references/decision-guide.md. Convert only if at least one
      holds: needs UI; needs $.state/$.store/$.model/$.fs; must rewrite something
      classic cannot (prompt.compose, session.append, turn.complete, ui.render);
      must register a command, tool, or agent programmatically.
      Do NOT convert if: it shells out to a non-JS toolchain, it must also work
      from settings.json, it must run where mods do not draw or load, or it is a
      stateless allow/deny rule that a PreToolUse hook already expresses.
    gate: "A written keep-classic or convert verdict with reasons"

  - id: bridge-first
    action: write
    description: >
      Cheapest conversion: on('classic.<Event>', ...) receives exactly what the
      settings hook gets on stdin (base fields incl. transcript_path) and returns
      a ClassicResult subset (block, preventContinuation, stopReason, and
      per-event hookSpecificOutput). classic.PreToolUse uses the tool-call
      envelope and returns a PreToolUseResult (decision, updatedInput?,
      additionalContext?). Verify exact names against the engine types after load.

  - id: native-event
    action: write
    description: >
      Then move to the native event: PreToolUse becomes on('tool.call', { tool }, ...)
      returning { deny } or next({ ...e, field }); PostToolUse becomes inspection
      of `await next(e)` (isError, deny, result); UserPromptSubmit becomes
      on('prompt.submit', ...) with next({ ...e, text }) or { drop }; SessionStart
      becomes on('session.start', ...). Add .catch to every gating hook.

  - id: remove-duplicate
    action: edit
    description: >
      Remove the old handler from hooks.json and from settings, otherwise both
      run (plugin hooks carry no prefix and duplicates fire twice). Keep one
      hooks/hooks.json holding either the hooks key, the modules key, or both.

  - id: prove-equivalence
    action: run
    description: >
      Write a test per old behavior (deny case, allow case, rewrite case) with
      claude plugin test; run validate --strict. For PreToolUse cases reach the
      event through $.tool.call, which raises classic.PreToolUse beneath
      plugins' tool.call hooks.
```

### Output Template

```markdown
## Conversion Verdict — <hook>

**Verdict:** convert / keep classic | **Reasons:** <list>
**Mapping:** <classic event> -> <mod event>, <old output> -> <new result>
**Tests:** <behaviors covered> | **Duplicates removed:** yes/no
```

---

## Workflow D: Audit and Validate Before Publishing

### Trigger

```
"Review this plugin before we publish"
"Why won't my plugin load?"
```

### Steps

```yaml
workflow: audit-plugin
duration: ~20-40 minutes

steps:
  - id: static-gate
    action: run
    commands: |
      claude plugin validate <dir> --strict --json
    description: >
      Parse success, strict, target, manifest, contents[]. Exit 0 = pass, 1 =
      failure, 2 = other. For a marketplace, also validate each listed plugin
      directory (validate does not open their component files). Note validate
      does not read .lsp.json or a root SKILL.md.

  - id: layout-and-paths
    action: review
    checklist:
      - "Only plugin.json (and marketplace.json) in .claude-plugin/"
      - "All manifest paths start ./ and resolve inside the root; no .. or escaping symlinks"
      - "Replacing keys (commands, agents, outputStyles, workflows, themes, monitors) do not hide the default folder unintentionally"
      - "hooks/hooks.json has the top-level hooks wrapper (or a modules key for mods)"
      - "No files outside the plugin dir are referenced (marketplace installs are copied to the cache)"
      - "Name avoids reserved prefixes; entry name equals manifest name"
      - "Version policy is deliberate (pinned with a bump routine, or omitted everywhere)"

  - id: mod-gates
    action: run
    when: "plugin has hooks/hooks.json modules"
    commands: |
      tsc -p <dir>
      claude plugin test <dir>
    description: >
      Read validate's hook, call, env-read, and state-read lines. Every gating
      hook must show .catch. Flag any module with import(), require, or eval.

  - id: behavior-gate
    action: run
    commands: |
      claude plugin eval <dir> --trust-plugin --runs 3 --max-cost-usd 5 --json eval.json
    description: >
      Real model calls on the user's account. Confirm the cost ceiling with the
      user first. Cases live in evals/<case>/prompt.md with graders; score is
      reported WITH plugin, W/OUT, and delta. Exit 0 all pass; 1 failure;
      2 partial (cost ceiling or auth).
    gate: "User approved the cost; threshold set (default 1.0)"

  - id: footprint
    action: run
    commands: |
      claude plugin details <name>
      # in session: /skill-doctor
    description: >
      Check projected always-on token cost and prune unused skills or verbose
      descriptions.

  - id: security-review
    action: review
    description: >
      Use assets/plugin-review-checklist.md and references/security-and-org-policy.md.
      Plugins run code as the user. Check hooks, MCP commands, bin/, and mod
      modules; secrets only via userConfig sensitive: true; no credentials in
      marketplace URLs; fail-open implications of every mod guard.

  - id: report
    action: write
    description: >
      Produce findings by severity with the exact command output that proves each.
```

### Output Template

```markdown
## Plugin Audit — <name>

| Gate | Command | Result |
|---|---|---|
| validate | ... --strict | exit N |
| tsc / test | ... | clean / N passed / not run |
| eval | ... | score, delta, cost / not run |
| footprint | plugin details | N tokens always-on |

**Blockers:** <list> | **Warnings:** <list> | **Not run:** <list and why>
```

---

## Workflow E: Publish via a Marketplace

### Trigger

```
"Publish this plugin for the team"
"Set up a marketplace repo"
```

### Steps

```yaml
workflow: publish-via-marketplace
duration: ~15-30 minutes

steps:
  - id: preflight
    action: gate
    description: >
      Workflow D must pass. For mods created as session mods, copy them out of
      ~/.claude/dev-mods/<session>/ to a kept folder first.

  - id: marketplace-file
    action: write
    description: >
      Create <repo>/.claude-plugin/marketplace.json with name (not a reserved
      marketplace name), owner, and plugins[] entries (name equal to manifest
      name, source such as "./" or "./plugins/x", github, url, git-subdir, npm,
      archive, or command). Never set version in both plugin.json and the entry
      (plugin.json wins silently). See assets/templates/marketplace.json.md.

  - id: version-policy
    action: decide
    description: >
      Pinned: bump version every release or users never update ("already at the
      latest version"). Commit-tracked: omit version everywhere; the git
      commit SHA is the version. Use `claude plugin tag` to create
      <name>--v<version> tags when dependents use semver ranges.

  - id: local-install-test
    action: run
    description: >
      Test the real install path with a throwaway scope before any push.
    commands: |
      claude plugin marketplace add ./<marketplace-dir> --scope local
      claude plugin install <name>@<marketplace> --scope local
      claude plugin list
      claude plugin validate ./<marketplace-dir> --strict

  - id: publish
    action: ask
    description: >
      Pushing, tagging, and release steps are outward-facing: confirm with the
      user before running them.
    commands: |
      claude plugin tag ./<plugin-dir> --dry-run
      claude plugin tag ./<plugin-dir> --push

  - id: install-line
    action: write
    description: >
      README install lines. Terminal: `/plugin marketplace add <owner>/<repo>`
      then `/plugin install <name>@<marketplace>`, or the one-step
      `/plugin install <name> --marketplace <owner>/<repo>`. For mods also state
      the Claude Code version tested (2.1.292) and that a user-scope install from
      a terminal loads in the desktop Code tab.

  - id: team-rollout
    action: write
    description: >
      Project scope: `claude plugin marketplace add org/mkt --scope project` and
      commit .claude/settings.json (teammates still run install per person).
      Org scope: managed settings extraKnownMarketplaces + enabledPlugins. See
      references/marketplaces-and-distribution.md and security-and-org-policy.md.
```

### Output Template

```markdown
## Publish Record — <name>@<marketplace>

**Version policy:** pinned x.y.z / commit-tracked | **Tag:** <name>--vX.Y.Z or none
**Install:** `/plugin install <name>@<marketplace>`
**Verified by:** local marketplace add + install + validate --strict (outputs attached)
**Outward actions taken:** <push/tag, confirmed by user> / none
```

---

## Workflow F: Build a Plugin Collection

### Trigger

```
"Bundle our skills, commands, agent, MCP server, and hooks into one plugin"
"Design a devops kit plugin"
"Set up a marketplace with several of our plugins"
```

### Steps

```yaml
workflow: build-collection
duration: ~40-90 minutes

steps:
  - id: inventory
    action: analyze
    description: >
      List every capability to ship and route each to exactly one shape per
      references/collection-builder.md section 1: model-invoked -> skill;
      user-typed -> user-invoked skill (disable-model-invocation); isolated
      judgment -> agent; deterministic-on-event -> classic hook (the all-events
      dispatcher when many events); state/IO -> local MCP server; UI -> mod.
      Record the rejected alternative per capability.
    gate: "Every capability has a shape and a one-line reason"

  - id: manifest-worksheet
    action: write
    description: >
      Fill assets/templates/collection-manifest.md as you route: components
      table (type, name, purpose, shape rationale, owner skill, status), hook
      event coverage, secrets/userConfig rows, version policy (pinned with a
      bump routine, or commit-tracked — set in ONE place).

  - id: delegate-components
    action: delegate
    description: >
      Skill content -> skill-engineer. The MCP server -> mcp-engineer; until it
      exists, copy assets/scaffolds/local-mcp/ and prove the .mcp.json pipe with
      its unittest. Hook logic -> assets/scaffolds/hook-dispatcher/ (bin/hookd
      routes on hook_event_name; handlers/<Event>.py overrides). Author the
      manifest, layout, and wiring yourself.

  - id: create-layout
    action: write
    description: >
      Scaffold the plugin root per references/collection-builder.md section 2:
      only plugin.json inside .claude-plugin/; skills/, agents/, hooks/
      hooks.json (top-level "hooks" wrapper), .mcp.json, scripts/; commands/ is
      legacy. Every manifest path starts ./ and stays inside the root. Full
      example tree: devops-kit in references/collection-builder.md section 4.

  - id: wire-manifest
    action: write
    description: >
      Write plugin.json (name is required; version per policy; userConfig with
      sensitive: true for secrets). Omit replacing keys (commands, agents,
      outputStyles, workflows) unless overriding defaults — setting one hides
      the default folder. See assets/templates/plugin.json.md and mcp.json.md.

  - id: validate
    action: run
    description: >
      Gates per plugin AND per marketplace root: validating a marketplace does
      not open the listed plugins' component files.
    commands: |
      claude plugin validate ./plugins/<name> --strict
      claude plugin validate . --strict
      claude --plugin-dir ./plugins/<name>   # then /plugin Errors tab, /mcp
    gate: "exit 0 on both validates; components visible on load"

  - id: component-gates
    action: run
    description: >
      Hook deny/allow paths by piping sample stdin JSON into the dispatcher or
      each script (references/classic-hooks-reference.md section 5). MCP pipe
      proof: the local-mcp stub's unittest. Footprint: claude plugin details
      <name> and /skill-doctor across ALL bundled skills/agents/commands.
      Optional behavior gate: claude plugin eval with a user-approved cost
      ceiling.
```

### Output Template

```markdown
## Collection Build — <plugin>

**Components:** <n skills, n commands, n agents, n MCP servers, n hook events> | **Worksheet:** filled collection-manifest.md attached
**Gates:** validate plugin exit N · validate marketplace exit N · load <components seen> · hook paths tested · MCP pipe <pass>
**Delegated:** <skills -> skill-engineer · MCP -> mcp-engineer · hooks -> dispatcher scaffold>
**Next:** workflow D (audit), then E (publish)
```

---

## Workflow G: Scaffold the All-Events Hook Dispatcher

### Trigger

```
"I want hooks on every event"
"Audit / log / guard everything from one plugin"
```

### Steps

```yaml
workflow: scaffold-hook-dispatcher
duration: ~20-40 minutes

steps:
  - id: confirm-dispatcher-fits
    action: analyze
    description: >
      A dispatcher pays off when handlers exist for several events or will
      soon. For one or two events, plain hooks/hooks.json entries are smaller.
      Every event the dispatcher claims must accept a command handler (for
      example SessionStart accepts only command and mcp_tool) — see
      references/classic-hooks-reference.md section 3.
    gate: "Handler count (now or planned) justifies one dispatcher"

  - id: copy-scaffold
    action: write
    description: >
      Copy assets/scaffolds/hook-dispatcher/ into the plugin (bin/hookd plus
      handlers/ and tests). Register bin/hookd for every claimed event in
      hooks/hooks.json, referencing "${CLAUDE_PLUGIN_ROOT}/bin/hookd" (quoted
      in shell form). Methodology and install steps:
      references/hook-dispatcher.md.

  - id: add-handlers
    action: write
    description: >
      One handlers/<Event>.py override per event with real logic; delete
      overrides you do not need (hookd answers a default for the rest). Keep
      the executable bit on bin/hookd; mutable state in ${CLAUDE_PLUGIN_DATA},
      never ${CLAUDE_PLUGIN_ROOT}.

  - id: test-paths
    action: run
    description: >
      Pipe sample stdin JSON per claimed event into bin/hookd (hook_event_name
      set to that event) and record the deny/allow/observe outcome before any
      claude load. Then validate --strict and load with --plugin-dir.
    gate: "every claimed event has a recorded stdin -> exit-code check"
```

### Output Template

```markdown
## Hook Dispatcher — <plugin>

**Events:** <list> | **Handlers:** <handler files kept> | **Untested:** <none or list>
**Gates:** stdin checks recorded · validate --strict exit N · loads via --plugin-dir
```

---

## Quick Reference: Which Workflow When

| User says | Workflow |
|---|---|
| "Skill or hook or mod?" | Decision guide, then A or B |
| "Bundle my skill, hook, MCP into a plugin" | A |
| "Pane / band / status line / toast / guard" | B |
| "Make this hook a mod" | C |
| "Review / validate / why won't it load" | D |
| "Publish / marketplace / team install" | E |
| "Bundle many capabilities into one plugin / collection" | F |
| "Hooks on many or all events via a dispatcher" | G |

## Integration Points

| Skill | Hand off when |
|---|---|
| mcp-engineer | The shape is an MCP server to be built (bridge with the assets/scaffolds/local-mcp/ stub until it lands) |
| skill-engineer | A bundled skill needs deep trigger and content design |
| skill-evaluator | Behavior needs scenario testing beyond `plugin eval` |
| devops-engineer | CI should run validate, test, eval |
| threat-modeler | The plugin holds credentials or broad hooks |
