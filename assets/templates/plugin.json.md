# Template: plugin.json

Annotated, fillable. Remove every `//` comment (JSON has none). Only `name` is required. Verified against Claude Code 2.1.292 (2026-10-07). Schema table: [../../references/plugin-anatomy.md](../../references/plugin-anatomy.md).

## Minimal

```json
{
  "name": "my-plugin"
}
```

## Full classic variant

```jsonc
{
  "$schema": "<schema URL>",             // optional, editor autocomplete only. The docs do not give a plugin.json URL in the research digest (verify).
  "name": "my-plugin",                    // REQUIRED. kebab-case. Never rename after publish. Not claude-/anthropic-/anthropics-/cc-plugin- prefixed.
  "displayName": "My Plugin",             // UI label. Marketplace entry value wins.
  "version": "0.1.0",                     // Setting this PINS users until you bump it. Omit to track commit SHA. Set in ONE place only.
  "description": "One sentence.",
  "author": { "name": "You", "email": "you@example.com", "url": "https://example.com" },  // name required inside
  "homepage": "https://example.com/my-plugin",   // must parse as a URL
  "repository": "https://github.com/you/my-plugin",
  "license": "MIT",                       // SPDX
  "keywords": ["tag1", "tag2"],
  "defaultEnabled": true,                 // false = installed but off until enabled
  "dependencies": ["other-plugin", "tools@my-marketplace", { "name": "x", "marketplace": "my-marketplace", "version": "~1.2.0" }],

  // Components. Paths start with ./ and stay inside the plugin root.
  "skills": ["./extra-skills/"],          // ADDS to skills/
  "commands": ["./commands/", "./legacy/"],   // REPLACES commands/. List defaults explicitly.
  "agents": ["./agents/reviewer.md"],     // REPLACES agents/. .md files only.
  "outputStyles": ["./output-styles/"],   // REPLACES output-styles/
  "hooks": "./hooks/hooks.json",          // path (wrapped file), or an inline event map without the "hooks" wrapper. MERGED with hooks/hooks.json
  "mcpServers": "./.mcp.json",            // path, inline map, array, or .mcpb/.dxt bundle. MERGED with .mcp.json
  "lspServers": "./.lsp.json",            // MERGED with .lsp.json. Unknown keys are errors.

  "settings": { "agent": "my-plugin:reviewer" },   // only agent and subagentStatusLine apply (verify value format)

  "userConfig": {
    "api_token": {
      "type": "string",                   // string | number | boolean | directory | file
      "title": "API token",               // required
      "description": "Token for the API", // required
      "sensitive": true,                  // masked; secure credential store
      "required": true
    },
    "region": {
      "type": "string",
      "title": "Region",
      "description": "Deployment region",
      "options": ["us", "eu"],            // string picker, v2.1.271+
      "default": "us"
    }
  },

  "experimental": {
    "evals": "./evals",                   // eval dir if not evals/
    "monitors": "./monitors/monitors.json",
    "themes": "./themes"
  }
}
```

Reference userConfig as `${user_config.api_token}` in `.mcp.json` env or exec-form hook `args`. Hooks also receive `CLAUDE_PLUGIN_OPTION_API_TOKEN`.

## Variant notes

| Plugin kind | Add |
|---|---|
| Skills only | Nothing. `skills/` loads by default. |
| Marketplace-listed | Make `name` equal the marketplace entry `name`. |
| Mod | `"types": "./types/index.d.ts"` and a `hooks/hooks.json` with `"modules": ["./register.tsx"]`. See the mods templates. |
| Org mod | Loaded from a local absolute directory marketplace. See [../../references/security-and-org-policy.md](../../references/security-and-org-policy.md). |

## Gotchas

- Unknown top-level keys are stripped with a warning. Unknown keys inside `userConfig` options, `channels`, `lspServers`, or `monitors` are ERRORS and the plugin will not load.
- A bad `homepage` URL stops the plugin loading.
- Do not set `version` in both plugin.json and the marketplace entry. plugin.json wins silently.
