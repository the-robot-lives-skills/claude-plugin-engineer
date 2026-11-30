# Claude Plugin Engineer — Project Tracker

Per-plugin progress tracker. Copy into the plugin project and fill in.

## Plugin Metadata

- **Name**: ___
- **Shape**: classic / mod / both
- **Target Date**: ___
- **Claude Code version tested**: ___ (verified baseline: 2.1.292, 2026-10-07)
- **Status**: Brief / Shape / Scaffold / Validate / Publish

## Phase Checklist

| Phase | Status | Started | Completed | Notes |
|-------|--------|---------|-----------|-------|
| Brief (worksheet Parts 1-3) | ☐ Not Started | — | — | |
| Shape (decision guide) | ☐ Not Started | — | — | |
| Scaffold (playbook A or B) | ☐ Not Started | — | — | |
| Validate (playbook D) | ☐ Not Started | — | — | |
| Publish (playbook E) | ☐ Not Started | — | — | |

## File Tracker

| File | Status | Priority | Notes |
|------|--------|----------|-------|
| .claude-plugin/plugin.json | ☐ | Critical | |
| skills/___/SKILL.md | ☐ | High | |
| agents/___.md | ☐ | Medium | |
| hooks/hooks.json | ☐ | High | `hooks` wrapper and/or `modules` |
| hooks/register.tsx | ☐ | High | mods only |
| types/index.d.ts | ☐ | Medium | only if `$.state` or a new `$` noun |
| tests/___.test.ts | ☐ | High | mods only |
| .mcp.json | ☐ | Medium | |
| evals/___/prompt.md | ☐ | Medium | |
| .claude-plugin/marketplace.json | ☐ | High | publish phase |
| README.md (install line, tested version) | ☐ | High | |

## Gate Log

| Date | Gate | Command | Result | Notes |
|------|------|---------|--------|-------|
| — | validate --strict | `claude plugin validate ./<p> --strict` | — | |
| — | tsc | `tsc -p ./<p>` | — | |
| — | test | `claude plugin test ./<p>` | — | |
| — | eval | `claude plugin eval ./<p> --trust-plugin` | — | cost: ___ |
| — | footprint | `claude plugin details <name>` | — | |

## Quality Audit Log

| Date | Score | Review checklist items failed | Decision | Notes |
|------|-------|-------------------------------|----------|-------|
| — | — | — | — | — |

## Decisions & Trade-offs

| Date | Decision | Rationale |
|------|----------|-----------|
| — | Shape chosen | ___ |
| — | Version policy (pinned vs commit-tracked) | ___ |
| — | Dev loop (`--plugin-dir`, not dev-mods) | ___ |
