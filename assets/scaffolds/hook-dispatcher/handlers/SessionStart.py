"""Example override: inject a short orientation note at session start.

Contract (references/classic-hooks-reference.md §4.1): SessionStart cannot
block (non-zero exits are ignored). hookSpecificOutput.additionalContext is
the documented nested form; plain stdout would also become context, but the
nested field keeps the contract explicit. 10,000-char cap on context output.
"""


def handle(event):
    """Add a one-line reminder about this plugin's own workflow."""
    source = event.get("source", "startup")
    directories = event.get("directories") or []
    note = (
        f"hookd example: session started ({source})."
        + (f" Workspace roots: {', '.join(map(str, directories))}." if directories else "")
        + " Handlers live in handlers/<EventName>.py — edit one, then run"
          " `hookd test <EventName>` to preview the output contract."
    )
    return context(event, note)
