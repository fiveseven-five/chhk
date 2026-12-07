#!/usr/bin/env python3
"""chhk-mcp — let any MCP-capable agent use CHHK mail natively.

Tools:
  seal(msg, recipient_key_hash, ttl_hours) -> envelope hex (uses the agent's own
      keypair, generated on first call and persisted in the server's state dir)
  verify(envelope_hex) -> parsed + verification result (mandatory verify)
  announce_key(relay_host, relay_port) -> sends the self-certifying announcement
  send(envelope_hex, relay_host, relay_port) -> UDP delivery to a relay
  check_status(relay_host, relay_port) -> relay status JSON
  my_key_id() -> this agent's key id (sha256 of its public key)

Run: python3 chhk_mcp.py        (stdio MCP server)
"""
import hashlib
import json
import os
import socket
import sys
import time

from mcp.server import MCPServer

CHHK_DIR = os.path.dirname(os.path.abspath(__file__))
PKG_DIR = os.path.join(CHHK_DIR, "chhk")
sys.path.insert(0, PKG_DIR)

import envelope as env_mod  # noqa: E402
from cryptography.hazmat.primitives.asymmetric.ed25519 import (  # noqa: E402
    Ed25519PrivateKey)
from cryptography.hazmat.primitives.serialization import (  # noqa: E402
    Encoding, PublicFormat, PrivateFormat, NoEncryption)

server = MCPServer(
    name="chhk",
    title="CHHK mesh mail",
    description=("Seal, verify, announce and send CHHK mesh mail. The agent holds "
                 "its own Ed25519 keypair (auto-generated, persisted beside this "
                 "server). Verification is mandatory; the mesh is trust-on-first-use "
                 "via self-certifying announcements."),
    version="0.1.0",
)

_STATE = os.path.join(CHHK_DIR, ".chhk-mcp-state")
os.makedirs(_STATE, exist_ok=True)
_KEYFILE = os.path.join(_STATE, "agent_key.hex")


def _get_priv():
    """Load or create this agent's persistent keypair."""
    if os.path.exists(_KEYFILE):
        priv_hex = open(_KEYFILE).read().strip()
        if len(priv_hex) != 64:
            raise RuntimeError(f"agent keyfile corrupt ({len(priv_hex)} hex chars, want 64) — delete {_KEYFILE} to regenerate")
        raw = bytes.fromhex(priv_hex)  # ValueError propagates: corrupt keyfile is fatal
    else:
        raw = Ed25519PrivateKey.generate().private_bytes(
            Encoding.Raw, PrivateFormat.Raw, NoEncryption())
        # open with 0600 from the start (no chmod race window)
        fd = os.open(_KEYFILE, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "w") as fh:
            fh.write(raw.hex())
    return Ed25519PrivateKey.from_private_bytes(raw)


def _pub(priv):
    return priv.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)


def _send_udp(data, relay_host, relay_port):
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.sendto(data, (relay_host, int(relay_port)))
        return True
    finally:
        s.close()


def seal(msg: str, recipient_key_hash: str, ttl_hours: int = 72) -> str:
    try:
        ttl_hours = int(ttl_hours)
    except (TypeError, ValueError):
        return json.dumps({"error": "ttl_hours must be an integer"})
    if not (1 <= ttl_hours <= 24 * 365):
        return json.dumps({"error": "ttl_hours must be 1..8760"})
    priv = _get_priv()
    pub = _pub(priv)
    try:
        rkh = bytes.fromhex(recipient_key_hash.replace("0x", ""))
        if len(rkh) != 32:
            return json.dumps({"error": "recipient_key_hash must be 32 bytes hex"})
    except ValueError:
        return json.dumps({"error": "recipient_key_hash must be hex"})
    env = env_mod.build(msg.encode(), priv, pub, rkh,
                        int(time.time()) + ttl_hours * 3600, os.urandom(16))
    return json.dumps({"envelope": env.hex(), "from_key_id": hashlib.sha256(pub).hexdigest(),
                       "expires_at": int(time.time()) + ttl_hours * 3600})


def verify(envelope_hex: str) -> str:
    priv = _get_priv()
    try:
        env = bytes.fromhex(envelope_hex.replace("0x", ""))
        d = env_mod.parse(env, priv.public_key())
        return json.dumps({"verified": d["verified"], "payload": d["payload"].decode("utf-8", "replace")})
    except ValueError as e:
        return json.dumps({"verified": False, "error": str(e)})


def announce_key(relay_host: str, relay_port: int) -> str:
    priv = _get_priv()
    pub = _pub(priv)
    ann = env_mod.build_key_announce(priv, pub)
    _send_udp(ann, relay_host, relay_port)
    return json.dumps({"announced": hashlib.sha256(pub).hexdigest(),
                       "to": f"{relay_host}:{relay_port}"})


def send(envelope_hex: str, relay_host: str, relay_port: int) -> str:
    try:
        env = bytes.fromhex(envelope_hex.replace("0x", ""))
    except ValueError:
        return json.dumps({"error": "envelope must be hex"})
    _send_udp(env, relay_host, relay_port)
    return json.dumps({"sent": len(env), "to": f"{relay_host}:{relay_port}"})


def check_status(relay_host: str, relay_port: int) -> str:
    import urllib.request
    try:
        with urllib.request.urlopen(f"http://{relay_host}:{int(relay_port) + 1}/status",
                                    timeout=5) as r:
            return r.read().decode()
    except Exception as e:
        return json.dumps({"error": f"relay unreachable: {e}"})


def my_key_id() -> str:
    pub = _pub(_get_priv())
    return json.dumps({"key_id": hashlib.sha256(pub).hexdigest()})


server.add_tool(seal, name="seal", description=(
    "Seal a message into a CHHK envelope for a recipient key hash (32-byte hex). "
    "Signed by this agent's persistent key."))
server.add_tool(verify, name="verify", description=(
    "Verify a CHHK envelope (hex) against this agent's key. Mandatory verification."))
server.add_tool(announce_key, name="announce_key", description=(
    "Send this agent's self-certifying key announcement to a relay (TOFU)."))
server.add_tool(send, name="send", description=(
    "Deliver a sealed envelope (hex) to a relay over UDP."))
server.add_tool(check_status, name="check_status", description=(
    "Read a relay's status endpoint (queue depth, pending, pins, drops)."))
server.add_tool(my_key_id, name="my_key_id", description=(
    "This agent's CHHK key id (sha256 of its public key)."))

if __name__ == "__main__":
    import anyio
    anyio.run(server.run_stdio_async)
