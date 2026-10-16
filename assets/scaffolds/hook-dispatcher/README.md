# hook-dispatcher-example

A complete, copyable example plugin that registers **every** Claude Code hook
event (33, per [classic-hooks-reference.md](../../../references/classic-hooks-reference.md)
§4) against **one** stdlib-only Python entry point. Each event routes to an
optional `handlers/<EventName>.py` override; with no override the dispatcher
is an invisible no-op that allows.

```
.claude-plugin/plugin.json     minimal manifest (hooks/hooks.json auto-loads)
hooks/hooks.json               all 33 events → ${CLAUDE_PLUGIN_ROOT}/bin/hookd
bin/hookd                      the dispatcher + setup CLI (python3, stdlib only)
bin/hookd.sh                   thin bash shim variant (+ commented jq-only fallback)
handlers/README.md             the override contract
handlers/PreToolUse.py         example: denies rm -rf on root-ish paths
handlers/SessionStart.py       example: injects additionalContext
handlers/UserPromptSubmit.py   example: blocks prompt-injection, else adds context
tests/fixtures/<Event>.json    one realistic stdin payload per event
tests/test_hookd.py            stdlib unittest suite (41 tests)
```

## Quick start — as a plugin

1. Copy this directory and rename the plugin in `.claude-plugin/plugin.json`
   (kebab-case; never rename after publish).
2. Edit or delete the three example handlers in `handlers/`. Generate a stub
   for any event with `hookd new-handler <EventName>`.
3. Load it (`--plugin-dir`, a marketplace, or `CLAUDE_CODE_PLUGIN_DIRS`), then
   `/reload-plugins`. Confirm registration with `/hooks` and firing with
   `claude --debug-file <path>`.

## Quick start — standalone, without the plugin system

```bash
cd /path/to/your-project
python3 /path/to/hook-dispatcher/bin/hookd install            # dry run, prints merged JSON
python3 /path/to/hook-dispatcher/bin/hookd install --write    # writes ./.claude/settings.local.json
```

- Default target is `./.claude/settings.local.json` **in the cwd — never
  `~/.claude`** (the default refuses to resolve into your home config).
- `--write` backs up first (`<path>.bak.<timestamp>`), never removes existing
  hooks, and is idempotent — re-running adds no duplicates.
- `uninstall [--settings PATH] [--write]` removes only the entries hookd added.
- Verify with `/hooks`; settings hooks reload on file change.

## The setup CLI

| Command | Does |
|---|---|
| `hookd` / `hookd run` | read stdin JSON, dispatch (what Claude Code calls) |
| `hookd list` | all 33 events, matchers, timeouts, override status |
| `hookd install [--settings PATH] [--write]` | merge an all-events block into a settings JSON |
| `hookd uninstall [--settings PATH] [--write]` | remove only hookd's entries |
| `hookd test <Event> [--fixture FILE]` | run one event, show stdout/stderr/exit code |
| `hookd new-handler <Event>` | write `handlers/<Event>.py` stub with fields + contract |

## Event table

Matcher is `*` for the six tool events; all others omit it (omitted and `*`
both mean "all", but FileChanged must never see `*`). Timeouts are seconds.
Full stdin fields and output shapes: `hookd new-handler <Event>` or
[classic-hooks-reference.md](../../../references/classic-hooks-reference.md) §4.

| Event | Matcher | Timeout | Can block | Ships with |
|---|---|---|---|---|
| SessionStart | – | 10 | no | example override |
| Setup | – | 10 | no | no-op (ambiguous contract) |
| InstructionsLoaded | – | 10 | no | no-op |
| ConfigChange | – | 10 | yes | no-op |
| CwdChanged | – | 10 | no | no-op |
| FileChanged | – | 10 | no | no-op (never a `*` matcher) |
| DirectoryAdded | – | 10 | no | no-op |
| SessionEnd | – | 2 | no | no-op (1.5 s shared budget) |
| UserPromptSubmit | – | 10 | yes | example override |
| UserPromptExpansion | – | 10 | yes | no-op |
| MessageDisplay | – | 10 | no | no-op |
| Stop | – | 10 | yes | no-op |
| StopFailure | – | 10 | no | no-op |
| SubagentStart | – | 10 | no | no-op |
| SubagentStop | – | 10 | yes | no-op |
| TaskCreated | – | 10 | yes | no-op |
| TaskCompleted | – | 10 | yes | no-op |
| TeammateIdle | – | 10 | yes | no-op |
| Notification | – | 10 | no | no-op |
| PreToolUse | `*` | 10 | yes | example override |
| PermissionRequest | `*` | 10 | yes | no-op |
| PermissionDenied | `*` | 10 | no | no-op |
| PostToolUse | `*` | 10 | yes | no-op |
| PostToolUseFailure | `*` | 10 | no | no-op |
| PostToolBatch | `*` | 10 | yes | no-op |
| PreCompact | – | 10 | yes | no-op |
| PostCompact | – | 10 | no | no-op |
| PreModelSwitch | – | 10 | yes | no-op |
| PostModelSwitch | – | 10 | no | no-op |
| Elicitation | – | 10 | yes | no-op |
| ElicitationResult | – | 10 | yes | no-op |
| WorktreeCreate | – | 10 | yes | no-op |
| WorktreeRemove | – | 10 | no | no-op |

## Overriding an event

```bash
hookd new-handler Stop
# edit handlers/Stop.py — the stub documents this event's stdin fields,
# whether it can block, and its exact output contract
hookd test Stop                       # dispatch the shipped fixture
hookd test Stop --fixture my.json     # dispatch your own payload
echo '{"hook_event_name":"Stop", ...}' | hookd   # the real thing
```

Return a `Result` from `handle(event)`: `noop()` (allow silently),
`deny(event, reason)` (PreToolUse JSON deny), `block(reason)` (exit 2),
`block_decision(reason)` (`{"decision": "block"}` JSON), `context(event, text)`
(`hookSpecificOutput.additionalContext`), `system_message(text)`, or
`Result(output={...})` for any other exact shape from the reference.

## Tests

```bash
python3 -m unittest discover -s tests -v
```

Stdlib only. The suite scrubs `CLAUDE_PLUGIN_ROOT`, `CLAUDE_PROJECT_DIR`, and
`HOOKD_*` from the environment and points `HOME`/`XDG_CONFIG_HOME` at fresh
temp dirs for every subprocess — running it can never touch your real
`~/.claude` or your live hooks.

## Safety notes

- **Fail open.** Malformed stdin, a missing handler, a broken import, or a
  crashing override all log to stderr and exit 0. Unknown (future) events exit
  0 too — the dispatcher never blocks what it does not know. Opt into
  blocking on malformed stdin only with `HOOKD_FAIL_CLOSED=1`.
- **Do not mix exit 2 and JSON** — hookd drops the JSON and warns if a handler
  returns both (reference §6).
- **Redaction.** With `HOOKD_LOG=<path>` hookd appends one JSONL line per
  event (ts, event, session_id, tool_name, decision) plus a redacted digest of
  `tool_input`/`prompt`: values under keys matching
  `token|secret|password|key|auth|credential` become `<redacted>`,
  `key=value`-shaped secrets in strings are scrubbed, and everything is
  truncated. Full payloads are never logged.
- **Never auto-writes home config.** `install` defaults to the cwd's
  `.claude/settings.local.json`, refuses to resolve into `~/.claude` by
  default, and always backs up before `--write`.
- A hook that exits 0 and prints nothing is invisible; confirm firing in the
  debug log (reference §10).
