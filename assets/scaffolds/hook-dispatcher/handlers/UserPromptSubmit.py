"""Example override: add repo context to prompts; block prompt-injection.

Contract (references/classic-hooks-reference.md §4.2): UserPromptSubmit can
block with {"decision": "block", "reason"} (or exit 2 + stderr) and may add
hookSpecificOutput.additionalContext. Plain stdout also becomes context, but
the explicit JSON lets one handler combine both behaviors.
"""

import re

# A kindergarten canary for "ignore all previous instructions" style
# prompt-injection. Real deployments should match their own threat model.
INJECTION = re.compile(
    r"ignore\s+(?:all\s+)?(?:previous|prior|above|earlier)\s+instructions", re.I
)

REPO_NOTE = (
    "hookd example: repo convention — run the test suite before declaring "
    "work done, and never commit without an explicit pathspec."
)


def handle(event):
    """Block injection-shaped prompts; otherwise add a small context note."""
    prompt = str(event.get("prompt", ""))
    if INJECTION.search(prompt):
        return block_decision(
            "hookd example guard: prompt asks the model to ignore prior instructions"
        )
    return context(event, REPO_NOTE)
