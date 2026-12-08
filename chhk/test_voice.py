"""Voice mail tests (VOICE-SPEC v0): payload codec, chunking, signing, reassembly.

Voice is a PAYLOAD TYPE of an ordinary signed envelope — the crypto layer is
untouched. These tests pin the wire format, the per-chunk signature isolation,
the loss/reassembly contract, and a live relay round-trip.
"""
import hashlib
import os
import random
import socket
import struct
import sys
import time

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))   # repo root -> `chhk` package
sys.path.insert(0, HERE)                    # flat modules for relay/envelope

from chhk.envelope import (  # noqa: E402
    CODEC_MULAW_8K, CODEC_OPUS_16K, MAX_SESSION_BYTES, VOICE_CHUNK_BYTES,
    VOICE_ENCODER_BPS, VOICE_ENCODER_KBPS, VOICE_FLAG, VOICE_HEADER_LEN,
    VOICE_MAGIC, VOICE_RECORD_CAP_BYTES, VOICE_RECORD_CAP_S, VoiceAssembler,
    build, build_key_announce, build_voice, build_voice_nack, chunk_voice,
    is_voice, is_voice_session_complete, parse, parse_voice, seal_voice)
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey  # noqa: E402
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat  # noqa: E402


def _keys():
    priv = Ed25519PrivateKey.generate()
    pub = priv.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)
    return priv, pub


def _seal_one(payload, priv, pub, rkh=b'\x22' * 32, nonce=None, flags=VOICE_FLAG):
    return build(payload, priv, pub, rkh, int(time.time()) + 3600,
                 nonce or os.urandom(16), flags=flags)


def _valid_payload():
    return build_voice(b'\x11' * 8, CODEC_OPUS_16K, 0, 2, 600, b'A' * 400)


# ---------------------------------------------------------------- roundtrip

@pytest.mark.parametrize('codec', [CODEC_OPUS_16K, CODEC_MULAW_8K])
@pytest.mark.parametrize('idx,total,total_bytes,frame_len',
                         [(0, 3, 1000, 400), (2, 3, 1000, 200), (0, 1, 37, 37)])
def test_build_parse_roundtrip(codec, idx, total, total_bytes, frame_len):
    sid = os.urandom(8)
    frame = os.urandom(frame_len)
    p = build_voice(sid, codec, idx, total, total_bytes, frame)
    d = parse_voice(p)
    assert d['codec'] == codec
    assert d['chunk_index'] == idx and d['chunk_total'] == total
    assert d['total_bytes'] == total_bytes
    assert d['session_id'] == sid.hex()
    assert d['frame'] == frame
    assert d['header_len'] == VOICE_HEADER_LEN == 17
    assert len(p) == VOICE_HEADER_LEN + frame_len
    # header layout is exactly the spec (magic, codec u8, index u8, total u8, u16 BE)
    assert p[:4] == b'VOIC'
    assert p[4] == codec and p[5] == idx and p[6] == total
    assert struct.unpack('>H', p[7:9])[0] == total_bytes


def test_hex_session_id_accepted():
    p = build_voice('a1b2c3d4e5f60708', CODEC_OPUS_16K, 0, 1, 4, b'abcd')
    assert parse_voice(p)['session_id'] == 'a1b2c3d4e5f60708'
    assert is_voice(p)


# ---------------------------------------------------------------- envelope flag

def test_voice_envelope_flag_and_is_voice():
    priv, pub = _keys()
    env = _seal_one(_valid_payload(), priv, pub)
    d = parse(env, pub)
    assert d['verified'] is True
    assert d['flags'] & VOICE_FLAG
    assert is_voice(env) and is_voice(d) and is_voice(d['payload'])
    # plain text mail is not voice
    text = build(b'hello', priv, pub, b'\x22' * 32, int(time.time()) + 3600,
                 os.urandom(16))
    assert not is_voice(text) and not is_voice(parse(text, pub))
    assert not is_voice(None) and not is_voice(b'') and not is_voice(b'VOI')


def test_voice_flag_is_signed_tamper_rejected():
    priv, pub = _keys()
    env = _seal_one(_valid_payload(), priv, pub)
    stripped = bytearray(env)
    stripped[5] = 0x00                      # clear VOICE bit in the signed header
    with pytest.raises(ValueError):
        parse(bytes(stripped), pub)
    flipped_payload = bytearray(env)
    flipped_payload[-1] ^= 0x01             # corrupt one audio byte
    with pytest.raises(ValueError):
        parse(bytes(flipped_payload), pub)


# ---------------------------------------------------------------- rejection

def test_wrong_magic_rejected():
    assert not is_voice(b'XUIC' + b'\x00' * 40)
    with pytest.raises(ValueError, match='bad magic'):
        parse_voice(b'XUIC' + _valid_payload()[4:])


def test_truncated_and_empty_rejected():
    p = _valid_payload()
    for cut in range(0, VOICE_HEADER_LEN):
        with pytest.raises(ValueError, match='truncated'):
            parse_voice(p[:cut])
    with pytest.raises(ValueError, match='frame empty'):
        parse_voice(p[:VOICE_HEADER_LEN])


@pytest.mark.parametrize('payload,msg', [
    (VOICE_MAGIC + struct.pack('>BBBH', 9, 0, 2, 600) + b'\x11' * 8 + b'A' * 300,
     'unsupported voice codec'),
    (VOICE_MAGIC + struct.pack('>BBBH', 1, 0, 0, 600) + b'\x11' * 8 + b'A' * 300,
     'chunk_total must be > 0'),
    (VOICE_MAGIC + struct.pack('>BBBH', 1, 2, 2, 600) + b'\x11' * 8 + b'A' * 300,
     'chunk_index out of range'),
    (VOICE_MAGIC + struct.pack('>BBBH', 1, 0, 2, 0) + b'\x11' * 8 + b'A' * 300,
     'total_bytes must be > 0'),
    (VOICE_MAGIC + struct.pack('>BBBH', 1, 0, 2, 100) + b'\x11' * 8,
     'frame empty'),
    (VOICE_MAGIC + struct.pack('>BBBH', 1, 0, 2, 100) + b'\x11' * 8 + b'A' * 101,
     'frame longer than total_bytes'),
    (VOICE_MAGIC + struct.pack('>BBBH', 1, 0, 1, 10) + b'\x11' * 8 + b'A' * 9,
     'single-chunk'),
])
def test_parse_voice_validation(payload, msg):
    with pytest.raises(ValueError, match=msg):
        parse_voice(payload)


def test_parse_voice_non_bytes_rejected():
    with pytest.raises(ValueError):
        parse_voice('VOIC not bytes')


def test_build_voice_validation():
    good = dict(session_id=b'\x11' * 8, codec=1, chunk_index=0, chunk_total=2,
                total_bytes=600, frame_bytes=b'A' * 400)
    bad = [
        dict(good, session_id=b'\x11' * 7),
        dict(good, session_id='zz' * 8),
        dict(good, codec=3),
        dict(good, chunk_total=0),
        dict(good, chunk_total=256),
        dict(good, chunk_index=2),
        dict(good, chunk_index=-1),
        dict(good, total_bytes=0),
        dict(good, total_bytes=65536),
        dict(good, frame_bytes=b''),
        dict(good, frame_bytes=b'A' * 601),
        dict(good, session_id=b'\x11' * 8, codec=1, chunk_index=0,
             chunk_total=1, total_bytes=10, frame_bytes=b'A' * 9),
    ]
    for kw in bad:
        with pytest.raises(ValueError):
            build_voice(**kw)


# ---------------------------------------------------------------- chunking

def test_chunk_voice_400b_arithmetic():
    # 12.5s of Opus 16k mono is ~100 chunks of 400B; pin the exact shape here.
    chunks = chunk_voice(b'\x00' * 40_000)
    assert len(chunks) == 100
    assert all(len(c['frame']) == 400 for c in chunks)
    assert [c['chunk_index'] for c in chunks] == list(range(100))
    assert {c['chunk_total'] for c in chunks} == {100}
    assert {c['total_bytes'] for c in chunks} == {40_000}
    # a short tail keeps its true length
    tail = chunk_voice(b'\x00' * 401)
    assert len(tail) == 2 and len(tail[-1]['frame']) == 1


def test_chunk_voice_limits():
    with pytest.raises(ValueError, match='empty'):
        chunk_voice(b'')
    with pytest.raises(ValueError, match='65535'):
        chunk_voice(b'\x00' * 65_536)
    assert len(chunk_voice(b'\x00' * 65_535)) == 164
    with pytest.raises(ValueError, match='chunk_total'):
        chunk_voice(b'\x00' * 300, chunk_bytes=1)   # 300 chunks > u8
    with pytest.raises(ValueError, match='chunk_bytes'):
        chunk_voice(b'abc', chunk_bytes=0)
    with pytest.raises(ValueError, match='chunk_bytes'):
        chunk_voice(b'abc', chunk_bytes=1025)


# ---------------------------------------------------------------- sessions

def test_full_session_signed_reassembled_out_of_order():
    priv, pub = _keys()
    sid = os.urandom(8)
    data = os.urandom(400 * 8 + 123)
    envelopes = seal_voice(sid, CODEC_OPUS_16K, data, priv, pub, b'\x22' * 32,
                           int(time.time()) + 3600)
    assert len(envelopes) == 9
    # every chunk is first-class mail: independently signed, distinct content hash
    digests = set()
    payloads = []
    for e in envelopes:
        d = parse(e, pub)
        assert is_voice(d)
        digests.add(d['sha256'])
        payloads.append(d['payload'])
    assert len(digests) == len(envelopes)
    # reassemble in arbitrary (reversed) arrival order
    asm = VoiceAssembler(sid)
    for p in reversed(payloads):
        asm.add(p)
    assert asm.complete() and asm.missing() == []
    assert asm.reassemble() == data
    assert hashlib.sha256(asm.reassemble()).digest() == hashlib.sha256(data).digest()


def test_loss_missing_and_nack_then_fill():
    sid = b'\x33' * 8
    data = os.urandom(2400)   # 6 chunks: indices 0..5
    payloads = [build_voice(sid, CODEC_OPUS_16K, c['chunk_index'], c['chunk_total'],
                            c['total_bytes'], c['frame'])
                for c in chunk_voice(data)]
    asm = VoiceAssembler()
    for p in payloads:
        if parse_voice(p)['chunk_index'] not in (2, 5):
            asm.add(p)
    assert asm.missing() == [2, 5]
    assert not asm.complete()
    with pytest.raises(ValueError, match='incomplete'):
        asm.reassemble()
    nack = build_voice_nack(sid, asm.missing(), chunk_total=5)
    assert nack.startswith(b'VOICE-NACK ' + sid.hex().encode())
    assert b'missing=2,5' in nack and b'total=5' in nack
    for i in (5, 2):                 # resend arrives out of order
        asm.add(payloads[i])
    assert asm.reassemble() == data


def test_assembler_rejects_mismatch_and_conflict():
    sid = b'\x44' * 8
    p0 = build_voice(sid, CODEC_OPUS_16K, 0, 2, 8, b'aaaa')
    p1 = build_voice(sid, CODEC_OPUS_16K, 1, 2, 8, b'bbbb')
    other = build_voice(b'\x55' * 8, CODEC_OPUS_16K, 1, 2, 8, b'bbbb')
    asm = VoiceAssembler()
    assert asm.add(p0)['added'] is True
    assert asm.add(p0)['added'] is False          # exact duplicate idempotent
    with pytest.raises(ValueError, match='session mismatch'):
        asm.add(other)
    conflicting = build_voice(sid, CODEC_OPUS_16K, 0, 2, 8, b'zzzz')
    with pytest.raises(ValueError, match='conflicting duplicate'):
        asm.add(conflicting)
    asm.add(p1)
    assert asm.reassemble() == b'aaaabbbb'
    assert asm.status()['session_id'] == sid.hex()


# ---------------------------------------------------------------- live relay

def _free_udp_port():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.bind(('127.0.0.1', 0))
    port = s.getsockname()[1]
    s.close()
    return port


def test_live_relay_delivers_every_voice_chunk():
    """Voice chunks survive a real relay: TOFU announce, N signed chunks, reassemble
    from the relay queue. Proves no relay change was needed."""
    import relay as relay_mod

    priv, pub = _keys()
    pub_b = pub
    sid = os.urandom(8)
    data = os.urandom(400 * 5 + 77)
    port = _free_udp_port()
    node = relay_mod.Relay(port, peers=[], keydir={})
    try:
        node.sock.sendto(build_key_announce(priv, pub_b), ('127.0.0.1', port))
        time.sleep(0.3)
        envelopes = seal_voice(sid, CODEC_OPUS_16K, data, priv, pub_b, b'\x22' * 32,
                               int(time.time()) + 3600)
        for e in envelopes:
            node.sock.sendto(e, ('127.0.0.1', port))
        deadline = time.time() + 5
        while time.time() < deadline and len(node.queue) < len(envelopes):
            time.sleep(0.05)
        assert node.status()['seen'] == len(envelopes), node.status()
        assert node.status()['verify_failures'] == 0, node.status()
        voice_payloads = [d['payload'] for d, _raw in node.queue
                          if is_voice(d) and d['payload'][:4] == VOICE_MAGIC]
        assert len(voice_payloads) == len(envelopes)
        asm = VoiceAssembler()
        for p in voice_payloads:
            asm.add(p)
        assert asm.reassemble() == data
    finally:
        node.sock.close()


# ------------------------------------------- 40 s record cap (VOICE-40S amendment)
# The firmware recipe is Opus 16 kHz mono @ 12 kbps with PTT_MAX_RECORD_S = 40.
# These tests pin the three facts that make that recipe legal on a u16 wire:
#   1. the full 40 s recording is exactly 150 chunks of 400 B and reassembles
#      byte-exact through the ordinary signed/verified path;
#   2. one chunk past the ceiling is refused, loudly, before anything is sealed;
#   3. the arithmetic that chose 12 kbps lives in the suite, not in a comment.

def test_40s_cap_150_chunks_reassembles_byte_exact():
    """A full 40 s, 60 000 B session: 150 signed chunks, out-of-order, exact."""
    priv, pub = _keys()
    sid = os.urandom(8)
    data = os.urandom(VOICE_RECORD_CAP_BYTES)          # 60 000 B == 40 s @ 12 kbps
    assert len(data) == 150 * VOICE_CHUNK_BYTES
    envelopes = seal_voice(sid, CODEC_OPUS_16K, data, priv, pub, b'\x22' * 32,
                           int(time.time()) + 3600)
    assert len(envelopes) == 150
    payloads, digests = [], set()
    for e in envelopes:
        d = parse(e, pub)                              # every chunk verifies alone
        assert d['verified'] is True and is_voice(d)
        digests.add(d['sha256'])
        payloads.append(d['payload'])
    assert len(digests) == 150                         # 150 distinct datagrams
    assert {parse_voice(p)['chunk_total'] for p in payloads} == {150}
    assert {parse_voice(p)['total_bytes'] for p in payloads} == {60_000}

    order = list(range(150))
    random.Random(40).shuffle(order)                   # 40 s, seed 40 — arbitrary loss order
    asm = VoiceAssembler(sid)
    for i in order[:-1]:
        asm.add(payloads[i])
    assert not asm.complete()
    assert is_voice_session_complete(asm) is False
    assert asm.missing() == [order[-1]]
    asm.add(payloads[order[-1]])
    assert asm.complete()
    assert is_voice_session_complete(asm) is True
    assert asm.reassemble() == data                    # byte-exact, not just hash-equal


def test_over_ceiling_164_chunk_session_rejected():
    """65 600 B (164 x 400 B) is 65 bytes past the u16 ceiling: refuse to build it.

    The assembler can never legitimately see such a session (total_bytes would
    have to lie about its u16 range), so the rejection is enforced at the two
    places that can create one — chunking and payload construction — and the
    completion helper refuses a forged over-ceiling status as defence in depth.
    """
    over = 164 * VOICE_CHUNK_BYTES                     # 65 600 B
    assert over == 65_600 and over > MAX_SESSION_BYTES
    with pytest.raises(ValueError, match='65535'):
        chunk_voice(b'\x00' * over)
    with pytest.raises(ValueError, match='65535'):
        build_voice(b'\x66' * 8, CODEC_OPUS_16K, 0, 164, over, b'\x00' * 400)
    # 65 535 (the ceiling itself, 164 chunks) is still legal — the boundary is exact
    assert len(chunk_voice(b'\x00' * MAX_SESSION_BYTES)) == 164
    # a forged 'complete' status beyond the ceiling is never playable
    forged = {'complete': True, 'total_bytes': over, 'total': 164}
    assert is_voice_session_complete(forged) is False
    assert is_voice_session_complete(forged, max_bytes=65_600) is True  # the knob works
    assert is_voice_session_complete(None) is False
    assert is_voice_session_complete({'complete': True, 'total_bytes': 0, 'total': 1}) is False


def test_doc_40s_at_12kbps_arithmetic():
    """Doc test for the pinned encoder constant — 40 s and 12 kbps are one fact.

    12 kbps = 1 500 B/s; 40 s = 60 000 B = 150 frames x 400 B; the u16 ceiling
    is 65 535 B, so the cap leaves ~8.4% headroom. 16 kbps would need 80 000 B
    and 13.108 kbps would sit exactly on the ceiling — neither is shippable.
    """
    assert VOICE_ENCODER_KBPS == 12 and VOICE_ENCODER_BPS == 12_000
    assert VOICE_RECORD_CAP_S == 40
    bytes_per_sec = VOICE_ENCODER_BPS / 8
    assert bytes_per_sec == 1_500
    assert VOICE_RECORD_CAP_S * bytes_per_sec == 60_000 == VOICE_RECORD_CAP_BYTES

    chunks = chunk_voice(b'\x00' * VOICE_RECORD_CAP_BYTES)
    assert len(chunks) == 150
    assert all(len(c['frame']) == 400 for c in chunks)
    assert {c['chunk_total'] for c in chunks} == {150}
    assert len(chunks) <= 163                          # 400 B frames under the u16 cap

    seconds = VOICE_RECORD_CAP_BYTES * 8 / VOICE_ENCODER_BPS
    assert seconds == 40.0
    # ± one 400 B frame of container rounding (400 B = 0.267 s at 12 kbps)
    assert abs(seconds - 40.0) <= 400 * 8 / VOICE_ENCODER_BPS

    assert VOICE_RECORD_CAP_BYTES <= MAX_SESSION_BYTES
    margin = (MAX_SESSION_BYTES - VOICE_RECORD_CAP_BYTES) / MAX_SESSION_BYTES
    assert 0.05 < margin < 0.15                        # 9% of the ceiling, to be exact
    max_fitting_bps = MAX_SESSION_BYTES * 8 / VOICE_RECORD_CAP_S
    assert 13_100 < max_fitting_bps < 13_200           # 13 107 bit/s is the true ceiling
    assert VOICE_ENCODER_BPS < max_fitting_bps         # 12 kbps fits with room
    assert 16_000 > max_fitting_bps                    # the tempting upgrade does not
    assert VOICE_RECORD_CAP_S * 16_000 / 8 == 80_000 > MAX_SESSION_BYTES

