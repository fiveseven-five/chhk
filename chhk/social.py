"""CHHK social surface: the contacts file, crews, and group mail.

The point of this module is that nothing here is a new protocol. Every social
object is an ordinary signed envelope:

  * a CONTACT is a local file entry: a name you gave to a key id you verified.
    It never leaves the device and no relay ever learns it.
  * a CREW is a group keypair plus a member list. An invite is a `CRW1` payload
    from the founder to the invitee's key hash. Possession of the group seed IS
    membership: the letter is the door.
  * a GROUP MESSAGE is any payload addressed to sha256(group_pub). Relays need
    no group support at all; the recipient field is opaque to them.
  * a REKEY is a `CRK1` payload epoch+1 mailed to every remaining member. The
    old seed stops opening new mail; old mail stays readable because it is mail.

What this module deliberately does NOT do: encrypt group mail. A group key is an
address and a membership token, not a cipher. Saying otherwise would be a lie a
security reviewer would find in ten minutes.
"""
import hashlib
import json
import os
import struct
import time

import envelope

CONTACTS_VERSION = 1
CREW_INVITE_MAGIC = b'CRW1'
CREW_REKEY_MAGIC = b'CRK1'
CREW_PAYLOAD_HEADER = 4 + 4 + 1        # magic, epoch, tag_len
TAG_RE = set('abcdefghijklmnopqrstuvwxyz0123456789_-')
NAME_MAX = 24
TAG_MAX = 24


class ContactError(ValueError):
    pass


class ContactConflict(ContactError):
    """A name already points at a different key. Never overwrite silently."""


def _now(now=None):
    return int(time.time()) if now is None else int(now)


def _key_hash(key_hash):
    if isinstance(key_hash, (bytes, bytearray, memoryview)):
        raw = bytes(key_hash)
        if len(raw) == 32:
            return raw.hex()
        raise ContactError('key hash bytes must be 32 bytes')
    if not isinstance(key_hash, str):
        raise ContactError('key hash must be hex or 32 bytes')
    h = key_hash.lower().strip()
    if len(h) != 64:
        raise ContactError('key hash must be 64 hex chars')
    try:
        bytes.fromhex(h)
    except ValueError:
        raise ContactError('key hash is not hex')
    return h


def _name(name):
    if not isinstance(name, str):
        raise ContactError('name must be a string')
    n = ' '.join(name.split())
    if not n or len(n) > NAME_MAX or any(ord(c) < 32 for c in n):
        raise ContactError('name must be 1..%d printable chars' % NAME_MAX)
    return n


def _tag(tag):
    if not isinstance(tag, str):
        raise ValueError('tag must be a string')
    t = tag.lower().strip().lstrip('@')
    if not t or len(t) > TAG_MAX or any(c not in TAG_RE for c in t):
        raise ValueError('tag must be 1..%d of a-z 0-9 _ -' % TAG_MAX)
    return t


class Contacts(object):
    """The local name -> key id file. Load, edit, save. No server, ever."""

    def __init__(self, path=None, entries=None):
        self.path = path
        self.entries = dict(entries or {})

    # ---------------------------------------------------------------- file io
    @classmethod
    def load(cls, path):
        try:
            with open(path) as fh:
                d = json.load(fh)
            if int(d.get('version', 0)) != CONTACTS_VERSION:
                raise ValueError('version')
            entries = d.get('entries') or {}
            if not isinstance(entries, dict):
                raise ValueError('entries')
            clean = {}
            for name, e in entries.items():
                clean[_name(name)] = {
                    'key_hash': _key_hash(e['key_hash']),
                    'added': int(e.get('added') or 0),
                    'last_seen': int(e.get('last_seen') or 0),
                    'via': str(e.get('via') or 'in-person')[:16],
                }
            out = cls(path, clean)
            out.loaded = True
            return out
        except FileNotFoundError:
            return cls(path, {})
        except Exception:
            # A corrupt contacts file is not silently replaced: an empty list
            # must never read as "no friends" when the truth is "unreadable".
            out = cls(path, {})
            out.loaded = False
            out.corrupt = True
            return out

    def save(self, path=None):
        p = path or self.path
        if not p:
            raise ContactError('no path to save contacts')
        tmp = p + '.tmp'
        with open(tmp, 'w') as fh:
            json.dump({'version': CONTACTS_VERSION, 'entries': self.entries},
                      fh, indent=1, sort_keys=True)
        os.replace(tmp, p)
        self.path = p
        return p

    # ---------------------------------------------------------------- edits
    def add(self, name, key_hash, via='in-person', replace=False, now=None):
        n = _name(name)
        h = _key_hash(key_hash)
        ts = _now(now)
        prev = self.entries.get(n)
        if prev and prev['key_hash'] != h:
            if not replace:
                raise ContactConflict(
                    '%s already points at %s; verify out of band, then replace'
                    % (n, prev['key_hash'][:8]))
            changed = True
        else:
            changed = prev is None
        self.entries[n] = {
            'key_hash': h,
            'added': (prev or {}).get('added') or ts,
            'last_seen': ts,
            'via': str(via)[:16],
        }
        return {'name': n, 'entry': dict(self.entries[n]), 'changed': changed,
                'previous': (prev or {}).get('key_hash')}

    def touch(self, name, now=None):
        n = _name(name)
        if n not in self.entries:
            raise ContactError('%s is not a contact' % n)
        self.entries[n]['last_seen'] = _now(now)
        return dict(self.entries[n])

    def remove(self, name):
        n = _name(name)
        e = self.entries.pop(n, None)
        if e is None:
            return {'name': n, 'removed': False, 'rotate': False,
                    'key_hash': None}
        return {'name': n, 'removed': True, 'rotate': True,
                'key_hash': e['key_hash'],
                'next': 'delete the entry, then rotate your node key '
                        '(publish a key transition so the old id dies at relays)'}

    def check(self, name, key_hash):
        n = _name(name)
        h = _key_hash(key_hash)
        e = self.entries.get(n)
        if e is None:
            return 'new'
        return 'same' if e['key_hash'] == h else 'changed'

    # ---------------------------------------------------------------- reads
    def get(self, name):
        return self.entries.get(_name(name))

    def names(self):
        return sorted(self.entries)

    def authorized(self, key_hash):
        try:
            h = _key_hash(key_hash)
        except ContactError:
            return False
        return any(e['key_hash'] == h for e in self.entries.values())

    def rows(self):
        out = []
        for n in self.names():
            e = self.entries[n]
            out.append({'name': n, 'key_hash': e['key_hash'],
                        'short': e['key_hash'][:4].upper(),
                        'added': e['added'], 'last_seen': e['last_seen'],
                        'via': e['via']})
        return out

    def __len__(self):
        return len(self.entries)


# --------------------------------------------------------------------- crews

def _crew_payload(magic, epoch, tag, name, group_pub, group_seed):
    if len(group_pub) != 32 or len(group_seed) != 32:
        raise ValueError('crew key material must be 32 bytes each')
    if not (0 <= int(epoch) <= 0xFFFFFFFF):
        raise ValueError('epoch must fit u32')
    t = _tag(tag).encode()
    n = _name(name).encode()
    if len(t) > 255 or len(n) > 255:
        raise ValueError('tag/name too long')
    return (magic + struct.pack('>I', int(epoch)) + bytes([len(t)]) + t
            + bytes([len(n)]) + n + group_pub + group_seed)


def parse_crew_payload(payload):
    p = bytes(payload)
    if len(p) < CREW_PAYLOAD_HEADER + 2 + 64:
        raise ValueError('crew payload truncated')
    magic = p[:4]
    if magic not in (CREW_INVITE_MAGIC, CREW_REKEY_MAGIC):
        raise ValueError('not a crew payload')
    epoch = struct.unpack('>I', p[4:8])[0]
    tl = p[8]
    o = 9
    if o + tl + 1 > len(p):
        raise ValueError('crew payload truncated (tag)')
    tag = p[o:o + tl].decode()
    o += tl
    nl = p[o]
    o += 1
    if o + nl + 64 > len(p):
        raise ValueError('crew payload truncated (name)')
    name = p[o:o + nl].decode()
    o += nl
    pub = p[o:o + 32]
    seed = p[o + 32:o + 64]
    return {'magic': magic, 'epoch': epoch, 'tag': tag, 'name': name,
            'group_pub': pub, 'group_seed': seed}


def _derive(seed):
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
    priv = Ed25519PrivateKey.from_private_bytes(bytes(seed))
    pub = priv.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)
    return priv, pub


class Crew(object):
    """A group key, a tag, an epoch, and the members who can read it."""

    def __init__(self, name, tag, seed, epoch=1, members=()):
        self.name = _name(name)
        self.tag = _tag(tag)
        if len(seed) != 32:
            raise ValueError('crew seed must be 32 bytes')
        self.group_seed = bytes(seed)
        _, self.group_pub = _derive(self.group_seed)
        self.group_hash = hashlib.sha256(self.group_pub).digest()
        self.epoch = int(epoch)
        self.members = [_key_hash(m) for m in members]

    @classmethod
    def create(cls, name, tag, seed=None, members=()):
        return cls(name, tag, seed or os.urandom(32), 1, members)

    @classmethod
    def from_seed(cls, name, tag, seed, epoch=1, members=()):
        return cls(name, tag, seed, epoch, members)

    @property
    def group_hash_hex(self):
        return self.group_hash.hex()

    def add_member(self, key_hash):
        h = _key_hash(key_hash)
        if h not in self.members:
            self.members.append(h)
        return h

    def drop_member(self, key_hash):
        h = _key_hash(key_hash)
        self.members = [m for m in self.members if m != h]
        return h

    def invite(self, invitee_hash, founder_priv, expires_in=86400, nonce=None,
               now=None):
        """Seal the group letter to one invitee. Possession will be membership."""
        payload = _crew_payload(CREW_INVITE_MAGIC, self.epoch, self.tag,
                                self.name, self.group_pub, self.group_seed)
        return self._seal_as_founder(payload, invitee_hash, founder_priv,
                                     expires_in, nonce, now)

    def rekey(self, new_seed=None, founder_priv=None, expires_in=86400,
              nonce=None, now=None):
        """Bump the epoch and mail the new key to every remaining member.

        Returns (new_crew, [envelope_bytes...]). The founder's private key is
        required to sign; without it only the local object moves and nothing is
        mailed, which is the honest outcome for a device that holds no key.
        """
        new = Crew(self.name, self.tag, new_seed or os.urandom(32),
                   self.epoch + 1, self.members)
        if founder_priv is None:
            return new, []
        payload = _crew_payload(CREW_REKEY_MAGIC, new.epoch, new.tag, new.name,
                                new.group_pub, new.group_seed)
        out = []
        for m in new.members:
            out.append(new._seal_as_founder(payload, m, founder_priv,
                                            expires_in, nonce, now))
        return new, out

    def _seal_as_founder(self, payload, recipient_hash, founder_priv, expires_in,
                         nonce, now):
        from cryptography.hazmat.primitives.serialization import (Encoding,
                                                                  PublicFormat)
        pub = founder_priv.public_key().public_bytes(Encoding.Raw,
                                                     PublicFormat.Raw)
        expiry = _now(now) + int(expires_in)
        return envelope.build(payload, founder_priv, pub,
                              _key_hash_bytes(recipient_hash), expiry,
                              nonce or os.urandom(16))

    def seal(self, text, sender_priv, expires_at=None, nonce=None, flags=0):
        """Ordinary mail addressed to the group hash. No protocol change."""
        from cryptography.hazmat.primitives.serialization import (Encoding,
                                                                  PublicFormat)
        pub = sender_priv.public_key().public_bytes(Encoding.Raw,
                                                    PublicFormat.Raw)
        body = text.encode('utf-8') if isinstance(text, str) else bytes(text)
        return envelope.build(body, sender_priv, pub, self.group_hash,
                              expires_at or int(time.time()) + 86400,
                              nonce or os.urandom(16), flags=flags)

    def accepts(self, recipient_hash):
        try:
            return _key_hash(recipient_hash) == self.group_hash_hex
        except ContactError:
            return False

    def __repr__(self):
        return '<Crew %s @%s E%d members=%d>' % (self.name, self.tag,
                                                 self.epoch, len(self.members))

    # ---------------------------------------------------------------- file io
    def to_json(self):
        return {'name': self.name, 'tag': self.tag, 'epoch': self.epoch,
                'group_seed': self.group_seed.hex(),
                'members': list(self.members)}

    @classmethod
    def from_json(cls, d):
        return cls(d['name'], d['tag'], bytes.fromhex(d['group_seed']),
                   int(d.get('epoch') or 1), d.get('members') or [])


def _key_hash_bytes(key_hash):
    if isinstance(key_hash, (bytes, bytearray, memoryview)) and len(key_hash) == 32:
        return bytes(key_hash)
    return bytes.fromhex(_key_hash(key_hash))


def open_crew_letter(raw, founder_pub, expect_magic=None):
    """Verify a founder-signed crew letter. Returns the parsed payload.

    The caller must already trust founder_pub (a CONTACTS entry, in the walkthrough).
    """
    d = envelope.parse(raw, founder_pub)
    parsed = parse_crew_payload(d['payload'])
    if expect_magic and parsed['magic'] != expect_magic:
        raise ValueError('wrong crew letter kind')
    derived_pub = _derive(parsed['group_seed'])[1]
    if derived_pub != parsed['group_pub']:
        raise ValueError('crew key material does not match')
    return parsed


def crew_from_letter(parsed, members=()):
    return Crew.from_seed(parsed['name'], parsed['tag'], parsed['group_seed'],
                          parsed['epoch'], members)
