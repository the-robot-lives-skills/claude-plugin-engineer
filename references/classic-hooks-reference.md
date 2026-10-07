# Classic Hooks Reference

Every settings-style hook event: trigger, matcher, stdin JSON, exit-code semantics, JSON output, handler types, timeouts, and the mod equivalent.

Docs: https://code.claude.com/docs/en/hooks , https://code.claude.com/docs/en/hooks-guide , https://code.claude.com/docs/en/plugins/components , https://code.claude.com/docs/en/plugins/mods/events

Verified against Claude Code 2.1.292 (2026-10-07). Field lists were summarizer-extracted from the docs; "(verify)" marks uncertain items. Confirm with `claude --debug-file <path>` after first load.

## 1. File shape

`hooks/hooks.json` REQUIRES the top-level `"hooks"` wrapper. A bare event map fails to load. The manifest `hooks` key takes the bare event map (no wrapper) or a path to a wrapped `.json` file. Both sources are merged.

```json
{
  "description": "Guards for this plugin",
  "hooks": {
    "PreToolUse": [
      {
        "matcher": "Bash",
        "hooks": [
          {
            "type": "command",
            "command": "\"${CLAUDE_PLUGIN_ROOT}/scripts/guard.sh\"",
            "timeout": 10
          }
        ]
      }
    ]
  }
}
```

| Fact | Detail |
|---|---|
| Registration | Plugin hooks register at plugin load and fire regardless of skill use. |
| Namespacing | None. A hook duplicated in settings and in a plugin runs twice. |
| Reload | `/reload-plugins` after editing. Settings hooks reload on settings file change. |
| Mods | `hooks/hooks.json` may also hold `"modules": ["./register.js"]` (exactly one path). See [mods-overview.md](mods-overview.md). |
| Frontmatter hooks | Skills and subagents may carry `hooks` in frontmatter. Skill hooks stay active for the rest of the session once invoked. Subagent `Stop` becomes `SubagentStop`. Plugin-shipped agents cannot. |

## 2. Matchers

| Matcher value | Meaning |
|---|---|
| `"*"`, empty, or omitted | All. (Exception: FileChanged, see its row.) |
| Only `[A-Za-z0-9_- ,\|]` characters | Exact name, or `A\|B` list. |
| Any other character | JavaScript regex, unanchored. |

| Event family | What the matcher tests |
|---|---|
| Tool events | Tool name. MCP tools: `mcp__server__.*`. Plugin server tools: `mcp__plugin_<plugin>_<server>__<tool>`. |
| SessionStart | `startup`, `resume`, `clear`, `compact`, `fork`. |
| Setup | `init`, `maintenance`. |
| SessionEnd | `clear`, `resume`, `logout`, `prompt_input_exit`, `other`. |
| PreCompact / PostCompact | `manual`, `auto`. |
| Notification | `notification_type` (see section 4). |
| StopFailure | error type, e.g. `rate_limit`, `authentication_failed`, `server_error`. |
| SubagentStart / SubagentStop | agent type. |
| UserPromptExpansion | command name. |
| PreModelSwitch / PostModelSwitch | canonical target model name or regex. Runs for all hooks if the canonical name is unknown, so check `to_model`. |
| Elicitation / ElicitationResult | MCP server name. |
| FileChanged | `\|`-separated literal filenames AND regex on basename. Omitted matcher matches all watched files without adding to the watch list. A `"*"` matcher registers a literal file named `*`. |
| UserPromptSubmit, Stop, others without a target | No matcher. |

The `if` field on a handler (tool events only) filters further with a permission-rule pattern such as `Bash(git *)` or `Edit(*.ts)`.

## 3. Handler types

| Type | Key fields | Notes |
|---|---|---|
| `command` | `command`, `args`, `async`, `asyncRewake`, `shell` | Gets stdin JSON. `args` present = exec form (no shell, PATH lookup). Absent = `sh -c` / Git Bash / PowerShell. |
| `http` | `url`, `headers`, `allowedEnvVars` | POST. `$VAR` in headers interpolated only for names in `allowedEnvVars`. Non-2xx is a non-blocking error. To block, return 2xx JSON with decision fields. |
| `mcp_tool` | `server` (bare or `plugin:<plugin>:<server>`), tool + input | Skipped for SessionStart/Setup at launch. |
| `prompt` | `prompt` (with `$ARGUMENTS`), `model`, `timeout`, `continueOnBlock` | Model must reply `{"ok": true\|false, "reason": "...", "impossible": true\|false}`. |
| `agent` (experimental) | `prompt`, `timeout` | Subagent with Read/Grep/Glob, up to 50 turns, replies `{ok, reason}`. No `continueOnBlock`, no `impossible`. |

Common handler fields: `type`, `if`, `timeout`, `statusMessage`, `once` (skills only).

Type support by event:

| Types allowed | Events |
|---|---|
| All five | PermissionDenied, PostToolBatch, PostToolUse, PostToolUseFailure, PreToolUse, Stop, SubagentStop, TaskCompleted, TaskCreated, TeammateIdle, UserPromptExpansion, UserPromptSubmit |
| command, http, mcp_tool, prompt | PermissionRequest |
| command, http, mcp_tool | ConfigChange, CwdChanged, DirectoryAdded, Elicitation, ElicitationResult, FileChanged, InstructionsLoaded, MessageDisplay, Notification, PostCompact, PostModelSwitch, PreCompact, PreModelSwitch, SessionEnd, StopFailure, SubagentStart |
| command, http | WorktreeCreate, WorktreeRemove (verify; one fetch listed mcp_tool too) |
| command, mcp_tool | SessionStart, Setup |

### 3.1 Timeouts

| Handler / event | Default |
|---|---|
| command (general) | 600 s |
| UserPromptSubmit, PreModelSwitch, PostModelSwitch | 30 s |
| MessageDisplay | 10 s |
| prompt | 30 s |
| agent | 60 s |
| DirectoryAdded | 600 s, background |
| SessionEnd | Shared 1.5 s budget raised to the highest per-hook `timeout` (max 60 s). Plugin hook timeouts do NOT raise it. `CLAUDE_CODE_SESSIONEND_HOOKS_TIMEOUT_MS` sets the budget (v2.1.268+). |

A PreModelSwitch timeout BLOCKS the switch (unlike PreToolUse).

### 3.2 Async hooks

`"async": true` on `type: "command"` only. Cannot block (decision, permissionDecision, continue ignored). `additionalContext` / `systemMessage` reach Claude on the next turn. No timeout enforced once running, except for `asyncRewake`. `asyncRewake` exiting 2 wakes Claude even when idle. Killed at teardown in `-p`. `classifierContext` only from sync hooks.

## 4. Events

Columns: mod equivalent is the native mod event, or `classic.<Event>` which receives exactly what the settings hook gets on stdin. Every event below is reachable as `classic.<Event>` from a mod (see [mods-event-catalog.md](mods-event-catalog.md)).

### 4.1 Session lifecycle

| Event | Trigger | Matcher | Extra stdin fields | Can block | Output | Mod equivalent |
|---|---|---|---|---|---|---|
| `SessionStart` | session begins/resumes/clears/compacts | source | `source`, `model`, `agent_type`, `session_title`, `directories` | no (non-zero exit ignored) | `hookSpecificOutput.additionalContext`, `initialUserMessage`, `sessionTitle`, `watchPaths`, `reloadSkills`. Plain stdout also becomes context. | `session.start` / `classic.SessionStart` |
| `Setup` | `--init` / maintenance | init, maintenance | (verify) | no | `CLAUDE_ENV_FILE` writable | `classic.Setup` |
| `InstructionsLoaded` | a CLAUDE.md / rules file loads | none | `file_path`, `memory_type`, `load_reason` (session_start, nested_traversal, path_glob_match, include, compact), `globs`, `trigger_file_path`, `parent_file_path` | no | none | `classic.InstructionsLoaded` |
| `ConfigChange` | a settings/skills file changes | source | `source` (user_settings, project_settings, local_settings, policy_settings, skills), `file_path?` | yes (not `policy_settings`) | `decision: "block"` + `reason`; exit 2 | `config.set` / `classic.ConfigChange` |
| `CwdChanged` | working directory changes | none | `old_cwd`, `new_cwd` | no | `watchPaths`, `systemMessage`; `CLAUDE_ENV_FILE` writable | `classic.CwdChanged` |
| `FileChanged` | a watched file changes | filenames | `file_path`, `event` (change, add, unlink) | no | `watchPaths` replaces the dynamic list; `CLAUDE_ENV_FILE` writable | `classic.FileChanged` |
| `DirectoryAdded` | directory added to session | none | `directory`, `source` (slash_command, register_repo_root) | no | none | `classic.DirectoryAdded` |
| `SessionEnd` | session ends | reason | `reason` | no | none | `session.end` / `classic.SessionEnd` |

### 4.2 Turn lifecycle

| Event | Trigger | Matcher | Extra stdin fields | Can block | Output | Mod equivalent |
|---|---|---|---|---|---|---|
| `UserPromptSubmit` | user submits a prompt | none | `prompt` (digest 1 also lists `prompt_text`, `is_edit`; verify), expanded paste text | yes (exit 2, or decision) | `decision: "block"` + `reason`; `hookSpecificOutput.additionalContext`, `sessionTitle`, `suppressOriginalPrompt`. Plain stdout becomes context. | `prompt.submit` (native) / `classic.UserPromptSubmit` |
| `UserPromptExpansion` | slash command or MCP prompt expands | command name | `expansion_type` (slash_command, mcp_prompt), `command_name`, `command_args`, `command_source`, `prompt` | yes | `decision: "block"`, `reason`, `additionalContext` | `command.run` / `classic.UserPromptExpansion` |
| `MessageDisplay` | message streams to screen | none | `turn_id`, `message_id`, `index`, `final`, `delta` | no | `hookSpecificOutput.displayContent` (screen only, transcript unchanged) | `ui.render` (AssistantMessage) / `classic.MessageDisplay` |
| `Stop` | Claude finishes responding | none | `stop_hook_active`, `last_assistant_message`, `background_tasks[]`, `session_crons[]` | yes | `decision: "block"` + `reason`; `additionalContext` | `turn.complete` / `classic.Stop` |
| `StopFailure` | turn ends on API error | error type | `error` (rate_limit, overloaded, authentication_failed, oauth_org_not_allowed, account_on_hold, billing_error, invalid_request, model_not_found, server_error, max_output_tokens, cloud_credential_error, unknown), `error_details`, `last_assistant_message` | no (logging only) | none | `classic.StopFailure` |
| `SubagentStart` | subagent spawns | agent type | `agent_id`, `agent_type` | no | `additionalContext` | `agent.spawn` / `classic.SubagentStart` |
| `SubagentStop` | subagent finishes | agent type | Stop fields plus `agent_id`, `agent_type`, `agent_transcript_path` | yes | same as Stop | `classic.SubagentStop` |
| `TaskCreated` | task created | none | `task_id`, `task_subject`, `task_description?`, `teammate_name?`, `team_name?` | yes | `decision: "block"` + `reason` | `classic.TaskCreated` |
| `TaskCompleted` | task completed | none | same as TaskCreated | yes (exit 2 gives feedback) | `continue: false` + `stopReason` also works | `classic.TaskCompleted` |
| `TeammateIdle` | teammate goes idle | none | `teammate_name`, `team_name` | yes (exit 2 keeps teammate working) | `continue: false` + `stopReason` | `classic.TeammateIdle` |
| `Notification` | Claude emits a notification | notification_type | `message`, `title?`, `notification_type` (permission_prompt, idle_prompt, auth_success, elicitation_dialog, elicitation_url_dialog, elicitation_complete, elicitation_response, agent_needs_input, agent_completed, quota_auto_resume_fired, quota_auto_resume_stale, quota_auto_resume_disabled) | no | `terminalSequence` allowed | `classic.Notification` |

Stop notes: at most 8 consecutive blocks with no tool call (override `CLAUDE_CODE_STOP_HOOK_BLOCK_CAP`). Check `stop_hook_active` to avoid loops. Stop does not fire on user interrupt; an API error fires StopFailure.

### 4.3 Tool events

| Event | Trigger | Matcher | Extra stdin fields | Can block | Output | Mod equivalent |
|---|---|---|---|---|---|---|
| `PreToolUse` | before a tool runs (before any permission-mode check) | tool name | `tool_name`, `tool_input`, `tool_use_id`, `mcp_server {name, source}` | yes (exit 2, or decision) | `hookSpecificOutput.permissionDecision` (allow, deny, ask, defer; defer only in `-p`), `permissionDecisionReason`, `updatedInput`, `additionalContext` | `tool.call` / `tool.check` (native) / `classic.PreToolUse` |
| `PermissionRequest` | permission dialog about to show | tool name | `tool_name`, `tool_input`, `permission_suggestions`, `mcp_server` | via decision JSON (exit 2 ignored) | `hookSpecificOutput.decision {behavior: allow\|deny, updatedInput, updatedPermissions[], message}`, `interrupt` (deny) | `classic.PermissionRequest` |
| `PermissionDenied` | auto-mode classifier denies | tool name | `reason` / `denial_reason` | no | `hookSpecificOutput.retry: true\|false` (prompt/agent hooks cannot set it) | `classic.PermissionDenied` |
| `PostToolUse` | after a tool succeeds | tool name | PreToolUse fields plus `tool_response`, `duration_ms` | feedback only | `decision: "block"` + `reason`, `additionalContext`, `classifierContext` (<= 2000 chars, sync only), `updatedToolOutput`, `updatedMCPToolOutput` | `tool.call` (await `next`) / `classic.PostToolUse` |
| `PostToolUseFailure` | after a tool fails | tool name | `error`, `is_interrupt`, `duration_ms` | no | `additionalContext` | `classic.PostToolUseFailure` |
| `PostToolBatch` | after a parallel batch | tool name | `tool_calls[{tool_name, tool_input, tool_use_id, tool_response}]` | yes | `additionalContext`, `decision: "block"`, `continue: false` stops the loop | `classic.PostToolBatch` |

PreToolUse input shapes by tool:

| Tool | `tool_input` |
|---|---|
| Bash / PowerShell | `command`, `description`, `timeout`, `run_in_background` |
| Write | `file_path`, `content` |
| Edit | `file_path`, `old_string`, `new_string`, `replace_all` |
| Read | `file_path`, `offset`, `limit` |
| Glob | `pattern`, `path` |
| Grep | `pattern`, `path`, `glob`, `output_mode`, `-i`, `multiline` |
| WebFetch | `url`, `prompt` |
| WebSearch | `query`, `allowed_domains`, `blocked_domains` |
| Agent | `prompt`, `description`, `subagent_type`, `model` |
| AskUserQuestion | `questions`, `answers` |
| ExitPlanMode | `plan`, `planFilePath`, `allowedPrompts` |

PreToolUse semantics:

- All matching hooks run in parallel to completion. A deny does not stop sibling side effects.
- Precedence across hooks: deny > defer > ask > allow.
- `allow` skips the prompt, but deny/ask rules, MCP `requiresUserInteraction` tools, and org-`ask` connector tools still prompt.
- Fires before any permission-mode check, so deny blocks even under `bypassPermissions`.
- Several `updatedInput` results: the last to finish wins (non-deterministic). Avoid rewriting from multiple hooks.

### 4.4 Context, model, and elicitation events

| Event | Trigger | Matcher | Extra stdin fields | Can block | Output | Mod equivalent |
|---|---|---|---|---|---|---|
| `PreCompact` | before compaction | manual, auto | `trigger`, `custom_instructions` (null for auto) | yes (exit 2 or decision; blocking auto-compact skips it) | `decision: "block"` | `session.compact` / `classic.PreCompact` |
| `PostCompact` | after compaction | manual, auto | `trigger`, `compact_summary` | no | none | `classic.PostCompact` |
| `PreModelSwitch` (v2.1.251+) | before a model switch | target model | `from_model`, `to_model`, `requested_model\|null`, `source` (command, picker, sdk), `context_tokens`, `prompt_cache_warm`, `cache_ttl` (5m, 1h), `estimated_cache_write_usd`, `pricing` | yes (exit 2, `decision: "block"`, or `permissionDecision`; `ask` only prompts for interactive `/model`) | `hookSpecificOutput.permissionDecision` allow/deny/ask + reason. Precedence deny > ask > allow. Not fired for automatic fallback/resume. | `classic.PreModelSwitch` |
| `PostModelSwitch` | after a model switch | target model | same fields; `source` also `auto`, `resume` | no | `additionalContext` or stdout rides the next request | `classic.PostModelSwitch` |
| `Elicitation` | MCP server asks for input | server name | `mcp_server_name`, `message`, `mode` (form, url), `url?`, `elicitation_id?`, `requested_schema` | yes (exit 2 denies silently) | `hookSpecificOutput {hookEventName: "Elicitation", action: accept\|decline\|cancel, content}` | `classic.Elicitation` |
| `ElicitationResult` | user answered an elicitation | server name | `mcp_server_name`, `action`, `mode`, `elicitation_id`, `content` | exit 2 becomes decline | same shape overrides the response | `classic.ElicitationResult` |
| `WorktreeCreate` | worktree being created | none | `name` (slug) | any failure fails creation | command hook prints the absolute path as the LAST non-empty stdout line; http returns `hookSpecificOutput.worktreePath`. Paths with `.`/`..` or through symlinks below the repo root are refused (v2.1.216+). `.worktreeinclude` is NOT processed. | `classic.WorktreeCreate` |
| `WorktreeRemove` | worktree being removed | none | `worktree_path` | non-zero fails only if the dir still exists | none | `classic.WorktreeRemove` |

## 5. Common stdin JSON

| Field | Notes |
|---|---|
| `session_id` | |
| `prompt_id` | |
| `transcript_path` | |
| `cwd` | |
| `scratchpad_dir` | |
| `permission_mode` | `default`, `plan`, `acceptEdits`, `auto`, `dontAsk`, `bypassPermissions`, `manual` |
| `effort.level` | |
| `hook_event_name` | |
| `agent_id`, `agent_type` | When inside a subagent. |

Test a script by hand:

```bash
echo '{"tool_name":"Bash","tool_input":{"command":"git push --force origin main"}}' | ./hook.sh; echo $?
```

## 6. Exit codes

| Exit | Meaning |
|---|---|
| 0 | Success. Stdout JSON is parsed. Plain stdout goes to the debug log, except UserPromptSubmit, SessionStart, PostModelSwitch where it becomes context. |
| 2 | Blocking error on events that can block. Stderr is the reason. On PostToolUse, Notification and similar it only shows stderr. PermissionRequest ignores exit 2 (use decision JSON). Some events surface no message (ConfigChange, Elicitation*). |
| other | Non-blocking error, UNLESS stdout is a valid JSON object that passes the schema (then the JSON alone decides and the exit code is ignored). |

- Per-event exception: WorktreeCreate fails on any non-zero exit.
- Do not mix exit 2 and JSON output.
- Shell profile `echo` output before the JSON makes stdout plain text and silently drops decisions. Guard profile output with `[[ $- == *i* ]]`.
- Misplaced fields (for example `permissionDecision` at the top level) are ignored. The debug log shows `Hook JSON output had unrecognized keys`.

## 7. JSON output fields

Return on stdout with exit 0.

### 7.1 Universal

| Field | Effect |
|---|---|
| `continue` | `false` stops Claude entirely. |
| `stopReason` | Shown to the user when `continue` is false. |
| `suppressOutput` | Hide hook stdout from the transcript (named in the task brief; verify it in current docs, it was not in either digest). |
| `systemMessage` | Warning shown to the user. |
| `terminalSequence` | Raw terminal sequence (verify allowed events; documented for Notification). |

### 7.2 Top-level decision

`decision: "block"` + `reason` for UserPromptSubmit, UserPromptExpansion, Stop, SubagentStop, PostToolUse, PostToolUseFailure (feedback), ConfigChange, PreCompact, TaskCompleted, TaskCreated, PostToolBatch.

### 7.3 hookSpecificOutput

Must include `hookEventName`. `additionalContext` MUST be nested here; a top-level `additionalContext` is silently ignored.

| Event | Fields |
|---|---|
| PreToolUse | `permissionDecision`, `permissionDecisionReason`, `updatedInput`, `additionalContext` |
| PermissionRequest | `decision {behavior, updatedInput, updatedPermissions, message}`, `interrupt` |
| PermissionDenied | `retry` |
| PostToolUse / PostToolUseFailure | `updatedToolOutput`, `updatedMCPToolOutput`, `additionalContext`, `classifierContext` |
| UserPromptSubmit | `additionalContext`, `sessionTitle`, `suppressOriginalPrompt` |
| SessionStart | `additionalContext`, `initialUserMessage`, `sessionTitle`, `watchPaths`, `reloadSkills` |
| Stop / SubagentStop / SubagentStart / PostModelSwitch | `additionalContext` |
| Elicitation / ElicitationResult | `action`, `content` |
| MessageDisplay | `displayContent` |
| WorktreeCreate | `worktreePath` |
| PreModelSwitch | `permissionDecision` |

Caps: `additionalContext`, `systemMessage`, and stdout are limited to 10,000 chars (overflow is saved to a file). Hook output `<system-reminder>` tags are escaped (2.1.288+).

### 7.4 Examples

Deny a tool call:

```json
{
  "hookSpecificOutput": {
    "hookEventName": "PreToolUse",
    "permissionDecision": "deny",
    "permissionDecisionReason": "Force pushes are blocked by repo-conventions."
  }
}
```

Rewrite input and add context:

```json
{
  "hookSpecificOutput": {
    "hookEventName": "PreToolUse",
    "permissionDecision": "allow",
    "updatedInput": { "command": "git push --force-with-lease origin main" },
    "additionalContext": "Rewrote --force to --force-with-lease."
  }
}
```

Block a Stop until tests run:

```json
{ "decision": "block", "reason": "Run the test suite before finishing." }
```

## 8. Prompt hook outcomes on `ok: false`

| Event | Effect |
|---|---|
| Stop, SubagentStop | Reason fed to Claude, which continues (unless `impossible: true`, then it stops). |
| PreToolUse | Denies. By default ends the turn with a warning. `continueOnBlock: true` returns the reason as a tool error. |
| PostToolUse | Ends the turn by default. `continueOnBlock` continues. |
| PostToolBatch, UserPromptSubmit, UserPromptExpansion | End the turn with a warning. |
| PostToolUseFailure, TaskCreated | Reason returned as a tool error. |
| TaskCompleted | Tool error (teammate-stop case behaves like TeammateIdle). |
| TeammateIdle | Stops the teammate. `continueOnBlock` keeps it working. |
| PermissionRequest, PermissionDenied | No effect. |

Agent hooks behave like a prompt hook with `continueOnBlock: true` on `ok: false`.

## 9. Environment in hooks

`CLAUDE_PROJECT_DIR`, `CLAUDE_PLUGIN_ROOT`, `CLAUDE_PLUGIN_DATA`, `CLAUDE_PLUGIN_OPTION_<KEY>`, `CLAUDE_ENV_FILE` (SessionStart, Setup, CwdChanged, FileChanged), `CLAUDE_EFFORT`, `CLAUDE_CODE_REMOTE`.

PowerShell: set `"shell": "powershell"`. Claude Code rewrites the three path variables to `${env:NAME}`. Do not use a bare `$CLAUDE_PROJECT_DIR`.

## 10. Debugging

| Tool | Use |
|---|---|
| `claude --debug-file <path>` or `claude --debug` | Debug log (default `~/.claude/debug/<session>.txt`). |
| `/debug` | Enable logging mid-session. |
| `CLAUDE_CODE_DEBUG_LOG_LEVEL=verbose` | Matcher counts. |
| Ctrl+O | Transcript shows `<hook> hook error` notices. |
| `/hooks` | Lists configured hooks. Shows `Only hooks from managed settings run here` under `allowManagedHooksOnly`. |
| `claude plugin validate ./p --strict` | Static checks on the manifest and referenced hook files. |

A hook that exits 0 and prints nothing is invisible. Confirm firing in the debug log.

## 11. Classic hooks versus mods

| Choose | When |
|---|---|
| Classic hook (this file) | Deterministic guard or automation, shell script, works everywhere, simple review. |
| Mod `classic.<Event>` | You want the same event in a function hook with `next` middleware. `e` equals the stdin JSON. Result is a subset of the JSON output (`block`, `preventContinuation`, `stopReason`, per-event fields). |
| Mod native event | `tool.call`, `tool.check`, `prompt.submit` give richer envelopes, rewrite/answer semantics, and `$` APIs. Always pair a gating hook with `.catch` (a failing guard is skipped, fail-open). |

A classic hook that fails (non-blocking error, timeout, crash) is also fail-open for everything except exit 2 and PreModelSwitch timeouts. See [security-and-org-policy.md](security-and-org-policy.md).
