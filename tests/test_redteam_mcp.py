"""RED TEAM: the MCP surface ('the agent is just another correspondent').

  E1  verify() with a crafted sender_pub_hex spoofs a verification result -> FIXED
  E2  send_voice wav path traversal                                      -> survives
  E3  symlinked secret with a .wav name is read (local-caller residual)  -> documented
  E4  an oversized datagram must return JSON error, not raise            -> FIXED
  E5  oversized hex voice payload                                        -> survives
  E6  daemon/relay loopback posture                                      -> survives

Run: python -m pytest tests/redteam_mcp.py -q
"""
import hashlib
import importlib
import json
import os
import struct
import sys
import time
import types

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, os.path.join(HERE, "..", "chhk"))

import envelope as E  # noqa: E402

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey  # noqa: E402
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat  # noqa: E402

RECIPIENT = b"\x22" * 32


class _FakeServer:
    def __init__(self, **kw):
        self.tools = {}

    def add_tool(self, fn, name=None, description=None):
        self.tools[name or fn.__name__] = fn


def _load_mcp(tmp_path, monkeypatch):
    fake_mcp = types.ModuleType("mcp")
    fake_server = types.ModuleType("mcp.server")
    fake_server.MCPServer = _FakeServer
    fake_mcp.server = fake_server
    monkeypatch.setitem(sys.modules, "mcp", fake_mcp)
    monkeypatch.setitem(sys.modules, "mcp.server", fake_server)
    monkeypatch.setenv("CHHK_MCP_STATE", str(tmp_path / "state"))
    monkeypatch.delenv("CHHK_DEVICE_HASH", raising=False)
    sys.modules.pop("chhk_mcp", None)
    return importlib.import_module("chhk_mcp")


def _keys():
    p = Ed25519PrivateKey.generate()
    return p, p.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)


def _crafted(claimed_id_hex, signer_priv, payload=b"you have been spoofed"):
    """An envelope whose header claims `claimed_id_hex` but is signed by
    `signer_priv`. Structurally valid; only a key-binding check can catch it."""
    key_id = bytes.fromhex(claimed_id_hex)
    exp = int(time.time()) + 3600
    nonce = os.urandom(16)
    digest = hashlib.sha256(payload).digest()
    sig_input = (E.DOMAIN + bytes([E.VERSION, 0]) + key_id + RECIPIENT
                 + exp.to_bytes(8, "big") + nonce + digest)
    sig = signer_priv.sign(sig_input)
    header = (struct.pack(">4sB", E.MAGIC, E.VERSION) + b"\x00" + key_id
              + RECIPIENT + struct.pack(">Q", exp) + nonce
              + struct.pack(">H", 0) + struct.pack(">H", len(sig)))
    return header + sig + payload


# ------------------------------------------------------------ E1 verify spoof
def test_verify_rejects_a_sender_pub_that_does_not_match_the_header(tmp_path, monkeypatch):
    mod = _load_mcp(tmp_path, monkeypatch)
    try:
        victim, victim_pub = _keys()
        victim_id = hashlib.sha256(victim_pub).hexdigest()
        mallory, mallory_pub = _keys()
        env = _crafted(victim_id, mallory)

        # the raw parser must refuse a verify key that is not the signed sender
        with pytest.raises(ValueError, match="signature verification failed"):
            E.parse(env, mallory_pub)
        # and the tool must never report a verified envelope from the victim
        out = json.loads(mod.verify(env.hex(), sender_pub_hex=mallory_pub.hex()))
        assert out["verified"] is False
        assert out.get("from_key_id") != victim_id
        # the victim's real key cannot validate it either
        assert json.loads(mod.verify(env.hex(), sender_pub_hex=victim_pub.hex()))["verified"] is False
    finally:
        sys.modules.pop("chhk_mcp", None)


# ------------------------------------------------------------ E2 traversal
def test_send_voice_refuses_arbitrary_files_and_traversal(tmp_path, monkeypatch):
    mod = _load_mcp(tmp_path, monkeypatch)
    try:
        rkh = (b"\x33" * 32).hex()
        for path in ("/etc/passwd", "../../etc/passwd", "/etc/passwd.wav"):
            out = json.loads(mod.send_voice(path=path, recipient_key_hash=rkh))
            assert "error" in out, f"{path} was read"
    finally:
        sys.modules.pop("chhk_mcp", None)


# ------------------------------------------------------------ E3 symlink residual
def test_symlink_with_audio_extension_is_read_local_caller_residual(tmp_path, monkeypatch):
    """The allow-list is extension/RIFF based, not content based. A local caller
    with filesystem access can already read any file it can name; the MCP tool
    must not be the reader. Document that a symlink defeats the extension gate —
    the real control is that the MCP caller is the same principal as the process."""
    mod = _load_mcp(tmp_path, monkeypatch)
    try:
        secret = tmp_path / "secret.txt"
        secret.write_bytes(b"TOP-SECRET-NOT-AUDIO")
        link = tmp_path / "leak.wav"
        os.symlink(secret, link)
        data, meta = mod._read_voice_source(str(link), "")
        assert data == b"TOP-SECRET-NOT-AUDIO"
        # but a plainly named non-audio file is refused
        with pytest.raises(ValueError, match="refusing"):
            mod._read_voice_source(str(secret), "")
    finally:
        sys.modules.pop("chhk_mcp", None)


# ------------------------------------------------------ E4 oversized datagram
def test_send_of_an_oversized_datagram_returns_json_not_an_exception(tmp_path, monkeypatch):
    mod = _load_mcp(tmp_path, monkeypatch)
    try:
        out = mod.send("00" * 70000, "127.0.0.1", 9)   # 70 kB > UDP payload ceiling
        parsed = json.loads(out)
        assert "error" in parsed
    finally:
        sys.modules.pop("chhk_mcp", None)


# --------------------------------------------------------- E5 oversized hex
def test_send_voice_rejects_oversized_hex_payload(tmp_path, monkeypatch):
    mod = _load_mcp(tmp_path, monkeypatch)
    try:
        rkh = (b"\x44" * 32).hex()
        out = json.loads(mod.send_voice(data_hex="00" * 70000,
                                        recipient_key_hash=rkh))
        assert "error" in out and "65535" in out["error"]
    finally:
        sys.modules.pop("chhk_mcp", None)


# --------------------------------------------------------------- E6 loopback
def test_relay_binds_loopback_only():
    import socket
    sys.path.insert(0, os.path.join(HERE, "..", "chhk"))
    from relay import Relay
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()
    r = Relay(port)
    try:
        assert r.sock.getsockname()[0] == "127.0.0.1"
        src = open(os.path.join(HERE, "..", "chhk", "relay.py")).read()
        assert "http.server.HTTPServer(('127.0.0.1', relay.port + 1)" in src
    finally:
        r.sock.close()
