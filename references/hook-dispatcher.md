# Hook Dispatcher Pattern

One executable routes every hook event to per-event handler files: single
policy point, per-event overrides, forward-compatible with new events. The
runnable reference implementation is
[assets/scaffolds/hook-dispatcher/](../assets/scaffolds/hook-dispatcher/) —
this doc explains the design decisions; the canonical event/field/output
source is [classic-hooks-reference.md](classic-hooks-reference.md).

## Why one dispatcher instead of per-event scripts

| | Per-event scripts (`guard.sh`, `notify.sh`, …) | One dispatcher (`hookd`) |
|---|---|---|
| Process spawns | One per firing event — identical total either way, because every registered event still spawns its handler | Same count; the dispatcher is just the common entry. Keep handler work in-memory so the 30 s UserPromptSubmit / 10 s MessageDisplay / 1.5 s SessionEnd budgets stay comfortable (§3.1) |
| Shared policy (logging, redaction, timeouts) | Re-implemented (or drift) in every script | One place. Change it once, every event inherits it |
| Shared state (a JSONL audit log, feature flags) | Awkward cross-file contracts | Trivial — one process writes `HOOKD_LOG` |
| Failure modes | N scripts, N failure behaviors | One failure behavior: fail open, logged (§11) |
| Blast radius | One broken script touches one event | One broken dispatcher touches all events — which is exactly why the default contract is fail-open, and why per-event overrides load and crash independently |
| Startup cost | `sh` scripts start fast; per-script runtimes multiply | Single Python process per event (~30–60 ms interpreter start). If that matters, register only the events you actually handle, or use `"async": true` for outputs that cannot block (§3.2) |

Choose per-event scripts when you have one or two events and want zero
abstraction. Choose the dispatcher when the hook set grows past ~3 events, or
when audit logging / consistent failure behavior matters more than a shell
one-liner.

## Routing design

`hooks/hooks.json` registers every event against the same command; tool
events carry `"matcher": "*"` (§2), all others omit the matcher. Omitted and
`"*"` both mean "all" — but never give FileChanged a `"*"` matcher: it would
register a literal file named `*` (§2).

Resolution order inside the dispatcher:

1. Parse stdin JSON. Malformed → stderr note + exit 0 (**fail open**), unless `HOOKD_FAIL_CLOSED=1` → exit 2.
2. Look up `hook_event_name`. Unknown → stderr note + exit 0. This is the forward-compatibility story: Claude Code adds an event, the old dispatcher allows it silently instead of erroring on every fire.
3. Load `handlers/<EventName>.py` (search: `HOOKD_HANDLERS_DIR` env → `$CLAUDE_PLUGIN_ROOT/handlers` → `handlers/` beside `bin/`). Missing file, import error, or a crash inside `handle()` → stderr note + exit 0, independently per event.
4. Call `handle(event) -> Result`; emit its JSON on stdout and/or exit code. A handler returning exit 2 **and** JSON has the JSON dropped — "do not mix exit 2 and JSON output" (§6).

Handlers are cached per process; since Claude Code spawns a fresh process per
event, caching only helps `hookd test`.

## The override convention

One file per event, named exactly: `PreToolUse.py`, not `pre_tool_use.py`.
One entry point: `def handle(event: dict) -> Result`. The dispatcher injects
helpers into the module (`noop`, `deny`, `block`, `block_decision`,
`context`, `system_message`, `Result`) so an override needs no imports from
the dispatcher. `hookd new-handler <Event>` writes a stub whose docstring
carries that event's stdin fields and output contract straight from the
reference. Worked examples ship in the scaffold: a PreToolUse `rm -rf` guard
(JSON deny), a SessionStart context injector, a UserPromptSubmit
injection-blocker + context adder.

## Output contract per event

Every row is normative in [classic-hooks-reference.md](classic-hooks-reference.md);
cite the section when you implement a handler. Abbreviated here for routing
decisions:

| Event (§) | Can block | Output that matters |
|---|---|---|
| SessionStart (§4.1) | no | `hookSpecificOutput.additionalContext`, `initialUserMessage`, `watchPaths`, `reloadSkills`; stdout becomes context |
| Setup (§4.1) | no | `CLAUDE_ENV_FILE` writable; contract otherwise ambiguous — leave the no-op |
| InstructionsLoaded / DirectoryAdded / SessionEnd / PostCompact (§4.1/4.4) | no | none |
| ConfigChange (§4.1) | yes (not `policy_settings`) | `decision: "block"` + reason; exit 2 |
| CwdChanged / FileChanged (§4.1) | no | `watchPaths`; `CLAUDE_ENV_FILE` writable |
| UserPromptSubmit (§4.2) | yes | `decision: "block"`, `additionalContext`, `sessionTitle`, `suppressOriginalPrompt`; stdout becomes context |
| UserPromptExpansion (§4.2) | yes | `decision: "block"`, `reason`, `additionalContext` |
| MessageDisplay (§4.2) | no | `hookSpecificOutput.displayContent` |
| Stop / SubagentStop (§4.2) | yes | `decision: "block"` + reason; check `stop_hook_active`, cap is 8 |
| StopFailure (§4.2) | no | none (logging only) |
| SubagentStart (§4.2) | no | `additionalContext` |
| TaskCreated / TaskCompleted (§4.2) | yes | `decision: "block"`; TaskCompleted also `continue: false` + `stopReason` |
| TeammateIdle (§4.2) | yes | `continue: false` + `stopReason`; exit 2 keeps the teammate working |
| Notification (§4.2) | no | `terminalSequence` (verify) |
| PreToolUse (§4.3) | yes | `permissionDecision` allow/deny/ask/defer + reason, `updatedInput`, `additionalContext`; exit 2 + stderr also blocks |
| PermissionRequest (§4.3) | via JSON | `hookSpecificOutput.decision {behavior: allow\|deny, updatedInput, updatedPermissions, message}`, `interrupt`; exit 2 ignored |
| PermissionDenied (§4.3) | no | `hookSpecificOutput.retry`; reference lists `reason`/`denial_reason` ambiguously — verify live |
| PostToolUse (§4.3) | feedback only | `decision: "block"` + reason, `additionalContext`, `classifierContext` (≤ 2000 chars), `updatedToolOutput` |
| PostToolUseFailure (§4.3) | no | `additionalContext` |
| PostToolBatch (§4.3) | yes | `additionalContext`, `decision: "block"`, `continue: false` |
| PreCompact (§4.4) | yes | `decision: "block"` (blocking auto-compact skips the compact) |
| PreModelSwitch (§4.4) | yes | `permissionDecision` + reason; exit 2 or timeout also blocks the switch |
| PostModelSwitch (§4.4) | no | `additionalContext`, or stdout rides the next request |
| Elicitation / ElicitationResult (§4.4) | yes | `hookSpecificOutput {action: accept\|decline\|cancel, content}`; exit 2 denies/declines silently |
| WorktreeCreate (§4.4) | yes | absolute path as the LAST non-empty stdout line; any non-zero fails creation |
| WorktreeRemove (§4.4) | no | none; non-zero fails only if the dir still exists |

Universal stdout fields (§7.1) pass through any handler: `continue`,
`stopReason`, `suppressOutput`, `systemMessage`. `additionalContext` must be
nested under `hookSpecificOutput` — a top-level copy is silently ignored
(§7.3). Output caps: 10,000 chars for `additionalContext` / `systemMessage` /
stdout.

## The setup CLI (standalone mode)

Plugins load `hooks/hooks.json` themselves. Without the plugin system,
`hookd install` merges the same all-events block into a settings file:

- Default target: `./.claude/settings.local.json` **in the cwd** — the default refuses to resolve into `~/.claude`; an explicit `--settings` for home is honored but warned.
- Dry run by default: prints the merged JSON. `--write` writes and backs up first (`<path>.bak.<timestamp>` — timestamped to microseconds so same-second writes never clobber a backup).
- Never removes existing hooks; idempotent — an event whose entries already contain this hookd's command is skipped, so re-running adds nothing.
- `uninstall` removes only entries whose command is this hookd (`<abs>/bin/hookd`, the `.sh` shim, or any `<somewhere>/bin/hookd`), prunes emptied event keys, and never touches foreign entries.
- Verify with `/hooks` (§10); settings hooks reload on file change, plugin hooks after `/reload-plugins` (§1).

## Testing

- `hookd test <Event> [--fixture FILE]` dispatches one payload and pretty-prints stdout / stderr / exit code — the fastest loop while writing a handler.
- The scaffold ships one fixture per event under `tests/fixtures/` built from the reference's stdin fields, plus a stdlib unittest suite: every fixture exits 0 with empty-or-JSON stdout, the three shipped overrides behave as documented, unknown events exit 0, malformed stdin fails open (and closed under `HOOKD_FAIL_CLOSED=1`), install is idempotent + dry-run-safe, uninstall round-trips, and the log redaction provably masks secrets.
- Test hooks run against fresh temp `HOME`/`XDG_CONFIG_HOME` with `CLAUDE_PLUGIN_ROOT` scrubbed — never against the developer's real `~/.claude`.
- End-to-end: `claude --debug-file <path>`, then check the log for hook firings; `/hooks` confirms registration (§10).

## Security

- **Fail open is the default, on purpose** (§11): a classic hook that fails, times out, or crashes is fail-open for everything except exit 2 and PreModelSwitch timeouts. A dispatcher inherits that and makes it uniform. If you need a guard that fails *closed*, do it explicitly per event inside the handler (catch, then `block()`), never by flipping global behavior.
- **Redaction**: `HOOKD_LOG` lines never carry full `tool_input` or `prompt`; values under keys matching `token|secret|password|key|auth|credential` are replaced, `key=value`-shaped secrets in strings are scrubbed, everything truncated. Assume prompts and tool inputs contain secrets until proven otherwise.
- **Never auto-write `~/.claude`**: the install default is project-local, refuses the home path, and always backs up before writing.
- **Uniqueness of policy**: hooks are namespaced nowhere (§1) — a hook registered in settings AND in a plugin runs twice. After `hookd install`, remove the plugin registration (or vice versa) or accept double-fire.
- Review the three example handlers before shipping anything copied from this scaffold — they are demos, not policy.

## Extending when Claude Code adds events

1. Add the event to the `EVENTS` registry in `bin/hookd` with its reference section, matcher, timeout, fields, and output contract — transcribed, never invented.
2. Add a fixture under `tests/fixtures/` and a row to the docs.
3. Regenerate `hooks/hooks.json` from `build_hooks_config` (the scaffold's tests assert registry ↔ hooks.json ↔ fixtures equality, so drift fails CI).
4. Until then, an unregistered event is already safe: unknown `hook_event_name` → stderr note + exit 0. Registering it is an upgrade, not a fix.
