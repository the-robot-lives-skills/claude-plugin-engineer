#!/usr/bin/env python3
"""Minimal MCP stdio server stub (Python stdlib only).

Implements the three methods a plugin's local server needs to prove its pipe:
initialize, tools/list, and tools/call for one example `echo` tool.

Protocol: newline-delimited JSON-RPC 2.0 on stdin/stdout; diagnostics go to
stderr only (stdout is reserved for protocol messages). This mirrors the shape
documented in references/worked-example-classic-plugin.md (the repo-facts.js
server) and references/classic-components.md section 4.

This is a SCAFFOLD for wiring and testing a plugin's .mcp.json entry.
Production servers: hand off to mcp-engineer and an official MCP SDK.
"""
import json
import os
import sys

PROTOCOL_VERSION = "2025-06-18"
SERVER_NAME = "local-mcp-stub"
SERVER_VERSION = "0.1.0"

TOOLS = [
    {
        "name": "echo",
        "description": "Return the given text prefixed with 'echo: '.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "text": {"type": "string", "description": "Text to echo back."}
            },
            "required": ["text"],
            "additionalProperties": False,
        },
    }
]


def handle_initialize(params):
    return {
        "protocolVersion": (params or {}).get("protocolVersion") or PROTOCOL_VERSION,
        "capabilities": {"tools": {}},
        "serverInfo": {"name": SERVER_NAME, "version": SERVER_VERSION},
    }


def handle_tools_list():
    return {"tools": TOOLS}


def handle_tools_call(params):
    name = (params or {}).get("name")
    arguments = (params or {}).get("arguments") or {}
    if name == "echo":
        text = arguments.get("text")
        if not isinstance(text, str):
            return {
                "content": [{"type": "text", "text": "error: 'text' must be a string"}],
                "isError": True,
            }
        return {"content": [{"type": "text", "text": "echo: " + text}]}
    return {
        "content": [{"type": "text", "text": "error: unknown tool %r" % (name,)}],
        "isError": True,
    }


def dispatch(method, params):
    """Return (result, error) for a protocol method."""
    if method == "initialize":
        return handle_initialize(params), None
    if method == "tools/list":
        return handle_tools_list(), None
    if method == "tools/call":
        return handle_tools_call(params), None
    return None, {"code": -32601, "message": "Method not found: %s" % (method,)}


def main():
    # Env passthrough demo: configuration arrives via env (see the .mcp.json
    # template: env maps ${CLAUDE_PLUGIN_DATA} / ${user_config.KEY}), never literals.
    data_dir = os.environ.get("MY_TOOLS_DATA")
    if data_dir:
        sys.stderr.write("[local-mcp-stub] data dir: %s\n" % data_dir)
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
        except ValueError:
            continue  # not JSON: ignore, keep serving
        if not isinstance(req, dict) or "id" not in req:
            continue  # notification (e.g. notifications/initialized): no response
        result, error = dispatch(req.get("method"), req.get("params"))
        resp = {"jsonrpc": "2.0", "id": req.get("id")}
        if error is not None:
            resp["error"] = error
        else:
            resp["result"] = result
        sys.stdout.write(json.dumps(resp) + "\n")
        sys.stdout.flush()


if __name__ == "__main__":
    main()
