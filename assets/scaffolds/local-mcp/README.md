# Scaffold: local-mcp — minimal stdio MCP server stub

A minimal, runnable Model Context Protocol stdio server in **Python stdlib only** (no SDK, no dependencies). Use it to wire and prove a plugin's `.mcp.json` entry end to end before committing to a real server implementation.

Verified protocol shape matches the skill's references (newline-delimited JSON-RPC 2.0; see [../../../references/classic-components.md](../../../references/classic-components.md) §4 and [../../../references/worked-example-classic-plugin.md](../../../references/worked-example-classic-plugin.md) §5).

## Files

| File | What it is |
|---|---|
| `server.py` | The server: `initialize`, `tools/list`, `tools/call` for one `echo` tool. Diagnostics to stderr only. |
| `tests/test_server.py` | Stdlib `unittest` suite that spawns `server.py` and drives it over the stdin/stdout pipe. |

## Run the tests

```bash
cd assets/scaffolds/local-mcp
HOME="$(mktemp -d)" python3 -m unittest discover -s tests -v
```

## Smoke it by hand

```bash
printf '%s\n' \
  '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-06-18"}}' \
  '{"jsonrpc":"2.0","id":2,"method":"tools/list"}' \
  '{"jsonrpc":"2.0","id":3,"method":"tools/call","params":{"name":"echo","arguments":{"text":"hi"}}}' \
  | python3 server.py
```

## Wire it into a plugin

Copy `server.py` to `<plugin>/servers/my-tools.py` and add to `<plugin>/.mcp.json` (see [../../templates/mcp.json.md](../../templates/mcp.json.md)):

```json
{
  "mcpServers": {
    "my-tools": {
      "command": "python3",
      "args": ["${CLAUDE_PLUGIN_ROOT}/servers/my-tools.py"],
      "env": { "MY_TOOLS_DATA": "${CLAUDE_PLUGIN_DATA}" }
    }
  }
}
```

Then replace the `echo` tool with your real tools: edit `TOOLS` and `handle_tools_call`. Once loaded, the tool appears as `mcp__plugin_<plugin>_<server>__echo`; `claude plugin validate <plugin> --strict` checks the entry (it cannot start the server — the tests above are the proof the pipe works).

## Scope note

This stub is for **scaffolding and testing the packaging only**. Production MCP servers — real transports, SDKs, sessions, resource handling, auth — are **mcp-engineer** work (`references/forge/` there); build the real server with an official MCP SDK and keep this skill's `.mcp.json` wiring.
