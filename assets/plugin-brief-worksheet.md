# Plugin Brief Worksheet

Fillable intake for a Claude Code plugin. Complete Parts 1-3 before scaffolding; Parts 4-6 before publishing. Pair with `references/decision-guide.md`. Verified against Claude Code 2.1.292 (2026-10-07).

---

## Part 1: Overview

- **Name** (kebab-case, permanent; not starting `claude-`, `anthropic-`, `anthropics-`, `cc-plugin-`): ___
- **Display name** (optional label): ___
- **One-sentence purpose**: ___
- **Audience**: just me / my team / my org / public
- **Owner / maintainer**: ___
- **Claude Code version tested**: ___ (verified baseline: 2.1.292)

## Part 2: Behaviors and Shape

List every behavior. Fill the shape using the five questions in `decision-guide.md`.

| # | Behavior | Needs UI? | Deny/rewrite a tool call or prompt? | Cross-session state? | Org-enforced? | Non-JS process? | Chosen shape | Rejected alternative |
|---|----------|-----------|-----------------------------------|---------------------|---------------|-----------------|--------------|----------------------|
| 1 | ___ | Y / N | Y / N | Y / N | Y / N | Y / N | skill / command / agent / classic hook / mod hook / mod UI / MCP / LSP / output style | ___ |
| 2 | ___ | Y / N | Y / N | Y / N | Y / N | Y / N | ___ | ___ |
| 3 | ___ | Y / N | Y / N | Y / N | Y / N | Y / N | ___ | ___ |

- **Mod justified by**: UI / in-process rewrite / `$.state` or `$.store` / programmatic registration / none (then no mod)
- **Surfaces targeted** (terminal, desktop, vscode, mobile, `-p`/SDK): ___

## Part 3: Components Inventory

| Component | Planned? | Names / events | Notes |
|-----------|----------|----------------|-------|
| Skills | ☐ | ___ | description trigger-grade? |
| Agents | ☐ | ___ | no `permissionMode`, `hooks`, `mcpServers`, `initialPrompt` (ignored in plugins) |
| Commands (legacy) | ☐ | ___ | prefer skills |
| Classic hooks | ☐ | ___ | events, matchers, handler types |
| Mod module | ☐ | `hooks/register.tsx` | events hooked: ___ |
| MCP servers | ☐ | ___ | stdio / http; secrets via `userConfig` |
| LSP servers | ☐ | ___ | binary installed by user |
| Output styles | ☐ | ___ | |
| Monitors / `bin/` | ☐ | ___ | `bin/` blocks claude.ai and Cowork install |

## Part 4: Configuration and Secrets

| userConfig key | type (string/number/boolean/directory/file) | required | sensitive | default / options |
|----------------|---------------------------------------------|----------|-----------|-------------------|
| ___ | ___ | Y / N | Y / N | ___ |

- Persistent data location: `${CLAUDE_PLUGIN_DATA}` / `$.store` / none
- Anything written under `${CLAUDE_PLUGIN_ROOT}`? (must be no)

## Part 5: Quality Gates

| Gate | Command | Required? | Owner |
|------|---------|-----------|-------|
| Manifest and source | `claude plugin validate ./<p> --strict` | Yes | ___ |
| Types (mods) | `tsc -p ./<p>` | If mod | ___ |
| Unit tests (mods) | `claude plugin test ./<p>` | If mod | ___ |
| Behavior evals | `claude plugin eval ./<p> --trust-plugin --max-cost-usd ___` | Optional | ___ |
| Footprint | `/skill-doctor`, `claude plugin details <name>` | Yes | ___ |

## Part 6: Distribution

- **Route**: `--plugin-dir` only / own marketplace repo / team marketplace / org managed settings / `~/.claude/skills/` (loads as `name@skills-dir`)
- **Marketplace name** (not reserved): ___
- **Source type**: relative path / github / url / git-subdir / npm / archive / command
- **Version policy**: pinned and bumped each release / omitted, commit-tracked
- **Tags** (`claude plugin tag`): Y / N
- **Install line for README**: `/plugin install ___@___`
- **Auto-update wanted**: Y / N

## Part 7: Risks and Anti-Scope

- What this plugin must NOT do: ___
- Fail-open exposure (mod guards without `.catch`): ___
- Trust review needed (hooks, MCP commands, `bin/`, modules): Y / N
- Open questions: ___
