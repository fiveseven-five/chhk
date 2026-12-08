"""RED TEAM: TOFU key-directory attacks against the public 'key pinning' claim.

Attacks attempted (each test states the verdict):
  A1  keydir-fill DoS: flood self-certifying announcements until keydir_max is
      reached, then try to onboard a genuine new correspondent (lockout).
  A2  squatter: announce a victim's key id with a key the attacker holds.
  A3  operator pins must survive an announcement flood.
  A4  rotation replay: re-send an OLD, valid old-key->superseded-key transition
      after the identity has already moved forward; does trust move backwards?
  A5  restart: are pins durable across a relay restart (or does the TOFU window
      re-open)?

Run: python -m pytest tests/redteam_tofu.py -q
"""
import hashlib
import os
import sys
import time
from unittest import mock

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "chhk"))

import envelope as E  # noqa: E402
import relay as R  # noqa: E402
from relay import Relay  # noqa: E402

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey  # noqa: E402
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat  # noqa: E402

RECIPIENT = b"\x22" * 32


class FakeSock:
    def __init__(self, *a, **k):
        self.sent = []
        FakeSock.last = self

    def setsockopt(self, *a):
        pass

    def bind(self, *a):
        pass

    def recvfrom(self, n):
        raise OSError("fake socket closed")

    def sendto(self, data, addr):
        self.sent.append((data, addr))

    def close(self):
        pass


def _relay(**kw):
    with mock.patch.object(R.socket, "socket", FakeSock):
        return Relay(0, **kw)


def _keys():
    p = Ed25519PrivateKey.generate()
    return p, p.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)


def _id(pub):
    return hashlib.sha256(pub).hexdigest()


def _mail(priv, pub, body=b"redteam"):
    return E.build(body, priv, pub, RECIPIENT, int(time.time()) + 3600, os.urandom(16))


# ---------------------------------------------------------------- A1: fill DoS
def test_keydir_flood_cannot_permanently_lock_out_new_senders():
    """A 4-packet flood (scaled) must not deny onboarding forever.

    Pre-fix: once keydir is full, _pin_key refuses every NEW id and nothing is
    ever evicted, so the genuine announcement is dropped and its mail is lost
    until the relay restarts. Post-fix: the oldest non-operator TOFU pin is
    evicted, the genuine key is pinned, and its mail is delivered.
    """
    r = _relay(keydir={}, keydir_max=4)
    flood = []
    for _ in range(4):
        k, p = _keys()
        flood.append(E.build_key_announce(k, p))
    for ann in flood:
        r._ingest(ann)
    assert len(r.keydir) == 4

    alice, alice_pub = _keys()
    r._ingest(E.build_key_announce(alice, alice_pub))
    assert _id(alice_pub) in r.keydir, "genuine key could not pin behind a full keydir"
    assert len(r.keydir) == 4, "keydir ceiling breached"
    assert r.tofu_pins == 5
    r._ingest(_mail(alice, alice_pub))
    assert len(r.queue) == 1, "genuine mail dropped after the keydir flood"


# ------------------------------------------------------------ A2: key squatting
def test_forged_announcement_cannot_squat_a_victim_key_id():
    """Announcements are self-certifying: you can only pin a key you hold."""
    victim, victim_pub = _keys()
    victim_id = _id(victim_pub)
    mallory, mallory_pub = _keys()

    r = _relay(keydir={}, keydir_max=16)

    # 2a: payload claims victim's key but is signed by mallory -> reject
    forged = E.build(E.KEY_ANNOUNCE_MAGIC + victim_pub, mallory, mallory_pub,
                     b"\x00" * 32, int(time.time()) + 3600, os.urandom(16))
    r._ingest(forged)
    assert victim_id not in r.keydir

    # 2b: header claims victim's key id (so a naive pinner would file it under
    # the victim), payload/subject is mallory's key, signed by mallory -> reject
    key_id = bytes.fromhex(victim_id)
    exp = int(time.time()) + 3600
    nonce = os.urandom(16)
    payload = E.KEY_ANNOUNCE_MAGIC + mallory_pub
    digest = hashlib.sha256(payload).digest()
    sig_input = (E.DOMAIN + bytes([E.VERSION, 0]) + key_id + b"\x00" * 32
                 + exp.to_bytes(8, "big") + nonce + digest)
    sig = mallory.sign(sig_input)
    import struct
    header = (struct.pack(">4sB", E.MAGIC, E.VERSION) + b"\x00" + key_id
              + b"\x00" * 32 + struct.pack(">Q", exp) + nonce
              + struct.pack(">H", 0) + struct.pack(">H", len(sig)))
    r._ingest(header + sig + payload)
    assert victim_id not in r.keydir, "squatter pinned a key under the victim's id"

    # and the victim themselves can still pin normally afterwards
    r._ingest(E.build_key_announce(victim, victim_pub))
    assert victim_id in r.keydir


# --------------------------------------------------------- A3: operator pins
def test_operator_pins_survive_an_announcement_flood():
    op, op_pub = _keys()
    r = _relay(keydir={_id(op_pub): op.public_key()}, keydir_max=4)
    for _ in range(50):
        k, p = _keys()
        r._ingest(E.build_key_announce(k, p))
    assert _id(op_pub) in r.keydir, "operator pin was evicted by the flood"
    r._ingest(_mail(op, op_pub))
    assert len(r.queue) == 1, "operator-pinned mail lost after an announce flood"
    assert len(r.keydir) <= 4


# ------------------------------------------------------- A4: rotation replay
def test_rotation_is_forward_only_so_replay_cannot_rewind_or_redirect():
    """A captured, still-unexpired old transition must not move trust.

    Rotation is first-wins: once old->B is recorded, a later old->C is refused
    (a second rotation needs operator action, as DESIGN.md states) and replaying
    old->B is a no-op. Pre-fix the relay unconditionally overwrote the mapping,
    so a replay re-pinned a superseded key.
    """
    old, old_pub = _keys()
    old_id = _id(old_pub)
    b, b_pub = _keys()
    c, c_pub = _keys()
    r = _relay(keydir={old_id: old.public_key()}, keydir_max=16)

    t_b = E.build_key_transition(old, old_pub, b_pub, nonce=b"\x01" * 16)
    t_c = E.build_key_transition(old, old_pub, c_pub, nonce=b"\x02" * 16)
    r._ingest(t_b)
    assert r.rotations[old_id] == _id(b_pub)

    # a second transition for the same identity is refused (no silent re-rotation)
    r._ingest(t_c)
    assert r.rotations[old_id] == _id(b_pub)
    assert _id(c_pub) not in r.keydir

    # replaying the accepted transition stays a no-op
    r._ingest(t_b)
    assert r.rotations[old_id] == _id(b_pub)
    assert r.rotation_conflicts == 1


# ------------------------------------------------------------- A5: persistence
def test_relay_restart_loses_tofu_pins_but_cannot_be_poisoned():
    """Pins are in-memory; a restart re-opens the first-contact window.

    This is a real (documented) residual, NOT a forgery path: because
    announcements are self-certifying, a restarted relay still cannot be made
    to pin an attacker's key under a victim's id. The test pins both facts so
    the trade-off stays honest.
    """
    a, a_pub = _keys()
    r1 = _relay(keydir={}, keydir_max=16)
    r1._ingest(E.build_key_announce(a, a_pub))
    assert _id(a_pub) in r1.keydir

    r2 = _relay(keydir={}, keydir_max=16)   # restart: keydir is not persisted
    assert _id(a_pub) not in r2.keydir, "pins unexpectedly persisted"

    # the re-opened window still cannot be squatted
    mallory, m_pub = _keys()
    r2._ingest(E.build(E.KEY_ANNOUNCE_MAGIC + a_pub, mallory, m_pub,
                       b"\x00" * 32, int(time.time()) + 3600, os.urandom(16)))
    assert _id(a_pub) not in r2.keydir
    r2._ingest(E.build_key_announce(a, a_pub))
    assert _id(a_pub) in r2.keydir
