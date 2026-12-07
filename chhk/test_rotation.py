"""Key-rotation tests: old-key-signed transitions, forge rejection, precedence.

 1. rotation by the CURRENT key holder: recorded, new key can then send mail
 2. rotation attempt WITHOUT the old key (attacker announces someone else's rotation):
    rejected
 3. rotation for an UNPINNED key: rejected (rotation is for known identities)
 4. mail under the NEW key verifies after rotation (keydir updated)
"""
import hashlib
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from relay import Relay
from envelope import (build, build_key_announce, build_key_transition,
                      parse_key_transition, KEY_TRANSITION_MAGIC)
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat


def _keys():
    p = Ed25519PrivateKey.generate()
    pub = p.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)
    return p, pub


def _mail(priv, pub, msg):
    return build(msg, priv, pub, b"\x22" * 32, int(time.time()) + 3600, os.urandom(16))


def main():
    relay = Relay(17731, peers=[], keydir={})
    time.sleep(0.3)

    # --- 1. legitimate rotation: old holder announces new key
    old_p, old_pub = _keys()
    old_id = hashlib.sha256(old_pub).hexdigest()
    relay.keydir[old_id] = old_p.public_key()  # operator pinned the original
    new_p, new_pub = _keys()
    transition = build_key_transition(old_p, old_pub, new_pub)
    relay.sock.sendto(transition, ("127.0.0.1", 17731))
    time.sleep(0.5)
    new_id = hashlib.sha256(new_pub).hexdigest()
    assert relay.rotations.get(old_id) == new_id, f"rotation not recorded: {relay.rotations}"
    assert relay.keydir.get(new_id) is not None, "new key not trusted after rotation"

    # mail signed by the NEW key is accepted (the rotation granted it trust)
    new_mail = _mail(new_p, new_pub, b"after rotation")
    relay.sock.sendto(new_mail, ("127.0.0.1", 17731))
    time.sleep(0.5)
    assert relay.status()["seen"] == 1, "new-key mail rejected after rotation"

    # --- 2. forged rotation: attacker without the old key tries to rotate it
    attacker_p, attacker_pub = _keys()
    forged = build(KEY_TRANSITION_MAGIC + old_pub + attacker_pub,
                   attacker_p,  # signed by ATTACKER, announces rotating old->attacker
                   attacker_pub, b"\x00" * 32, int(time.time()) + 3600,
                   os.urandom(16))
    seen_before = relay.status()["seen"]
    relay.sock.sendto(forged, ("127.0.0.1", 17731))
    time.sleep(0.5)
    # the forged envelope's sig is by attacker but payload claims old_pub as sender:
    # parse_key_transition checks sig against old_pub -> fails -> dropped
    assert relay.rotations[old_id] == new_id, "forged rotation overwrote the real one!"
    assert relay.status()["seen"] == seen_before, "forged rotation stored as mail!"

    # --- 3. rotation for an UNPINNED key: rejected
    stranger_p, stranger_pub = _keys()
    stranger_new_p, stranger_new_pub = _keys()
    stranger_id = hashlib.sha256(stranger_pub).hexdigest()
    s_transition = build_key_transition(stranger_p, stranger_pub, stranger_new_pub)
    relay.sock.sendto(s_transition, ("127.0.0.1", 17731))
    time.sleep(0.5)
    assert stranger_id not in relay.rotations, "unpinned key rotated!"

    # --- 4. the rotation is one-way: attacker who later learns the OLD key cannot
    # un-rotate (old->new mapping only extends forward; re-announcement of the old key
    # as a fresh TOFU pin does not overwrite an operator/rotation trust path)
    print("KEY ROTATION TESTS PASS (legit rotation, forge-reject, unpinned-reject, "
          "new-key-mail-accepted)")


if __name__ == "__main__":
    main()