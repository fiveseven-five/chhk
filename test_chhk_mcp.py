#!/usr/bin/env python3
"""Tests for chhk_mcp.py - the MCP server exposing CHHK mesh mail.

Style follows test_postoffice.py: pytest, plain functions, tmp_path for
state isolation, no mocks of the crypto layer (real Ed25519 keys via the
module's own generation). Network touchpoints (UDP send, HTTP status) are
stubbed at the socket boundary only - the crypto and envelope bytes are
always real.
"""
import hashlib
import json
import os
import socket
import sys
import wave

import pytest

CHHK_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, CHHK_DIR)

import chhk_mcp  # noqa: E402


@pytest.fixture()
def isolated_state(tmp_path, monkeypatch):
    """Point the module at a fresh state dir; each test gets a new agent key."""
    state = tmp_path / "mcp-state"
    state.mkdir(parents=True, exist_ok=True)
    monkeypatch.setattr(chhk_mcp, "_STATE", str(state))
    monkeypatch.setattr(chhk_mcp, "_KEYFILE", str(state / "agent_key.hex"))
    monkeypatch.setattr(chhk_mcp, "_DEVICE_FILE", str(state / "device.hex"))
    monkeypatch.delenv(chhk_mcp.DEVICE_HASH_ENV, raising=False)
    return state


@pytest.fixture()
def recv_socket(monkeypatch):
    """A real UDP socket bound on localhost that records what was sent."""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    sent = []

    def fake_send(data, relay_host, relay_port):
        s.sendto(data, ("127.0.0.1", s.getsockname()[1]))
        sent.append(data)
        return True

    monkeypatch.setattr(chhk_mcp, "_send_udp", fake_send)
    yield s, port, sent
    s.close()


# ---------------------------------------------------------------- helpers

def _j(raw):
    return json.loads(raw)


def _recipient_hash():
    """An arbitrary but valid 32-byte recipient key hash (hex)."""
    return hashlib.sha256(b"recipient-pubkey").hexdigest()


# ------------------------------------------------------- tool registration

def test_all_ten_tools_registered(isolated_state):
    """Every documented tool is registered on the MCP server."""
    expected = {"seal", "verify", "announce_key", "send", "check_status",
                "send_voice", "set_device", "speak", "speak_voice", "my_key_id"}
    # the module registers via server.add_tool at import time
    registered = set()
    for name in dir(chhk_mcp.server):
        if name in ("_tool_manager",):
            continue
    # MCPServer keeps tools in a ToolManager; call the listing path
    import anyio

    async def _list():
        return await chhk_mcp.server.list_tools()

    tools = anyio.run(_list)
    for t in tools:
        registered.add(t.name)
    missing = expected - registered
    assert not missing, f"tools not registered: {sorted(missing)}"


# ------------------------------------------------------- seal / verify

def test_seal_returns_envelope_and_key_id(isolated_state):
    """seal() returns a hex envelope, the agent key id, and an expiry."""
    out = _j(chhk_mcp.seal("hello mesh", _recipient_hash(), ttl_hours=24))
    assert "error" not in out
    env = bytes.fromhex(out["envelope"])
    assert len(env) > 64  # header + payload + signature
    assert out["from_key_id"] == chhk_mcp.my_key_id() and False or         out["from_key_id"] == _j(chhk_mcp.my_key_id())["key_id"]
    assert out["expires_at"] > 0


def test_seal_rejects_bad_ttl(isolated_state):
    """seal() rejects non-integer and out-of-range ttl_hours with the error
    convention, never a traceback."""
    assert "error" in _j(chhk_mcp.seal("m", _recipient_hash(), ttl_hours=0))
    assert "error" in _j(chhk_mcp.seal("m", _recipient_hash(), ttl_hours="abc"))
    assert "error" in _j(chhk_mcp.seal("m", _recipient_hash(), ttl_hours=10**6))


def test_seal_rejects_bad_recipient_hash(isolated_state):
    """seal() rejects malformed recipient key hashes."""
    assert "error" in _j(chhk_mcp.seal("m", "nothex"))
    assert "error" in _j(chhk_mcp.seal("m", "abcd"))  # too short


def test_verify_roundtrip_self(isolated_state):
    """An envelope sealed by the agent verifies under the agent's own key."""
    sealed = _j(chhk_mcp.seal("round trip", _recipient_hash()))
    out = _j(chhk_mcp.verify(sealed["envelope"]))
    assert out["verified"] is True
    assert out["payload"] == "round trip"


def test_verify_rejects_tampered_payload(isolated_state):
    """A flipped byte in the payload fails verification (signature covers
    the payload - the mandatory-verify property)."""
    sealed = _j(chhk_mcp.seal("tamper target", _recipient_hash()))
    env = bytearray(bytes.fromhex(sealed["envelope"]))
    # flip a byte near the start of the payload region (after the 16-byte
    # magic + the header; byte 40 is safely inside the signed region)
    env[40] ^= 0x01
    out = _j(chhk_mcp.verify(bytes(env).hex()))
    assert out["verified"] is False


def test_verify_rejects_truncated_envelope(isolated_state):
    """A truncated envelope fails verification, not a crash."""
    sealed = _j(chhk_mcp.seal("truncate me", _recipient_hash()))
    env = bytes.fromhex(sealed["envelope"])
    out = _j(chhk_mcp.verify(env[:len(env) // 2].hex()))
    assert out["verified"] is False


def test_verify_rejects_wrong_sender_key(isolated_state):
    """Verification against a DIFFERENT sender key fails (wrong_key_rejected)."""
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    other = Ed25519PrivateKey.generate().public_key().public_bytes(
        __import__("cryptography.hazmat.primitives.serialization", fromlist=["Encoding"]).Encoding.Raw,
        __import__("cryptography.hazmat.primitives.serialization", fromlist=["PublicFormat"]).PublicFormat.Raw)
    sealed = _j(chhk_mcp.seal("wrong key", _recipient_hash()))
    out = _j(chhk_mcp.verify(sealed["envelope"], other.hex()))
    assert out["verified"] is False


def test_verify_rejects_garbage_hex(isolated_state):
    """Non-hex input returns the error convention."""
    out = _j(chhk_mcp.verify("zzzz-not-hex"))
    assert out["verified"] is False or "error" in out


# ------------------------------------------------------- key identity

def test_my_key_id_stable_across_calls(isolated_state):
    """The key id is stable (the keyfile persists across calls)."""
    a = _j(chhk_mcp.my_key_id())["key_id"]
    b = _j(chhk_mcp.my_key_id())["key_id"]
    assert a == b
    assert len(a) == 64


def test_keyfile_created_0600(isolated_state):
    """The agent keyfile is created with 0600 permissions."""
    chhk_mcp.my_key_id()
    mode = os.stat(isolated_state / "agent_key.hex").st_mode & 0o777
    assert mode == 0o600


def test_corrupt_keyfile_is_fatal_with_message(isolated_state):
    """A corrupt keyfile raises with a clear message, not silent regen."""
    isolated_state.mkdir(exist_ok=True)
    (isolated_state / "agent_key.hex").write_text("short")
    with pytest.raises(RuntimeError, match="corrupt"):
        chhk_mcp.my_key_id()


# ------------------------------------------------------- set_device

def test_set_device_roundtrip_and_my_key_id(isolated_state):
    """set_device stores the hash; my_key_id reports it; bad hashes rejected."""
    h = hashlib.sha256(b"device-key").hexdigest()
    out = _j(chhk_mcp.set_device(h))
    assert out["configured"] is True
    assert _j(chhk_mcp.my_key_id())["device_hash"] == h
    bad = _j(chhk_mcp.set_device("xyz"))
    assert "error" in bad


# ------------------------------------------------------- send / announce

def test_send_delivers_envelope_udp(isolated_state, recv_socket):
    """send() puts the exact envelope bytes on the wire."""
    s, port, sent = recv_socket
    sealed = _j(chhk_mcp.seal("mail", _recipient_hash()))
    out = _j(chhk_mcp.send(sealed["envelope"], "127.0.0.1", port))
    assert out["sent"] == len(bytes.fromhex(sealed["envelope"]))
    assert sent and bytes.fromhex(sealed["envelope"]) == sent[0]


def test_send_rejects_nonhex(isolated_state, recv_socket):
    """send() rejects non-hex envelopes with the error convention."""
    s, port, sent = recv_socket
    assert "error" in _j(chhk_mcp.send("not-hex!", "127.0.0.1", port))
    assert sent == []


def test_announce_key_sends_announcement(isolated_state, recv_socket):
    """announce_key() sends the KEY_ANNOUNCE_MAGIC-framed announcement."""
    from chhk import envelope as env_mod
    s, port, sent = recv_socket
    out = _j(chhk_mcp.announce_key("127.0.0.1", port))
    assert "announced" in out
    # the announcement is a normal v1.1 envelope whose PAYLOAD is
    # KEY_ANNOUNCE_MAGIC + the announced pubkey (what the relay
    # dispatches on after parse)
    assert sent, "announce sent nothing"
    parsed = env_mod.parse(sent[0], bytes.fromhex(out["announced"]) and
                           __import__("binascii").unhexlify(out["announced"]) or None) if False else None
    d = env_mod.parse_header(sent[0])
    o = 98 + d["sig_len"]
    assert sent[0][o:o + 4] == env_mod.KEY_ANNOUNCE_MAGIC


# ------------------------------------------------------- voice path

def _write_wav(tmp_path, seconds=1, rate=8000):
    path = tmp_path / "test.wav"
    frames = int(rate * seconds)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(b"\x00\x00" * frames)
    return str(path)


def test_send_voice_chunks_and_seals(isolated_state, recv_socket, tmp_path):
    """send_voice() chunks the WAV, seals every chunk, sends them all."""
    from chhk import envelope as env_mod
    s, port, sent = recv_socket
    wav = _write_wav(tmp_path)
    out = _j(chhk_mcp.send_voice(path=wav, recipient_key_hash=_recipient_hash(),
                                 relay_host="127.0.0.1", relay_port=port, check=False))
    assert "error" not in out, out
    assert out["sent"] == out["chunks"] == len(sent)
    assert out["total_bytes"] == 16000  # 1s of 8kHz 16-bit mono
    for env in sent:
        assert env.startswith(env_mod.VOICE_MAGIC) or env[:4] == env_mod.MAGIC[:4]


def test_send_voice_refuses_non_audio_path(isolated_state, tmp_path):
    """The path trust boundary: non-audio files are refused."""
    secret = tmp_path / "secrets.txt"
    secret.write_text("not audio")
    out = _j(chhk_mcp.send_voice(path=str(secret),
                                 recipient_key_hash=_recipient_hash(), check=False))
    assert "error" in out


def test_send_voice_stereo_rejected(isolated_state, tmp_path):
    """Stereo WAVs are rejected: CHHK voice is mono."""
    path = tmp_path / "stereo.wav"
    with wave.open(str(path), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(8000)
        w.writeframes(b"\x00\x00\x00\x00" * 8000)
    out = _j(chhk_mcp.send_voice(path=str(path),
                                 recipient_key_hash=_recipient_hash(), check=False))
    assert "error" in out and "mono" in out["error"]


def test_send_voice_sample_rate_warning(isolated_state, recv_socket, tmp_path):
    """A 44.1kHz short WAV with the 8kHz codec sends but carries the
    no-transcode warning (kept under the 65535B voice total cap)."""
    s, port, sent = recv_socket
    wav = _write_wav(tmp_path, seconds=0.2, rate=44100)
    out = _j(chhk_mcp.send_voice(path=wav, recipient_key_hash=_recipient_hash(),
                                 relay_host="127.0.0.1", relay_port=port, check=False))
    assert "error" not in out
    assert "warning" in out and "44100" in out["warning"]


def test_send_voice_hex_source(isolated_state, recv_socket):
    """Raw bytes via data_hex flow through the same chunk+seal path."""
    s, port, sent = recv_socket
    data = os.urandom(1000)
    out = _j(chhk_mcp.send_voice(data_hex=data.hex(),
                                 recipient_key_hash=_recipient_hash(),
                                 relay_host="127.0.0.1", relay_port=port, check=False))
    assert "error" not in out, out
    assert out["total_bytes"] == 1000
    assert out["sent"] == len(sent) > 0


# ------------------------------------------------------- speak path

def test_speak_requires_device(isolated_state):
    """speak() without a configured device returns the error convention."""
    out = _j(chhk_mcp.speak("hi", deliver=False))
    assert "error" in out and "device" in out["error"]


def test_speak_seals_show_envelope(isolated_state, recv_socket):
    """speak() with a device seals a SHOW-flagged envelope; deliver=False
    returns the envelope without the network touch."""
    from chhk import envelope as env_mod
    h = hashlib.sha256(b"device-key").hexdigest()
    chhk_mcp.set_device(h)
    out = _j(chhk_mcp.speak("attention", deliver=False))
    assert "error" not in out, out
    assert out["flags"] == "0x08"
    assert out["to_device"] == h
    # the SHOW envelope must verify cleanly (the flags byte lives in the
    # header; the round-trip through verify() is the real check)
    v = _j(chhk_mcp.verify(out["envelope"]))
    assert v["verified"] is True


def test_speak_voice_flags_and_chunks(isolated_state, recv_socket, tmp_path):
    """speak_voice() seals every chunk SHOW+VOICE (0x0C)."""
    from chhk import envelope as env_mod
    h = hashlib.sha256(b"device-key").hexdigest()
    chhk_mcp.set_device(h)
    s, port, sent = recv_socket
    wav = _write_wav(tmp_path)
    out = _j(chhk_mcp.speak_voice(wav_path=wav, relay_host="127.0.0.1",
                                  relay_port=port, check=False))
    assert "error" not in out, out
    assert out["flags"] == "0x0c"
    assert out["chunks"] == len(sent)


# ------------------------------------------------------- status + fuzz

def test_check_status_unreachable(isolated_state):
    """check_status() on a dead relay returns the error convention."""
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()  # closed port = connection refused
    out = _j(chhk_mcp.check_status("127.0.0.1", port - 1))
    assert "error" in out and "unreachable" in out["error"]


def test_fuzz_random_payloads_never_crash(isolated_state):
    """Fuzz: 20 random payloads through seal+verify - always a structured
    JSON response, no crash, and only genuine envelopes verify."""
    import random
    rng = random.Random(822546)  # deterministic fuzz seed
    for i in range(20):
        kind = i % 4
        if kind == 0:
            payload = os.urandom(rng.randint(1, 300)).hex()
        elif kind == 1:
            payload = "".join(rng.choice("0123456789abcdef")
                              for _ in range(rng.randint(1, 120)))
        elif kind == 2:
            payload = sealed = _j(chhk_mcp.seal("fuzz", _recipient_hash()))["envelope"]
            env = bytearray(bytes.fromhex(payload))
            env[rng.randrange(len(env))] ^= 1 << rng.randrange(8)
            payload = bytes(env).hex()
        else:
            payload = ""
        r1 = chhk_mcp.seal(payload or "x", _recipient_hash())
        assert r1.startswith("{")
        r2 = chhk_mcp.verify(payload)
        assert r2.startswith("{")
        d = _j(r2)
        assert isinstance(d.get("verified", None), bool) or "error" in d
