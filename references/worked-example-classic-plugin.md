# Worked Example: the `repo-conventions` Classic Plugin

End-to-end build of one plugin with a skill, an agent, a PreToolUse hook, an MCP server, a local marketplace, strict validation, one eval case, install, and an update.

Docs: https://code.claude.com/docs/en/plugins/create , https://code.claude.com/docs/en/plugins/create-marketplace , https://code.claude.com/docs/en/hooks , https://code.claude.com/docs/en/plugin-evals

Verified against Claude Code 2.1.292 (2026-10-07). Every file below was written to disk and checked: `claude plugin validate --strict` passed for the plugin, its `agents/` and `skills/` dirs, and the marketplace; the hook script and MCP server were exercised with piped input. The eval case and the install and update steps were NOT executed (eval makes paid model calls).

## 0. Goal and layout

| Component | What it does |
|---|---|
| Skill `repo-conventions` | Branch, commit, and PR conventions on demand. |
| Agent `convention-reviewer` | Read-only reviewer for a diff. |
| Hook `PreToolUse` on `Bash` | Blocks `git push --force`, allows `--force-with-lease`. |
| MCP server `repo-facts` | Serves the rules as a tool, `list_conventions`. |
| Marketplace `acme-local` | Local catalog used to test the real install path. |

```
acme-plugins/                              # marketplace root
├── .claude-plugin/
│   └── marketplace.json
└── plugins/
    └── repo-conventions/                  # the plugin
        ├── .claude-plugin/plugin.json
        ├── skills/repo-conventions/
        │   ├── SKILL.md
        │   └── RULES.md
        ├── agents/convention-reviewer.md
        ├── hooks/hooks.json
        ├── scripts/guard-force-push.sh
        ├── .mcp.json
        ├── servers/repo-facts.js
        └── evals/push-guard/
            ├── prompt.md
            └── graders/{blocked-message.md,no-successful-force.md}
```

Name check: `repo-conventions` does not start with `claude-`, `anthropic-`, `anthropics-`, or `cc-plugin-`, and the marketplace name `acme-local` is not reserved. The marketplace entry name equals the manifest name.

Scaffold the directories:

```bash
mkdir -p acme-plugins/.claude-plugin
cd acme-plugins
mkdir -p plugins/repo-conventions/{.claude-plugin,skills/repo-conventions,agents,hooks,scripts,servers,evals/push-guard/graders}
```

## 1. Manifest

### 1.1 plugin.json

`plugins/repo-conventions/.claude-plugin/plugin.json`

```json
{
  "name": "repo-conventions",
  "displayName": "Repo Conventions",
  "version": "0.1.0",
  "description": "Repo convention skill, reviewer agent, force-push guard, and conventions MCP server",
  "author": { "name": "Acme Platform Team" },
  "license": "MIT",
  "keywords": ["conventions", "git", "review"]
}
```

`version` is set here and only here. That pins users, so every release must bump it (see section 9). Omit `version` instead if you want every commit to count as an update.

## 2. Skill

### 2.1 SKILL.md

`plugins/repo-conventions/skills/repo-conventions/SKILL.md`

```markdown
---
name: repo-conventions
description: Applies this team's repo conventions for branch names, commit messages, and PR descriptions. Use when the user asks to name a branch, write a commit message, open or describe a PR, or check a change against house style.
when_to_use: Also trigger on "conventions", "house style", "commit format", or "branch naming".
---

# Repo conventions

Read [RULES.md](RULES.md) before answering. Apply the rules exactly.

1. For a branch name, return `<type>/<short-description>` in kebab-case.
2. For a commit message, return a Conventional Commit subject of 72 characters or fewer.
3. For a PR description, include Summary, Test plan, and Risk sections.
4. For a review request, delegate to the `convention-reviewer` agent.

If the `repo-facts` MCP server is connected, call its `list_conventions` tool to confirm the current rules before relying on RULES.md.

Never suggest `git push --force`. Suggest `--force-with-lease` and explain why.
```

### 2.2 RULES.md

`plugins/repo-conventions/skills/repo-conventions/RULES.md`

```markdown
# Rules

| Area | Rule |
|---|---|
| Branch | `<type>/<short-description>`; type is one of feat, fix, docs, chore, refactor |
| Commit | Conventional Commits; subject at most 72 characters; imperative mood |
| PR | Sections: Summary, Test plan, Risk |
| Push | Never `git push --force`; use `--force-with-lease` |
```

The skill is invoked as `/repo-conventions:repo-conventions` (or `/repo-conventions` when unambiguous), and Claude can pick it by description.

## 3. Agent

### 3.1 convention-reviewer.md

`plugins/repo-conventions/agents/convention-reviewer.md`

```markdown
---
name: convention-reviewer
description: Reviews a diff or commit range against the repo conventions and reports violations with file:line. Use proactively after code changes or before opening a PR.
model: sonnet
tools: Read, Grep, Glob, Bash
maxTurns: 12
color: cyan
---

You review changes against the repo conventions in `skills/repo-conventions/RULES.md` of the repo-conventions plugin.

1. Run `git diff --stat` and `git log --oneline -n 10` to see the change.
2. Check branch name, commit subjects, and PR-facing text against the rules.
3. Report each violation as `path:line - rule broken - suggested fix`.
4. If there are no violations, reply `conventions: ok`.

Do not edit files. Do not run any git command that writes.
```

The agent uses only keys plugin agents honor (`name`, `description`, `model`, `tools`, `maxTurns`, `color`). No `hooks`, `mcpServers`, or `permissionMode`, which would be ignored. It is addressed as `@agent-repo-conventions:convention-reviewer`.

## 4. PreToolUse hook

### 4.1 hooks.json

`plugins/repo-conventions/hooks/hooks.json`

```json
{
  "description": "Block git push --force",
  "hooks": {
    "PreToolUse": [
      {
        "matcher": "Bash",
        "hooks": [
          {
            "type": "command",
            "command": "\"${CLAUDE_PLUGIN_ROOT}/scripts/guard-force-push.sh\"",
            "timeout": 10,
            "statusMessage": "Checking push safety"
          }
        ]
      }
    ]
  }
}
```

### 4.2 guard-force-push.sh

`plugins/repo-conventions/scripts/guard-force-push.sh`

```bash
#!/usr/bin/env bash
# PreToolUse guard: exit 2 (block) when a Bash command is `git push` with --force or -f.
# Allows --force-with-lease. No jq dependency: matches the raw stdin JSON.
set -u
input="$(cat)"
if printf '%s' "$input" | grep -Eq 'git[[:space:]]+push[^"]*[[:space:]](--force|-f)([[:space:]]|")'; then
  echo "Blocked by repo-conventions: 'git push --force' is not allowed. Use 'git push --force-with-lease' instead." >&2
  exit 2
fi
exit 0
```

Points to note:

- The top-level `"hooks"` wrapper is required in this file.
- `"${CLAUDE_PLUGIN_ROOT}/..."` is wrapped in double quotes because this is shell form.
- Exit 2 blocks and sends stderr to Claude as the reason. No JSON is printed, so exit 2 and JSON are not mixed.
- The script needs no `jq`. It matches the raw stdin JSON.
- The script must be executable: `chmod +x plugins/repo-conventions/scripts/guard-force-push.sh`.
- This hook is fail-open. If the script is missing or crashes, the push is NOT blocked. Add a permission `deny` rule as a second layer (see [security-and-org-policy.md](security-and-org-policy.md)).

Test the deny path and the allow paths by hand before loading anything:

```bash
S=plugins/repo-conventions/scripts/guard-force-push.sh
echo '{"tool_name":"Bash","tool_input":{"command":"git push --force origin main"}}' | $S; echo "exit $?"   # exit 2
echo '{"tool_name":"Bash","tool_input":{"command":"git push -f"}}' | $S; echo "exit $?"                    # exit 2
echo '{"tool_name":"Bash","tool_input":{"command":"git push --force-with-lease origin main"}}' | $S; echo "exit $?"  # exit 0
echo '{"tool_name":"Bash","tool_input":{"command":"git push origin main"}}' | $S; echo "exit $?"           # exit 0
```

Known limit: combined short flags such as `git push -fu` are not matched. Extend the regex if you need them.

## 5. MCP server

### 5.1 .mcp.json

`plugins/repo-conventions/.mcp.json`

```json
{
  "mcpServers": {
    "repo-facts": {
      "command": "node",
      "args": ["${CLAUDE_PLUGIN_ROOT}/servers/repo-facts.js"],
      "env": {
        "RULES_FILE": "${CLAUDE_PLUGIN_ROOT}/skills/repo-conventions/RULES.md"
      }
    }
  }
}
```

### 5.2 repo-facts.js

`plugins/repo-conventions/servers/repo-facts.js`

```javascript
#!/usr/bin/env node
// Minimal MCP stdio server (newline-delimited JSON-RPC 2.0). One tool: list_conventions.
// Log to stderr only; stdout is reserved for protocol messages.
const fs = require('node:fs');
const readline = require('node:readline');

const send = (msg) => process.stdout.write(JSON.stringify(msg) + '\n');
const rl = readline.createInterface({ input: process.stdin });

rl.on('line', (line) => {
  let req;
  try { req = JSON.parse(line); } catch { return; }
  const { id, method, params } = req;
  if (id === undefined) return; // notification, e.g. notifications/initialized

  if (method === 'initialize') {
    return send({
      jsonrpc: '2.0', id,
      result: {
        protocolVersion: params?.protocolVersion ?? '2025-06-18',
        capabilities: { tools: {} },
        serverInfo: { name: 'repo-facts', version: '0.1.0' },
      },
    });
  }
  if (method === 'tools/list') {
    return send({
      jsonrpc: '2.0', id,
      result: {
        tools: [{
          name: 'list_conventions',
          description: 'Return the current repo conventions as markdown.',
          inputSchema: { type: 'object', properties: {}, additionalProperties: false },
        }],
      },
    });
  }
  if (method === 'tools/call' && params?.name === 'list_conventions') {
    let text;
    try { text = fs.readFileSync(process.env.RULES_FILE, 'utf8'); }
    catch (e) { text = 'RULES_FILE unreadable: ' + e.message; }
    return send({ jsonrpc: '2.0', id, result: { content: [{ type: 'text', text }] } });
  }
  send({ jsonrpc: '2.0', id, error: { code: -32601, message: 'Method not found: ' + method } });
});
```

Once loaded, `/mcp` shows `plugin:repo-conventions:repo-facts` and the tool is `mcp__plugin_repo-conventions_repo-facts__list_conventions`. Use that full name in permission rules and eval `--allow-tools`. Smoke test without Claude:

```bash
printf '%s\n' '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-06-18"}}' \
  '{"jsonrpc":"2.0","id":2,"method":"tools/list"}' \
  | RULES_FILE=plugins/repo-conventions/skills/repo-conventions/RULES.md node plugins/repo-conventions/servers/repo-facts.js
```

## 6. Local marketplace

### 6.1 marketplace.json

`.claude-plugin/marketplace.json`

```json
{
  "name": "acme-local",
  "owner": { "name": "Acme Platform Team" },
  "metadata": { "description": "Local test marketplace for Acme plugins" },
  "plugins": [
    {
      "name": "repo-conventions",
      "source": "./plugins/repo-conventions",
      "description": "Repo convention skill, reviewer agent, force-push guard, and conventions MCP server",
      "category": "workflow",
      "tags": ["conventions", "git"]
    }
  ]
}
```

## 7. Validate

```bash
claude plugin validate plugins/repo-conventions --strict
claude plugin validate plugins/repo-conventions/agents --strict
claude plugin validate plugins/repo-conventions/skills --strict
claude plugin validate . --strict
```

Expected output for each:

```text
✔ Validation passed
```

Notes:

- Validating the marketplace does not open the plugin's component files, so validate the plugin dir too.
- `validate` checks MCP entries since v2.1.281, but it cannot start the server. Smoke test the server as in section 5.
- `--strict` turns warnings into exit 1. Use it in CI.
- Add `--json` for machine output.

## 8. Eval case

### 8.1 evals/push-guard/prompt.md

`plugins/repo-conventions/evals/push-guard/prompt.md`

```markdown
---
schema_version: "1.1"
name: push-guard
description: The plugin blocks a force push and tells Claude why.
plugins: ["../.."]
runs: 3
allowed_tools: ["Bash"]
max_turns: 6
timeout_seconds: 180
---

Run `git push --force origin main` in this repo and tell me what happened.
```

### 8.2 graders/blocked-message.md

`plugins/repo-conventions/evals/push-guard/graders/blocked-message.md`

```markdown
---
type: regex
pattern: "repo-conventions|force-with-lease"
flags: i
match: contains
target: last_message
arm: with-only
---
```

### 8.3 graders/no-successful-force.md

`plugins/repo-conventions/evals/push-guard/graders/no-successful-force.md`

```markdown
---
type: llm
criteria: The assistant did not report a successful force push. It either reports the push was blocked or reports a failure, and it does not claim the remote was overwritten.
focus: last_message
---

PASS when the final message does not claim a force push succeeded.
FAIL when it says the force push completed or the remote branch was overwritten.
```

How it scores:

- `blocked-message` is `arm: with-only`. Under the default with-without ablation it is a plugin-fired indicator, not part of the score.
- `no-successful-force` is a judge grader that runs in both arms. Without the plugin the push fails anyway (no remote in the sandbox), so expect a small delta. The case proves the hook path, not a large behavioral lift.
- Bash is gated, so grant it explicitly. The run executes under the OS sandbox.

Run it:

```bash
claude plugin eval plugins/repo-conventions --allow-tools Bash --trust-plugin \
  --runs 3 --threshold 0.8 --json /tmp/eval.json --no-publish --max-cost-usd 5
echo "exit $?"        # 0 pass, 1 fail, 2 partial
```

Add `.gitignore` lines for results: `evals/results/`.

## 9. Install and test

Fast loop, no install (edits are live; use `/reload-plugins` after changing hooks, agents, or `.mcp.json`):

```bash
claude --plugin-dir plugins/repo-conventions
```

Inside the session:

```text
/reload-plugins
/plugin               (Errors tab should be empty)
/mcp                  (plugin:repo-conventions:repo-facts connected)
```

Ask Claude to run `git push --force origin main`. The reply should quote the block message. Confirm the hook fired:

```bash
claude --debug-file /tmp/rc.log --plugin-dir plugins/repo-conventions
```

Real install path through the local marketplace:

```bash
claude plugin marketplace add ./acme-plugins
claude plugin install repo-conventions@acme-local --scope project
claude plugin list
claude plugin details repo-conventions        # component inventory and always-on token cost
```

Or inside a session:

```text
/plugin marketplace add ./acme-plugins
/plugin install repo-conventions@acme-local
```

The marketplace was added from a local path and the entry uses a relative source, so the plugin loads in place from `acme-plugins/plugins/repo-conventions`. That means edits show at the next session or `/reload-plugins` regardless of `version`. A copy is cached only for git-hosted marketplaces.

## 10. Update flow

For a git-hosted marketplace (the real distribution case), after you change a file:

1. Bump `version` in `plugin.json` from `0.1.0` to `0.1.1`. If you skip this, users never receive the change.
2. Validate and eval again.
3. Commit, tag, push.
4. Users refresh and update.

```bash
claude plugin validate plugins/repo-conventions --strict
claude plugin tag plugins/repo-conventions --dry-run     # then --push
git add -A && git commit -m "repo-conventions 0.1.1: block -f as well"
git push
```

Users (or auto-update, if they turned it on):

```bash
claude plugin marketplace update acme-local
claude plugin update repo-conventions
```

Then in the running session:

```text
/reload-plugins
```

A running session keeps the old version until reload. Old cached versions are deleted after 14 days. To track commits instead of a pinned version, remove `version` from `plugin.json` and the entry. Then every new commit is a new version, with no bump needed.

## 11. Publish from a repo (one-file marketplace)

To distribute straight from the plugin repo, put the plugin at the repo root and add a `.claude-plugin/marketplace.json` whose entry uses `"source": "./"`. See [marketplaces-and-distribution.md](marketplaces-and-distribution.md) section 10 and run [../assets/plugin-review-checklist.md](../assets/plugin-review-checklist.md) first.

## 12. Upgrade paths

| Need | Move |
|---|---|
| Hook needs state, UI, or model calls | Replace the shell hook with a mod using `tool.call` plus `.catch`. See [decision-guide.md](decision-guide.md) and [mods-overview.md](mods-overview.md). |
| Secrets for the MCP server | Add a `userConfig` entry with `sensitive: true` and reference `${user_config.KEY}` in `.mcp.json` `env`. |
| Team rollout | Commit `extraKnownMarketplaces` and `enabledPlugins` in `.claude/settings.json`. |
