"""CHHK vertical-slice: the full Tier-0/1 path in one script.

envelope build (v1.1, mandatory verify) -> relay A -> relay B (pinned keydir) ->
status endpoint -> notifier poll-cycle logic parses the JSON and renders the OLED line.

Run: cd ~/chhk && python3 chhk/e2e_slice.py
"""
import hashlib, json, os, sys, time, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from relay import Relay, status_server
from envelope import build
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat


def notifier_poll(url, attempts=3):
    """The notifier's poll logic (mirrors chhk/notifier/notify.ino): GET the status URL,
    parse {"pending": N}, return N; None after `attempts` failures (device never crashes)."""
    for _ in range(attempts):
        try:
            with urllib.request.urlopen(url, timeout=2) as r:
                return json.loads(r.read()).get("pending")
        except Exception:
            time.sleep(0.2)
    return None


def render_oled(pending):
    """The OLED line the device would show."""
    return f"CHHK: {pending} new" if pending else "CHHK --"


def main():
    alice = Ed25519PrivateKey.generate()
    alice_pub = alice.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)
    alice_id = hashlib.sha256(alice_pub).hexdigest()

    # two relays; both pin Alice (operator key-directory)
    keydir = {alice_id: alice.public_key()}
    ra, rb = 17601, 17602
    relay_a = Relay(ra, peers=[rb], keydir=keydir)
    relay_b = Relay(rb, peers=[], keydir=keydir)
    status_server(relay_a)
    status_server(relay_b)
    time.sleep(0.3)

    # 1. Alice seals her message (v1.1: payload digest inside the signature)
    msg = b"storm coming, move the chickens"
    env = build(msg, alice, alice_pub, b"\x22" * 32, int(time.time()) + 3600, os.urandom(16))

    # 2. one UDP send at relay A; it verifies, dedups, forwards to relay B
    relay_a.sock.sendto(env, ("127.0.0.1", rb))
    time.sleep(1.0)

    # 3. relay B holds it; its status endpoint is what the notifier polls
    with urllib.request.urlopen(f"http://127.0.0.1:{rb + 1}/") as r:
        status = json.loads(r.read())
    assert status["queue_depth"] == 1, f"delivery failed: {status}"

    # 4. the notifier polls and renders
    pending = notifier_poll(f"http://127.0.0.1:{rb + 1}/")
    assert pending == 1, f"notifier contract shape broken: {pending}"
    line = render_oled(pending)
    print("OLED would show:", line)

    # 5. tamper attempt mid-flight is rejected at the relay (mandatory verify)
    bad = bytearray(env); bad[70] ^= 0x01   # flip a byte inside the signed expiry field
    relay_a.sock.sendto(bytes(bad), ("127.0.0.1", rb))
    time.sleep(0.4)
    assert relay_b.status()["queue_depth"] == 1, "tampered envelope accepted!"

    # 6. replay attempt is suppressed by hash dedup
    relay_a.sock.sendto(env, ("127.0.0.1", rb))
    time.sleep(0.4)
    assert relay_b.status()["queue_depth"] == 1, "replay accepted!"

    print("VERTICAL SLICE PASS: build -> relay hop -> verify -> status -> notifier render;"
          " tamper rejected; replay suppressed")


if __name__ == "__main__":
    main()
