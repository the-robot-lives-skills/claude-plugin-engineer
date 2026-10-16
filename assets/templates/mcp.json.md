# Template: .mcp.json (plugin MCP servers)

Location: `<plugin>/.mcp.json` at plugin root (with or without the `mcpServers` wrapper), or the manifest `mcpServers` key (merged with this file; later name wins). Remove `//` comments before use. Verified against Claude Code 2.1.292 (2026-10-07). References: [../../references/classic-components.md](../../references/classic-components.md) §4, [../../references/plugin-anatomy.md](../../references/plugin-anatomy.md) §4.

## Stdio local server (plugin-bundled script)

```jsonc
{
  "mcpServers": {
    "my-tools": {
      "command": "python3",                                  // looked up on PATH; runs on the user's machine
      "args": ["${CLAUDE_PLUGIN_ROOT}/servers/my-tools.py"], // exec form: no quoting needed
      "env": {
        "MY_TOOLS_DATA": "${CLAUDE_PLUGIN_DATA}",            // survives plugin updates; root does not
        "API_TOKEN": "${user_config.api_token}"              // from plugin.json userConfig, sensitive: true
      }
    }
  }
}
```

- `${CLAUDE_PLUGIN_ROOT}`, `${CLAUDE_PLUGIN_DATA}`, and `${user_config.KEY}` substitute in `command`, `args`, and `env` of stdio servers, and are exported as env vars to the server process.
- Never hardcode secrets here. Declare them in plugin.json `userConfig` with `sensitive: true` (masked, secure credential store) and reference `${user_config.KEY}`.
- Tool names become `mcp__plugin_<plugin>_<server>__<tool>`. Use the full name in permission rules, hook matchers, and eval `--allow-tools`; a matcher on the server name alone never fires.
- Stdio servers run on Claude Code and desktop Cowork, not claude.ai. For claude.ai reach, host the server remotely and use an https URL.
- A minimal runnable stdio stub lives in [../scaffolds/local-mcp/](../scaffolds/local-mcp/); production servers are **mcp-engineer** work.

## Remote server (http/sse)

The path-variable table documents substitution in MCP `url`, `headers`, and `headersHelper` for http/sse/ws servers. The exact entry shape is not shown in the researched docs — verify against current docs (https://code.claude.com/docs/en/plugins/manifest-reference) before relying on the field names below.

```jsonc
{
  "mcpServers": {
    "remote-tools": {
      "type": "http",                                        // verify: transport key and values (http | sse | ws)
      "url": "https://tools.example.com/mcp",                // ${CLAUDE_PLUGIN_ROOT} etc. substitute here
      "headers": { "Authorization": "Bearer ${user_config.api_token}" }   // no literal secrets
    }
  }
}
```

`${user_config.*}` is REJECTED in `headersHelper` (error, not run). Do not embed credentials in URLs.

## Checks

- [ ] Server name unique across `.mcp.json` and manifest `mcpServers` (merged, later name wins).
- [ ] No literal secrets; sensitive values come from `userConfig` (`sensitive: true`).
- [ ] `${CLAUDE_PLUGIN_ROOT}` paths only for files inside the plugin (marketplace installs are copied).
- [ ] Writable state goes to `${CLAUDE_PLUGIN_DATA}`, never the plugin root.
- [ ] `claude plugin validate <plugin> --strict` passes (checks entries since v2.1.281), and the server was smoke-tested over its stdio pipe or URL — validate cannot start it.
