"""CHHK v1 message envelope: build/parse with SHA-256 content addressing.
Byte layout matches docs/DESIGN.md section 2:
  0..3   magic b'CHHK'          4      version (1)
  5      flags                  6..7   hop_count (u16 BE)
  8..11  ttl_hours (u32 BE)    12..43  msg_sha256 (32B content address)
  44..107 ed25519_signature (64B)
  108..  payload
Ed25519 via the 'cryptography' package if available; raises with instructions otherwise.
"""
import hashlib, struct

MAGIC = b'CHHK'
VERSION = 1
HEADER = struct.Struct('>4sBBHI32s64s')

def _signer():
    try:
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey
        from cryptography.exceptions import InvalidSignature
        return Ed25519PrivateKey, Ed25519PublicKey, InvalidSignature
    except ImportError:
        raise ImportError('CHHK signing needs cryptography: pip install cryptography')

def build(msg: bytes, priv_key, ttl_hours: int = 24, hops_max: int = 8, flags: int = 0) -> bytes:
    digest = hashlib.sha256(msg).digest()
    sig = priv_key.sign(msg)
    header = HEADER.pack(MAGIC, VERSION, flags, hops_max, ttl_hours, digest, sig)
    return header + msg

def parse(env: bytes, verify_key=None, enforce_ttl: bool = True, enforce_hops: bool = True) -> dict:
    if len(env) < HEADER.size:
        raise ValueError('envelope too short')
    magic, version, flags, hops_max, ttl_hours, digest, sig = HEADER.unpack(env[:HEADER.size])
    if magic != MAGIC:
        raise ValueError('bad magic')
    if version != VERSION:
        raise ValueError('unsupported version')
    payload = env[HEADER.size:]
    if hashlib.sha256(payload).digest() != digest:
        raise ValueError('content hash mismatch')
    if enforce_ttl and ttl_hours <= 0:
        raise ValueError('envelope expired: ttl_hours <= 0')
    if enforce_hops and hops_max <= 0:
        raise ValueError('hop limit reached: hops_max <= 0')
    if verify_key is not None:
        Ed25519PrivateKey, Ed25519PublicKey, InvalidSignature = _signer()
        try:
            verify_key.verify(sig, payload)
        except InvalidSignature:
            raise ValueError('signature verification failed')
    return {'version': version, 'flags': flags, 'hops_max': hops_max, 'ttl_hours': ttl_hours,
            'sha256': digest.hex(), 'signature': sig.hex(), 'payload': payload}

def self_test():
    msg = b'hello chhk'
    digest = hashlib.sha256(msg).digest()
    env = HEADER.pack(MAGIC, VERSION, 0, 8, 24, digest, b'\x00' * 64) + msg
    d = parse(env)
    assert d['sha256'] == digest.hex(), 'round-trip digest mismatch'
    bad = env[:-1] + bytes([env[-1] ^ 0xFF])
    try:
        parse(bad)
        raise AssertionError('tampered envelope accepted')
    except ValueError:
        pass
    return True

if __name__ == '__main__':
    self_test()
    print('envelope self-test OK')
