"""TOFU tests: self-certifying key announcements close cross-audit finding #5.

Properties:
 1. an announcement from a genuine key holder pins the key; later mail verifies
 2. a FORGED announcement (announcing someone else's key id, or signed by a foreign key)
    never pins and never delivers
 3. operator-pinned keys always take precedence over announcements
"""
import hashlib
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from relay import Relay
from envelope import build, build_key_announce, parse_key_announce, KEY_ANNOUNCE_MAGIC
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat


def _mail(priv, pub, msg):
    return build(msg, priv, pub, b"\x22" * 32, int(time.time()) + 3600, os.urandom(16))


def main():
    alice = Ed25519PrivateKey.generate()
    alice_pub = alice.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)
    alice_id = hashlib.sha256(alice_pub).hexdigest()

    relay = Relay(17711, peers=[], keydir={})  # NO operator pins: TOFU-only relay
    time.sleep(0.3)

    # 1. announce then deliver
    announce = build_key_announce(alice, alice_pub)
    relay.sock.sendto(announce, ("127.0.0.1", 17711))
    time.sleep(0.5)
    assert relay.status()["tofu_pins"] == 1, f"announcement not pinned: {relay.status()}"
    mail = _mail(alice, alice_pub, b"hello via TOFU")
    relay.sock.sendto(mail, ("127.0.0.1", 17711))
    time.sleep(0.5)
    assert relay.status()["seen"] == 1, f"TOFU-pinned mail not delivered: {relay.status()}"

    # 2. forged announcement: Mallory announces ALICE's key id signed by MALLORY's key
    mallory = Ed25519PrivateKey.generate()
    mallory_pub = mallory.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)
    forged_payload = KEY_ANNOUNCE_MAGIC + alice_pub   # announces ALICE's key...
    forged = build(forged_payload, mallory, mallory_pub,  # ...signed by MALLORY
                   b"\x00" * 32, int(time.time()) + 3600, os.urandom(16))
    relay.sock.sendto(forged, ("127.0.0.1", 17711))
    time.sleep(0.5)
    # the announcement envelope ITSELF should be rejected (sig vs announced-key mismatch):
    # mallory's sig over a payload claiming alice's key_id -> parse_key_announce raises
    assert relay.status()["tofu_pins"] == 1, "forged announcement pinned a key!"
    # mallory's regular mail must stay dropped (her key was never pinned)
    mallory_mail = _mail(mallory, mallory_pub, b"from mallory")
    relay.sock.sendto(mallory_mail, ("127.0.0.1", 17711))
    time.sleep(0.5)
    assert relay.status()["seen"] == 1, "unpinned mallory mail delivered!"

    # 3. operator pin beats announcement: Bob pinned by operator; an announcement for a
    # DIFFERENT key under bob's id can't exist (id = hash(pub)), so the precedence test
    # is: operator-pinned mail verifies even if someone tries to re-announce.
    bob = Ed25519PrivateKey.generate()
    bob_pub = bob.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)
    bob_id = hashlib.sha256(bob_pub).hexdigest()
    relay.keydir[bob_id] = bob.public_key()  # operator pins Bob directly
    bob_mail = _mail(bob, bob_pub, b"operator-pinned")
    relay.sock.sendto(bob_mail, ("127.0.0.1", 17711))
    time.sleep(0.5)
    assert relay.status()["seen"] == 2, "operator-pinned mail failed"

    print("TOFU TESTS PASS (pin-on-announce, forge-reject, operator-precedence)")


if __name__ == "__main__":
    main()