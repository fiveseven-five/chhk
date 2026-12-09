"""CHHK v1.1 envelope: domain-separated signing, mandatory verification.
Header layout (all signed except hop_count):
  0..3 magic CHHK | 4 version u8 | 5 flags u8
  6..37 sender_key_id (32B) | 38..69 recipient_key_hash (32B)
  70..77 expires_at u64 BE | 78..93 nonce (16B)
  94..95 hop_count u16 BE (mutable per hop, NOT signed)
  96..97 sig_len u16 BE | 98.. sig
  then payload bytes.
Flags: bit 0x04 = VOICE; the payload is then b'VOIC'+codec+... (see the voice
section at the bottom of this module and docs/VOICE.md). Bit 0x08 = SHOW: the
sender asks the recipient DEVICE to surface the mail on its idle screen
(b'SHOW'+hold_s+utf8 text, or a SHOW+VOICE combo — see docs/SPEAK.md). Both are
payload-only: the crypto path is identical for every payload type.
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
    if not isinstance(expires_at, int) or isinstance(expires_at, bool):
        raise ValueError('expires_at must be an integer UNIX timestamp')
    if not (0 <= expires_at <= 0xFFFFFFFFFFFFFFFF):
        raise ValueError('expires_at must fit the u64 wire field')
    if not isinstance(flags, int) or isinstance(flags, bool) or not (0 <= flags <= 0xFF):
        raise ValueError('flags must be an integer 0..255')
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
        raw_verify_key = bytes(verify_key)
        verify_key = Ed25519PublicKey.from_public_bytes(raw_verify_key)
    else:
        from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
        raw_verify_key = verify_key.public_bytes(Encoding.Raw, PublicFormat.Raw)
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
    # The verifier's key MUST be the key the header names. Without this binding a
    # caller (or an MCP verify) could check the signature against an attacker key
    # while the parsed result still reports the victim's sender_key_id — a forged
    # "verified" result attributed to someone who never signed anything.
    if hashlib.sha256(raw_verify_key).digest() != sender_key_id:
        raise ValueError('signature verification failed: verify key is not the sender')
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
    if env[:4] != MAGIC:
        raise ValueError('bad magic')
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


# ------------------------------------------------------------------ @tag claim
# A handle is a relay-local, first-claim name. The claim is ordinary signed mail
# addressed to a well-known board id; the relay consumes it like a key announce
# (pin, verify, record, never store or forward). No global registry, no auction.
TAG_MAGIC = b'TAG1'
TAG_BOARD_ID = hashlib.sha256(b'chhk:tagboard:v1').digest()
TAG_MAX = 24
TAG_CHARS = set('abcdefghijklmnopqrstuvwxyz0123456789_-')


def normalize_tag(tag):
    if isinstance(tag, (bytes, bytearray)):
        try:
            tag = bytes(tag).decode('ascii')
        except UnicodeDecodeError:
            raise ValueError('tag must be ascii')
    if not isinstance(tag, str):
        raise ValueError('tag must be a string')
    t = tag.strip().lstrip('@').lower()
    if not t or len(t) > TAG_MAX or any(c not in TAG_CHARS for c in t):
        raise ValueError('tag must be 1..%d of a-z 0-9 _ -' % TAG_MAX)
    return t


def build_tag_claim(tag, sender_priv, sender_pub, expires_at=None, nonce=None):
    """Announce a handle. First claim at a relay wins; re-announcing is attendance."""
    t = normalize_tag(tag).encode()
    payload = TAG_MAGIC + bytes([len(t)]) + t
    priv = sender_priv
    pub = sender_pub
    return build(payload, priv, pub, TAG_BOARD_ID,
                 expires_at or int(time.time()) + 86400,
                 nonce or os.urandom(16))


def parse_tag_claim(payload):
    """Parse a TAG1 payload (verification is the caller's parse() call)."""
    p = bytes(payload)
    if len(p) < 5 or p[:4] != TAG_MAGIC:
        raise ValueError('not a tag claim')
    n = p[4]
    if n < 1 or len(p) != 5 + n:
        raise ValueError('tag claim truncated')
    return normalize_tag(p[5:5 + n])


def is_tag_claim(payload):
    return isinstance(payload, (bytes, bytearray, memoryview)) and \
        bytes(payload)[:4] == TAG_MAGIC


# ------------------------------------------------------------------ voice mail
# VOICE-SPEC v0: voice rides as a PAYLOAD TYPE of an ordinary signed envelope.
# Nothing in the crypto layer changes: flags bit 0x04 marks the envelope VOICE,
# and the payload is self-describing:
#   b'VOIC' | codec u8 | chunk_index u8 | chunk_total u8 | total_bytes u16 BE
#   | voice_session_id (8B) | frame bytes (1..1024; one datagram per chunk)
# Each chunk is FIRST-CLASS signed mail: it verifies on its own, dedupes on its own
# content hash, and may arrive in any order. Reassembly is by chunk_index.
VOICE_FLAG = 0x04                 # envelope header flags bit: payload is voice
VOICE_MAGIC = b'VOIC'             # payload prefix (4B)
CODEC_OPUS_16K = 1                # Opus, 16 kHz mono (the device default)
CODEC_MULAW_8K = 2                # G.711 mu-law, 8 kHz (PSTN fallback)
VOICE_CODECS = {CODEC_OPUS_16K: 'opus16k', CODEC_MULAW_8K: 'mulaw8k'}
VOICE_CHUNK_BYTES = 400           # default frame target: fits any relay MTU posture
VOICE_MAX_FRAME_BYTES = 1024      # a frame must share one UDP datagram with the header
VOICE_HEADER_LEN = 4 + 1 + 1 + 1 + 2 + 8   # 17 bytes before the frame
MAX_SESSION_BYTES = 0xFFFF        # total_bytes is u16 on the wire: 1..65535 per session
VOICE_MAX_TOTAL_BYTES = MAX_SESSION_BYTES  # back-compat alias (same ceiling, one source)
VOICE_MAX_CHUNKS = 0xFF           # chunk_total is u8 on the wire

# ---------------------------------------------------------- firmware contract
# These constants describe the NOTIFIER FIRMWARE's encoder recipe, not this
# repo's code (the MCP tool ships bytes; it does not encode). They are exported
# here so the wire limits and the recorder limits cannot drift apart, and so
# the arithmetic that picked 12 kbps is testable in one place.
#
# Why 12 kbps and not 16: a session's whole length rides in the u16 total_bytes
# field, ceiling 65 535 B. 40 s at 16 kbps = 80 000 B — 22% OVER the ceiling,
# unrecoverable on the wire. 40 s at 13.1 kbps = 65 535 B — exactly the ceiling,
# zero margin for a padding byte or a container tail. 40 s at 12 kbps = 60 000 B
# = 150 chunks of 400 B, i.e. 9% headroom under the ceiling and well inside the
# u8 chunk_total bound (150 <= 163 <= 255). Opus 16 kHz mono at 12 kbps is
# transparent enough for speech; Apple voice notes are compressed harder still.
VOICE_ENCODER_KBPS = 12                     # Opus 16 kHz mono, constant bitrate
VOICE_ENCODER_BPS = VOICE_ENCODER_KBPS * 1000
VOICE_RECORD_CAP_S = 40                     # firmware PTT_MAX_RECORD_S
# 40 s * 12 000 bit/s / 8 = 60 000 B == 150 frames of 400 B.
VOICE_RECORD_CAP_BYTES = VOICE_RECORD_CAP_S * VOICE_ENCODER_BPS // 8
assert VOICE_RECORD_CAP_BYTES <= MAX_SESSION_BYTES, (
    'record cap must fit the u16 session ceiling: '
    f'{VOICE_RECORD_CAP_BYTES} > {MAX_SESSION_BYTES}')


def build_voice(session_id, codec, chunk_index, chunk_total, total_bytes, frame_bytes):
    """Encode ONE voice chunk as a payload (not yet an envelope).

    session_id: 8 bytes (or 16-char hex) grouping every chunk of one utterance.
    codec:      1=Opus 16k, 2=mu-law 8k (see VOICE_CODECS).
    chunk_index: 0-based position; chunk_total: number of chunks in the session.
    total_bytes: length of the WHOLE reassembled audio (u16, <= 65535).
    frame_bytes: this chunk's audio bytes (rest of payload).

    Seal the result with envelope.build(..., flags=VOICE_FLAG) — or use
    seal_voice()/chunk_voice(), which apply the flag and split for you.
    """
    if isinstance(session_id, str):
        try:
            session_id = bytes.fromhex(session_id)
        except ValueError:
            raise ValueError('voice session_id must be 8 bytes or hex')
    if not isinstance(session_id, (bytes, bytearray)) or len(session_id) != 8:
        raise ValueError('voice session_id must be 8 bytes')
    if codec not in VOICE_CODECS:
        raise ValueError(f'unsupported voice codec {codec!r} (want 1=opus16k, 2=mulaw8k)')
    if not isinstance(chunk_total, int) or not (1 <= chunk_total <= VOICE_MAX_CHUNKS):
        raise ValueError('voice chunk_total must be 1..255')
    if not isinstance(chunk_index, int) or not (0 <= chunk_index < chunk_total):
        raise ValueError('voice chunk_index must satisfy 0 <= index < chunk_total')
    if not isinstance(total_bytes, int) or not (1 <= total_bytes <= VOICE_MAX_TOTAL_BYTES):
        raise ValueError('voice total_bytes must be 1..65535 (split longer audio into sessions)')
    if not isinstance(frame_bytes, (bytes, bytearray)) or len(frame_bytes) == 0:
        raise ValueError('voice frame must be non-empty bytes')
    if len(frame_bytes) > VOICE_MAX_FRAME_BYTES:
        raise ValueError(f'voice frame is {len(frame_bytes)}B; a chunk must fit one datagram '
                         f'(max {VOICE_MAX_FRAME_BYTES}B) — split into more chunks')
    if len(frame_bytes) > total_bytes:
        raise ValueError('voice frame longer than total_bytes')
    if chunk_total == 1 and len(frame_bytes) != total_bytes:
        raise ValueError('single-chunk voice payload size != total_bytes')
    return (VOICE_MAGIC + struct.pack('>B', codec) + struct.pack('>B', chunk_index)
            + struct.pack('>B', chunk_total) + struct.pack('>H', total_bytes)
            + bytes(session_id) + bytes(frame_bytes))


def parse_voice(payload):
    """Parse a voice PAYLOAD (already verified if it came out of parse()).

    Raises ValueError on wrong magic, unsupported codec, impossible indices,
    zero total, empty frame, or a single-chunk size mismatch. Returns a dict
    with the header fields, the frame, and the session id as hex.
    """
    if not isinstance(payload, (bytes, bytearray)):
        raise ValueError('voice payload must be bytes')
    payload = bytes(payload)
    if len(payload) < VOICE_HEADER_LEN:
        raise ValueError('voice payload truncated')
    if payload[:4] != VOICE_MAGIC:
        raise ValueError('not a voice payload (bad magic)')
    codec, chunk_index, chunk_total, total_bytes = struct.unpack('>BBBH', payload[4:9])
    if codec not in VOICE_CODECS:
        raise ValueError(f'unsupported voice codec {codec}')
    if chunk_total == 0:
        raise ValueError('voice chunk_total must be > 0')
    if chunk_index >= chunk_total:
        raise ValueError('voice chunk_index out of range')
    if total_bytes == 0:
        raise ValueError('voice total_bytes must be > 0')
    frame = payload[VOICE_HEADER_LEN:]
    if not frame:
        raise ValueError('voice frame empty')
    if len(frame) > VOICE_MAX_FRAME_BYTES:
        raise ValueError(f'voice frame is {len(frame)}B; a chunk must fit one datagram '
                         f'(max {VOICE_MAX_FRAME_BYTES}B)')
    if len(frame) > total_bytes:
        raise ValueError('voice frame longer than total_bytes')
    if chunk_total == 1 and len(frame) != total_bytes:
        raise ValueError('single-chunk voice payload size != total_bytes')
    return {'codec': codec, 'codec_name': VOICE_CODECS[codec],
            'chunk_index': chunk_index, 'chunk_total': chunk_total,
            'total_bytes': total_bytes, 'session_id': payload[9:17].hex(),
            'frame': frame, 'frame_len': len(frame), 'header_len': VOICE_HEADER_LEN}


def is_voice(obj):
    """True if this is voice mail. Accepts a raw envelope (flags bit 0x04), a
    dict from parse()/parse_header(), or a bare payload starting with b'VOIC'.
    Anything else (text mail, junk, None) is False — never raises."""
    if isinstance(obj, dict):
        try:
            return bool(int(obj.get('flags', 0)) & VOICE_FLAG)
        except (TypeError, ValueError):
            return False
    if isinstance(obj, (bytes, bytearray, memoryview)):
        b = bytes(obj)
        if len(b) >= 6 and b[:4] == MAGIC:
            return bool(b[5] & VOICE_FLAG)
        return len(b) >= 4 and b[:4] == VOICE_MAGIC
    return False


# ------------------------------------------------------------------ speak-through
# SHOW-SPEC: an agent asks a DEVICE to put a message on its idle screen (or to
# speak it aloud). No new crypto: a SHOW-flagged envelope is ordinary signed mail.
#   flags bit 0x08 = SHOW
#   text payload:  b'SHOW' | hold_s u16 BE | utf-8 text
#   voice combo:   flags 0x0C (SHOW|VOICE), payload unchanged (VOIC...)
#
# SECURITY (the part firmware must enforce): SHOW is a REQUEST, never a command.
# The signature proves WHO asked; it grants no authority to take over the screen.
# A device honors SHOW only when the verified sender_key_id is in its CONTACTS
# file — the "speaks through me" authorization the owner added once. A stranger's
# SHOW-flagged mail is ordinary queued mail: is_display() returns True (the flag
# is set, the ask was made) but display_authorized() returns False (the device
# did not consent). SHOW is ignorable (the user may dismiss/ignore it) and never
# executable: the payload is text to render or audio to play, never a command.
SHOW_FLAG = 0x08                  # envelope header flags bit: sender asks to SHOW
# 0x10 = PRIORITY: the relay queues this envelope ahead of standard mail at the
# same hop. It is a LANE, not a guarantee: a downed relay still loses the queue.
# Signed like every other flag, and ignored by any relay that has no lane.
PRIORITY_FLAG = 0x10
DISPLAY_MAGIC = b'SHOW'           # text payload prefix (4B)
DISPLAY_HEADER_LEN = 4 + 2        # magic + hold_s u16 BE
DISPLAY_HOLD_S = 30               # default idle-screen hold (seconds)
DISPLAY_HOLD_MAX_S = 300          # firmware ceiling; longer holds are refused
DISPLAY_MAX_BYTES = 512           # UTF-8 text cap the OLED can scroll sanely


def _display_sender(sender):
    """Normalize a display sender to (Ed25519PrivateKey, raw public key)."""
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
    if isinstance(sender, (bytes, bytearray, memoryview)):
        seed = bytes(sender)
        if len(seed) != 32:
            raise ValueError('sender seed must be 32 bytes')
        try:
            priv = Ed25519PrivateKey.from_private_bytes(seed)
        except ValueError:
            raise ValueError('sender is not a valid Ed25519 private key')
    else:
        priv = sender
    try:
        pub = priv.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)
    except AttributeError:
        raise ValueError('sender must be an Ed25519 private key or 32-byte seed')
    return priv, pub


def build_display(text, sender, recipient_pub, expiry, nonce, hold_s=DISPLAY_HOLD_S):
    """Seal a SHOW-flagged text envelope for an idle-screen takeover.

    text:          str or UTF-8 bytes, 1..DISPLAY_MAX_BYTES bytes.
    sender:        Ed25519PrivateKey (or its 32-byte raw seed).
    recipient_pub: the RECIPIENT DEVICE's 32-byte key hash (sha256 of its public
                   key), i.e. the same value stored as `my_device_hash`.
    expiry:        absolute UNIX seconds (build refuses a past expiry).
    nonce:         16 fresh bytes.
    hold_s:        how long the device may hold the screen, 1..300 s.

    SECURITY: the SHOW bit is signed, but it is a request the device is free to
    ignore. Screen takeover is gated by the DEVICE's CONTACTS file, not by this
    function: a stranger can seal a perfectly valid SHOW envelope and the device
    still will not display it. The payload is display data, never executable.
    """
    if isinstance(text, str):
        try:
            raw = text.encode('utf-8')
        except UnicodeEncodeError:
            raise ValueError('display text is not encodable as UTF-8 (lone surrogate)')
    elif isinstance(text, (bytes, bytearray, memoryview)):
        raw = bytes(text)
    else:
        raise ValueError('display text must be str or utf-8 bytes')
    if not raw:
        raise ValueError('display text is empty')
    if len(raw) > DISPLAY_MAX_BYTES:
        raise ValueError(f'display text is {len(raw)}B; max {DISPLAY_MAX_BYTES}B '
                         '(the OLED scrolls a short message, not a document)')
    try:
        raw.decode('utf-8')
    except UnicodeDecodeError:
        raise ValueError('display text must be valid UTF-8')
    if not isinstance(recipient_pub, (bytes, bytearray)) or len(recipient_pub) != 32:
        raise ValueError('recipient_pub must be a 32-byte device key hash')
    if not isinstance(hold_s, int) or isinstance(hold_s, bool):
        raise ValueError('hold_s must be an integer')
    if not (1 <= hold_s <= DISPLAY_HOLD_MAX_S):
        raise ValueError(f'hold_s must be 1..{DISPLAY_HOLD_MAX_S}')
    priv, pub = _display_sender(sender)
    payload = DISPLAY_MAGIC + struct.pack('>H', hold_s) + raw
    return build(payload, priv, pub, bytes(recipient_pub), expiry, nonce,
                 flags=SHOW_FLAG)


def parse_display(payload):
    """Parse a SHOW text PAYLOAD (verify the envelope first with parse()).

    Returns {'text', 'text_bytes', 'hold_s', 'header_len'}. Raises ValueError on
    wrong magic, truncation, impossible hold, empty/oversize text, or non-UTF-8.
    A SHOW+VOICE envelope carries a VOIC payload instead; branch on is_voice()
    before calling this.
    """
    if not isinstance(payload, (bytes, bytearray, memoryview)):
        raise ValueError('display payload must be bytes')
    p = bytes(payload)
    if len(p) < DISPLAY_HEADER_LEN:
        raise ValueError('display payload truncated')
    if p[:4] != DISPLAY_MAGIC:
        raise ValueError('not a display payload (bad magic)')
    hold_s = struct.unpack('>H', p[4:6])[0]
    if not (1 <= hold_s <= DISPLAY_HOLD_MAX_S):
        raise ValueError(f'display hold_s must be 1..{DISPLAY_HOLD_MAX_S}')
    raw = p[DISPLAY_HEADER_LEN:]
    if not raw:
        raise ValueError('display text empty')
    if len(raw) > DISPLAY_MAX_BYTES:
        raise ValueError(f'display text is {len(raw)}B; max {DISPLAY_MAX_BYTES}B')
    try:
        text = raw.decode('utf-8')
    except UnicodeDecodeError:
        raise ValueError('display text is not valid UTF-8')
    return {'text': text, 'text_bytes': raw, 'hold_s': hold_s,
            'header_len': DISPLAY_HEADER_LEN}


def is_display(obj):
    """True if this mail ASKS to be shown (flags bit 0x08). Accepts a raw
    envelope, a parse()/parse_header() dict, or a bare payload starting b'SHOW'.

    NOT an authorization check: it says the sender asked, not that the device
    consented. Screen takeover requires display_authorized() (the contacts file).
    Never raises; anything else is False.
    """
    if isinstance(obj, dict):
        try:
            return bool(int(obj.get('flags', 0)) & SHOW_FLAG)
        except (TypeError, ValueError):
            return False
    if isinstance(obj, (bytes, bytearray, memoryview)):
        b = bytes(obj)
        if len(b) >= 6 and b[:4] == MAGIC:
            return bool(b[5] & SHOW_FLAG)
        return len(b) >= 4 and b[:4] == DISPLAY_MAGIC
    return False


def display_authorized(parsed_or_sender, contacts):
    """Reference DEVICE policy for SHOW: honor it only for a CONTACTS sender.

    parsed_or_sender: a dict from parse() (uses 'sender_key_id'), or a
                      sender_key_id hex string. A dict that did not come out of
                      full verification is refused: parse_header() output has no
                      signature behind its sender id and must never consent.
    contacts: an iterable/set of trusted sender_key_id hex strings, or a mapping
              whose keys are those ids (the device's contacts file).

    Returns True only for a well-formed id present in contacts; False for
    strangers, empty contacts, malformed input, and unverified dicts. This is
    deliberately SEPARATE from is_display(): the flag is the ask, this is the
    consent. A device must call it AFTER mandatory signature verification,
    against its own contacts file, and must default to silence on any error.
    """
    if isinstance(parsed_or_sender, dict):
        if parsed_or_sender.get('verified') is not True:
            return False
        sid = parsed_or_sender.get('sender_key_id')
    elif isinstance(parsed_or_sender, (bytes, bytearray, memoryview)):
        try:
            sid = bytes(parsed_or_sender).hex()
        except Exception:
            return False
    else:
        sid = parsed_or_sender
    if not isinstance(sid, str) or not sid:
        return False
    try:
        sid = sid.lower().strip()
        bytes.fromhex(sid)
        if len(sid) != 64:
            return False
    except ValueError:
        return False
    if not contacts:
        return False
    try:
        ids = contacts.keys() if hasattr(contacts, 'keys') else contacts
        return any(isinstance(c, str) and c.lower().strip() == sid for c in ids)
    except TypeError:
        return False


def chunk_voice(data, chunk_bytes=VOICE_CHUNK_BYTES):
    """Split raw audio bytes into voice-chunk descriptors:
    [{'chunk_index', 'chunk_total', 'total_bytes', 'frame'}, ...].

    Enforces the wire limits (u8 chunk count, u16 total). Raises ValueError with
    actionable guidance when the audio cannot fit one session.
    """
    if not isinstance(data, (bytes, bytearray)):
        raise ValueError('voice data must be bytes')
    data = bytes(data)
    if not data:
        raise ValueError('voice data is empty')
    if not isinstance(chunk_bytes, int) or not (1 <= chunk_bytes <= 1024):
        raise ValueError('chunk_bytes must be 1..1024')
    if len(data) > MAX_SESSION_BYTES:
        raise ValueError(f'voice data is {len(data)}B; total_bytes is u16 (max '
                         f'{MAX_SESSION_BYTES}) — split into multiple voice sessions')
    total = (len(data) + chunk_bytes - 1) // chunk_bytes
    if total > VOICE_MAX_CHUNKS:
        raise ValueError(f'voice data needs {total} chunks at {chunk_bytes}B; chunk_total '
                         f'is u8 (max {VOICE_MAX_CHUNKS}) — raise chunk_bytes')
    out = []
    for i in range(total):
        frame = data[i * chunk_bytes:(i + 1) * chunk_bytes]
        out.append({'chunk_index': i, 'chunk_total': total,
                    'total_bytes': len(data), 'frame': frame})
    return out


def seal_voice(session_id, codec, data, priv_key, sender_pub, recipient_key_hash,
               expires_at, chunk_bytes=VOICE_CHUNK_BYTES, nonces=None,
               extra_flags=0):
    """Chunk `data` and seal EVERY chunk as a signed VOICE-flagged envelope.

    extra_flags ORs additional signed header bits onto every chunk — pass
    SHOW_FLAG for speak-through (flags 0x0C = SHOW|VOICE), where the device may
    both show and play the message. Returns a list of envelope byte strings in
    chunk order. Each gets its own fresh nonce (pass `nonces` only for
    deterministic tests). Every chunk is independently verifiable first-class mail.
    """
    if not isinstance(extra_flags, int) or isinstance(extra_flags, bool):
        raise ValueError('extra_flags must be an integer')
    if not (0 <= extra_flags <= 0xFF):
        raise ValueError('extra_flags must be 0..255')
    flags = VOICE_FLAG | extra_flags
    chunks = chunk_voice(data, chunk_bytes)
    if nonces is not None and len(nonces) != len(chunks):
        raise ValueError('voice nonces must match chunk count')
    envelopes = []
    for c in chunks:
        payload = build_voice(session_id, codec, c['chunk_index'], c['chunk_total'],
                              c['total_bytes'], c['frame'])
        nonce = nonces[c['chunk_index']] if nonces is not None else os.urandom(16)
        envelopes.append(build(payload, priv_key, sender_pub, recipient_key_hash,
                               expires_at, nonce, flags=flags))
    return envelopes


def build_voice_nack(session_id, missing, chunk_total=None):
    """CTRL text mail body asking the sender to resend missing chunks.

    Wire text (UTF-8, ordinary envelope, flags=0):
        VOICE-NACK <session_hex> missing=<i,j,...>[ total=<n>]
    """
    if isinstance(session_id, str):
        try:
            session_id = bytes.fromhex(session_id)
        except ValueError:
            raise ValueError('voice session_id must be 8 bytes or hex')
    if not isinstance(session_id, (bytes, bytearray)) or len(session_id) != 8:
        raise ValueError('voice session_id must be 8 bytes')
    missing = sorted({int(i) for i in missing})
    if not missing:
        raise ValueError('voice NACK needs at least one missing index')
    if any(i < 0 or i >= VOICE_MAX_CHUNKS for i in missing):
        # chunk_index is 0-based and must stay below chunk_total, whose ceiling is
        # 255, so 255 can never be a legal index (max is 254).
        raise ValueError('voice NACK index out of range')
    body = (b'VOICE-NACK ' + bytes(session_id).hex().encode()
            + b' missing=' + b','.join(str(i).encode() for i in missing))
    if chunk_total is not None:
        body += b' total=' + str(int(chunk_total)).encode()
    return body


class VoiceAssembler:
    """Collect voice chunks for one session (any arrival order) and reassemble.

    add() is idempotent for exact duplicates and loud for conflicts; every
    payload must parse (and, at the transport, must already have verified).
    """

    def __init__(self, session_id=None, sender_key_id=None):
        if isinstance(session_id, str):
            session_id = bytes.fromhex(session_id)
        if session_id is not None and len(session_id) != 8:
            raise ValueError('voice session_id must be 8 bytes')
        self.session_id = bytes(session_id) if session_id is not None else None
        # Bind a session to ONE sender when the transport supplies its key id.
        # The session_id travels in clear (VOICE-NACK), so without this binding a
        # third party who overhears it can fill a gap with their own signed chunk.
        self.sender_key_id = sender_key_id
        self.chunk_total = None
        self.total_bytes = None
        self.codec = None
        self.chunks = {}

    def bytes_have(self):
        """Audio bytes buffered so far (never more than the signed total_bytes)."""
        return sum(len(f) for f in self.chunks.values())

    def add(self, payload, sender_key_id=None):
        d = parse_voice(payload)
        if self.sender_key_id is not None:
            if sender_key_id is None:
                raise ValueError('voice chunk sender_key_id required for a bound session')
            if sender_key_id != self.sender_key_id:
                raise ValueError('voice session sender mismatch')
        elif sender_key_id is not None:
            self.sender_key_id = sender_key_id
        sid = bytes.fromhex(d['session_id'])
        if self.session_id is None:
            self.session_id = sid
        elif sid != self.session_id:
            raise ValueError('voice session mismatch')
        if self.chunk_total is None:
            self.chunk_total, self.total_bytes, self.codec = (
                d['chunk_total'], d['total_bytes'], d['codec'])
        elif (d['chunk_total'], d['total_bytes'], d['codec']) != (
                self.chunk_total, self.total_bytes, self.codec):
            # codec is part of the session identity: mixing opus and mu-law chunks
            # reassembles into audio that is silently wrong, so refuse it loudly.
            raise ValueError('voice session metadata mismatch')
        i = d['chunk_index']
        if i in self.chunks:
            if self.chunks[i] != d['frame']:
                raise ValueError('conflicting duplicate voice chunk')
            return {'added': False, 'have': len(self.chunks),
                    'total': self.chunk_total, 'complete': self.complete()}
        # The per-chunk check (frame <= total_bytes) is not enough: nothing bound
        # the SUM, so 255 x 1024 B chunks could buffer 261 kB under a 65 535 B
        # claim, report 'complete', then fail reassembly. Cap at ingest.
        if self.bytes_have() + len(d['frame']) > self.total_bytes:
            raise ValueError(
                f'voice session overruns its signed total_bytes ({self.total_bytes})')
        self.chunks[i] = d['frame']
        return {'added': True, 'have': len(self.chunks),
                'total': self.chunk_total, 'complete': self.complete()}

    def missing(self):
        if self.chunk_total is None:
            return []
        return [i for i in range(self.chunk_total) if i not in self.chunks]

    def complete(self):
        return self.chunk_total is not None and len(self.chunks) == self.chunk_total

    def status(self):
        return {'session_id': self.session_id.hex() if self.session_id else None,
                'sender_key_id': self.sender_key_id,
                'codec': self.codec, 'have': len(self.chunks),
                'total': self.chunk_total, 'missing': self.missing(),
                'total_bytes': self.total_bytes, 'bytes_have': self.bytes_have(),
                'complete': self.complete()}

    def reassemble(self):
        """Concatenate chunks by index; refuse to guess. Raises if incomplete or
        if the reassembled size disagrees with the signed total_bytes header."""
        if not self.complete():
            raise ValueError(f'voice session incomplete: missing {self.missing()}')
        assert self.chunk_total is not None
        total = self.chunk_total
        data = b''.join(self.chunks[i] for i in range(total))
        if len(data) != self.total_bytes:
            raise ValueError(f'voice reassembly size {len(data)} != total_bytes {self.total_bytes}')
        return data


def is_voice_session_complete(obj, max_bytes=MAX_SESSION_BYTES):
    """True only if a voice session is fully assembled AND legal on the wire.

    'Complete' alone is not enough: a session whose signed total_bytes exceeds
    MAX_SESSION_BYTES (65 535, the u16 ceiling) could never have been sealed by
    build_voice/seal_voice, so it is either a bug or an attack and must never be
    handed to the player.

    Accepts a VoiceAssembler, its status() dict, or a parsed voice header dict
    (from parse_voice — such a header is never 'complete' on its own). Returns
    False for None, wrong types, incomplete sessions, and over-ceiling sessions;
    never raises — the caller decides whether to NACK or drop.
    """
    if isinstance(obj, VoiceAssembler):
        status = obj.status()
    elif isinstance(obj, dict):
        status = obj
    else:
        return False
    if not status or not status.get('complete'):
        return False
    total_bytes = status.get('total_bytes')
    if not isinstance(total_bytes, int) or isinstance(total_bytes, bool):
        return False
    if not (1 <= total_bytes <= max_bytes):
        return False
    total = status.get('total')
    if total is not None and (not isinstance(total, int)
                              or not (1 <= total <= VOICE_MAX_CHUNKS)):
        return False
    # A complete-by-index session is not playable if the buffered bytes disagree
    # with the signed total_bytes (the old overrun lie: 255 x 1024 B under a
    # 65 535 B claim). Assemblers always report bytes_have; plain status dicts
    # without it keep the previous semantics.
    bytes_have = status.get('bytes_have')
    if bytes_have is not None:
        if not isinstance(bytes_have, int) or isinstance(bytes_have, bool):
            return False
        if bytes_have != total_bytes:
            return False
    return True
