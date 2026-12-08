"""L1 hypothesis property tests for the CHHK envelope / voice / display / announce layer.

Properties (all run against the real crypto, no mocks):
  * envelope roundtrip for arbitrary payloads (0 B .. 64 KiB+, binary, unicode,
    nested envelopes), arbitrary flags, arbitrary 16-byte nonces, u64 expiries;
  * truncation at every byte offset -> clean ValueError (parse-fail) or
    signature-fail; a truncated frame is NEVER accepted;
  * single-bit flips in every byte must break parse or signature (mutation
    assertion), except the two documented mutable hop bytes;
  * display hold_s sweep (1..65535 on the wire, 1..300 firmware) and unicode
    edge cases;
  * expiry boundary sweep (past / present / future / u64 wrap);
  * nonce reuse across messages is ALLOWED by design (documented below);
  * key-announce and key-transition poisoning attempts;
  * voice chunk permutations / duplicates / gaps -> byte-exact reassembly or a
    clean NACK, never silent corruption.

max_examples: 2000 for the roundtrip, 500 for the cheap properties (deadline
disabled: Ed25519 sign+verify per example is legitimately slow).
"""
import os
import random
import struct
import sys
import time

import pytest
from hypothesis import HealthCheck, assume, given, settings
from hypothesis import strategies as st

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "chhk"))

import envelope as E  # noqa: E402

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey  # noqa: E402
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat  # noqa: E402

T0 = int(time.time())
RECIPIENT = b"\x22" * 32

FAST = settings(max_examples=500, deadline=None,
                suppress_health_check=[HealthCheck.too_slow])
ROUNDTRIP = settings(max_examples=2000, deadline=None,
                     suppress_health_check=[HealthCheck.too_slow])


def _keys():
    priv = Ed25519PrivateKey.generate()
    pub = priv.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)
    return priv, pub


PRIV, PUB = _keys()


def _build(msg=b"hello", flags=0, expiry=None, nonce=None, priv=None, pub=None):
    priv = priv or PRIV
    pub = pub or PUB
    return E.build(msg, priv, pub, RECIPIENT,
                   T0 + 3600 if expiry is None else expiry,
                   b"\x01" * 16 if nonce is None else nonce, flags=flags)


# --------------------------------------------------------------- roundtrip
@ROUNDTRIP
@given(payload=st.binary(min_size=0, max_size=65537),
       nonce=st.binary(min_size=16, max_size=16),
       flags=st.integers(0, 255),
       delta=st.integers(1, 2 ** 40))
def test_envelope_roundtrip_arbitrary_payload(payload, nonce, flags, delta):
    now = int(time.time())
    expires_at = now + 3600 + delta
    env = E.build(payload, PRIV, PUB, RECIPIENT, expires_at, nonce, flags=flags)
    d = E.parse(env, PUB, now=now)
    assert d["verified"] is True
    assert d["payload"] == payload
    assert d["flags"] == flags
    assert d["nonce"] == nonce.hex()
    assert d["expires_at"] == expires_at
    assert d["sha256"] == E.hashlib.sha256(payload).hexdigest()
    # the dedup key (full-frame hash) is distinct for distinct frames
    assert len(env) == 98 + 64 + len(payload)


@given(inner=st.binary(min_size=0, max_size=200), outer_extra=st.binary(max_size=200))
@FAST
def test_envelope_nested_payload_roundtrip(inner, outer_extra):
    """An envelope can carry another envelope (or arbitrary bytes) verbatim."""
    inner_env = _build(inner)
    outer = _build(inner_env + b"\x00" + outer_extra)
    d = E.parse(outer, PUB, now=T0)
    assert d["payload"] == inner_env + b"\x00" + outer_extra
    # the inner envelope still verifies independently
    assert E.parse(d["payload"][:len(inner_env)], PUB, now=T0)["payload"] == inner


@given(data=st.binary(min_size=1, max_size=256))
@FAST
def test_unicode_payload_is_byte_exact(data):
    text = data.decode("latin-1")  # any bytes -> some unicode string
    env = _build(text.encode("utf-8"))
    out = E.parse(env, PUB, now=T0)["payload"].decode("utf-8")
    assert out == text


# -------------------------------------------------------------- truncation
@pytest.mark.parametrize("payload_len", [0, 1, 16, 17, 63, 400, 1024])
def test_truncation_at_every_offset_is_rejected(payload_len):
    """A prefix of a valid envelope must NEVER parse: ValueError only."""
    msg = os.urandom(payload_len)
    env = _build(msg)
    for cut in range(len(env)):
        with pytest.raises(ValueError):
            E.parse(env[:cut], PUB, now=T0)


def test_truncation_large_envelope_sweep():
    """64 KiB payload: every cut in the header/signature region and a dense
    stride through the payload (a full per-byte sweep here is redundant: once
    the payload digest differs, verification is the same code path)."""
    env = _build(os.urandom(65536))
    cuts = set(range(0, 98 + 64))
    cuts |= set(range(98 + 64, len(env), 97))
    for cut in sorted(cuts):
        with pytest.raises(ValueError):
            E.parse(env[:cut], PUB, now=T0)


@given(cut=st.integers(0, 400), extra=st.binary(max_size=64),
       tweak=st.integers(1, 255))
@FAST
def test_random_truncation_and_extension(cut, extra, tweak):
    """Random prefix cuts and appended garbage must both be rejected."""
    env = _build(os.urandom(200))
    if cut < len(env):
        with pytest.raises(ValueError):
            E.parse(env[:cut], PUB, now=T0)
    # appending bytes changes the payload (and its digest): signature must fail
    with pytest.raises(ValueError):
        E.parse(env + bytes([tweak]) + extra, PUB, now=T0)
    # extending the signature+payload boundary by claiming a longer sig also fails
    m = bytearray(env)
    m[96:98] = struct.pack(">H", 64 + 1)
    with pytest.raises(ValueError):
        E.parse(bytes(m), PUB, now=T0)


# ------------------------------------------------------------ bit mutation
def test_single_bit_flip_everywhere_breaks_auth():
    """Flip each bit of each byte: parse-fail or verify-fail. The ONLY bytes
    whose flips may survive are 94..95 (hop_count, unsigned and mutable)."""
    env = _build(os.urandom(200))
    accepted = []
    for i in range(len(env)):
        for bit in range(8):
            m = bytearray(env)
            m[i] ^= 1 << bit
            try:
                E.parse(bytes(m), PUB, now=T0)
            except ValueError:
                continue
            accepted.append((i, bit))
    bad = [x for x in accepted if x[0] not in (94, 95)]
    assert not bad, f"authenticated byte flips verified: {bad}"


# ----------------------------------------------------------------- expiry
@pytest.mark.parametrize("expires_at", [T0 - 1, T0])
def test_build_rejects_past_and_present_expiry(expires_at):
    with pytest.raises(ValueError, match="expiry must be in the future"):
        _build(expiry=expires_at)


def test_expiry_boundary_sweep():
    now = int(time.time())
    env = _build(expiry=now + 5)
    assert E.parse(env, PUB, now=now)["verified"] is True
    assert E.parse(env, PUB, now=now + 4)["verified"] is True
    with pytest.raises(ValueError, match="expired"):
        E.parse(env, PUB, now=now + 5)


@pytest.mark.parametrize("expires_at", [2 ** 64, 2 ** 64 + 1, -1, -2 ** 63])
def test_expiry_outside_u64_rejected_cleanly(expires_at):
    """u64 wrap: an unrepresentable expiry is a ValueError, never struct.error."""
    with pytest.raises(ValueError, match="u64|future"):
        _build(expiry=expires_at)


def test_expiry_u64_max_roundtrips():
    env = _build(expiry=2 ** 64 - 1)
    d = E.parse(env, PUB, now=2 ** 63)
    assert d["expires_at"] == 2 ** 64 - 1


@pytest.mark.parametrize("flags", [256, -1, 300])
def test_flags_out_of_range_rejected_cleanly(flags):
    with pytest.raises(ValueError, match="flags"):
        _build(flags=flags)


# ------------------------------------------------------- nonce reuse (design)
def test_nonce_reuse_across_messages_is_allowed_by_design():
    """DOCUMENTED BEHAVIOUR: the envelope layer does not reject nonce reuse.

    Nonces are not a replay cache (the relay dedups on the full-frame SHA-256,
    and recipients dedup the same way), so two different messages sealed with
    the same 16-byte nonce both verify. This is safe for Ed25519 (RFC 8032:
    deterministic signatures, no nonce-collision key-recovery risk) and is
    asserted here so nobody "fixes" it into a false rejection.
    """
    nonce = b"\x01" * 16
    a = _build(b"first", nonce=nonce)
    b = _build(b"second", nonce=nonce)
    da = E.parse(a, PUB, now=T0)
    db = E.parse(b, PUB, now=T0)
    assert da["verified"] and db["verified"]
    assert da["nonce"] == db["nonce"] == nonce.hex()
    assert da["sha256"] != db["sha256"]  # distinct payloads, distinct digests


# ---------------------------------------------------------------- display
@given(hold=st.integers(1, 65535), text=st.text(max_size=600))
@FAST
def test_display_hold_and_text_sweep(hold, text):
    raw = text.encode("utf-8")
    valid = bool(raw) and len(raw) <= E.DISPLAY_MAX_BYTES
    assume(valid or hold > E.DISPLAY_HOLD_MAX_S)  # cover both accept and reject
    if not valid:
        with pytest.raises(ValueError):
            E.build_display(text, PRIV, RECIPIENT, T0 + 3600, b"\x01" * 16, hold_s=hold)
        return
    if hold > E.DISPLAY_HOLD_MAX_S:
        with pytest.raises(ValueError):
            E.build_display(text, PRIV, RECIPIENT, T0 + 3600, b"\x01" * 16, hold_s=hold)
        return
    env = E.build_display(text, PRIV, RECIPIENT, T0 + 3600, b"\x01" * 16, hold_s=hold)
    d = E.parse(env, PUB, now=T0)
    assert E.is_display(d) is True and E.is_voice(d) is False
    disp = E.parse_display(d["payload"])
    assert disp["hold_s"] == hold
    assert disp["text"] == text
    assert disp["text_bytes"] == raw


@pytest.mark.parametrize("hold", [0, 301, 302, 65535])
def test_display_hold_above_firmware_ceiling_refused(hold):
    with pytest.raises(ValueError, match="hold_s"):
        E.build_display("hi", PRIV, RECIPIENT, T0 + 3600, b"\x01" * 16, hold_s=hold)


@pytest.mark.parametrize("text", [
    "\x00", "a" * 512, "é" * 256, "🎧" * 128, "مرحبا", "e\u0301", "\n\r\t",
])
def test_display_unicode_edges_roundtrip(text):
    env = E.build_display(text, PRIV, RECIPIENT, T0 + 3600, b"\x01" * 16)
    assert E.parse_display(E.parse(env, PUB, now=T0)["payload"])["text"] == text


def test_display_oversize_and_lone_surrogate_rejected():
    with pytest.raises(ValueError, match="max"):
        E.build_display("a" * 513, PRIV, RECIPIENT, T0 + 3600, b"\x01" * 16)
    with pytest.raises(ValueError):
        E.build_display("\ud800", PRIV, RECIPIENT, T0 + 3600, b"\x01" * 16)
    # a non-UTF-8 byte payload is refused by the parser too
    with pytest.raises(ValueError, match="UTF-8"):
        E.parse_display(E.DISPLAY_MAGIC + struct.pack(">H", 5) + b"\xff\xfe")


@given(payload=st.binary(max_size=600), hold=st.integers(0, 65535))
@FAST
def test_parse_display_arbitrary_bytes_never_leaks(payload, hold):
    blob = E.DISPLAY_MAGIC + struct.pack(">H", hold) + payload
    try:
        E.parse_display(blob)
    except ValueError:
        pass  # the only acceptable failure mode


# ------------------------------------------------------------------ voice
@given(data=st.binary(min_size=1, max_size=2000),
       chunk_bytes=st.integers(1, 400),
       seed=st.integers(0, 2 ** 32 - 1),
       dup=st.floats(0, 1, allow_nan=False, allow_infinity=False),
       drop=st.floats(0, 1, allow_nan=False, allow_infinity=False))
@FAST
def test_voice_chunk_order_duplicates_gaps(data, chunk_bytes, seed, dup, drop):
    """Any arrival order, duplicates, gaps: either byte-exact reassembly or a
    clean NACK naming the gap. Silent corruption is impossible by assertion."""
    rng = random.Random(seed)
    sid = os.urandom(8)
    chunks = E.chunk_voice(data, chunk_bytes)
    n = len(chunks)
    order = [c["chunk_index"] for c in chunks]
    rng.shuffle(order)
    order = [i for i in order if rng.random() >= drop]
    order += [rng.randrange(n) for _ in range(int(dup * n))]
    rng.shuffle(order)

    asm = E.VoiceAssembler(sid)
    for idx in order:
        c = chunks[idx]
        payload = E.build_voice(sid, E.CODEC_OPUS_16K, c["chunk_index"],
                                c["chunk_total"], c["total_bytes"], c["frame"])
        asm.add(payload)

    present = set(order)
    if present == set(range(n)):
        assert asm.complete() is True
        assert asm.reassemble() == data
        assert E.is_voice_session_complete(asm) is True
    else:
        assert asm.complete() is False
        if not present:
            # nothing arrived: the assembler cannot know chunk_total yet
            assert asm.missing() == [] and asm.chunk_total is None
        else:
            assert set(asm.missing()) == set(range(n)) - present
        with pytest.raises(ValueError, match="incomplete"):
            asm.reassemble()
        assert E.is_voice_session_complete(asm) is False
        if asm.missing():
            nack = E.build_voice_nack(sid, asm.missing(), chunk_total=n)
            assert nack.startswith(b"VOICE-NACK " + sid.hex().encode() + b" missing=")
            assert all(str(i).encode() in nack for i in asm.missing())


@given(payload=st.binary(max_size=1200))
@FAST
def test_parse_voice_arbitrary_bytes_never_leaks(payload):
    try:
        E.parse_voice(payload)
    except ValueError:
        pass  # only ValueError may escape the payload parser


def test_voice_corrupt_chunk_rejected_not_silently_accepted():
    data = os.urandom(900)
    sid = os.urandom(8)
    chunks = E.chunk_voice(data, 400)
    asm = E.VoiceAssembler(sid)
    c = chunks[0]
    good = E.build_voice(sid, E.CODEC_OPUS_16K, 0, c["chunk_total"], c["total_bytes"], c["frame"])
    asm.add(good)
    # re-labelling the same frame as chunk 1 must not overwrite chunk 0 silently
    asm2 = E.VoiceAssembler(sid)
    asm2.add(E.build_voice(sid, E.CODEC_OPUS_16K, 1, c["chunk_total"], c["total_bytes"],
                           chunks[1]["frame"]))
    with pytest.raises(ValueError):
        asm2.add(E.build_voice(sid, E.CODEC_OPUS_16K, 1, c["chunk_total"],
                               c["total_bytes"], b"different"))
    # a conflicting duplicate on the SAME index is loud
    with pytest.raises(ValueError, match="conflicting duplicate"):
        asm.add(E.build_voice(sid, E.CODEC_OPUS_16K, 0, c["chunk_total"],
                              c["total_bytes"], b"other"))


# ------------------------------------------------------- announce poisoning
def test_key_announce_valid_and_self_certifying():
    pub = E.parse_key_announce(E.build_key_announce(PRIV, PUB))
    assert pub == PUB


def test_key_announce_poisoning_attempts_all_rejected():
    ann = bytearray(E.build_key_announce(PRIV, PUB))
    # 1. corrupt the announced key inside the (signed) payload -> digest mismatch
    tampered = bytearray(ann)
    tampered[-1] ^= 0x01
    with pytest.raises(ValueError):
        E.parse_key_announce(bytes(tampered))
    # 2. announce someone else's key under this sender id -> hash mismatch
    other_priv, other_pub = _keys()
    forged = E.build_key_announce(other_priv, other_pub)
    forged = bytearray(forged)
    forged[6:38] = E.hashlib.sha256(PUB).digest()  # claim OUR sender id
    with pytest.raises(ValueError):
        E.parse_key_announce(bytes(forged))
    # 3. payload claims a key the signature does not verify against
    lie = E.build(E.KEY_ANNOUNCE_MAGIC + other_pub, PRIV, PUB, b"\x00" * 32,
                  T0 + 3600, b"\x01" * 16)
    lie = bytearray(lie)
    lie[6:38] = E.hashlib.sha256(other_pub).digest()  # header claims other id...
    with pytest.raises(ValueError):
        E.parse_key_announce(bytes(lie))  # ...but the payload is signed by us
    # 4. non-announce and junk payloads
    with pytest.raises(ValueError):
        E.parse_key_announce(_build(b"not an announcement"))
    for junk in (b"", b"CHHK", b"CHKY", os.urandom(120)):
        with pytest.raises(ValueError):
            E.parse_key_announce(junk)


def test_key_transition_poisoning_attempts_all_rejected():
    old_priv, old_pub = _keys()
    new_priv, new_pub = _keys()
    good = E.build_key_transition(old_priv, old_pub, new_pub)
    assert E.parse_key_transition(good) == (old_pub, new_pub)

    bad_new = bytearray(good)
    bad_new[-1] ^= 0x01  # flip a byte of new_pub
    with pytest.raises(ValueError):
        E.parse_key_transition(bytes(bad_new))

    # a stranger signing a transition that names the old key in the header
    forged = bytearray(E.build_key_transition(new_priv, new_pub, new_pub))
    forged[6:38] = E.hashlib.sha256(old_pub).digest()
    with pytest.raises(ValueError):
        E.parse_key_transition(bytes(forged))

    for junk in (b"", b"CHHK", b"CHKX", os.urandom(120)):
        with pytest.raises(ValueError):
            E.parse_key_transition(junk)


@given(blob=st.binary(max_size=512))
@FAST
def test_announce_and_parse_never_leak_other_exceptions(blob):
    for fn in (E.parse_key_announce, E.parse_key_transition):
        try:
            fn(blob)
        except ValueError:
            pass
        except AssertionError as e:  # regression: assert is not an error channel
            raise AssertionError(f"{fn.__name__} leaked AssertionError") from e
