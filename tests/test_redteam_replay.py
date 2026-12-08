"""RED TEAM: replay, expiry and the unsigned hop byte.

  B1  same relay dedup (claim: 'relay deduplication')            -> survives
  B2  cross-relay replay: dedup is per-relay, both accept        -> scoped claim
  B3  bounded seen-set: churn evicts a hash, replay re-delivers  -> costed
  B4  expired envelope is rejected at the relay                  -> survives
  B5  hop byte is unsigned: reset to 0 and keep travelling       -> claim overstated

Run: python -m pytest tests/redteam_replay.py -q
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


def _mail(priv, pub, body=b"redteam", hop=None):
    env = E.build(body, priv, pub, RECIPIENT, int(time.time()) + 3600, os.urandom(16))
    if hop is not None:
        wire = bytearray(env)
        wire[94:96] = hop.to_bytes(2, "big")
        env = bytes(wire)
    return env


# ------------------------------------------------------------------ B1 dedup
def test_same_relay_dedup_holds_including_across_hop_rewrites():
    a, a_pub = _keys()
    r = _relay(keydir={_id(a_pub): a.public_key()})
    env = _mail(a, a_pub)
    for _ in range(20):
        r._ingest(env)
    assert len(r.queue) == 1 and len(r.seen) == 1
    # the dedup key deliberately ignores the unsigned hop byte, so a hop rewrite
    # cannot be used to re-inject the same mail through the same relay
    wire = bytearray(env)
    wire[94:96] = (3).to_bytes(2, "big")
    r._ingest(bytes(wire))
    assert len(r.queue) == 1


# ------------------------------------------------------- B2 cross-relay replay
def test_cross_relay_replay_is_accepted_by_both_relays():
    """Dedup is per-relay state. A second relay has never seen the envelope, so
    it stores and forwards it too; the recipient sees two copies unless it
    dedups on the digest. The public wording is 'relay deduplication' — true
    per relay, not end-to-end."""
    a, a_pub = _keys()
    keydir = {_id(a_pub): a.public_key()}
    r1, r2 = _relay(keydir=dict(keydir)), _relay(keydir=dict(keydir))
    env = _mail(a, a_pub)
    r1._ingest(env)
    r2._ingest(env)
    assert len(r1.queue) == 1 and len(r2.queue) == 1
    assert r1.status()["seen"] == 1 and r2.status()["seen"] == 1


# ------------------------------------------------------ B3 seen-set eviction
def test_seen_eviction_lets_a_churned_hash_be_replayed():
    """Bounded memory is evictable memory. 8 novel envelopes (scaled from the
    4096 default: ~half the window) push the original hash out, after which the
    same signed envelope is accepted again. Replay cost: len(seen)//2 packets
    per re-delivery, and expiry still caps the useful window."""
    a, a_pub = _keys()
    r = _relay(keydir={_id(a_pub): a.public_key()}, seen_max=8)
    env = _mail(a, a_pub, b"original")
    orig = hashlib.sha256(b"original").hexdigest()
    r._ingest(env)
    for i in range(8):
        r._ingest(_mail(a, a_pub, b"churn-%d" % i))
    assert not any(k[2] == orig for k in r.seen), "churn did not evict the original"
    r._ingest(env)
    assert any(k[2] == orig for k in r.seen), "replay after seen-set churn was not admitted"


# ------------------------------------------------------------------ B4 expiry
def test_expired_envelope_is_refused_at_the_relay():
    a, a_pub = _keys()
    r = _relay(keydir={_id(a_pub): a.public_key()})
    env = E.build(b"short lived", a, a_pub, RECIPIENT, int(time.time()) + 1,
                  os.urandom(16))
    time.sleep(1.3)
    r._ingest(env)
    assert len(r.queue) == 0
    with pytest.raises(ValueError, match="expired"):
        E.parse(env, a.public_key())


# ---------------------------------------------------------------- B5 hop byte
def test_hop_byte_reset_bypasses_the_forward_stop():
    """At hop 8 a relay queues but does not forward. Rewriting the unsigned hop
    byte to 0 at a *fresh* relay makes the same bytes travel again. Any node on
    the path (or anyone who captured the datagram) can do this, so 'hop limit
    enforced' is a per-relay forwarding stop, not an anti-replay control: the
    only loop bound that survives is per-relay dedup (B1)."""
    a, a_pub = _keys()
    keydir = {_id(a_pub): a.public_key()}
    env = _mail(a, a_pub, b"burned", hop=8)

    r1 = _relay(peers=[9999], keydir=dict(keydir))
    r1._ingest(env)
    time.sleep(0.4)
    assert r1.sock.sent == [], "hop-8 envelope was forwarded"
    assert len(r1.queue) == 1

    # same datagram, hop reset to 0, offered to a relay that has not seen it
    r2 = _relay(peers=[9999], keydir=dict(keydir))
    r2._ingest(_mail(a, a_pub, b"burned", hop=0))
    time.sleep(0.4)
    assert len(r2.sock.sent) == 1, "reset hop did not re-enter forwarding"
    assert int.from_bytes(r2.sock.sent[0][0][94:96], "big") == 1
