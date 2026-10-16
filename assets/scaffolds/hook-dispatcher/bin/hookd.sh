#!/usr/bin/env bash
# hookd.sh — thin bash shim for the hookd dispatcher.
#
# Some teams prefer every hooks.json command to end in .sh (editor highlighting,
# shell-check linting, org policy). This shim just hands off to the Python
# binary next to it; all subcommands behave identically.
#
#   "${CLAUDE_PLUGIN_ROOT}/bin/hookd.sh"          # dispatch stdin JSON
#   "${CLAUDE_PLUGIN_ROOT}/bin/hookd.sh" list     # etc.
#
# Python 3 is still required; this shim adds no dependency of its own.

exec python3 "$(dirname "$0")/hookd" "$@"

# ---------------------------------------------------------------------------
# jq-only fallback (no Python): a single-event guard, if you ever need one
# event WITHOUT the dispatcher. Keep in mind a jq guard cannot list, log,
# or test itself — that is the trade the dispatcher exists to remove.
#
# PreToolUse deny example, drop-in for hooks.json (mind the quoting):
#
#   #!/usr/bin/env bash
#   payload="$(cat)"
#   command="$(printf '%s' "$payload" | jq -r '.tool_input.command // ""')"
#   if printf '%s' "$command" | grep -qE 'rm[[:space:]]+(-[a-zA-Z]+r[a-zA-Z]+f|-[a-zA-Z]+f[a-zA-Z]+r)[[:space:]]+(/|~|\*)'; then
#     jq -n '{hookSpecificOutput: {
#       hookEventName: "PreToolUse",
#       permissionDecision: "deny",
#       permissionDecisionReason: "rm -rf on a root-ish path blocked by jq fallback"
#     }}'
#     exit 0
#   fi
#   exit 0
#
# ---------------------------------------------------------------------------

# exit 0  # unreachable: the exec above replaces this process
