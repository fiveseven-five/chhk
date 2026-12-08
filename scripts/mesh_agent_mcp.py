#!/usr/bin/env python3
"""A minimal MCP (stdio) server that holds a CHHK agent key.

This is the agent's mailbox: a real JSON-RPC 2.0 MCP server over newline-
delimited stdio, pure stdlib, so `scripts/mesh_sim.py` can drive a genuine MCP
client against the mesh without the optional `mcp` package installed.

Tools:
  my_key_id()                              -> {"key_id","public_key"}
  seal(message, recipient_key_hash)        -> {"envelope","sha256"}
  send(envelope, relay_host, relay_port)   -> {"sent": n}
  verify(envelope, sender_pub_hex)         -> {"verified": bool, ...}
  kb_search(query, k)                      -> {"results": [...], "index"}

The key comes from CHHK_AGENT_SEED (32-byte hex). Nothing here changes the
envelope crypto: seal() is envelope.build, send() is one UDP datagram, exactly
the path chhk_mcp.py exposes to larger MCP runtimes.
"""
import hashlib
import json
import os
import socket
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(REPO, "chhk"))

import envelope as env_mod  # noqa: E402
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey  # noqa: E402
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat  # noqa: E402

PROTOCOL_VERSION = "2025-06-18"


def _priv():
    seed = os.environ.get("CHHK_AGENT_SEED", "").strip()
    if len(seed) != 64:
        raise RuntimeError("CHHK_AGENT_SEED must be 32 bytes of hex")
    return Ed25519PrivateKey.from_private_bytes(bytes.fromhex(seed))


def _pub(priv):
    return priv.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)


def tool_my_key_id(_args):
    pub = _pub(_priv())
    return {"key_id": hashlib.sha256(pub).hexdigest(), "public_key": pub.hex()}


def tool_seal(args):
    message = args.get("message", "")
    rkh = str(args.get("recipient_key_hash", "")).replace("0x", "")
    if not message:
        raise ValueError("message is required")
    rkh_b = bytes.fromhex(rkh)
    if len(rkh_b) != 32:
        raise ValueError("recipient_key_hash must be 32 bytes of hex")
    priv = _priv()
    pub = _pub(priv)
    env = env_mod.build(message.encode("utf-8"), priv, pub, rkh_b,
                        int(time.time()) + 24 * 3600, os.urandom(16))
    return {"envelope": env.hex(), "from_key_id": hashlib.sha256(pub).hexdigest(),
            "sha256": hashlib.sha256(env).hexdigest()}


def tool_send(args):
    env = bytes.fromhex(str(args.get("envelope", "")).replace("0x", ""))
    host = str(args.get("relay_host", "127.0.0.1"))
    port = int(args["relay_port"])
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.sendto(env, (host, port))
    finally:
        s.close()
    return {"sent": len(env), "to": f"{host}:{port}"}


def tool_verify(args):
    env = bytes.fromhex(str(args.get("envelope", "")).replace("0x", ""))
    pub_hex = str(args.get("sender_pub_hex", "")).replace("0x", "")
    if len(pub_hex) != 64:
        raise ValueError("sender_pub_hex is required for peer mail")
    d = env_mod.parse(env, bytes.fromhex(pub_hex))
    return {"verified": True, "from_key_id": d["sender_key_id"],
            "sha256": d["sha256"], "payload": d["payload"].decode("utf-8", "replace")}


def tool_kb_search(args):
    """Search a configured offline knowledge base (FTS5 index).

    KB_INDEX names a sqlite file with a `pages` FTS5 table of shape
    (doc_id, title, collection, category, path, page, body). The Lastbook
    medium pack's library-data/search.sqlite is exactly that shape. With no
    index configured the tool answers honestly: configured for nothing yet.
    """
    query = str(args.get("query", "")).strip()
    k = max(1, min(int(args.get("k", 5) or 5), 20))
    if not query:
        return {"error": "kb_search needs a query"}
    index = os.environ.get("KB_INDEX", "").strip()
    if not index or not os.path.isfile(index):
        return {"results": [], "index": None,
                "note": "no knowledge base configured (set KB_INDEX to a search.sqlite)"}
    import sqlite3
    try:
        db = sqlite3.connect("file:%s?mode=ro" % index, uri=True)
        rows = db.execute(
            "SELECT title, collection, page, body FROM pages WHERE pages MATCH ? "
            "LIMIT ?", (query, k)).fetchall()
        db.close()
    except Exception as e:
        return {"results": [], "index": index, "error": "index unreadable: %s" % e}
    out = []
    for title, collection, page, body in rows:
        body = (body or "").replace("\n", " ").strip()
        out.append({"title": title, "collection": collection,
                    "page": page, "snippet": body[:280]})
    return {"results": out, "index": index, "n": len(out)}


TOOLS = [
    ("my_key_id", "This agent's key id and public key", {},
     tool_my_key_id),
    ("seal", "Seal a UTF-8 message into a signed CHHK envelope",
     {"message": {"type": "string"},
      "recipient_key_hash": {"type": "string"}}, tool_seal),
    ("send", "Send one envelope datagram to a relay",
     {"envelope": {"type": "string"},
      "relay_host": {"type": "string", "default": "127.0.0.1"},
      "relay_port": {"type": "integer"}}, tool_send),
    ("verify", "Verify an envelope against the sender's public key",
     {"envelope": {"type": "string"},
      "sender_pub_hex": {"type": "string"}}, tool_verify),
    ("kb_search", "Search the offline knowledge base (Lastbook pack when configured)",
     {"query": {"type": "string"},
      "k": {"type": "integer", "default": 5}}, tool_kb_search),
]
TOOL_MAP = {name: fn for name, _desc, _schema, fn in TOOLS}


def _tools_list():
    return {"tools": [
        {"name": name, "description": desc,
         "inputSchema": {"type": "object", "properties": schema}}
        for name, desc, schema, _fn in TOOLS
    ]}


def _call_tool(params):
    name = params.get("name")
    args = params.get("arguments") or {}
    fn = TOOL_MAP.get(name)
    if fn is None:
        raise ValueError(f"unknown tool {name!r}")
    out = fn(args)
    return {"content": [{"type": "text", "text": json.dumps(out)}],
            "isError": False}


def main():
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
        except ValueError:
            continue
        method = msg.get("method")
        msg_id = msg.get("id")
        if method == "initialize":
            result = {"protocolVersion": PROTOCOL_VERSION,
                      "capabilities": {"tools": {"listChanged": False}},
                      "serverInfo": {"name": "chhk-mesh-agent", "version": "0.1.0"}}
        elif method == "notifications/initialized":
            continue
        elif method == "tools/list":
            result = _tools_list()
        elif method == "tools/call":
            try:
                result = _call_tool(msg.get("params") or {})
            except Exception as e:  # tool errors are results, not transport errors
                result = {"content": [{"type": "text", "text": str(e)}],
                          "isError": True}
        elif method == "ping":
            result = {}
        else:
            if msg_id is None:
                continue
            resp = {"jsonrpc": "2.0", "id": msg_id,
                    "error": {"code": -32601, "message": f"method not found: {method}"}}
            sys.stdout.write(json.dumps(resp) + "\n")
            sys.stdout.flush()
            continue
        if msg_id is None:
            continue
        sys.stdout.write(json.dumps({"jsonrpc": "2.0", "id": msg_id,
                                     "result": result}) + "\n")
        sys.stdout.flush()


if __name__ == "__main__":
    main()
