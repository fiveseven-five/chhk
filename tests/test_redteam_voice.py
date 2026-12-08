"""RED TEAM: voice session binding, total_bytes lies, NACK amplification.

  C1  session mixing when the transport does not bind a sender     -> API hazard
  C2  total_bytes lie: 255x1024 B buffered under a 65 535 B claim  -> claim broken
  C3  session hijack: first arriving chunk wins the binding        -> DoS, mitigated
  C4  NACK amplification ratio (no auto-responder in this repo)    -> survives
  C5  a genuine 150 x 400 B session still reassembles byte-exact   -> regression

Run: python -m pytest tests/redteam_voice.py -q
"""
import hashlib
import os
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "chhk"))

import envelope as E  # noqa: E402


def _chunk(sid, codec, idx, total, total_bytes, frame):
    return E.build_voice(sid, codec, idx, total, total_bytes, frame)


# ------------------------------------------------------------------ C1 mixing
def test_unbound_assembler_can_mix_two_speakers_into_one_session():
    """session_id travels in clear (VOICE-NACK). An attacker who overhears it can
    fill a gap with their own signed chunk. If the transport does not pass
    sender_key_id, the assembler accepts it and the audio mixes speakers.

    The shipped mesh endpoint (scripts/mesh_sim.py) pre-binds sender_key_id, so
    the end-to-end claim survives there — but the assembler's default is unsafe.
    """
    sid = b"\x42" * 8
    total = 12
    victim0 = _chunk(sid, E.CODEC_OPUS_16K, 0, 3, total, b"GOOD")
    victim2 = _chunk(sid, E.CODEC_OPUS_16K, 2, 3, total, b"END!")
    evil1 = _chunk(sid, E.CODEC_OPUS_16K, 1, 3, total, b"EVIL")

    unbound = E.VoiceAssembler(sid)
    unbound.add(victim0)
    unbound.add(victim2)
    unbound.add(evil1, sender_key_id="mallory")
    assert unbound.complete()
    assert unbound.reassemble() == b"GOOD" + b"EVIL" + b"END!"

    bound = E.VoiceAssembler(sid, sender_key_id="victim")
    bound.add(victim0, sender_key_id="victim")
    with pytest.raises(ValueError, match="sender mismatch"):
        bound.add(evil1, sender_key_id="mallory")
    assert not bound.complete()


# ------------------------------------------------------- C2 total_bytes lie
def test_total_bytes_lie_cannot_buffer_four_times_the_ceiling():
    """Each frame must be <= total_bytes, but the SUM was never checked: 255
    chunks of 1024 B under a 65 535 B claim buffer 261 120 B (~4x), 'complete'
    reports True, is_voice_session_complete() says True, and reassemble() then
    raises. Bound the running total at ingest."""
    sid = b"\x43" * 8
    ceiling = E.MAX_SESSION_BYTES            # 65 535
    payloads = [_chunk(sid, E.CODEC_OPUS_16K, i, 255, ceiling, b"\x00" * 1024)
                for i in range(255)]
    asm = E.VoiceAssembler(sid)
    accepted = 0
    with pytest.raises(ValueError, match="total_bytes"):
        for p in payloads:
            asm.add(p)
            accepted += 1
    assert accepted * 1024 <= ceiling, f"buffered {accepted * 1024}B past the ceiling"
    assert not asm.complete()
    assert E.is_voice_session_complete(asm) is False
    assert asm.status()["bytes_have"] <= ceiling


def test_small_overrun_session_is_refused_at_ingest():
    sid = b"\x44" * 8
    asm = E.VoiceAssembler(sid)
    asm.add(_chunk(sid, E.CODEC_OPUS_16K, 0, 4, 1000, b"a" * 400))
    asm.add(_chunk(sid, E.CODEC_OPUS_16K, 1, 4, 1000, b"b" * 400))
    with pytest.raises(ValueError, match="total_bytes"):
        asm.add(_chunk(sid, E.CODEC_OPUS_16K, 2, 4, 1000, b"c" * 400))
    assert not asm.complete()


# ------------------------------------------------------------- C3 hijack/DoS
def test_first_arriving_chunk_binds_the_session_and_can_deny_the_owner():
    """With sender binding supplied by the transport, whoever arrives first owns
    the session id: an attacker who saw the id in a NACK can bind it to their
    key and the real sender's chunks are then rejected. Impact is denial, not
    injection (no mixing) — and only if the endpoint did not pre-bind."""
    sid = b"\x45" * 8
    asm = E.VoiceAssembler(sid)
    asm.add(_chunk(sid, E.CODEC_OPUS_16K, 0, 2, 8, b"EVIL"), sender_key_id="mallory")
    with pytest.raises(ValueError, match="sender mismatch"):
        asm.add(_chunk(sid, E.CODEC_OPUS_16K, 1, 2, 8, b"good"), sender_key_id="victim")

    # pre-bound (the shipped endpoint's shape): the hijack is refused outright
    pre = E.VoiceAssembler(sid, sender_key_id="victim")
    with pytest.raises(ValueError, match="sender mismatch"):
        pre.add(_chunk(sid, E.CODEC_OPUS_16K, 0, 2, 8, b"EVIL"), sender_key_id="mallory")


# --------------------------------------------------------- C4 NACK amplification
def test_nack_request_is_small_but_names_a_large_retransmit():
    """A ~500 B signed NACK can name 150 missing chunks = 60 000 B of retransmit
    (~120x). In this repo nothing auto-responds to a NACK: the repair is a
    test/sim-driven, out-of-band action (scripts/mesh_sim.py), so a forged NACK
    is inert text mail. If an auto-responder is added, it must authenticate the
    requester and cap the resend."""
    sid = b"\x46" * 8
    body = E.build_voice_nack(sid, range(150), chunk_total=150)
    retransmit = 150 * E.VOICE_CHUNK_BYTES
    assert len(body) < 700
    assert retransmit / len(body) > 80
    # no code path consumes this string and retransmits (grep-verified in report)


# ------------------------------------------------------------- C5 regression
def test_genuine_40s_session_still_reassembles_byte_exact():
    data = os.urandom(E.VOICE_RECORD_CAP_BYTES)     # 60 000 B == 150 chunks
    sid = b"\x47" * 8
    chunks = E.chunk_voice(data)
    asm = E.VoiceAssembler(sid, sender_key_id="alice")
    for c in chunks:
        asm.add(E.build_voice(sid, E.CODEC_OPUS_16K, c["chunk_index"],
                              c["chunk_total"], c["total_bytes"], c["frame"]),
                sender_key_id="alice")
    assert asm.complete()
    assert E.is_voice_session_complete(asm) is True
    assert asm.reassemble() == data
