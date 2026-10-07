# Template: hooks/hooks.json (classic)

Remove `//` comments before use. The top-level `"hooks"` wrapper is REQUIRED in this file. Verified against Claude Code 2.1.292 (2026-10-07). Reference: [../../references/classic-hooks-reference.md](../../references/classic-hooks-reference.md).

```jsonc
{
  "description": "What these hooks do",
  "hooks": {
    "PreToolUse": [
      {
        "matcher": "Bash",                      // tool name, A|B list, or regex. Omit / "*" = all.
        "hooks": [
          {
            "type": "command",
            "command": "\"${CLAUDE_PLUGIN_ROOT}/scripts/guard.sh\"",   // shell form: QUOTE the variable
            "timeout": 10,                      // seconds
            "if": "Bash(git *)",                // optional permission-rule filter (tool events only)
            "statusMessage": "Checking command"
          }
        ]
      },
      {
        "matcher": "Edit|Write",
        "hooks": [
          {
            "type": "command",
            "command": "node",                  // exec form: args present, no shell, no quoting needed
            "args": ["${CLAUDE_PLUGIN_ROOT}/scripts/protect.js"]
          }
        ]
      }
    ],
    "PostToolUse": [
      {
        "matcher": "Edit|Write",
        "hooks": [{ "type": "command", "command": "\"${CLAUDE_PLUGIN_ROOT}/scripts/format.sh\"", "async": true }]   // async cannot block
      }
    ],
    "SessionStart": [
      {
        "matcher": "startup|resume|compact",
        "hooks": [{ "type": "command", "command": "\"${CLAUDE_PLUGIN_ROOT}/scripts/context.sh\"" }]   // stdout becomes context
      }
    ],
    "UserPromptSubmit": [
      { "hooks": [{ "type": "command", "command": "\"${CLAUDE_PLUGIN_ROOT}/scripts/prompt-check.sh\"" }] }   // no matcher; 30 s default timeout
    ],
    "Stop": [
      {
        "hooks": [
          {
            "type": "prompt",
            "prompt": "Did the assistant finish the task and run tests? Reply with JSON {\"ok\": true|false, \"reason\": \"...\"}. Context: $ARGUMENTS",
            "timeout": 30
          }
        ]
      }
    ]
  }
}
```

## Exit codes and output

| Exit | Result |
|---|---|
| 0 | Success. Stdout JSON parsed. Stdout text becomes context on UserPromptSubmit, SessionStart, PostModelSwitch. |
| 2 | Block (where the event can block). Stderr is the reason. Do not also print JSON. |
| other | Non-blocking error (fail-open). |

Deny with JSON instead of exit 2:

```json
{
  "hookSpecificOutput": {
    "hookEventName": "PreToolUse",
    "permissionDecision": "deny",
    "permissionDecisionReason": "Reason shown to Claude."
  }
}
```

## Guard script skeleton

```bash
#!/usr/bin/env bash
set -u
input="$(cat)"                       # stdin JSON
# Example: block a pattern
if printf '%s' "$input" | grep -Eq 'PATTERN'; then
  echo "Blocked: reason" >&2
  exit 2
fi
exit 0
```

Test before loading:

```bash
echo '{"tool_name":"Bash","tool_input":{"command":"..."}}' | ./scripts/guard.sh; echo $?
```

## Mod alongside classic hooks

```json
{
  "modules": ["./register.tsx"],
  "hooks": { "PreToolUse": [] }
}
```

`"modules"` takes exactly one path relative to hooks.json. See [mods-overview.md](../../references/mods-overview.md).

## Checks

- [ ] Wrapper `"hooks"` present.
- [ ] `${CLAUDE_PLUGIN_ROOT}` quoted (shell form) or used via `args`.
- [ ] Script executable. Deny and allow paths tested.
- [ ] Not duplicated in user settings.
- [ ] `additionalContext` nested under `hookSpecificOutput`.
