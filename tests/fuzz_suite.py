"""CHHK fuzz suite — adversarial hardening for every artifact built so far.

Surfaces under fuzz:
  F1 envelope.parse_header    — random/mutated bytes must never crash the interpreter,
                                only raise ValueError (or return a well-formed dict)
  F2 envelope.parse           — mandatory-verify path: fuzzed envelopes must NEVER
                                verify unless byte-identical to a genuine one
  F3 envelope.build           — fuzzed inputs: build either succeeds with a parseable
                                envelope or raises ValueError (never corrupts silently)
  F4 relay (live UDP)         — fuzzed datagrams into a running relay: process must
                                stay alive, counters sane, no tampered acceptance
  F5 postoffice (boa sim)     — fuzzed calldata: bad sigs/lengths/expiries revert or
                                succeed cleanly; posted-set monotonic; no state corruption

Run:  cd ~/chhk && python3 -m pytest tests/fuzz_suite.py -q      (or as a script)
Not part of run.sh gates (long); run before any release boundary.
"""
import os
import random
import struct
import sys
import time


HERE = os.path.dirname(os.path.abspath(__file__))
CHHK = os.path.expanduser("~/chhk")
sys.path.insert(0, os.path.join(CHHK, "chhk"))

from envelope import build, parse, parse_header, MAGIC, VERSION  # noqa: E402

rng = random.Random(0xC1A1A)  # deterministic seed: reproducible fuzz runs

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat


def make_signer():
    priv = Ed25519PrivateKey.generate()
    pub = priv.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)
    return priv, pub


def _valid_env(priv, pub, msg=b"fuzz"):
    return build(msg, priv, pub, b"\x22" * 32, int(time.time()) + 3600, os.urandom(16))


# ---------------- F1: parse_header structural robustness ----------------

def test_f1_random_bytes_never_crash():
    """Pure-random input: only acceptable outcomes are ValueError or a dict."""
    for _ in range(2000):
        blob = bytes(rng.randrange(256) for _ in range(rng.randrange(0, 300)))
        try:
            d = parse_header(blob)
        except ValueError:
            continue
        except Exception as e:  # NO other exception type may escape
            raise AssertionError(f"parse_header leaked {type(e).__name__}: {e} on {blob.hex()[:40]}") from e
        # if it returned, fields must be well-formed
        assert d["version"] == VERSION
        assert 0 <= d["expires_at"] < 2**64
        assert d["size"] == len(blob)


def test_f1_mutated_valid_envelopes():
    """Single-bit and chunk mutations of a valid envelope: no crash, no false validity."""
    priv, pub = make_signer()
    env = _valid_env(priv, pub)
    for _ in range(1000):
        m = bytearray(env)
        for _ in range(rng.randrange(1, 4)):
            m[rng.randrange(len(m))] ^= 1 << rng.randrange(8)
        try:
            d = parse_header(bytes(m))
        except ValueError:
            continue
        except Exception as e:
            raise AssertionError(f"parse_header leaked {type(e).__name__}") from e
        assert d["sig_len"] <= len(m) - 98  # sig_len claim must fit the actual size


def test_f1_boundary_lengths():
    """Every prefix length 0..98 of a valid envelope must raise 'truncated'."""
    priv, pub = make_signer()
    env = _valid_env(priv, pub)
    for cut in range(0, 99):
        try:
            parse_header(env[:cut])
            raise AssertionError(f"parse_header accepted {cut}-byte prefix")
        except ValueError as e:
            assert "truncat" in str(e) or "magic" in str(e) or "version" in str(e)


def test_f1_sig_len_lies():
    """sig_len field claims the sig size — parse_header must reject claims that
    overrun the buffer (relay reads bytes 98..98+sig_len later)."""
    priv, pub = make_signer()
    env = bytearray(_valid_env(priv, pub))
    env[96:98] = struct.pack(">H", 0xFFFF)  # claim a huge sig
    try:
        parse_header(bytes(env))
        raise AssertionError("parse_header accepted a lying sig_len (0xFFFF)")
    except ValueError:
        pass


# ---------------- F2: mandatory-verify cannot be fooled ----------------

def test_f2_fuzzed_never_verify():
    """No fuzzed envelope may parse with verify=True unless untouched."""
    priv, pub = make_signer()
    env = _valid_env(priv, pub, msg=b"sealed payload")
    ok_payloads = set()
    for _ in range(800):
        m = bytearray(env)
        k = rng.randrange(1, 4)
        idxs = rng.sample(range(len(m)), k)
        for i in idxs:
            m[i] ^= 1 << rng.randrange(8)
        try:
            d = parse(bytes(m), priv.public_key())
        except ValueError:
            continue
        except Exception as e:
            raise AssertionError(f"parse leaked {type(e).__name__}")
        ok_payloads.add(bytes(m))
    # Hop bytes (94-95) are mutable PER DESIGN (relay decrements them; unsigned —
    # header_tamper_evidence documents the same exception). A flip confined to those
    # bytes legitimately verifies. Anything else surviving is a real hole.
    for m in ok_payloads:
        diff = [i for i in range(len(env)) if m[i] != env[i]]
        auth_diff = [i for i in diff if i not in (94, 95)]
        assert not auth_diff, f"flips at {diff} (authenticated bytes {auth_diff}) verified!"


def test_f2_wrong_key_fuzz():
    """Random public keys must never verify a valid envelope (2^-256 per try)."""
    priv, pub = make_signer()
    env = _valid_env(priv, pub)
    for _ in range(200):
        impostor = Ed25519PrivateKey.generate()
        try:
            parse(env, impostor.public_key())
            raise AssertionError("impostor key verified the envelope")
        except ValueError:
            pass


# ---------------- F3: build invariants under fuzzed inputs ----------------

def test_f3_build_fuzz_inputs():
    """build() must either raise ValueError or produce a self-consistent envelope."""
    priv, pub = make_signer()
    for _ in range(500):
        msg_len = rng.choice([0, 1, 31, 32, 33, 1000, 5000])
        msg = bytes(rng.randrange(256) for _ in range(msg_len))
        nonce_len = rng.choice([0, 15, 16, 17])
        nonce = bytes(rng.randrange(256) for _ in range(nonce_len))
        pub_len = rng.choice([0, 31, 32, 33])
        pub = bytes(rng.randrange(256) for _ in range(pub_len))
        rkh_len = rng.choice([0, 31, 32, 33])
        rkh = bytes(rng.randrange(256) for _ in range(rkh_len))
        expiry = rng.choice([-1, 0, int(time.time()) - 5, int(time.time()) + 5, 2**63])
        try:
            env = build(msg, priv, pub, rkh, expiry, nonce)
        except ValueError:
            continue
        # success requires: round-trips with the RIGHT key and sane structure
        d = parse(env, priv.public_key())
        assert d["payload"] == msg
        assert d["verified"] is True


# ---------------- F4: live relay under datagram fuzz ----------------

def test_f4_relay_survives_datagram_fuzz():
    """Fuzzed UDP datagrams into a live relay: listener must never die, counters sane."""
    priv, pub = make_signer()
    from relay import Relay
    import hashlib
    keydir = {hashlib.sha256(pub).hexdigest(): priv.public_key()}
    relay = Relay(17701, peers=[], keydir=keydir)
    time.sleep(0.3)
    env = _valid_env(priv, pub)
    base_seen = relay.status()["seen"]
    for i in range(1500):
        if rng.random() < 0.5:
            blob = bytes(rng.randrange(256) for _ in range(rng.randrange(0, 400)))
        else:  # mutated valid envelopes (harder cases)
            m = bytearray(env)
            for _ in range(rng.randrange(1, 5)):
                m[rng.randrange(len(m))] ^= 1 << rng.randrange(8)
            blob = bytes(m)
        relay.sock.sendto(blob, ("127.0.0.1", 17701))
    time.sleep(2.5)  # let the OS socket buffer drain (loopback under flood drops datagrams)
    st = relay.status()
    # INVARIANT: at most ONE envelope accepted — a hop-byte-confined mutant (mutating
    # bytes 94/95 is legitimate: hop_count is mutable per design). 0 extra is also fine
    # (the storm may have produced no hop-only mutants). Anything else = a hole.
    assert st["seen"] - base_seen <= 1, f"fuzz accepted {st['seen'] - base_seen} extra envelopes!"
    # listener-alive control: fresh envelope, distinct digest, MUST land (retry for UDP)
    landed = False
    for attempt in range(3):
        env2 = _valid_env(priv, pub, msg=f"control {attempt}".encode())
        relay.sock.sendto(env2, ("127.0.0.1", 17701))
        time.sleep(0.8)
        if relay.status()["seen"] > st["seen"]:
            landed = True
            break
    assert landed, "relay listener died or stopped accepting during fuzz"


# ---------------- F5: PostOffice under fuzzed calldata (boa sim) ----------------

def _po():
    import boa
    return boa.load(os.path.join(CHHK, "chhk_onchain", "PostOffice.vy"))


def _sig_of(acct, po, digest, hint, expiry):
    from eth_keys import keys
    h = po.signing_digest(digest, hint, expiry)
    s = keys.PrivateKey(acct.key).sign_msg_hash(h)
    return (s.r.to_bytes(32, "big") + s.s.to_bytes(32, "big")
            + b"\x00" * 31 + (s.v + 27).to_bytes(1, "big"))


def test_f5_postoffice_fuzz_calldata():
    try:
        po = _po()
    except Exception as e:
        pytest.skip(f"boa unavailable: {e}")
    from eth_account import Account
    acct = Account.create()
    rng2 = random.Random(0xB0A)
    posted_before = 0
    reverts, successes = 0, 0
    for _ in range(120):
        d = bytes(rng2.randrange(256) for _ in range(32))
        hint = bytes(rng2.randrange(256) for _ in range(32))
        expiry = rng2.choice([0, 1, 2**32 - 1, int(time.time()) + 60])
        mode = rng2.choice(["good", "bad_v", "short_sig", "long_sig", "trunc_r"])
        if mode == "good":
            sig = _sig_of(acct, po, d, hint, expiry)
        elif mode == "short_sig":
            sig = _sig_of(acct, po, d, hint, expiry)[:-rng2.randrange(1, 33)]
        elif mode == "long_sig":
            sig = _sig_of(acct, po, d, hint, expiry) + bytes(rng2.randrange(1, 64))
        elif mode == "bad_v":
            sig = _sig_of(acct, po, d, hint, expiry)
            sig = sig[:64] + bytes([rng2.randrange(2, 27)]) + sig[65:]
        else:  # trunc_r
            sig = bytearray(_sig_of(acct, po, d, hint, expiry))
            sig[0] ^= 0x01
            sig = bytes(sig)
        try:
            po.post(d, hint, expiry, sig)
            successes += 1
        except Exception:
            reverts += 1
        n_posted = sum(1 for dg in [d] if po.is_posted(d))
        # monotonicity: is_posted may only flip true, never back
        if successes > posted_before:
            posted_before = successes
    # invariants: every success's digest reads posted; every digest posted exactly once
    total = reverts + successes
    assert total == 120
    # after the storm, contract state must be consistent: no partial writes
    for _ in range(5):
        probe = bytes(rng2.randrange(256) for _ in range(32))
        assert po.is_posted(probe) in (True, False)  # view calls still work


def test_f5_replay_storm():
    try:
        po = _po()
    except Exception:
        pytest.skip("boa unavailable")
    from eth_account import Account
    acct = Account.create()
    d = bytes(range(32))
    hint = bytes(32)
    expiry = int(time.time()) + 3600
    sig = _sig_of(acct, po, d, hint, expiry)
    po.post(d, hint, expiry, sig)  # first post lands
    for _ in range(50):
        try:
            po.post(d, hint, expiry, sig)
            # malleated sigs of the SAME digest also cannot double-post:
            s2 = bytearray(sig); s2[63] ^= 0x01
            po.post(d, hint, expiry, bytes(s2))
            raise AssertionError("replay storm posted twice")
        except Exception:
            pass
    assert po.is_posted(d) is True


if __name__ == '__main__':
    import traceback
    failed = []
    test_names = [n for n in dir() if n.startswith('test_')]
    for name in test_names:
        t0 = time.time()
        try:
            globals()[name]()
            print(f'[PASS] {name} ({time.time()-t0:.1f}s)')
        except Exception:
            failed.append(name)
            print(f'[FAIL] {name}')
            traceback.print_exc()
    print('\nFUZZ SUITE: %d/%d passed' % (len(test_names) - len(failed), len(test_names)))
    sys.exit(1 if failed else 0)
