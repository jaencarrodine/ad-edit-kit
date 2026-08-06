#!/usr/bin/env python3
"""Minimal MCP client for the Epidemic Sound HTTP endpoint.

The server is a remote HTTP MCP (Apollo MCP Server) whose authorization server
is login.epidemicsound.com — the same issuer as the account bearer token, so
the token works directly as `Authorization: Bearer`.

    python3 es_mcp.py tools
    python3 es_mcp.py call <ToolName> '<json args>'
"""
import json, os, sys, urllib.request

URL = "https://www.epidemicsound.com/a/mcp-service/mcp"
TOKEN_FILE = os.environ.get("ES_TOKEN_FILE",
                            os.path.expanduser("~/.hermes/epidemic_token"))
TOKEN = open(TOKEN_FILE).read().strip()

_session = {"id": None}


def _post(payload, want_body=True):
    req = urllib.request.Request(
        URL,
        data=json.dumps(payload).encode(),
        headers={
            "Content-Type": "application/json",
            "Accept": "application/json, text/event-stream",
            "Authorization": "Bearer " + TOKEN,
            **({"mcp-session-id": _session["id"]} if _session["id"] else {}),
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=60) as r:
        if _session["id"] is None:
            _session["id"] = r.headers.get("mcp-session-id")
        if not want_body:
            return None
        raw = r.read().decode()
    # responses come back as SSE frames
    for line in raw.splitlines():
        line = line.strip()
        if line.startswith("data:"):
            line = line[5:].strip()
        if not line:
            continue
        try:
            return json.loads(line)
        except json.JSONDecodeError:
            continue
    return None


def connect():
    _post({"jsonrpc": "2.0", "id": 1, "method": "initialize",
           "params": {"protocolVersion": "2024-11-05", "capabilities": {},
                      "clientInfo": {"name": "a1", "version": "1"}}})
    _post({"jsonrpc": "2.0", "method": "notifications/initialized"}, want_body=False)


def tools():
    return _post({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})


def call(name, args):
    return _post({"jsonrpc": "2.0", "id": 3, "method": "tools/call",
                  "params": {"name": name, "arguments": args}})


if __name__ == "__main__":
    connect()
    if sys.argv[1] == "tools":
        for t in tools()["result"]["tools"]:
            schema = t.get("inputSchema", {})
            props = ", ".join(schema.get("properties", {}))
            print("%-32s (%s)" % (t["name"], props))
    elif sys.argv[1] == "call":
        r = call(sys.argv[2], json.loads(sys.argv[3]))
        print(json.dumps(r, indent=2)[:6000])
