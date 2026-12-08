"""Regression tests for the 2026-12-08 residual audit (voice layer, relay dedup).

Each test pins a bug that was reproduced before the fix. Run from the repo root:
    python -m pytest chhk/ -q
"""
import hashlib
import os
import socket
import sys
import time

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)

from chhk.envelope import (  # noqa: E402
    CODEC_MULAW_8K, CODEC_OPUS_16K, VOICE_MAX_FRAME_BYTES, VoiceAssembler,
    build, build_voice, build_voice_nack, parse_voice)
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey  # noqa: E402
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat  # noqa: E402


def _keys():
    priv = Ed25519PrivateKey.generate()
    return priv, priv.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)


# ------------------------------------------------------------------ voice layer

def test_codec_mismatch_is_rejected_not_silently_mixed():
    sid = b'\x11' * 8
    p0 = build_voice(sid, CODEC_OPUS_16K, 0, 2, 8, b'aaaa')
    p1 = build_voice(sid, CODEC_MULAW_8K, 1, 2, 8, b'bbbb')   # same sizes, wrong codec
    asm = VoiceAssembler()
    asm.add(p0)
    with pytest.raises(ValueError, match='metadata mismatch'):
        asm.add(p1)


def test_session_rejects_a_chunk_from_another_sender():
    sid = b'\x22' * 8
    p0 = build_voice(sid, CODEC_OPUS_16K, 0, 2, 8, b'good')
    evil = build_voice(sid, CODEC_OPUS_16K, 1, 2, 8, b'EVIL')
    asm = VoiceAssembler(sid, sender_key_id='alice')
    asm.add(p0, sender_key_id='alice')
    with pytest.raises(ValueError, match='sender mismatch'):
        asm.add(evil, sender_key_id='mallory')
    with pytest.raises(ValueError, match='sender_key_id required'):
        asm.add(evil)                       # binding is not optional once set


def test_nack_rejects_index_255():
    # chunk_total <= 255 and index < chunk_total, so 255 is never a legal index.
    with pytest.raises(ValueError, match='out of range'):
        build_voice_nack(b'\x33' * 8, [255], chunk_total=255)
    # 254 is the highest legal index
    assert b'missing=254' in build_voice_nack(b'\x33' * 8, [254], chunk_total=255)


def test_frame_larger_than_one_datagram_is_refused():
    # 64 KiB in one frame cannot share a UDP datagram with the 98-byte header.
    with pytest.raises(ValueError, match='datagram'):
        build_voice(b'\x44' * 8, CODEC_OPUS_16K, 0, 1, 65535, b'\x00' * 65535)
    # the ceiling itself is legal
    p = build_voice(b'\x44' * 8, CODEC_OPUS_16K, 0, 1, VOICE_MAX_FRAME_BYTES,
                    b'\x00' * VOICE_MAX_FRAME_BYTES)
    assert parse_voice(p)['frame_len'] == VOICE_MAX_FRAME_BYTES
    # and a hand-built over-size payload is refused on parse too
    bad = (b'VOIC' + bytes([CODEC_OPUS_16K, 0, 1]) + (2000).to_bytes(2, 'big')
           + b'\x44' * 8 + b'\x00' * (VOICE_MAX_FRAME_BYTES + 1))
    with pytest.raises(ValueError, match='datagram'):
        parse_voice(bad)


# ------------------------------------------------------------------ relay

def _free_port():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.bind(('127.0.0.1', 0))
    p = s.getsockname()[1]
    s.close()
    return p


def _relay(**kw):
    import relay as relay_mod
    return relay_mod.Relay(_free_port(), **kw)


def test_relay_does_not_collapse_identical_bodies_from_different_senders():
    from relay import Relay
    a, ap = _keys()
    b, bp = _keys()
    keydir = {hashlib.sha256(ap).hexdigest(): a.public_key(),
              hashlib.sha256(bp).hexdigest(): b.public_key()}
    port = _free_port()
    node = Relay(port, keydir=keydir)
    try:
        now = int(time.time()) + 3600
        env_a = build(b'hello', a, ap, b'\x22' * 32, now, os.urandom(16))
        env_b = build(b'hello', b, bp, b'\x22' * 32, now, os.urandom(16))
        node.sock.sendto(env_a, ('127.0.0.1', port))
        time.sleep(0.2)
        node.sock.sendto(env_b, ('127.0.0.1', port))
        time.sleep(0.2)
        st = node.status()
        assert st['seen'] == 2, st
        assert st['queue_depth'] == 2, st
        # the same envelope twice is still deduped
        node.sock.sendto(env_a, ('127.0.0.1', port))
        time.sleep(0.2)
        assert node.status()['seen'] == 2
    finally:
        node.sock.close()


def test_relay_status_exposes_queued_digests_for_the_daemon():
    from relay import Relay
    priv, pub = _keys()
    kid = hashlib.sha256(pub).hexdigest()
    port = _free_port()
    node = Relay(port, keydir={kid: priv.public_key()})
    try:
        env = build(b'digest me', priv, pub, b'\x22' * 32,
                    int(time.time()) + 3600, os.urandom(16))
        node.sock.sendto(env, ('127.0.0.1', port))
        time.sleep(0.25)
        st = node.status()
        assert st['digests'], st
        assert hashlib.sha256(b'digest me').hexdigest() in st['digests']
    finally:
        node.sock.close()


def test_relay_increments_hop_count_when_forwarding():
    from relay import Relay
    priv, pub = _keys()
    kid = hashlib.sha256(pub).hexdigest()
    pa, pb = _free_port(), _free_port()
    a = Relay(pa, peers=[pb], keydir={kid: priv.public_key()})
    b = Relay(pb, keydir={kid: priv.public_key()})
    try:
        env = build(b'hop', priv, pub, b'\x22' * 32,
                    int(time.time()) + 3600, os.urandom(16))
        a.sock.sendto(env, ('127.0.0.1', pa))   # into A, which forwards to B
        deadline = time.time() + 3
        while time.time() < deadline and not b.queue:
            time.sleep(0.05)
        assert b.queue, 'relay B never stored the forwarded envelope'
        assert b.queue[0][0]['hop_count'] == 1, b.queue[0][0]['hop_count']
        assert 'forward_overflows' in b.status()
    finally:
        a.sock.close()
        b.sock.close()
