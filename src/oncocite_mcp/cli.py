"""CLI and JSON-RPC 2.0 stdio MCP server for oncocite-mcp."""

from __future__ import annotations

import argparse
import json
import sys
from typing import Any, Dict, List, Optional

from . import __version__
from .client import DEFAULT_BASE_URL, OncoCiteClient, SAMPLE_DEMO_PAYLOAD, parse_clinical_query

MCP_TOOLS: List[Dict[str, Any]] = [
    {
        "name": "oncocite_ask",
        "description": "Ask a cited oncology clinical trial benchmark question (e.g. 'phase 3 breast cancer overall survival').",
        "inputSchema": {
            "type": "object",
            "properties": {
                "q": {"type": "string", "description": "Clinical benchmark query"},
                "limit": {"type": "integer", "minimum": 1, "maximum": 50, "default": 10},
                "verify": {"type": "boolean", "default": False},
            },
            "required": ["q"],
        },
    },
    {
        "name": "oncocite_trial",
        "description": "Retrieve normalized outcome tables and arm citations for a single NCT trial identifier.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "nct_id": {"type": "string", "description": "ClinicalTrials.gov identifier (e.g. NCT01234337)"},
            },
            "required": ["nct_id"],
        },
    },
    {
        "name": "oncocite_stats",
        "description": "Return OncoCite corpus coverage (trials, outcome cells, endpoints).",
        "inputSchema": {"type": "object", "properties": {}},
    },
]


def _handle_mcp_message(msg: Dict[str, Any], client: OncoCiteClient) -> Optional[Dict[str, Any]]:
    msg_id = msg.get("id")
    method = msg.get("method")
    params = msg.get("params") or {}

    if method == "notifications/initialized":
        return None
    if method == "initialize":
        return {
            "jsonrpc": "2.0",
            "id": msg_id,
            "result": {
                "protocolVersion": "2024-11-05",
                "capabilities": {"tools": {"listChanged": False}},
                "serverInfo": {"name": "oncocite-mcp", "version": __version__},
            },
        }
    if method == "ping":
        return {"jsonrpc": "2.0", "id": msg_id, "result": {}}
    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": msg_id, "result": {"tools": MCP_TOOLS}}
    if method == "tools/call":
        name = params.get("name")
        args = params.get("arguments") or {}
        try:
            if name == "oncocite_ask":
                out = client.ask(args["q"], limit=int(args.get("limit", 10)), verify=bool(args.get("verify", False)))
            elif name == "oncocite_trial":
                out = client.trial(args["nct_id"])
            elif name == "oncocite_stats":
                out = client.stats()
            else:
                return {"jsonrpc": "2.0", "id": msg_id, "error": {"code": -32601, "message": f"Unknown tool: {name}"}}
            return {
                "jsonrpc": "2.0",
                "id": msg_id,
                "result": {"content": [{"type": "text", "text": json.dumps(out, indent=2)}], "isError": False},
            }
        except Exception as exc:  # noqa: BLE001
            return {
                "jsonrpc": "2.0",
                "id": msg_id,
                "result": {"content": [{"type": "text", "text": json.dumps({"error": str(exc)})}], "isError": True},
            }
    return {"jsonrpc": "2.0", "id": msg_id, "error": {"code": -32601, "message": f"Method not found: {method}"}}


def run_mcp_stdio(client: OncoCiteClient) -> int:
    for raw in sys.stdin:
        line = raw.strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
        except json.JSONDecodeError as exc:
            sys.stdout.write(json.dumps({"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": str(exc)}}) + "\n")
            sys.stdout.flush()
            continue
        reply = _handle_mcp_message(msg, client)
        if reply is not None:
            sys.stdout.write(json.dumps(reply) + "\n")
            sys.stdout.flush()
    return 0


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="OncoCite cited oncology benchmark CLI & stdio MCP server")
    parser.add_argument("--base-url", default=DEFAULT_BASE_URL, help="OncoCite API base URL")
    sub = parser.add_subparsers(dest="command", required=True)

    p_ask = sub.add_parser("ask", help="Query posted oncology trial benchmarks")
    p_ask.add_argument("query", help="Benchmark question")
    p_ask.add_argument("--limit", type=int, default=10)
    p_ask.add_argument("--verify", action="store_true")

    p_trial = sub.add_parser("trial", help="Fetch normalized outcomes for one NCT trial id")
    p_trial.add_argument("nct_id")

    sub.add_parser("stats", help="Fetch live corpus statistics")
    p_parse = sub.add_parser("parse", help="Offline deterministic query parser")
    p_parse.add_argument("query")
    sub.add_parser("demo", help="Run offline schema demo (zero network calls)")
    sub.add_parser("mcp-stdio", help="Start JSON-RPC 2.0 MCP stdio server")

    args = parser.parse_args(argv)
    client = OncoCiteClient(base_url=args.base_url)

    if args.command == "demo":
        print(json.dumps(SAMPLE_DEMO_PAYLOAD, indent=2))
        return 0
    if args.command == "parse":
        print(json.dumps(parse_clinical_query(args.query), indent=2))
        return 0
    if args.command == "ask":
        print(json.dumps(client.ask(args.query, limit=args.limit, verify=args.verify), indent=2))
        return 0
    if args.command == "trial":
        print(json.dumps(client.trial(args.nct_id), indent=2))
        return 0
    if args.command == "stats":
        print(json.dumps(client.stats(), indent=2))
        return 0
    if args.command == "mcp-stdio":
        return run_mcp_stdio(client)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
