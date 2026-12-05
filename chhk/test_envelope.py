"""Tests for chhk.envelope: round-trip, tamper rejection, TTL expiry, hop limit.

Run: python3 chhk/test_envelope.py   (exit 0 on success)
"""
import hashlib
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from chhk.envelope import build, parse, self_test, HEADER, VERSION


def _keypair():
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    priv = Ed25519PrivateKey.generate()
    return priv, priv.public_key()


def test_self_test():
    assert self_test() is True


def test_round_trip():
    priv, pub = _keypair()
    msg = b'hello chhk'
    env = build(msg, priv, ttl_hours=24, hops_max=8)
    assert len(env) == HEADER.size + len(msg), 'unexpected envelope length'
    d = parse(env, verify_key=pub)
    assert d['payload'] == msg, 'payload mismatch'
    assert d['sha256'] == hashlib.sha256(msg).hexdigest(), 'content address mismatch'
    assert d['version'] == VERSION, 'version mismatch'
    assert d['hops_max'] == 8, 'hops_max mismatch'
    assert d['ttl_hours'] == 24, 'ttl_hours mismatch'
    assert d['signature'] == env[44:108].hex(), 'signature field mismatch'


def test_round_trip_wrong_key_rejected():
    priv1, pub1 = _keypair()
    priv2, pub2 = _keypair()
    env = build(b'hello chhk', priv1, ttl_hours=24, hops_max=8)
    try:
        parse(env, verify_key=pub2)
        raise AssertionError('signature verified with wrong public key')
    except ValueError:
        pass


def test_tamper_rejection():
    priv, pub = _keypair()
    msg = b'hello chhk'
    env = build(msg, priv, ttl_hours=24, hops_max=8)
    # tamper with the last payload byte -> content hash mismatch
    bad = env[:-1] + bytes([env[-1] ^ 0xFF])
    try:
        parse(bad, verify_key=pub)
        raise AssertionError('tampered payload accepted')
    except ValueError:
        pass
    # tamper with the signature -> signature verification failure
    bad = env[:44] + bytes([env[44] ^ 0xFF]) + env[45:]
    try:
        parse(bad, verify_key=pub)
        raise AssertionError('tampered signature accepted')
    except ValueError:
        pass
    # tamper with the magic -> bad magic
    bad = b'XXXX' + env[4:]
    try:
        parse(bad)
        raise AssertionError('tampered magic accepted')
    except ValueError:
        pass


def test_expired_ttl_rejection():
    priv, pub = _keypair()
    env = build(b'hello chhk', priv, ttl_hours=0, hops_max=8)
    try:
        parse(env, verify_key=pub)
        raise AssertionError('expired TTL accepted')
    except ValueError as e:
        assert 'expired' in str(e), f'unexpected error: {e}'


def test_hop_limit_enforcement():
    priv, pub = _keypair()
    env = build(b'hello chhk', priv, ttl_hours=24, hops_max=0)
    try:
        parse(env, verify_key=pub)
        raise AssertionError('zero hop limit accepted')
    except ValueError as e:
        assert 'hop' in str(e), f'unexpected error: {e}'


def test_short_envelope_rejection():
    try:
        parse(b'CHHK')
        raise AssertionError('short envelope accepted')
    except ValueError:
        pass


def test_bad_magic_rejection():
    try:
        parse(b'XXXX' + b'\x00' * (HEADER.size - 4))
        raise AssertionError('bad magic accepted')
    except ValueError:
        pass


def main():
    tests = [v for k, v in sorted(globals().items()) if k.startswith('test_')]
    failed = 0
    for t in tests:
        try:
            t()
            print(f'PASS {t.__name__}')
        except Exception as e:
            failed += 1
            print(f'FAIL {t.__name__}: {type(e).__name__}: {e}')
    print(f'{len(tests) - failed}/{len(tests)} tests passed')
    sys.exit(1 if failed else 0)


if __name__ == '__main__':
    main()
