"""Stdlib unittest for the local-mcp stub: drives server.py over a subprocess pipe."""
import json
import select
import subprocess
import sys
import unittest
from pathlib import Path

SERVER = Path(__file__).resolve().parent.parent / "server.py"


class StdioServer:
    """Run server.py as a subprocess and speak newline-delimited JSON-RPC to it."""

    def __init__(self, timeout=10.0):
        self.timeout = timeout
        self.proc = subprocess.Popen(
            [sys.executable, "-I", str(SERVER)],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            text=True,
            bufsize=1,
        )

    def send_raw(self, obj):
        self.proc.stdin.write(json.dumps(obj) + "\n")
        self.proc.stdin.flush()

    def read_line(self, timeout=None):
        ready, _, _ = select.select([self.proc.stdout], [], [], timeout or self.timeout)
        if not ready:
            return None
        return self.proc.stdout.readline()

    def request(self, id_, method, params=None):
        req = {"jsonrpc": "2.0", "id": id_, "method": method}
        if params is not None:
            req["params"] = params
        self.send_raw(req)
        line = self.read_line()
        if line is None:
            self.fail("server did not answer %r within %ss" % (method, self.timeout))
        return json.loads(line)

    def close(self):
        for pipe in (self.proc.stdin, self.proc.stdout):
            try:
                if pipe:
                    pipe.close()
            except Exception:
                pass
        self.proc.wait(timeout=5)


class TestLocalMcpStub(unittest.TestCase):
    def setUp(self):
        self.srv = StdioServer()

    def tearDown(self):
        self.srv.close()

    def test_initialize(self):
        resp = self.srv.request(1, "initialize", {"protocolVersion": "2025-06-18"})
        self.assertEqual(resp["jsonrpc"], "2.0")
        self.assertEqual(resp["id"], 1)
        self.assertNotIn("error", resp)
        self.assertIn("protocolVersion", resp["result"])
        self.assertEqual(resp["result"]["serverInfo"]["name"], "local-mcp-stub")

    def test_tools_list_advertises_echo(self):
        resp = self.srv.request(2, "tools/list")
        names = [t["name"] for t in resp["result"]["tools"]]
        self.assertIn("echo", names)
        schema = [t for t in resp["result"]["tools"] if t["name"] == "echo"][0]["inputSchema"]
        self.assertEqual(schema["properties"]["text"]["type"], "string")

    def test_tools_call_echo_round_trip(self):
        resp = self.srv.request(3, "tools/call", {"name": "echo", "arguments": {"text": "hello"}})
        self.assertNotIn("error", resp)
        self.assertEqual(resp["result"]["content"][0]["type"], "text")
        self.assertEqual(resp["result"]["content"][0]["text"], "echo: hello")

    def test_tools_call_rejects_missing_text(self):
        resp = self.srv.request(4, "tools/call", {"name": "echo", "arguments": {}})
        self.assertTrue(resp["result"].get("isError"))

    def test_unknown_method_is_minus_32601(self):
        resp = self.srv.request(5, "prompts/list")
        self.assertEqual(resp["error"]["code"], -32601)

    def test_notification_gets_no_response(self):
        # A JSON-RPC notification (no id) must not produce a stdout line.
        self.srv.send_raw({"jsonrpc": "2.0", "method": "notifications/initialized"})
        line = self.srv.read_line(timeout=1.0)
        self.assertFalse(line, "server answered a notification: %r" % (line,))

    def test_garbage_line_does_not_kill_the_server(self):
        self.proc_write("not json at all\n")
        resp = self.srv.request(6, "tools/list")
        self.assertIn("tools", resp["result"])

    def proc_write(self, text):
        self.srv.proc.stdin.write(text)
        self.srv.proc.stdin.flush()


if __name__ == "__main__":
    unittest.main()
