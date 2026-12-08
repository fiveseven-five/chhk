"""In-process chaos fuzzing of the CHHK relay (no sockets, no sleeping on IO).

The relay's datagram handler is driven synchronously through Relay._ingest with a
fake socket, so adversarial clients can be replayed deterministically:

  * 10k identical envelopes            -> dedup holds (1 queued, 1 seen)
  * every truncation offset            -> clean drop, never an exception leak
  * random bytes / length-prefix lies  -> rejected, zero crash
  * announce flood from fresh keys     -> keydir stays bounded, entries valid
  * announces interleaved with mail    -> keydir/mail consistency
  * voice flood from one sender        -> forward budget engages; overflows counted
  * replay after key rotation          -> no crash, dedup still holds
  * queue/seen flood                   -> memory stays bounded

Invariants checked after every phase: queue bounded, seen bounded, keydir bounded
and every entry is a well-formed Ed25519 key whose id is its SHA-256, rotations
point at pinned keys, counters are ints, and no exception escapes ingestion.
"""
import hashlib
import os
import sys
import threading
import time
from unittest import mock

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "chhk"))

import envelope as E  # noqa: E402
import relay as R  # noqa: E402
from relay import Relay  # noqa: E402

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey  # noqa: E402
from cryptography.hazmat.primitives.serialization import (  # noqa: E402
    Encoding, PublicFormat,
)

RECIPIENT = b"\x22" * 32


class FakeSock:
    """Minimal UDP stand-in: records sends, never receives (listen loop exits)."""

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


def _keys():
    priv = Ed25519PrivateKey.generate()
    return priv, priv.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)


def _id(pub):
    return hashlib.sha256(pub).hexdigest()


def _mail(priv, pub, body=b"chaos mail", nonce=None, flags=0, expiry=None):
    return E.build(body, priv, pub, RECIPIENT,
                   int(time.time()) + 3600 if expiry is None else expiry,
                   os.urandom(16) if nonce is None else nonce, flags=flags)


def _relay(**kw):
    with mock.patch.object(R.socket, "socket", FakeSock):
        return Relay(0, **kw)


def _raw_key(pubobj):
    return pubobj.public_bytes(Encoding.Raw, PublicFormat.Raw)


def _check_invariants(r, label=""):
    """Bounded memory + well-formed trust state. Called after every phase."""
    assert len(r.queue) <= r.seen_max, f"{label}: queue unbounded ({len(r.queue)})"
    assert len(r.seen) <= r.seen_max, f"{label}: seen unbounded ({len(r.seen)})"
    assert len(r.keydir) <= r.keydir_max, f"{label}: keydir unbounded ({len(r.keydir)})"
    for kid, vk in r.keydir.items():
        assert isinstance(kid, str) and len(kid) == 64, f"{label}: bad key id {kid!r}"
        raw = _raw_key(vk)                       # raises if not a public key
        assert len(raw) == 32, f"{label}: key {kid} is not a 32-byte Ed25519 key"
        assert hashlib.sha256(raw).hexdigest() == kid, f"{label}: key id != sha256(key)"
    for old, new in r.rotations.items():
        assert old in r.keydir, f"{label}: rotation from unpinned {old}"
        assert new in r.keydir, f"{label}: rotation target {new} unpinned"
    for d, raw in r.queue:
        assert isinstance(d["sha256"], str) and len(d["sha256"]) == 64
        assert isinstance(raw, (bytes, bytearray))
    for name in ("dropped_unpinned", "tofu_pins", "verify_failures",
                 "forward_overflows"):
        assert isinstance(getattr(r, name), int), f"{label}: {name} not an int"
    st = r.status()
    assert st["queue_depth"] == len(r.queue) and st["seen"] == len(r.seen)
    assert isinstance(st["digests"], list)


@pytest.fixture
def alice():
    priv, pub = _keys()
    return priv, pub


# --------------------------------------------------------- dedup under a storm
def test_chaos_duplicate_hash_storm_10000(alice):
    priv, pub = alice
    r = _relay(keydir={_id(pub): priv.public_key()})
    env = _mail(priv, pub, b"one and only")
    for _ in range(10_000):
        r._ingest(env)
    assert len(r.queue) == 1 and len(r.seen) == 1
    assert r.status()["queue_depth"] == 1
    # a second, genuinely different message is still accepted
    r._ingest(_mail(priv, pub, b"a genuinely different body"))
    assert len(r.queue) == 2
    _check_invariants(r, "dedup storm")


# ------------------------------------------------- truncation / junk / prefixes
def test_chaos_truncation_at_every_offset(alice):
    priv, pub = alice
    r = _relay(keydir={_id(pub): priv.public_key()})
    env = _mail(priv, pub, os.urandom(200))
    for cut in range(len(env)):
        r._ingest(env[:cut])           # must never raise
    assert len(r.queue) == 0            # no truncated frame was ever accepted
    assert r.verify_failures > 0        # header-valid prefixes hit verify
    assert isinstance(r.last_verify_error, str) and r.last_verify_error
    _check_invariants(r, "truncation")


def test_chaos_random_bytes_and_length_prefix_attacks(alice):
    priv, pub = alice
    r = _relay(keydir={_id(pub): priv.public_key()})
    env = _mail(priv, pub, b"control")
    r._ingest(env)
    assert len(r.queue) == 1

    # pure junk, junk with a valid magic, over-claimed signature lengths,
    # absurd expiry, and a 64 KiB payload frame (larger than any UDP read)
    frames = []
    for n in (0, 1, 4, 5, 97, 98, 200, 1200):
        frames.append(os.urandom(n))
        frames.append(E.MAGIC + os.urandom(n))
    for sig_len in (0xFFFF, 0x8000, 0x00FF, 0):
        m = bytearray(env)
        m[96:98] = sig_len.to_bytes(2, "big")
        frames.append(bytes(m))
    m = bytearray(env)
    m[70:78] = b"\xff" * 8              # expires_at = u64 max
    frames.append(bytes(m))
    m = bytearray(env)
    m[70:78] = b"\x00" * 8              # expires_at = 0 (expired)
    frames.append(bytes(m))
    frames.append(env + os.urandom(65536))
    frames.append(env[:98] + os.urandom(64) + os.urandom(64))

    for f in frames:
        r._ingest(f)
    assert len(r.queue) == 1, "a forged frame entered the queue"
    assert r.verify_failures > 0
    _check_invariants(r, "junk/prefix")


# ------------------------------------------------------- TOFU / keydir floods
def test_chaos_announce_flood_keydir_bounded(alice):
    priv, pub = alice
    r = _relay(keydir={_id(pub): priv.public_key()}, keydir_max=32)
    announces = []
    for i in range(500):
        k, p = _keys()
        announces.append(E.build_key_announce(k, p))
    for ann in announces:
        r._ingest(ann)
    assert len(r.keydir) == 32, f"keydir flood pinned {len(r.keydir)} keys"
    # redteam fix: a full keydir evicts the oldest NON-operator TOFU pin instead
    # of hard-refusing every new correspondent until restart. All 500 announces
    # therefore pin (churning slots); the operator key is never a victim.
    assert r.tofu_pins == 500
    assert r.dropped_unpinned == 0
    assert _id(pub) in r.keydir, "operator pin was evicted by the flood"
    assert len(r.queue) == 0            # announcements are control traffic
    _check_invariants(r, "announce flood")


def test_chaos_announce_interleaved_with_mail(alice):
    priv, pub = alice
    r = _relay(keydir={_id(pub): priv.public_key()})
    bob_priv, bob_pub = _keys()
    bob_ann = E.build_key_announce(bob_priv, bob_pub)

    r._ingest(bob_ann)
    assert _id(bob_pub) in r.keydir and r.tofu_pins == 1
    for i in range(100):
        r._ingest(_mail(priv, pub, b"alice %d" % i))
        r._ingest(bob_ann)                          # repeat announce: idempotent
        r._ingest(_mail(bob_priv, bob_pub, b"bob %d" % i))
        if i % 10 == 0:
            _check_invariants(r, f"interleave {i}")
    assert len(r.queue) == 200
    assert r.tofu_pins == 1                          # re-announce never re-pins
    assert len(r.keydir) == 2
    _check_invariants(r, "interleave")


def test_chaos_unpinned_stranger_mail_never_queued(alice):
    priv, pub = alice
    r = _relay(keydir={_id(pub): priv.public_key()})
    s_priv, s_pub = _keys()
    for _ in range(50):
        r._ingest(_mail(s_priv, s_pub))
    assert len(r.queue) == 0
    assert r.dropped_unpinned == 50
    _check_invariants(r, "stranger")


# ---------------------------------------------------- forward thread budget
def test_chaos_voice_flood_forward_budget_engages(alice):
    priv, pub = alice
    r = _relay(peers=[9], keydir={_id(pub): priv.public_key()})
    sid = os.urandom(8)
    envs = E.seal_voice(sid, E.CODEC_OPUS_16K, os.urandom(150 * 400),
                        priv, pub, RECIPIENT, int(time.time()) + 3600,
                        chunk_bytes=400)
    assert len(envs) == 150

    # saturate the 64-slot budget: every forward request must be counted, none
    # may spawn an unbounded thread, and every envelope still queues locally.
    held = 0
    while r._forward_slots.acquire(blocking=False):
        held += 1
    assert held == 64
    threads_before = threading.active_count()
    for env in envs:
        r._ingest(env)
    assert r.forward_overflows == 150
    assert threading.active_count() == threads_before
    assert FakeSock.last.sent == []
    assert len(r.queue) == 150

    for _ in range(held):
        r._forward_slots.release()

    # with budget available a forward happens (hop 0 -> 1), bounded by the budget
    r._ingest(_mail(priv, pub, b"forward me"))
    deadline = time.time() + 2.0
    while not FakeSock.last.sent and time.time() < deadline:
        time.sleep(0.01)
    assert FakeSock.last.sent, "release did not restore forwarding"
    sent, addr = FakeSock.last.sent[0]
    assert addr == ("127.0.0.1", 9)
    assert int.from_bytes(sent[94:96], "big") == 1

    # a fresh storm with the budget free: thread count stays bounded, overflow
    # still counts the excess instead of queueing threads
    threads_before = threading.active_count()
    for i in range(300):
        r._ingest(_mail(priv, pub, b"storm %d" % i))
    assert threading.active_count() <= threads_before + 64 + 5
    assert r.forward_overflows > 150
    _check_invariants(r, "forward budget")


def test_chaos_forward_respects_hop_limit(alice):
    priv, pub = alice
    r = _relay(peers=[9], keydir={_id(pub): priv.public_key()})
    env = bytearray(_mail(priv, pub, b"at the limit"))
    env[94:96] = r.hops_max.to_bytes(2, "big")
    r._ingest(bytes(env))
    time.sleep(0.2)
    assert FakeSock.last.sent == [], "relay forwarded past hops_max"
    _check_invariants(r, "hop limit")


# ------------------------------------------------------- rotate then replay
def test_chaos_replay_after_rotation_is_safe_and_deduped():
    old_priv, old_pub = _keys()
    new_priv, new_pub = _keys()
    r = _relay(keydir={_id(old_pub): old_priv.public_key()})
    old_env = _mail(old_priv, old_pub, b"pre-rotation")
    r._ingest(old_env)
    assert len(r.queue) == 1

    transition = E.build_key_transition(old_priv, old_pub, new_pub)
    r._ingest(transition)
    assert r.rotations == {_id(old_pub): _id(new_pub)}
    assert _id(new_pub) in r.keydir

    # DOCUMENTED: rotation is NOT revocation — the old key stays pinned and its
    # pre-rotation mail still verifies (signed before rotation). Replays dedup.
    for _ in range(100):
        r._ingest(old_env)
    assert len(r.queue) == 1
    r._ingest(_mail(new_priv, new_pub, b"post-rotation"))
    assert len(r.queue) == 2
    assert len(r.seen) == 2
    _check_invariants(r, "rotation")

    # a stranger cannot rotate anything: the transition verifies against a key
    # the relay never pinned, so it is dropped without touching keydir/rotations
    s_priv, s_pub = _keys()
    before = (len(r.keydir), dict(r.rotations))
    r._ingest(E.build_key_transition(s_priv, s_pub, s_pub))
    assert (len(r.keydir), dict(r.rotations)) == before
    _check_invariants(r, "rotation forge")


# --------------------------------------------------------- bounded memory
def test_chaos_queue_and_seen_stay_bounded_under_flood(alice):
    priv, pub = alice
    r = _relay(keydir={_id(pub): priv.public_key()}, seen_max=64)
    envs = [_mail(priv, pub, b"flood %d" % i) for i in range(500)]
    for env in envs:
        r._ingest(env)
        assert len(r.queue) <= 64
        assert len(r.seen) <= 64
    assert len(r.queue) <= 64
    # replaying everything again keeps both structures at their ceiling
    for env in envs:
        r._ingest(env)
    assert len(r.queue) <= 64 and len(r.seen) <= 64
    _check_invariants(r, "flood")


# ------------------------------------------------- mixed adversarial session
def test_chaos_mixed_storm_all_invariants(alice):
    """Everything at once, in a deterministic interleave; no exception may escape."""
    priv, pub = alice
    r = _relay(peers=[], keydir={_id(pub): priv.public_key()}, seen_max=256,
               keydir_max=16)
    bob_priv, bob_pub = _keys()
    sid = os.urandom(8)
    voice = E.seal_voice(sid, E.CODEC_MULAW_8K, os.urandom(2400),
                         priv, pub, RECIPIENT, int(time.time()) + 3600)
    valid = _mail(priv, pub, b"mixed control")
    junk = [os.urandom(n) for n in (0, 1, 7, 60, 300)]
    trunc = [valid[:cut] for cut in range(0, len(valid), 7)]

    for i in range(40):
        r._ingest(bob_pub and E.build_key_announce(bob_priv, bob_pub))
        r._ingest(junk[i % len(junk)])
        r._ingest(trunc[i % len(trunc)])
        r._ingest(voice[i % len(voice)])
        r._ingest(valid)
        _check_invariants(r, f"mixed {i}")
    assert len(r.queue) <= r.seen_max
    assert _id(bob_pub) in r.keydir
