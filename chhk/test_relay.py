"""End-to-end relay test: two relays on adjacent loopback ports exchange a
v1.1 signed envelope (mandatory verify via the pinned key directory). Asserts delivery,
duplicate suppression, tamper rejection, and unpinned-sender rejection."""
import hashlib, json, os, sys, time, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from relay import Relay, status_server
from envelope import build
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat


def main():
    priv = Ed25519PrivateKey.generate()
    pub_bytes = priv.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)
    sender_key_id = hashlib.sha256(pub_bytes).hexdigest()   # what the envelope header carries

    # both relays pin the sender's key (operator key-directory model; TOFU auto-pin is
    # a documented gap, not silently enabled)
    keydir = {sender_key_id: priv.public_key()}
    ra, rb = 17501, 17502
    relay_a = Relay(ra, peers=[rb], keydir=keydir)
    relay_b = Relay(rb, peers=[], keydir=keydir)
    status_server(relay_a)
    status_server(relay_b)
    time.sleep(0.3)

    msg = b'relay end-to-end test message'
    import os as _os, time as _time
    env = build(msg, priv, pub_bytes, b'\x22' * 32,
                int(_time.time()) + 3600, _os.urandom(16))

    relay_a.sock.sendto(env, ('127.0.0.1', rb))
    time.sleep(1.0)
    sb = relay_b.status()
    assert sb['seen'] == 1, f'relay_b did not receive: {sb}'
    assert sb['queue_depth'] == 1, f'relay_b queue wrong: {sb}'

    # duplicate suppression: send again
    relay_a.sock.sendto(env, ('127.0.0.1', rb))
    time.sleep(0.5)
    assert relay_b.status()['seen'] == 1, 'duplicate not suppressed'

    # tamper rejection: corrupt a signed header byte (flags) — verify must fail
    tampered = bytearray(env); tampered[5] ^= 0x01
    relay_a.sock.sendto(bytes(tampered), ('127.0.0.1', rb))
    time.sleep(0.5)
    assert relay_b.status()['seen'] == 1, 'tampered envelope accepted'

    # unpinned sender rejection: a NEW key posting is dropped (TOFU not auto-enabled)
    stranger = Ed25519PrivateKey.generate()
    stranger_pub = stranger.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)
    stranger_id = hashlib.sha256(stranger_pub).hexdigest()
    env2 = build(b'from stranger', stranger, stranger_pub, b'\x22' * 32,
                 int(_time.time()) + 3600, _os.urandom(16))
    relay_a.sock.sendto(env2, ('127.0.0.1', rb))
    time.sleep(0.5)
    assert relay_b.status()['seen'] == 1, 'unpinned sender envelope accepted!'
    assert relay_b.status()['dropped_unpinned'] == 1, 'unpinned drop not counted'

    # status endpoint sanity
    with urllib.request.urlopen(f'http://127.0.0.1:{rb + 1}/') as r:
        body = json.loads(r.read())
    assert body['seen'] == 1, f'status endpoint wrong: {body}'
    assert body['peers'] == [], f'status peers wrong: {body}'
    print('RELAY END-TO-END TESTS PASS (delivery, dedup, tamper-reject, unpinned-reject)')


if __name__ == '__main__':
    main()
