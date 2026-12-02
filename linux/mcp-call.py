#!/usr/bin/env python3
"""Call one browser-use MCP tool over stdio and print the result as JSON.

Usage:
  mcp-call.py <tool-name> [arguments-json]
  mcp-call.py browser_navigate '{"action":"goto","url":"https://example.com"}'
  mcp-call.py browser_snapshot '{}'

Spawns the `browser-use` stdio MCP server, runs initialize, calls the tool,
prints the CallToolResult JSON to stdout, and exits. The hub keeps browser
state, so one-shot sessions are fine. Set BROWSER_USE_BIN to override the
binary location; by default it is target/release/browser-use next to the
repo root (two levels up from this script).
"""
import json
import os
import select
import subprocess
import sys

DEFAULT_BIN = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "target", "release", "browser-use",
)
BIN = os.environ.get("BROWSER_USE_BIN", DEFAULT_BIN)


def main():
    if len(sys.argv) < 2:
        print("usage: mcp-call.py <tool-name> [arguments-json]", file=sys.stderr)
        return 2
    tool = sys.argv[1]
    try:
        args = json.loads(sys.argv[2]) if len(sys.argv) > 2 else {}
    except json.JSONDecodeError as e:
        print(f"bad arguments JSON: {e}", file=sys.stderr)
        return 2

    proc = subprocess.Popen(
        [BIN], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
        text=True, bufsize=1,
    )

    def send(obj):
        # Fire-and-forget (notifications get no reply).
        proc.stdin.write(json.dumps(obj) + "\n")
        proc.stdin.flush()

    def rpc(obj, timeout=60):
        send(obj)
        ready, _, _ = select.select([proc.stdout], [], [], timeout)
        if not ready:
            raise TimeoutError(f"no reply to {obj.get('method')} within {timeout}s")
        line = proc.stdout.readline()
        if not line:
            raise EOFError("MCP server closed stdout")
        return json.loads(line)

    try:
        rpc({"jsonrpc": "2.0", "id": 1, "method": "initialize",
             "params": {"protocolVersion": "2025-03-26", "capabilities": {},
                        "clientInfo": {"name": "mcp-call", "version": "0.1.0"}}})
        send({"jsonrpc": "2.0", "method": "notifications/initialized"})
        result = rpc({"jsonrpc": "2.0", "id": 2, "method": "tools/call",
                      "params": {"name": tool, "arguments": args}})
    finally:
        try:
            proc.stdin.close()
        except Exception:
            pass
        try:
            proc.wait(timeout=5)
        except Exception:
            proc.kill()

    if "error" in result:
        print(json.dumps(result["error"], indent=2), file=sys.stderr)
        return 1
    print(json.dumps(result.get("result", {}), indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
