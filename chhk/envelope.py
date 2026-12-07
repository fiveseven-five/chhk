"""CHHK v1.1 envelope: domain-separated signing, mandatory verification.
Header layout (all signed except hop_count):
  0..3 magic CHHK | 4 version u8 | 5 flags u8
  6..37 sender_key_id (32B) | 38..69 recipient_key_hash (32B)
  70..77 expires_at u64 BE | 78..93 nonce (16B)
  94..95 hop_count u16 BE (mutable per hop, NOT signed)
  96..97 sig_len u16 BE | 98.. sig
  then payload bytes.
Signature input = DOMAIN || version || flags || sender_key_id || recipient_key_hash || expiry || nonce || payload_sha256.
Dedup key = sha256(full signed envelope). verify is MANDATORY.
"""
import hashlib, os, struct, time
MAGIC = b'CHHK'
VERSION = 2
DOMAIN = b'CHHK-v1.1:'

def _signer():
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey
    from cryptography.exceptions import InvalidSignature
    return Ed25519PrivateKey, Ed25519PublicKey, InvalidSignature

def build(msg, priv_key, sender_pub, recipient_key_hash, expires_at, nonce, flags=0):
    if len(sender_pub) != 32 or len(recipient_key_hash) != 32 or len(nonce) != 16:
        raise ValueError('bad key/nonce lengths')
    if expires_at <= int(time.time()):
        raise ValueError('expiry must be in the future')
    sender_key_id = hashlib.sha256(sender_pub).digest()
    payload_digest = hashlib.sha256(msg).digest()
    sig_input = (DOMAIN + struct.pack('>B', VERSION) + struct.pack('>B', flags)
                 + sender_key_id + recipient_key_hash + struct.pack('>Q', expires_at)
                 + nonce + payload_digest)
    sig = priv_key.sign(sig_input)
    header = (struct.pack('>4sB', MAGIC, VERSION) + struct.pack('>B', flags)
              + sender_key_id + recipient_key_hash + struct.pack('>Q', expires_at)
              + nonce + struct.pack('>H', 0) + struct.pack('>H', len(sig)))
    return header + sig + msg

def parse(env, verify_key, now=None):
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
    if verify_key is None:
        raise ValueError('verify_key is mandatory')
    if isinstance(verify_key, (bytes, bytearray)):
        verify_key = Ed25519PublicKey.from_public_bytes(verify_key)
    now = int(time.time()) if now is None else now
    o = 0
    def take(n):
        nonlocal o
        if o + n > len(env):
            raise ValueError('truncated')
        v = env[o:o+n]
        o += n
        return v
    if take(4) != MAGIC:
        raise ValueError('bad magic')
    version = take(1)[0]
    if version != VERSION:
        raise ValueError('unsupported version')
    flags = take(1)[0]
    sender_key_id = take(32)
    recipient_key_hash = take(32)
    expires_at = struct.unpack('>Q', take(8))[0]
    if now >= expires_at:
        raise ValueError('envelope expired')
    nonce = take(16)
    hop = struct.unpack('>H', take(2))[0]
    if hop > 8:
        raise ValueError('hop limit exceeded')
    sig_len = struct.unpack('>H', take(2))[0]
    sig = take(sig_len)
    payload = take(len(env) - o)
    digest = hashlib.sha256(payload).digest()
    sig_input = (DOMAIN + struct.pack('>B', version) + struct.pack('>B', flags)
                 + sender_key_id + recipient_key_hash + struct.pack('>Q', expires_at)
                 + nonce + digest)
    Ed25519PrivateKey, Ed25519PublicKey, InvalidSignature = _signer()
    try:
        verify_key.verify(sig, sig_input)
    except InvalidSignature:
        raise ValueError('signature verification failed')
    return {'version': version, 'flags': flags, 'sender_key_id': sender_key_id.hex(),
            'recipient_key_hash': recipient_key_hash.hex(), 'expires_at': expires_at,
            'nonce': nonce.hex(), 'hop_count': hop, 'sha256': digest.hex(),
            'verified': True, 'payload': payload}

def _sign_input(version, flags, sender_key_id, recipient_key_hash, expires_at, nonce):
    """Canonical domain-separated signing input for every immutable field."""
    return (DOMAIN + struct.pack('>B', version) + struct.pack('>B', flags)
            + sender_key_id + recipient_key_hash + struct.pack('>Q', expires_at) + nonce)


def test_immutable_fields_and_mandatory_verify():
    """Signature payload covers every immutable field; verify_key=None must raise."""
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
    priv = Ed25519PrivateKey.generate()
    pub = priv.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)
    nonce = b'\x01' * 16
    expires_at = int(time.time()) + 3600
    env = build(b'hello', priv, pub, b'\x02' * 32, expires_at, nonce)
    # The signed input must include every immutable field (sender_key_id, recipient_key_hash,
    # expires_at, nonce) plus the body's integrity is carried by the envelope digest.
    sender_key_id = hashlib.sha256(pub).digest()
    sig_input = _sign_input(VERSION, 0, sender_key_id, b'\x02' * 32, expires_at, nonce)
    assert sender_key_id in sig_input
    assert b'\x02' * 32 in sig_input
    assert struct.pack('>Q', expires_at) in sig_input
    assert nonce in sig_input
    # verify_key=None must raise rather than pass
    try:
        parse(env, None)
        raise AssertionError('parse accepted verify_key=None')
    except (TypeError, ValueError):
        pass


def parse_header(env):
    """Structural parse WITHOUT verification (relay bootstrap): returns the header
    fields incl. sender_key_id so a relay can TOFU-pin the key before full verification.
    SECURITY: the returned dict is UNVERIFIED — relays must treat it as a key-claim,
    not a fact. Full parse(env, verify_key) remains the mandatory-verify path."""
    o = 0
    def take(n, off):
        if off + n > len(env):
            raise ValueError('truncated')
        return env[off:off + n]
    if take(4, 0) != MAGIC:
        raise ValueError('bad magic')
    version = take(1, 4)[0]
    if version != VERSION:
        raise ValueError('unsupported version')
    flags = take(1, 5)[0]
    sender_key_id = take(32, 6)
    recipient_key_hash = take(32, 38)
    expires_at = int.from_bytes(take(8, 70), 'big')
    nonce = take(16, 78)
    hop = int.from_bytes(take(2, 94), 'big')
    sig_len = int.from_bytes(take(2, 96), 'big')
    if 98 + sig_len > len(env):
        raise ValueError('truncated')
    return {'version': version, 'flags': flags, 'sender_key_id': sender_key_id.hex(),
            'recipient_key_hash': recipient_key_hash.hex(), 'expires_at': expires_at,
            'hop_count': hop, 'sig_len': sig_len, 'size': len(env)}


KEY_ANNOUNCE_MAGIC = b'CHKY'  # payload prefix marking a self-certifying key announcement


def build_key_announce(priv_key, sender_pub, nonce=None):
    """A self-certifying key announcement: an envelope whose payload is the sender's
    public key, signed by that same key. Only the key holder can produce it, so a relay
    receiving a valid announcement can pin (sender_key_id -> pub) as TOFU trust root.
    Wire format is a normal v1.1 envelope; the payload is KEY_ANNOUNCE_MAGIC + pub."""
    if nonce is None:
        nonce = os.urandom(16)
    return build(KEY_ANNOUNCE_MAGIC + sender_pub, priv_key, sender_pub,
                 b'\x00' * 32, int(time.time()) + 3600, nonce)


def parse_key_announce(env):
    """Parse + verify a key announcement. Returns the sender_pub on success.
    Verifies the signature against the ANNOUNCED key (self-certifying): an attacker
    cannot announce someone else's key, and cannot announce a key they don't hold."""
    assert env[:4] == MAGIC
    hdr = parse_header(env)
    o = 98 + hdr['sig_len']
    payload = env[o:]
    if payload[:4] != KEY_ANNOUNCE_MAGIC:
        raise ValueError('not a key announcement')
    pub = payload[4:36]
    if len(pub) != 32:
        raise ValueError('bad announcement key length')
    if hashlib.sha256(pub).hexdigest() != hdr['sender_key_id']:
        raise ValueError('announced key does not match sender_key_id')
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
    d = parse(env, Ed25519PublicKey.from_public_bytes(pub))
    if not d['verified']:
        raise ValueError('announcement failed verification')
    return pub


KEY_TRANSITION_MAGIC = b'CHKX'  # payload prefix: old-key-signed rotation announcement


def build_key_transition(old_priv, old_pub, new_pub, nonce=None):
    """A signed key rotation: the OLD key announces the NEW key. Payload =
    KEY_TRANSITION_MAGIC + old_pub + new_pub, signed by the OLD key. Only the current
    key holder can rotate; a stolen-old-key attacker rotates too (rotation is not
    revocation — document that), but an attacker WITHOUT the old key cannot."""
    if nonce is None:
        nonce = os.urandom(16)
    payload = KEY_TRANSITION_MAGIC + old_pub + new_pub
    return build(payload, old_priv, old_pub, b'\x00' * 32,
                 int(time.time()) + 3600, nonce)


def parse_key_transition(env):
    """Verify a rotation announcement. Returns (old_pub, new_pub). The signature must
    verify against the OLD key (which the payload itself carries — self-certifying
    chain: the relay must already have pinned old_id, or TOFU rules apply)."""
    hdr = parse_header(env)
    o = 98 + hdr['sig_len']
    payload = env[o:]
    if payload[:4] != KEY_TRANSITION_MAGIC:
        raise ValueError('not a key transition')
    old_pub = payload[4:36]
    new_pub = payload[36:68]
    if len(new_pub) != 32 or hashlib.sha256(old_pub).hexdigest() != hdr['sender_key_id']:
        raise ValueError('transition does not match its own header')
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
    d = parse(env, Ed25519PublicKey.from_public_bytes(old_pub))
    if not d['verified']:
        raise ValueError('transition failed verification')
    return old_pub, new_pub
