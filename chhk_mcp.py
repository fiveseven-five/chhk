#!/usr/bin/env python3
"""chhk-mcp — let any MCP-capable agent use CHHK mail natively.

Tools:
  seal(msg, recipient_key_hash, ttl_hours) -> envelope hex (uses the agent's own
      keypair, generated on first call and persisted in the server's state dir)
  verify(envelope_hex) -> parsed + verification result (mandatory verify)
  announce_key(relay_host, relay_port) -> sends the self-certifying announcement
  send(envelope_hex, relay_host, relay_port) -> UDP delivery to a relay
  send_voice(path|data_hex, recipient_key_hash, relay_host, relay_port) ->
      chunk + seal + send a whole voice mail in one call (VOICE-SPEC v0)
  check_status(relay_host, relay_port) -> relay status JSON (+ voice note)
  my_key_id() -> this agent's key id (sha256 of its public key)
  set_device(device_key_hash) -> configure the owner's device once (speak target)
  speak(text, ...) -> seal a SHOW-flagged text envelope to that device + send
  speak_voice(wav_path|data_hex, ...) -> SHOW+VOICE mail the device speaks aloud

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
                 "via self-certifying announcements. speak/speak_voice mail a "
                 "SHOW-flagged envelope to the owner's device for OLED/text or "
                 "spoken playback."),
    version="0.3.0",
)

_STATE = os.environ.get("CHHK_MCP_STATE") or os.path.join(CHHK_DIR, ".chhk-mcp-state")
os.makedirs(_STATE, exist_ok=True)
_KEYFILE = os.path.join(_STATE, "agent_key.hex")
_DEVICE_FILE = os.path.join(_STATE, "device.hex")
DEVICE_HASH_ENV = "CHHK_DEVICE_HASH"


def _normalize_hash(value):
    """Validate a 32-byte key hash (64 hex chars, optional 0x) -> lowercase hex."""
    v = str(value or "").strip()
    if v.lower().startswith("0x"):
        v = v[2:]
    if len(v) != 64:
        raise ValueError("device_key_hash must be 32 bytes hex (64 hex chars)")
    try:
        bytes.fromhex(v)
    except ValueError:
        raise ValueError("device_key_hash must be hex")
    return v.lower()


def _get_device_hash():
    """The owner's device key hash: env override, else the file set_device wrote.

    This is the addressee of every speak-through envelope. It is NOT a trust
    token — the device decides whether to display, using its own contacts file.
    """
    value = os.environ.get(DEVICE_HASH_ENV, "").strip()
    if not value and os.path.exists(_DEVICE_FILE):
        with open(_DEVICE_FILE) as fh:
            value = fh.read().strip()
    if not value:
        raise RuntimeError(
            "no device configured: call set_device(device_key_hash=...) once, "
            f"or set {DEVICE_HASH_ENV}")
    return _normalize_hash(value)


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


def verify(envelope_hex: str, sender_pub_hex: str = "") -> str:
    """Verify an envelope. With sender_pub_hex (64 hex chars) the signature is
    checked against THAT key — the normal case for mail a peer sent you; without
    it the agent's own key is used (self-sent mail only)."""
    priv = _get_priv()
    try:
        env = bytes.fromhex(envelope_hex.replace("0x", ""))
        if sender_pub_hex:
            pub = bytes.fromhex(sender_pub_hex.replace("0x", ""))
            if len(pub) != 32:
                return json.dumps({"verified": False,
                                   "error": "sender_pub_hex must be 32 bytes hex"})
            d = env_mod.parse(env, pub)
        else:
            d = env_mod.parse(env, priv.public_key())
        out = {"verified": d["verified"], "from_key_id": d["sender_key_id"],
               "flags": d["flags"], "sha256": d["sha256"]}
        if env_mod.is_voice(d):
            v = env_mod.parse_voice(d["payload"])
            out["voice"] = {k: v[k] for k in ("codec_name", "chunk_index",
                                              "chunk_total", "total_bytes", "session_id")}
        else:
            out["payload"] = d["payload"].decode("utf-8", "replace")
        return json.dumps(out)
    except ValueError as e:
        return json.dumps({"verified": False, "error": str(e)})


def announce_key(relay_host: str, relay_port: int) -> str:
    priv = _get_priv()
    pub = _pub(priv)
    ann = env_mod.build_key_announce(priv, pub)
    try:
        _send_udp(ann, relay_host, relay_port)
    except OSError as e:
        return json.dumps({"error": f"announce failed: {e}"})
    return json.dumps({"announced": hashlib.sha256(pub).hexdigest(),
                       "to": f"{relay_host}:{relay_port}"})


def send(envelope_hex: str, relay_host: str, relay_port: int) -> str:
    try:
        env = bytes.fromhex(envelope_hex.replace("0x", ""))
    except ValueError:
        return json.dumps({"error": "envelope must be hex"})
    try:
        _send_udp(env, relay_host, relay_port)
    except OSError as e:  # e.g. EMSGSIZE for an over-UDP-limit envelope
        return json.dumps({"error": f"send failed: {e}"})
    return json.dumps({"sent": len(env), "to": f"{relay_host}:{relay_port}"})


VOICE_NOTE = {
    "flag": "0x04",
    "tool": "send_voice",
    "payload": "VOIC + codec + chunk_index + chunk_total + total_bytes + session_id + frame",
    "note": ("voice rides as a payload type of ordinary signed mail; each chunk "
             "verifies on its own and reassembles by index. Loss -> VOICE-NACK."),
}


def check_status(relay_host: str, relay_port: int) -> str:
    import urllib.request
    try:
        with urllib.request.urlopen(f"http://{relay_host}:{int(relay_port) + 1}/status",
                                    timeout=5) as r:
            body = r.read().decode()
    except Exception as e:
        return json.dumps({"error": f"relay unreachable: {e}", "voice": VOICE_NOTE})
    try:
        status = json.loads(body)
    except ValueError:
        return json.dumps({"relay_raw": body, "voice": VOICE_NOTE})
    if isinstance(status, dict):
        status.setdefault("voice", VOICE_NOTE)
        return json.dumps(status)
    return json.dumps({"relay": status, "voice": VOICE_NOTE})


VOICE_SOURCE_MAX_BYTES = 2 * 1024 * 1024   # refuse to slurp an arbitrary huge file
VOICE_SOURCE_EXTS = (".wav", ".pcm", ".raw", ".opus", ".ogg", ".ulaw", ".s16", ".bin")


def _read_voice_source(path, data_hex):
    """Return (audio_bytes, meta). WAV is unwrapped with the stdlib wave module
    (headers stripped, PCM frames kept); anything else is treated as raw
    Opus/PCM. This tool does NOT transcode — the caller picks the codec.

    The path is a trust boundary: an MCP caller must not be able to point this at
    a key ring or /etc/passwd and mail it out. Only audio-looking files are read
    (extension allow-list or a RIFF/WAVE header); anything else needs data_hex."""
    if data_hex:
        data_hex = data_hex.strip()
        if len(data_hex) > 2 * VOICE_SOURCE_MAX_BYTES:
            raise ValueError("data_hex is larger than any legal voice session")
        try:
            return bytes.fromhex(data_hex.replace("0x", "")), {"source": "hex"}
        except ValueError:
            raise ValueError("data_hex must be hex")
    if not path:
        raise ValueError("provide path (wav/pcm file) or data_hex")
    path = os.path.expanduser(os.path.expandvars(str(path)))
    try:
        size = os.path.getsize(path)
    except OSError as e:
        raise ValueError(f"cannot read {path!r}: {e.strerror}")
    if size > VOICE_SOURCE_MAX_BYTES:
        raise ValueError(f"{path} is {size}B; voice sources must be under "
                         f"{VOICE_SOURCE_MAX_BYTES}B (512 kb at 8 kHz mono is a long memo)")
    with open(path, "rb") as fh:
        blob = fh.read(VOICE_SOURCE_MAX_BYTES + 1)
    is_wav = blob[:4] == b"RIFF" and blob[8:12] == b"WAVE"
    if not is_wav and not path.lower().endswith(VOICE_SOURCE_EXTS):
        raise ValueError(
            "voice source must be a .wav/.pcm/.raw/.opus/.ogg file (or a RIFF/WAVE); "
            "refusing to read an arbitrary file — pass data_hex for raw bytes")
    if is_wav:
        import io
        import wave
        with wave.open(io.BytesIO(blob), "rb") as w:
            meta = {"source": "wav", "sample_rate": w.getframerate(),
                    "channels": w.getnchannels(), "sample_width": w.getsampwidth(),
                    "frames": w.getnframes()}
            if meta["channels"] != 1:
                raise ValueError(
                    f"WAV has {meta['channels']} channels; CHHK voice is mono — "
                    "downmix to mono before sending")
            return w.readframes(w.getnframes()), meta
    return blob, {"source": "raw", "path": path}


def send_voice(path: str = "", recipient_key_hash: str = "",
               relay_host: str = "127.0.0.1", relay_port: int = 9000,
               data_hex: str = "", codec: int = 1,
               chunk_bytes: int = 400, ttl_hours: int = 72,
               check: bool = True) -> str:
    """Chunk raw audio (or a WAV file), seal every chunk as VOICE mail, send all.

    Provide either `path` (wav/pcm file) or `data_hex` (raw bytes hex).
    Returns per-session counts, digests, and (check=True) relay status after send.
    """
    try:
        ttl_hours = int(ttl_hours)
        if not (1 <= ttl_hours <= 24 * 365):
            return json.dumps({"error": "ttl_hours must be 1..8760"})
        chunk_bytes = int(chunk_bytes)
        if not (1 <= chunk_bytes <= 1024):
            return json.dumps({"error": "chunk_bytes must be 1..1024"})
        if codec not in env_mod.VOICE_CODECS:
            return json.dumps({"error": "codec must be 1 (opus 16k) or 2 (mulaw 8k)"})
        rkh = bytes.fromhex(recipient_key_hash.replace("0x", ""))
        if len(rkh) != 32:
            return json.dumps({"error": "recipient_key_hash must be 32 bytes hex"})
        if not path and not data_hex:
            return json.dumps({"error": "provide path (wav/pcm file) or data_hex"})
        data, meta = _read_voice_source(path, data_hex)
    except Exception as e:  # bad wav/hex/path must never crash the tool
        return json.dumps({"error": f"{type(e).__name__}: {e}"})
    if not data:
        return json.dumps({"error": "voice source is empty"})
    warm = None
    if meta.get("source") == "wav":
        want = 16000 if codec == env_mod.CODEC_OPUS_16K else 8000
        if meta["sample_rate"] != want:
            warm = (f"sample_rate {meta['sample_rate']}Hz but codec "
                    f"{env_mod.VOICE_CODECS[codec]} expects {want}Hz — "
                    "no transcoding is done here")
    try:
        chunks = env_mod.chunk_voice(data, chunk_bytes)
    except ValueError as e:
        return json.dumps({"error": str(e)})
    priv = _get_priv()
    pub = _pub(priv)
    sid = os.urandom(8)
    expires_at = int(time.time()) + ttl_hours * 3600
    envelopes = env_mod.seal_voice(sid, codec, data, priv, pub, rkh,
                                   expires_at, chunk_bytes=chunk_bytes)
    oversized = [len(e) for e in envelopes if len(e) > 65507]  # UDP payload ceiling
    if oversized:
        return json.dumps({"error": f"envelope of {oversized[0]}B exceeds the 65507B UDP "
                                    "payload limit; lower chunk_bytes"})
    digests = []
    try:
        for env in envelopes:
            _send_udp(env, relay_host, relay_port)
            digests.append(hashlib.sha256(env).hexdigest())
    except OSError as e:
        return json.dumps({"error": f"send failed after {len(digests)} of "
                                    f"{len(envelopes)} chunks: {e}",
                           "session_id": sid.hex(), "digests": digests})
    out = {"sent": len(envelopes), "session_id": sid.hex(),
           "codec": env_mod.VOICE_CODECS[codec], "chunk_bytes": chunk_bytes,
           "total_bytes": len(data), "chunks": chunks[0]["chunk_total"],
           "digests": digests, "to": f"{relay_host}:{relay_port}", "source": meta}
    if warm:
        out["warning"] = warm
    if check:
        time.sleep(0.15)
        try:
            import urllib.request
            with urllib.request.urlopen(
                    f"http://{relay_host}:{int(relay_port) + 1}/status",
                    timeout=3) as r:
                out["relay"] = json.loads(r.read().decode())
        except Exception as e:
            out["relay"] = {"error": f"status unavailable: {e}"}
    return json.dumps(out)


def my_key_id() -> str:
    pub = _pub(_get_priv())
    out = {"key_id": hashlib.sha256(pub).hexdigest()}
    try:
        out["device_hash"] = _get_device_hash()
    except (RuntimeError, ValueError):
        out["device_hash"] = None
        out["device_note"] = "call set_device(device_key_hash=...) to enable speak"
    return json.dumps(out)


def set_device(device_key_hash: str) -> str:
    """Configure the owner's device key hash once (the addressee of `speak`).

    Stored 0600 beside the agent key. The device must ALSO list this agent's key
    id in its contacts file; configuring the address grants no display rights.
    """
    try:
        device_hash = _normalize_hash(device_key_hash)
    except ValueError as e:
        return json.dumps({"error": str(e)})
    fd = os.open(_DEVICE_FILE, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as fh:
        fh.write(device_hash + "\n")
    return json.dumps({
        "configured": True, "device_hash": device_hash,
        "note": ("speak targets this device; the device shows/spoken-plays SHOW "
                 "mail only if this agent's key id is in its CONTACTS file"),
    })


def _speak_target():
    """Return (device_hash_bytes, device_hash_hex) or raise RuntimeError/ValueError."""
    device_hex = _get_device_hash()
    return bytes.fromhex(device_hex), device_hex


def _relay_after(relay_host, relay_port):
    """Best-effort status read; never raises."""
    try:
        import urllib.request
        with urllib.request.urlopen(
                f"http://{relay_host}:{int(relay_port) + 1}/status", timeout=3) as r:
            return json.loads(r.read().decode())
    except Exception as e:  # status is informational, never fatal
        return {"error": f"status unavailable: {e}"}


def speak(text: str, relay_host: str = "127.0.0.1", relay_port: int = 9000,
          hold_s: int = 30, ttl_hours: int = 72, deliver: bool = True,
          check: bool = True) -> str:
    """Seal a SHOW-flagged text envelope to the configured device and send it.

    The agent 'speaks' by mailing the device. Returns the envelope digest (plus
    the hex envelope so a caller can deliver it via `send`). Screen takeover is
    the DEVICE's decision: it only honors SHOW from contacts. The payload is
    text to display, never a command.
    """
    try:
        rkh, device_hex = _speak_target()
        ttl_hours = int(ttl_hours)
        if not (1 <= ttl_hours <= 24 * 365):
            return json.dumps({"error": "ttl_hours must be 1..8760"})
        priv = _get_priv()
        pub = _pub(priv)
        expires_at = int(time.time()) + ttl_hours * 3600
        env = env_mod.build_display(text, priv, rkh, expires_at, os.urandom(16),
                                    hold_s=hold_s)
    except (RuntimeError, ValueError, TypeError) as e:
        return json.dumps({"error": f"{type(e).__name__}: {e}"})
    digest = hashlib.sha256(env).hexdigest()
    out = {"speak": True, "digest": digest, "envelope": env.hex(),
           "to_device": device_hex, "from_key_id": hashlib.sha256(pub).hexdigest(),
           "flags": "0x08", "hold_s": int(hold_s), "expires_at": expires_at,
           "delivered": False}
    if not deliver:
        return json.dumps(out)
    try:
        _send_udp(env, relay_host, relay_port)
    except OSError as e:
        out["error"] = f"sealed but send failed: {e}"
        return json.dumps(out)
    out["delivered"] = True
    out["to"] = f"{relay_host}:{relay_port}"
    if check:
        time.sleep(0.15)
        out["relay"] = _relay_after(relay_host, relay_port)
    return json.dumps(out)


def speak_voice(wav_path: str = "", relay_host: str = "127.0.0.1",
                relay_port: int = 9000, data_hex: str = "", codec: int = 1,
                chunk_bytes: int = 400, ttl_hours: int = 72,
                deliver: bool = True, check: bool = True) -> str:
    """Send SHOW+VOICE mail to the configured device: it speaks the message aloud.

    Provide a mono WAV path (`wav_path`) or raw Opus/PCM bytes (`data_hex`). Every
    chunk is sealed with flags 0x0C (SHOW|VOICE) and is independently signed; the
    device reassembles and plays through the voice-kit speaker, but only if the
    sender is in its contacts file.
    """
    try:
        rkh, device_hex = _speak_target()
        ttl_hours = int(ttl_hours)
        if not (1 <= ttl_hours <= 24 * 365):
            return json.dumps({"error": "ttl_hours must be 1..8760"})
        chunk_bytes = int(chunk_bytes)
        if not (1 <= chunk_bytes <= 1024):
            return json.dumps({"error": "chunk_bytes must be 1..1024"})
        if codec not in env_mod.VOICE_CODECS:
            return json.dumps({"error": "codec must be 1 (opus 16k) or 2 (mulaw 8k)"})
        if not wav_path and not data_hex:
            return json.dumps({"error": "provide wav_path or data_hex"})
        data, meta = _read_voice_source(wav_path, data_hex)
    except Exception as e:  # bad wav/hex/path/config must never crash the tool
        return json.dumps({"error": f"{type(e).__name__}: {e}"})
    if not data:
        return json.dumps({"error": "voice source is empty"})
    warm = None
    if meta.get("source") == "wav":
        want = 16000 if codec == env_mod.CODEC_OPUS_16K else 8000
        if meta["sample_rate"] != want:
            warm = (f"sample_rate {meta['sample_rate']}Hz but codec "
                    f"{env_mod.VOICE_CODECS[codec]} expects {want}Hz — "
                    "no transcoding is done here")
    try:
        chunks = env_mod.chunk_voice(data, chunk_bytes)
        priv = _get_priv()
        pub = _pub(priv)
        sid = os.urandom(8)
        expires_at = int(time.time()) + ttl_hours * 3600
        envelopes = env_mod.seal_voice(sid, codec, data, priv, pub, rkh,
                                       expires_at, chunk_bytes=chunk_bytes,
                                       extra_flags=env_mod.SHOW_FLAG)
    except (RuntimeError, ValueError) as e:
        return json.dumps({"error": f"{type(e).__name__}: {e}"})
    oversized = [len(e) for e in envelopes if len(e) > 65507]
    if oversized:
        return json.dumps({"error": f"envelope of {oversized[0]}B exceeds the 65507B "
                                    "UDP payload limit; lower chunk_bytes"})
    digests = []
    if deliver:
        try:
            for env in envelopes:
                _send_udp(env, relay_host, relay_port)
                digests.append(hashlib.sha256(env).hexdigest())
        except OSError as e:
            return json.dumps({"error": f"send failed after {len(digests)} of "
                                        f"{len(envelopes)} chunks: {e}",
                               "session_id": sid.hex(), "digests": digests})
    else:
        digests = [hashlib.sha256(env).hexdigest() for env in envelopes]
    out = {"speak_voice": True, "flags": "0x0c", "session_id": sid.hex(),
           "to_device": device_hex, "codec": env_mod.VOICE_CODECS[codec],
           "chunk_bytes": chunk_bytes, "total_bytes": len(data),
           "chunks": chunks[0]["chunk_total"], "digests": digests,
           "delivered": bool(deliver), "expires_at": expires_at,
           "source": meta}
    if warm:
        out["warning"] = warm
    if deliver:
        out["to"] = f"{relay_host}:{relay_port}"
        if check:
            time.sleep(0.15)
            out["relay"] = _relay_after(relay_host, relay_port)
    return json.dumps(out)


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
    "Read a relay's status endpoint (queue depth, pending, pins, drops) plus a "
    "voice-mail note (flag 0x04, send_voice)."))
server.add_tool(send_voice, name="send_voice", description=(
    "Send a voice mail end to end: chunk a wav/pcm source into 400B VOICE "
    "frames, seal EACH chunk as signed mail (flag 0x04), and deliver all to a "
    "relay. Provide path= or data_hex=; returns session id and chunk digests."))
server.add_tool(set_device, name="set_device", description=(
    "Configure the owner's device key hash once (32-byte hex). This is the "
    "address `speak`/`speak_voice` mail; it grants no display rights — the "
    "device honors SHOW only from keys in its contacts file."))
server.add_tool(speak, name="speak", description=(
    "Speak through the owner's device: seal a SHOW-flagged text envelope "
    "(flag 0x08) addressed to the configured device and send it to a relay. "
    "The device may take over its OLED for hold_s seconds; it is contact-gated, "
    "ignorable and never executable. Returns the envelope digest."))
server.add_tool(speak_voice, name="speak_voice", description=(
    "Speak aloud through the owner's device: chunk a wav/pcm source, seal every "
    "chunk as SHOW+VOICE mail (flags 0x0C), and send to a relay. The device "
    "reassembles and plays it through the voice-kit speaker if the sender is a "
    "contact. Returns session id and chunk digests."))
server.add_tool(my_key_id, name="my_key_id", description=(
    "This agent's CHHK key id (sha256 of its public key) and configured device "
    "hash, if set."))

if __name__ == "__main__":
    import anyio
    anyio.run(server.run_stdio_async)
