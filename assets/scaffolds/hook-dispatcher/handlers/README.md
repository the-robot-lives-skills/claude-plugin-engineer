# handlers/ — event overrides

Drop a `<EventName>.py` file here (or in `$CLAUDE_PLUGIN_ROOT/handlers`) and
hookd routes that event to your `handle(event)` instead of its built-in
no-op. Generate a correctly-shaped stub with:

```bash
hookd new-handler Stop        # writes handlers/Stop.py (refuses to overwrite)
```

## Contract

Each override defines one function:

```python
def handle(event: dict) -> Result:
```

`event` is the parsed stdin JSON (common fields plus the event's own fields —
see the stub docstring or `references/classic-hooks-reference.md` §4–§7).
Return one of the helpers hookd injects into your module:

| Helper | Emits | Use for |
|---|---|---|
| `noop()` | exit 0, no stdout | allow / no-op (the invisible default) |
| `deny(event, "...")` | `hookSpecificOutput.permissionDecision: "deny"` + reason | PreToolUse, PreModelSwitch |
| `block("...")` | exit 2, reason on stderr | any event that can block; never also return JSON |
| `block_decision("...")` | `{"decision": "block", "reason": ...}` | UserPromptSubmit, Stop, SubagentStop, PostToolUse, ConfigChange, PreCompact, TaskCreated/Completed, PostToolBatch |
| `context(event, "...")` | `hookSpecificOutput.additionalContext` | SessionStart, UserPromptSubmit, Stop, SubagentStart, PostToolUse, ... |
| `system_message("...")` | `{"systemMessage": ...}` | a warning line shown to the user |
| `Result(output={...})` | exact JSON, exit 0 | any other documented shape (PermissionRequest `decision.behavior`, WorktreeCreate path, Elicitation `action`, ...) |

Match the shape to the event: `additionalContext` MUST be nested under
`hookSpecificOutput` (a top-level field is silently ignored), PermissionRequest
ignores exit 2 and wants `decision {behavior: ...}`, and WorktreeCreate wants
the absolute path as the last non-empty stdout line.

## Resolution and failure

- Lookup order: `HOOKD_HANDLERS_DIR` env (dev/testing) → `$CLAUDE_PLUGIN_ROOT/handlers` → `handlers/` next to `bin/`.
- File name must match the event name exactly (`PreToolUse.py`, not `pre_tool_use.py`).
- A missing file → built-in no-op. A file that fails to import or crashes → stderr note and **fail open** (exit 0): a broken guard never blocks work. The one exception you can opt into is `HOOKD_FAIL_CLOSED=1`, which makes malformed *stdin* exit 2.
- Block-cap sanity: Stop-family blocks stop after 8 consecutive rounds; check `stop_hook_active` before blocking again.

## Workflow

1. `hookd new-handler <Event>` — stub with that event's fields and contract.
2. Edit `handle()`.
3. `hookd test <Event> [--fixture FILE]` — see stdout, stderr, exit code.
4. `/reload-plugins` (plugin) or save your settings file (settings hooks) to pick it up.

The three files shipped here are small, realistic examples — read them, then
replace them with your own rules:

- `PreToolUse.py` — denies `rm -rf` on root-ish paths (JSON deny contract).
- `SessionStart.py` — injects an orientation note (`additionalContext`).
- `UserPromptSubmit.py` — blocks prompt-injection phrasing, else adds a context note.
