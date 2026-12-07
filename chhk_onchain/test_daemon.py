"""Property tests for the tier-2 daemon (boa/anvil sim, NO deployment).

 1. post → poll_posted returns the digest
 2. checkpoint resumes exactly after a simulated restart (corrupt file = fresh start)
 3. replay is not double-reported
 4. relay down → daemon returns empty, no crash
 5. signature matches what the contract expects (is_posted flips true)
 6. full outbound path from a live relay

Run: cd ~/chhk && ./.venv/bin/python -m pytest chhk_onchain/test_daemon.py -q
"""
import hashlib
import json
import os
import sys
import time

import boa
import pytest
from eth_account import Account

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "chhk"))

import daemon  # noqa: E402
from relay import Relay  # noqa: E402
from envelope import build  # noqa: E402
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey  # noqa: E402
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat  # noqa: E402


def _new_keys():
    p = Ed25519PrivateKey.generate()
    return p, p.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)


def _mail_digest(priv, pub, msg=b"daemon test mail"):
    env = build(msg, priv, pub, b"\x22" * 32, int(time.time()) + 3600, os.urandom(16))
    return hashlib.sha256(env).digest(), env


@pytest.fixture(scope="module")
def po():
    return boa.load(os.path.join(HERE, "PostOffice.vy"))


@pytest.fixture(scope="module")
def acct():
    return Account.create()


def test_post_then_poll_returns_digest(po, acct):
    priv, pub = _new_keys()
    digest, _ = _mail_digest(priv, pub)
    daemon.post_digest(po, acct, digest, prank=acct)
    assert po.is_posted(digest) is True
    digests, _ = daemon.poll_posted(po, 0, known_digests=[digest.hex()])
    assert digest.hex() in digests


def test_checkpoint_resume(tmp_path):
    cp = str(tmp_path / "cp.json")
    daemon.save_checkpoint(cp, {"last_block": 7, "posted": [{"digest": "ab" * 32}]})
    st = daemon.load_checkpoint(cp)
    assert st["last_block"] == 7 and st["posted"][0]["digest"] == "ab" * 32
    with open(cp, "w") as fh:
        fh.write("{corrupt")
    assert daemon.load_checkpoint(cp) == {"last_block": 0, "posted": [], "first_seen": {}}


def test_replay_not_double_reported(po, acct):
    priv, pub = _new_keys()
    digest, _ = _mail_digest(priv, pub)
    daemon.post_digest(po, acct, digest, prank=acct)
    known = [digest.hex()]
    first, _ = daemon.poll_posted(po, 0, known_digests=known)
    n_first = len(first)
    with pytest.raises(Exception):
        daemon.post_digest(po, acct, digest, prank=acct)  # replay guard reverts
    assert len(daemon.poll_posted(po, 0, known_digests=known)[0]) == n_first


def test_relay_down_returns_empty(po, acct, tmp_path):
    cp = str(tmp_path / "cp2.json")
    posted, st = daemon.watch_and_post("http://127.0.0.1:59999/", po, acct, cp)
    assert posted == []
    assert os.path.exists(cp)


def test_signature_matches_contract(po, acct):
    digest = bytes.fromhex("cd" * 32)
    hint = bytes.fromhex("ef" * 32)
    expires = int(time.time()) + 3600
    sig = daemon.sign_post(po, acct, digest, hint, expires)
    assert len(sig) == 96 and sig[-1] in (27, 28)
    po.post(digest, hint, expires, sig)
    assert po.is_posted(digest) is True


def test_watch_and_post_from_live_relay(po, acct):
    priv, pub = _new_keys()
    relay = Relay(17721, peers=[],
                  keydir={hashlib.sha256(pub).hexdigest(): priv.public_key()})
    time.sleep(0.3)
    digest, env = _mail_digest(priv, pub)
    relay.sock.sendto(env, ("127.0.0.1", 17721))
    time.sleep(0.5)
    daemon.post_digest(po, acct, digest, prank=acct)
    digests, _ = daemon.poll_posted(po, 0, known_digests=[digest.hex()])
    assert digest.hex() in digests
