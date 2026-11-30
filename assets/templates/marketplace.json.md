# Template: marketplace.json

Location: `<root>/.claude-plugin/marketplace.json`. Remove `//` comments before use. Verified against Claude Code 2.1.292 (2026-10-07). Reference: [../../references/marketplaces-and-distribution.md](../../references/marketplaces-and-distribution.md).

```jsonc
{
  "$schema": "https://anthropic.com/claude-code/marketplace.schema.json",
  "name": "my-marketplace",              // REQUIRED. letters, digits, . _ -; start alphanumeric. Not reserved (no claudeai- prefix, no official names).
  "owner": { "name": "My Team", "email": "team@example.com", "url": "https://example.com" },  // REQUIRED; name required inside
  "description": "What this catalog is.",
  "metadata": {
    "description": "Longer description",
    "version": "1.0.0",
    "pluginRoot": "./plugins"            // v2.1.239+: bare source names resolve under this
  },
  "forceRemoveDeletedPlugins": false,    // true uninstalls plugins removed from this file
  "renames": { "old-name": "new-name" }, // append-only; null value = removed with no successor
  "plugins": [                           // REQUIRED
    {
      "name": "my-plugin",               // REQUIRED. Must equal the plugin's manifest name.
      "source": "./plugins/my-plugin",   // REQUIRED. String = relative path from this marketplace root. Or an object, below.
      "description": "One sentence.",
      "version": "1.0.0",                // optional; plugin.json version wins. Set in ONE place.
      "category": "workflow",
      "tags": ["tag"],
      "strict": true,                    // default true: entry fields are APPENDED to plugin.json. false: any overlap is a conflict.
      "defaultEnabled": true,
      "displayName": "My Plugin"
    },
    { "name": "from-github",   "source": { "source": "github", "repo": "owner/repo", "ref": "v1.0.0", "sha": "<40-hex>" } },
    { "name": "from-git-url",  "source": { "source": "url", "url": "https://git.example.com/org/repo.git", "ref": "main", "sha": "<40-hex>" } },
    { "name": "from-subdir",   "source": { "source": "git-subdir", "url": "owner/monorepo", "path": "plugins/x", "ref": "main", "sha": "<40-hex>" } },
    { "name": "from-npm",      "source": { "source": "npm", "package": "@org/plugin", "version": "1.2.3", "registry": "https://registry.npmjs.org" } },
    { "name": "from-archive",  "source": { "source": "archive", "url": "https://dl.example.com/p-1.0.0.zip", "sha256": "<64-hex>" } },
    { "name": "from-command",  "source": { "source": "command", "command": "./fetch.sh", "timeout": 60, "mode": "copy" } }
  ]
}
```

(The source discriminator key `source` inside the source object follows the marketplace-add source shape. Confirm with `claude plugin validate . --strict`.)

## One-file "your repo is a marketplace"

```json
{
  "name": "my-marketplace",
  "owner": { "name": "My Team" },
  "plugins": [{ "name": "my-plugin", "source": "./" }]
}
```

Place it at `.claude-plugin/marketplace.json` in the plugin repo, with a `.claude-plugin/plugin.json` named `my-plugin`.

## Users and teams

```bash
claude plugin marketplace add owner/repo
claude plugin install my-plugin@my-marketplace
```

Team auto-register in `.claude/settings.json`:

```json
{
  "extraKnownMarketplaces": {
    "my-marketplace": {
      "source": { "source": "github", "repo": "owner/repo", "ref": "main" },
      "autoUpdate": true
    }
  },
  "enabledPlugins": { "my-plugin@my-marketplace": true }
}
```

## Checks

- [ ] Entry `name` equals manifest `name`.
- [ ] `version` set in at most one place.
- [ ] External sources carry `sha` or `sha256`.
- [ ] `claude plugin validate . --strict` passes, and each plugin dir passes too.
- [ ] Relative sources are not used if the marketplace is hosted as a bare URL.
