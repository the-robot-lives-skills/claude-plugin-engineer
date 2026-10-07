# Template: eval case

Layout, frontmatter, and graders for `claude plugin eval`. Verified against Claude Code 2.1.292 (2026-10-07). Reference: [../../references/cli-and-evals.md](../../references/cli-and-evals.md). Quick scaffold: `claude plugin eval init --bare <case>`.

## Layout

```
evals/
└── <case>/
    ├── prompt.md              # frontmatter + the prompt body (sent verbatim)
    ├── case.yaml              # optional (schema_version "1.1" + name)
    └── graders/
        ├── <name>.md          # one grader per file
        └── ...
```

Add `evals/results/` to `.gitignore`.

## prompt.md

Unknown frontmatter keys are errors.

```markdown
---
schema_version: "1.1"
name: my-case                 # unique, kebab-case
description: What behavior this proves.
tags: [smoke]
plugins: ["../.."]            # path to the plugin under test, relative to this case
runs: 3                       # 1-50, default 3
expected_outcome: Short statement of the pass condition.
model: sonnet                 # optional; pin in CI
max_turns: 10                 # default 10, max 200
timeout_seconds: 300          # default 300, max 3600
allowed_tools: ["Read", "Grep"]   # read-only unless you grant more; Bash runs in the OS sandbox
append_system_prompt: ""      # optional
env:                          # keys must match EVAL_[A-Z0-9_]*
  EVAL_FLAG: "1"
---

The exact prompt sent to Claude. Write it as a user would.
```

## Graders

Frontmatter: `type`, `weight` (default 1), `arm` (`with-only` | `both`). Six types. No custom-code graders.

### regex

```markdown
---
type: regex
pattern: "repo-conventions|force-with-lease"
flags: i
match: contains               # contains | not_contains | "count:N"
target: last_message          # last_message (default) | trace | files | {source: file, path: ...} | mock_calls
arm: with-only                # plugin-fired indicator under the default with-without ablation
---
```

### tool_used

```markdown
---
type: tool_used
tool: Skill
input_match: "repo-conventions"
min: 1
arm: with-only
---
```

### tool_order

```markdown
---
type: tool_order
before: Read
after: Edit
---
```

### file_exists

```markdown
---
type: file_exists
path: out/report.md
exists: true
---
```

### llm

PASS needs 2 of 3 judge votes. The body is the rubric.

```markdown
---
type: llm
criteria: One sentence stating the pass condition.
focus: last_message           # or trace | files
weight: 2
---

PASS when the answer names the branch format `<type>/<short-description>`.
FAIL when it invents a different format.
```

### baseline

```markdown
---
type: baseline
baseline_file: fixtures/expected.md
criteria: Output matches the baseline in structure and facts.
---
```

## Scoring

| Concept | Rule |
|---|---|
| Arms | With-plugin and without-plugin (default `--ablation with-without`). Report columns: `WITH`, `W/OUT`, `Δ`. |
| `with-only` graders | Indicators, excluded from the score in two-arm runs. |
| Case pass | Score >= `--threshold` (default 1.0). |
| Judge | Default `haiku`. Override with `--judge-model`. |

## Run

```bash
claude plugin eval . --allow-tools Bash --trust-plugin --threshold 0.8 \
  --json results.json --no-publish --max-cost-usd 10
```

Put the target before `--tag`, `--allow-tools`, `--json`. Exit codes: 0 pass, 1 fail, 2 partial, 130 interrupted, 143 terminated.

## Checks

- [ ] One behavior per case.
- [ ] At least one deterministic grader.
- [ ] At least one `arm: both` grader that measures the outcome.
- [ ] `runs` >= 3.
- [ ] No secrets in prompt or `env`.
- [ ] Tools beyond read-only are granted explicitly.
