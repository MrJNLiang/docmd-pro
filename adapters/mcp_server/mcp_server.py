#!/usr/bin/env python3
"""Zero-SDK JSON-RPC 2.0 MCP Server (stdio) for Claude Desktop, Cursor, Smithery, ClawHub & WorkBuddy Connector."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

_HERE = Path(__file__).resolve().parent
for p in (_HERE, _HERE.parent.parent / "core"):
    if (p / "docmd_core").is_dir() and str(p) not in sys.path:
        sys.path.insert(0, str(p))

from docmd_core import extract_document  # noqa: E402

SERVER_INFO = {"name": "docmd-pro-mcp", "version": "1.0.0"}

TOOLS = [
    {
        "name": "extract_document_file",
        "description": "Convert a local PDF (multi-column + tables), DOCX, XLSX, CSV, or HTML file to LLM-ready Markdown with structured tables JSON and optional page-cited RAG chunks.",
        "inputSchema": {
            "type": "object",
            "required": ["path"],
            "properties": {
                "path": {"type": "string", "description": "Local path to document file"},
                "include_tables": {"type": "boolean", "default": True},
                "chunk_size": {"type": "integer", "default": 0},
            },
        },
    },
    {
        "name": "extract_document_url",
        "description": "Fetch a public PDF, DOCX, XLSX, CSV, or webpage URL and convert to LLM-ready Markdown + structured tables + RAG citation chunks.",
        "inputSchema": {
            "type": "object",
            "required": ["url"],
            "properties": {
                "url": {"type": "string", "description": "Public HTTP(S) URL"},
                "include_tables": {"type": "boolean", "default": True},
                "chunk_size": {"type": "integer", "default": 0},
            },
        },
    },
    {
        "name": "extract_html_markdown",
        "description": "Convert raw HTML into clean LLM-ready Markdown and structured table JSON.",
        "inputSchema": {
            "type": "object",
            "required": ["html"],
            "properties": {
                "html": {"type": "string"},
                "source_name": {"type": "string", "default": "inline.html"},
                "include_tables": {"type": "boolean", "default": True},
                "chunk_size": {"type": "integer", "default": 0},
            },
        },
    },
]


def handle_request(req: dict[str, Any]) -> dict[str, Any] | None:
    method = req.get("method", "")
    req_id = req.get("id")
    params = req.get("params") or {}

    if method == "notifications/initialized":
        return None
    if method == "initialize":
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "protocolVersion": "2024-11-05",
                "capabilities": {"tools": {}},
                "serverInfo": SERVER_INFO,
            },
        }
    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": req_id, "result": {"tools": TOOLS}}
    if method == "tools/call":
        name = params.get("name", "")
        args = params.get("arguments") or {}
        try:
            if name == "extract_document_file":
                fpath = Path(str(args["path"]))
                res = extract_document(
                    data=fpath.read_bytes(),
                    filename=fpath.name,
                    include_tables=bool(args.get("include_tables", True)),
                    chunk_size=int(args.get("chunk_size") or 0),
                )
            elif name == "extract_document_url":
                res = extract_document(
                    url=str(args["url"]),
                    include_tables=bool(args.get("include_tables", True)),
                    chunk_size=int(args.get("chunk_size") or 0),
                )
            elif name == "extract_html_markdown":
                res = extract_document(
                    html_text=str(args["html"]),
                    filename=str(args.get("source_name") or "inline.html"),
                    include_tables=bool(args.get("include_tables", True)),
                    chunk_size=int(args.get("chunk_size") or 0),
                )
            else:
                return {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "error": {"code": -32601, "message": f"Unknown tool: {name}"},
                }
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [{"type": "text", "text": json.dumps(res.to_dict(), ensure_ascii=False)}],
                    "isError": False,
                },
            }
        except Exception as exc:
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [{"type": "text", "text": f"{type(exc).__name__}: {exc}"}],
                    "isError": True,
                },
            }
    return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32601, "message": f"Unsupported method: {method}"}}


def main() -> None:
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
        except json.JSONDecodeError:
            continue
        resp = handle_request(req)
        if resp is not None:
            sys.stdout.write(json.dumps(resp, ensure_ascii=False) + "\n")
            sys.stdout.flush()


if __name__ == "__main__":
    main()
