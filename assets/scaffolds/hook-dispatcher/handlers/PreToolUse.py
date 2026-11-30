"""Example override: block destructive rm -rf commands run through Bash.

Contract (references/classic-hooks-reference.md §4.3, §7.3, §7.4): PreToolUse
may deny with exit 0 and hookSpecificOutput.permissionDecision = "deny" plus
permissionDecisionReason, or exit 2 with the reason on stderr. We use the
JSON contract so the reason is structured and stays reviewable.

Demo scope: this pattern catches combined short flags (rm -rf, -fr, -Rf, ...)
aimed at a root-ish target (/, /*, ~, *). It does NOT catch the long-flag
form (--recursive --force), multiple commands, or flags separated from the
target by variables. Treat it as a starting point and extend to your own
threat model.
"""

import re

DANGEROUS_RM = re.compile(
    r"\brm\s+"
    r"(?:-{1,2}[A-Za-z]*[rR][A-Za-z]*[fF][A-Za-z]*"
    r"|-{1,2}[A-Za-z]*[fF][A-Za-z]*[rR][A-Za-z]*)"
    r"\s+(?:/(?:\s|$)|/\*|~(?:/|\s|$)|\*)"
)


def handle(event):
    """Deny rm -rf /-style Bash commands; allow everything else silently."""
    if event.get("tool_name") not in ("Bash", "PowerShell"):
        return noop()
    command = str((event.get("tool_input") or {}).get("command", ""))
    if DANGEROUS_RM.search(command):
        return deny(
            event,
            "hookd example guard: refusing rm -rf on a root-ish path "
            "(matched pattern in a Bash command)",
        )
    return noop()
