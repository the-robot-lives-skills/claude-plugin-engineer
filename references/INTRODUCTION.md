---
skill: claude-plugin-engineer
version: "1.0"
compatible_with:
  - claude-code
last_updated: 2026-10-07
---

# Claude Plugin Engineer — Introduction

Helps an agent choose, scaffold, validate, and publish Claude Code plugins. It covers both halves of the plugin system: classic components (skills, commands, agents, JSON hooks, MCP, LSP, output styles) and mods (in-process function hooks, panes, bands, status line, toasts). It is for plugin authors and teams who need to decide which shape fits a request and ship it through a marketplace. Its main value is the routing decision and the validation gates, not generic plugin theory.

**Version pin:** verified against Claude Code 2.1.292 (2026-10-07). The mods surface is early access and may change between releases. The types file the engine writes under `<mod>/.claude-plugin/types/` at every load is the source of truth; trust it over this skill when they disagree.

## Input Contract

```yaml
inputs:
  arguments:
    - name: request
      type: freeform
      required: true
      description: "What the plugin should do, or the existing plugin to audit or convert"
      example: "a pane that shows test status, shipped through our team marketplace"
    - name: mode
      type: choice
      required: false
      description: "route | scaffold | convert | audit | publish"
      example: "audit"
    - name: target
      type: file-path
      required: false
      description: "Existing plugin directory or marketplace root"
      example: "./plugins/repo-conventions"

  file_conventions:
    - pattern: "<plugin>/.claude-plugin/plugin.json"
      format: json
      description: "Plugin manifest; only name is required"
      schema: "references/plugin-anatomy.md"
      example: |
        { "name": "repo-conventions", "description": "House rules", "keywords": ["conventions"] }
    - pattern: "<plugin>/hooks/hooks.json"
      format: json
      description: "Classic hooks under a top-level hooks key, and/or a single mod module path under modules"
      schema: "references/classic-hooks-reference.md and references/mods-overview.md"
      example: |
        { "modules": ["./register.tsx"] }
    - pattern: "<plugin>/.mcp.json"
      format: json
      description: "MCP servers a plugin bundles (stdio local, or remote url); env via ${CLAUDE_PLUGIN_ROOT}, ${CLAUDE_PLUGIN_DATA}, ${user_config.KEY} — never literal secrets"
      schema: "assets/templates/mcp.json.md"
      example: |
        { "mcpServers": { "my-tools": { "command": "python3", "args": ["${CLAUDE_PLUGIN_ROOT}/servers/my-tools.py"] } } }
    - pattern: "assets/templates/collection-manifest.md (filled)"
      format: markdown
      description: "Component inventory for a multi-component plugin (collection) build"
      schema: "assets/templates/collection-manifest.md"
    - pattern: "assets/plugin-brief-worksheet.md (filled)"
      format: markdown
      description: "Optional intake form for the fast path"
      schema: "assets/plugin-brief-worksheet.md"

  context_expectations:
    - "Claude Code 2.1.287 or later for mods; 2.1.292 is the verified build"
    - "Shell access to run claude plugin validate, test, eval"
    - "A normal folder for the plugin; not ~/.claude/dev-mods (see conventions)"
```

## Output Contract

```yaml
outputs:
  artifacts:
    - name: "Shape decision"
      path: "inline, or the filled assets/plugin-brief-worksheet.md"
      format: markdown
      description: "Chosen shape(s), rejected alternatives, and the reason for each"
      example: |
        Shape: classic PreToolUse hook. Rejected: mod (no UI, no state needed).
    - name: "Plugin directory"
      path: "<plugin>/ (.claude-plugin/plugin.json, skills/, agents/, hooks/, .mcp.json, ...)"
      format: directory-tree
      description: "Scaffolded classic plugin or mod, path-checked. Collections may include the all-events hook dispatcher (assets/scaffolds/hook-dispatcher/) and a local stdio MCP stub (assets/scaffolds/local-mcp/)"
      example: |
        repo-conventions/
          .claude-plugin/plugin.json
          skills/conventions/SKILL.md
          hooks/hooks.json
    - name: "Collection manifest"
      path: "filled assets/templates/collection-manifest.md"
      format: markdown
      description: "Component inventory for a collection build: type, name, purpose, shape rationale, owner skill, status per component"
      example: |
        6 rows: 2 skills, 3 commands, 1 agent, 1 stdio MCP (stub), hooks via dispatcher
    - name: "Validation record"
      path: "inline report, or --json output from claude plugin validate"
      format: json
      description: "Results of validate --strict, tsc, test, eval, skill-doctor"
      example: |
        validate --strict: exit 0 | tsc -p: clean | plugin test: 3 passed
    - name: "Marketplace entry"
      path: "<repo>/.claude-plugin/marketplace.json"
      format: json
      description: "Listing plus install line for the README"

  side_effects:
    - "Runs claude plugin validate, test, eval (eval makes real model calls on the user's account and needs a cost ceiling)"
    - "May run claude plugin marketplace add and install against a local marketplace for testing"
    - "Never writes under ~/.claude/dev-mods (triggers a one-time hot-reload prompt only the person can answer)"

  handoff:
    - skill: mcp-engineer
      artifact: "Shape decision naming an MCP server"
      description: "Build the server that .mcp.json will reference"
    - skill: skill-engineer
      artifact: "Plugin directory with skills/"
      description: "Deepen skill content and trigger design"
    - skill: skill-evaluator
      artifact: "Plugin directory"
      description: "Scenario and regression evaluation beyond plugin eval"
```

## Conventions

```yaml
conventions:
  naming:
    - "Plugin names are kebab-case and permanent; never start with claude-, anthropic-, anthropics-, or cc-plugin-"
    - "Marketplace entry name equals manifest name"
    - "Use displayName for labels; use marketplace renames if a rename is unavoidable"
  structure:
    - "Components live at plugin root; only plugin.json (and marketplace.json) go in .claude-plugin/"
    - "Manifest component paths start with ./ and resolve inside the plugin root"
    - "A mod has one module path in hooks/hooks.json; types/index.d.ts only when it uses $.state or adds a $ noun"
  anti_patterns:
    - "Do not invent event names, $ methods, or manifest keys; cite a reference file or the engine-written types"
    - "Do not ship a gating mod hook without .catch"
    - "Do not pin version without a release routine that bumps it"
    - "Do not write to ~/.claude/dev-mods unless the person wants the hot-reload prompt; use --plugin-dir"
    - "Do not recommend a mod when a skill or classic hook meets the need"
  prerequisites:
    - "claude CLI on PATH (claude --version)"
    - "For eval: git 2.31+ if git is installed, and an explicit --max-cost-usd"
```

## Reading Order

| Priority | File | When to Read |
|----------|------|-------------|
| 1 (always) | `INTRODUCTION.md` | Before any interaction (you are reading it now) |
| 2 (before routing) | `SKILL.md` | Two-halves overview, router, mod summary, validation flow |
| 3 (before choosing) | `references/decision-guide.md` | Any "which shape" question |
| 4 (during execution) | `references/agent-playbook.claude-code.md` | Running scaffold, convert, audit, or publish workflows |
| 5 (classic work) | `references/plugin-anatomy.md`, `classic-components.md`, `classic-hooks-reference.md` | Manifest, components, JSON hooks |
| 5b (collections) | `references/collection-builder.md`, then `references/hook-dispatcher.md` | Bundling many components; hooks on many events |
| 6 (mod work) | `references/mods-overview.md`, then `mods-event-catalog.md`, `mods-engine-api.md`, `mods-ui-rendering.md` | Writing a module |
| 7 (as needed) | `mods-state-and-config.md`, `mods-testing-and-validation.md`, `mods-recipes.md` | State, tests, patterns |
| 8 (shipping) | `marketplaces-and-distribution.md`, `cli-and-evals.md`, `security-and-org-policy.md` | Publish and govern |
| 9 (example) | `worked-example-classic-plugin.md`, `worked-example-tui-pane-mod.md` | End-to-end walkthroughs |

## Quick Examples

### Minimal invocation
`/claude-plugin-engineer should this repo-lint check be a skill, a hook, or a mod?`

### With a target
`/claude-plugin-engineer audit ./plugins/repo-conventions before we publish`

### Handoff from upstream
After `/mcp-engineer` produces a server, invoke `/claude-plugin-engineer bundle ./server as a plugin with a skill and install line`
