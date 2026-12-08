"""RED TEAM: the SHOW / speak-through gate.

  D1  a forged header carrying a contact's key id passes an unverified gate -> FIXED
  D2  a stranger's byte-perfect SHOW is flagged but not authorized          -> survives
  D3  contact-id case/whitespace/type confusion                            -> survives
  D4  512-byte text and 300 s hold boundaries                              -> survives
  D5  flag confusion (SHOW bit on voice, SHOW|VOICE payload mix-ups)       -> survives
  D6  unicode / homoglyph / RTL text is display DATA, not control          -> survives

Run: python -m pytest tests/redteam_display.py -q
"""
import hashlib
import os
import struct
import sys
import time

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, os.path.join(HERE, "..", "chhk"))

from chhk.envelope import (  # noqa: E402
    DISPLAY_HOLD_MAX_S, DISPLAY_MAX_BYTES, SHOW_FLAG, VOICE_FLAG, build,
    build_display, display_authorized, is_display, is_voice, parse,
    parse_display, parse_header, parse_voice, seal_voice)

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey  # noqa: E402
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat  # noqa: E402

DEVICE = b"\xAB" * 32


def _keys():
    p = Ed25519PrivateKey.generate()
    return p, p.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)


# --------------------------------------------------------- D1 unverified header
def test_unverified_header_cannot_satisfy_the_display_gate():
    """display_authorized() documented parse_header() as valid input, but a
    parse_header dict has no signature check: copy the contact's key id into
    bytes 6..38 of any envelope and the gate opens, even though parse() rejects
    the envelope. Consent must consume only post-verification identity."""
    contact, contact_pub = _keys()
    contact_id = hashlib.sha256(contact_pub).hexdigest()
    contacts = {contact_id}
    mallory, mallory_pub = _keys()

    env = build_display("trust me", mallory, DEVICE, int(time.time()) + 3600,
                        b"\x01" * 16)
    forged = bytearray(env)
    forged[6:38] = bytes.fromhex(contact_id)   # claim the contact as sender
    forged = bytes(forged)

    hdr = parse_header(forged)
    assert hdr["sender_key_id"] == contact_id
    assert display_authorized(hdr, contacts) is False, (
        "an unverified header was accepted as display consent")
    # the honest path rejects the same envelope twice: bad signature, then gate
    with pytest.raises(ValueError):
        parse(forged, mallory_pub)
    d = parse(env, mallory_pub)
    assert is_display(d) and display_authorized(d, contacts) is False


# ----------------------------------------------------------------- D2 stranger
def test_stranger_show_is_flagged_but_not_authorized():
    stranger, stranger_pub = _keys()
    device_owner, owner_pub = _keys()
    env = build_display("hello", stranger, DEVICE, int(time.time()) + 3600,
                        b"\x02" * 16)
    d = parse(env, stranger_pub)
    assert is_display(d) is True
    assert display_authorized(d, {hashlib.sha256(owner_pub).hexdigest()}) is False
    assert display_authorized(d, set()) is False
    assert display_authorized(d, None) is False


# ------------------------------------------------------- D3 contacts edge cases
def test_contact_id_case_whitespace_and_type_confusion_deny():
    contact, pub = _keys()
    cid = hashlib.sha256(pub).hexdigest()
    env = build_display("ok", contact, DEVICE, int(time.time()) + 3600,
                        b"\x03" * 16)
    d = parse(env, pub)
    assert display_authorized(d, {cid}) is True
    assert display_authorized(d, {cid.upper()}) is True          # documented normalization
    assert display_authorized(d, {cid + " "}) is True            # strip() normalization
    assert display_authorized(d, {" " + cid[:63]}) is False      # truncation
    assert display_authorized(d, {cid + "0"}) is False           # 65 chars
    assert display_authorized(d, {cid[:32] + " " + cid[32:]}) is False  # inner space
    assert display_authorized(d, {"0x" + cid}) is False          # not a bare id
    assert display_authorized(d, {bytes.fromhex(cid): True}) is False   # bytes key
    assert display_authorized({"sender_key_id": cid}, {cid}) is False  # unverified dict
    assert display_authorized({"sender_key_id": cid, "verified": True}, {cid}) is True


# ---------------------------------------------------------------- D4 limits
def test_display_text_and_hold_boundaries():
    sender, pub = _keys()
    for n in (1, DISPLAY_MAX_BYTES):
        env = build_display(b"x" * n, sender, DEVICE, int(time.time()) + 3600,
                            os.urandom(16), hold_s=1)
        assert len(parse(env, pub)["payload"]) == 6 + n
    with pytest.raises(ValueError, match="512"):
        build_display(b"x" * (DISPLAY_MAX_BYTES + 1), sender, DEVICE,
                      int(time.time()) + 3600, os.urandom(16))
    # multibyte: the cap is BYTES, not codepoints
    with pytest.raises(ValueError, match="512"):
        build_display("\u4e16" * 171, sender, DEVICE,
                      int(time.time()) + 3600, os.urandom(16))  # 513 B
    assert build_display("\u4e16" * 170, sender, DEVICE,
                         int(time.time()) + 3600, os.urandom(16))

    assert build_display("y", sender, DEVICE, int(time.time()) + 3600,
                         os.urandom(16), hold_s=DISPLAY_HOLD_MAX_S)
    with pytest.raises(ValueError, match="300"):
        build_display("y", sender, DEVICE, int(time.time()) + 3600,
                      os.urandom(16), hold_s=DISPLAY_HOLD_MAX_S + 1)
    # hand-built payload with an impossible hold is refused on parse
    with pytest.raises(ValueError, match="hold_s"):
        parse_display(b"SHOW" + struct.pack(">H", 301) + b"hi")


# ------------------------------------------------------------ D5 flag confusion
def test_flag_confusion_never_yields_text_rendering():
    sender, pub = _keys()
    # VOICE flag, SHOW payload: is_voice() says voice, parse_voice() refuses
    mism = build(b"SHOW" + b"\x00\x1e" + b"text" * 8, sender, pub, DEVICE,
                 int(time.time()) + 3600, os.urandom(16), flags=VOICE_FLAG)
    d = parse(mism, pub)
    assert is_voice(d) and not is_display(d)
    with pytest.raises(ValueError, match="magic"):
        parse_voice(d["payload"])

    # SHOW|VOICE with a VOIC payload: display-flagged but only parseable as voice
    audio = os.urandom(900)
    envs = seal_voice(b"\x55" * 8, 1, audio, sender, pub, DEVICE,
                      int(time.time()) + 3600, extra_flags=SHOW_FLAG)
    d = parse(envs[0], pub)
    assert d["flags"] == SHOW_FLAG | VOICE_FLAG
    assert is_display(d) and is_voice(d)
    with pytest.raises(ValueError, match="display payload"):
        parse_display(d["payload"])
    assert parse_voice(d["payload"])["session_id"]


# --------------------------------------------------------------- D6 unicode
def test_unicode_and_control_lookalikes_are_display_data():
    """RTL overrides, zero-width joiners and homoglyphs survive the wire as
    UTF-8 text and are capped by bytes. No renderer ships in this repo; the
    contract is 'glyphs, never instructions', and these strings carry no
    markup/command channel (the payload is a fixed 6-byte header + bytes)."""
    sender, pub = _keys()
    tricky = "a\u202eb\u200b\u2028\U0001F600 \u0430\u2013\u2014"  # RTLO, ZWSP, LS, emoji, homoglyph
    env = build_display(tricky, sender, DEVICE, int(time.time()) + 3600,
                        os.urandom(16))
    d = parse(env, pub)
    body = parse_display(d["payload"])
    assert body["text"] == tricky
    assert body["text_bytes"] == tricky.encode("utf-8")
    # a lone surrogate is not encodable and is refused at seal time
    with pytest.raises(ValueError, match="surrogate"):
        build_display("\ud800", sender, DEVICE, int(time.time()) + 3600,
                      os.urandom(16))
