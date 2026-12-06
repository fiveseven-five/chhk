"""CHHK v1.1 envelope tests: header tamper, expiry, wrong key, round-trip."""
import os
import sys
import time

import pytest

sys.path.insert(0, sys.path[0])

from chhk.envelope import build, parse, VERSION
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat


def _keys():
    priv = Ed25519PrivateKey.generate()
    pub = priv.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)
    return priv, pub


def _build(priv, pub, msg=b'hello', expires_at=None, nonce=None):
    if expires_at is None:
        expires_at = int(time.time()) + 3600
    if nonce is None:
        nonce = b'\x01' * 16
    return build(msg, priv, pub, b'\x02' * 32, expires_at, nonce)


def test_header_tamper_rejected():
    """Flipping any signed header byte must fail signature verification."""
    priv, pub = _keys()
    env = _build(priv, pub)
    HOP_BYTES = {94, 95}  # hop_count is mutable per hop by design (unsigned)
    for i in range(98):  # all header bytes (magic..sig_len)
        if i in HOP_BYTES:
            continue
        tampered = bytearray(env)
        tampered[i] ^= 0x01
        with pytest.raises(ValueError):
            parse(bytes(tampered), pub)  # any ValueError = rejection (bad magic OR sig fail)


def test_expiry_rejected():
    """An envelope whose expires_at is in the past must be rejected."""
    priv, pub = _keys()
    env = _build(priv, pub, expires_at=int(time.time()) + 3600)
    with pytest.raises(ValueError, match='envelope expired'):
        parse(env, pub, now=int(time.time()) + 7200)
    # and the same envelope is accepted before expiry
    assert parse(env, pub, now=int(time.time()))['verified'] is True


def test_wrong_key_rejected():
    """Verification with a different recipient key must fail."""
    priv, pub = _keys()
    env = _build(priv, pub)
    other_priv, other_pub = _keys()
    with pytest.raises(ValueError, match='signature verification failed'):
        parse(env, other_pub)


def test_round_trip():
    """Build then parse returns the original payload and verified flag."""
    priv, pub = _keys()
    msg = b'round-trip payload'
    env = _build(priv, pub, msg=msg)
    result = parse(env, pub)
    assert result['payload'] == msg
    assert result['verified'] is True
    assert result['version'] == VERSION
    assert result['sha256'] == __import__('hashlib').sha256(msg).hexdigest()


# ---- Edge-case battery (added by first-ten-users redesign, hostile-tester persona) ----

def test_empty_payload_roundtrip():
    """Empty payload must survive the full sign/verify round-trip."""
    priv, pub = _keys()
    env = build(b"", priv, pub, b"\x22" * 32, int(time.time()) + 3600, os.urandom(16))
    d = parse(env, priv.public_key())
    assert d["verified"] is True and d["payload"] == b""


def test_large_payload_roundtrip():
    """100KB payload: hash-pinning + signature must hold at size."""
    priv, pub = _keys()
    msg = os.urandom(100_000)
    env = build(msg, priv, pub, b"\x22" * 32, int(time.time()) + 3600, os.urandom(16))
    d = parse(env, priv.public_key())
    assert d["payload"] == msg


def test_truncated_envelope_rejected():
    """Every truncation of a valid envelope must raise, never parse partially."""
    priv, pub = _keys()
    env = build(b"payload", priv, pub, b"\x22" * 32, int(time.time()) + 3600, os.urandom(16))
    for cut in range(1, min(len(env), 130)):
        with pytest.raises(ValueError):
            parse(env[:-cut], priv.public_key())


def test_zero_nonce_accepted_consistently():
    """All-zero nonce is structurally legal (build accepts it) — parse must agree."""
    priv, pub = _keys()
    env = build(b"m", priv, pub, b"\x22" * 32, int(time.time()) + 3600, b"\x00" * 16)
    d = parse(env, priv.public_key())   # consistency is the contract
    assert d["verified"] is True


def test_payload_tamper_rejected():
    """Flipping a payload byte must break the content hash -> signature input."""
    priv, pub = _keys()
    env = build(b"original", priv, pub, b"\x22" * 32, int(time.time()) + 3600, os.urandom(16))
    bad = bytearray(env)
    bad[-1] ^= 0x01
    with pytest.raises(ValueError):
        parse(bytes(bad), priv.public_key())
