# Worksheet: Collection Manifest

Fill this while routing capabilities in [../../references/collection-builder.md](../../references/collection-builder.md) §1; keep it with the plugin as the change ledger. One row per planned component; add rows as the collection grows. Companion to [plugin-brief-worksheet.md](../plugin-brief-worksheet.md) (which decides shapes for ONE plugin; this tracks the whole bundle).

## 1. Plugin identity

| Field | Value |
|---|---|
| Plugin `name` (kebab-case, permanent) | |
| `displayName` | |
| One-line `description` | |
| Reserved-prefix check (not `claude-`/`anthropic-`/`anthropics-`/`cc-plugin-`) | ☐ passed |
| Marketplace it ships in (if any) | |
| Version policy | ☐ pinned (bump every release) · ☐ commit-tracked (omit `version` everywhere) |

## 2. Planned components

| # | Type | Name | Purpose (one line) | Shape rationale (why not the alternatives) | Owner skill | Status |
|---|---|---|---|---|---|---|
| 1 | skill | | | | skill-engineer / self | ☐ planned ☐ drafted ☐ bundled |
| 2 | skill (user-invoked) | | | | skill-engineer / self | ☐ planned ☐ drafted ☐ bundled |
| 3 | command (legacy) | | | | self | ☐ planned ☐ drafted ☐ bundled |
| 4 | agent | | | | self | ☐ planned ☐ drafted ☐ bundled |
| 5 | hook (dispatcher) | | | | hook-dispatcher scaffold | ☐ planned ☐ drafted ☐ bundled |
| 6 | MCP server (local stdio) | | | | local-mcp stub → mcp-engineer | ☐ planned ☐ drafted ☐ bundled |
| 7 | output style | | | | self | ☐ planned ☐ drafted ☐ bundled |
| 8 | mod | | | | self | ☐ planned ☐ drafted ☐ bundled |

Type values: `skill` · `skill (user-invoked)` · `command (legacy)` · `agent` · `hook (dispatcher)` · `MCP server (local stdio)` · `MCP server (remote)` · `output style` · `LSP server` · `mod`. Duplicate a row rather than stacking two capabilities in one component.

## 3. Hook event coverage (dispatcher plugins)

| Event (stdin `hook_event_name`) | Matcher | Handler / `handlers/<Event>.py` | Can block? | Deny path tested |
|---|---|---|---|---|
| | | | | ☐ |
| | | | | ☐ |

Every listed event must accept the handler type used (see [../../references/classic-hooks-reference.md](../../references/classic-hooks-reference.md) §3 — e.g. `SessionStart` accepts only `command` and `mcp_tool`).

## 4. Secrets and config

| userConfig key | Type | Sensitive | Consumed by (`${user_config.KEY}` / `CLAUDE_PLUGIN_OPTION_*`) |
|---|---|---|---|
| | | | |

No literal secrets in `.mcp.json`, `hooks.json`, or skill bodies.

## 5. Validation record

| Gate | Command | Result / date |
|---|---|---|
| validate --strict (each plugin) | `claude plugin validate ./plugins/<name> --strict` | |
| validate --strict (marketplace) | `claude plugin validate . --strict` | |
| load + components visible | `claude --plugin-dir ...`, `/plugin`, `/mcp` | |
| hook deny/allow paths | pipe sample stdin JSON | |
| MCP stub round trip | `python3 -m unittest discover -s tests` (local-mcp) | |
| eval (cost approved) | `claude plugin eval ... --trust-plugin --max-cost-usd <n>` | |
| footprint | `claude plugin details <name>`, `/skill-doctor` | |

## 6. Change ledger

| Date | Component | Change | Version bumped? (pinned policy) |
|---|---|---|---|
| | | | |
