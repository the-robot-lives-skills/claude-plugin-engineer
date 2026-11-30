# claude-plugin-engineer

 Build, validate, and publish Claude Code plugins and plugin collections: plugin.json, marketplace.json, hooks.json, bundled skills/commands/agents/MCP/LSP/output styles, classic hooks (PreToolUse, PostToolUse, SessionStart, all-events dispatcher), local stdio MCP server stubs, multi-plugin marketplaces, and the newer mods: function hooks, TUI plugins, panes, bands, status line, toasts, $.ui, register(on), hot reload, claude plugin validate/test/eval, /skill-doctor. Not generic plugin-system architecture (plugin-architect), MCP server authoring (mcp-engineer), standalone skill authoring (skill-engineer), or standalone TUI apps (tui-engineer).

## Install

**1. Clone — the repo root IS the skill directory, so this works directly:**

```bash
git clone https://github.com/the-robot-lives-skills/claude-plugin-engineer ~/.claude/skills/claude-plugin-engineer
```

**2. Copy:** copy this directory's contents into `~/.claude/skills/claude-plugin-engineer/`.

**3. Plugin / marketplace:** aggregation of the `the-robot-lives-skills` organization
into a plugin/marketplace package is planned — no date promised.

---

*Mirror of a subtree in the-robot-lives/skills — development happens upstream; PRs here are absorbed via subtree pull.*
