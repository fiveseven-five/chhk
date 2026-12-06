"""End-to-end relay test: two relays on adjacent loopback ports exchange a
signed envelope. Asserts delivery, duplicate suppression, and tamper rejection."""
import json, os, socket, sys, time, urllib.request
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__))))
from relay import Relay, status_server
from envelope import MAGIC, VERSION, HEADER, build
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat

def main():
    priv = Ed25519PrivateKey.generate()
    pub_bytes = priv.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)
    ra, rb = 17501, 17502
    relay_a = Relay(ra, peers=[rb])
    relay_b = Relay(rb, peers=[])
    status_server(relay_a)
    status_server(relay_b)
    time.sleep(0.3)
    msg = b'relay end-to-end test message'
    env = build(msg, priv, ttl_hours=24, hops_max=8)
    relay_a.sock.sendto(env, ('127.0.0.1', rb))
    time.sleep(1.0)
    sb = relay_b.status()
    assert sb['seen'] == 1, f'relay_b did not receive: {sb}'
    assert sb['queue_depth'] == 1, f'relay_b queue wrong: {sb}'
    # duplicate suppression: send again
    relay_a.sock.sendto(env, ('127.0.0.1', rb))
    time.sleep(0.5)
    assert relay_b.status()['seen'] == 1, 'duplicate not suppressed'
    # tamper rejection: corrupt the magic bytes
    tampered = b'XXXX' + env[4:]
    relay_a.sock.sendto(tampered, ('127.0.0.1', rb))
    time.sleep(0.5)
    assert relay_b.status()['seen'] == 1, 'tampered envelope accepted'
    # status endpoint sanity
    with urllib.request.urlopen(f'http://127.0.0.1:{rb + 1}/') as r:
        body = json.loads(r.read())
    assert body['seen'] == 1, f'status endpoint wrong: {body}'
    assert body['peers'] == [], f'status peers wrong: {body}'
    print('RELAY END-TO-END TESTS PASS (delivery, dedup, tamper-reject)')

if __name__ == '__main__':
    main()
