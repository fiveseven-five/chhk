"""Speak-through tests: SHOW flag, display payload, and the contact gate.

SHOW is a REQUEST: `is_display()` says the sender asked, `display_authorized()`
says the device consented (sender id is in its contacts file). These tests pin
that separation, the payload wire format, flag isolation from VOICE, tamper
rejection, and the MCP speak/speak_voice path.
"""
import hashlib
import importlib
import json
import os
import struct
import sys
import time
import types

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))   # repo root -> `chhk` package / chhk_mcp
sys.path.insert(0, HERE)                    # flat modules

from chhk.envelope import (  # noqa: E402
    CODEC_OPUS_16K, DISPLAY_HEADER_LEN, DISPLAY_HOLD_MAX_S, DISPLAY_MAGIC,
    DISPLAY_MAX_BYTES, SHOW_FLAG, VOICE_FLAG, VoiceAssembler, build,
    build_display, display_authorized, is_display, is_voice, parse,
    parse_display, parse_voice, seal_voice)
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey  # noqa: E402
from cryptography.hazmat.primitives.serialization import (  # noqa: E402
    Encoding, PublicFormat, PrivateFormat, NoEncryption)


def _keys():
    priv = Ed25519PrivateKey.generate()
    pub = priv.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)
    return priv, pub


def _device_hash(byte=0xAB):
    return bytes([byte]) * 32


def _display(text='agent speaking', hold_s=30, rkh=None, nonce=None,
             expiry=None, sender=None):
    priv, pub = _keys()
    env = build_display(text, sender or priv, rkh or _device_hash(), 
                        expiry or int(time.time()) + 3600,
                        nonce or b'\x07' * 16, hold_s=hold_s)
    return priv, pub, env


# ---------------------------------------------------------------- roundtrip

def test_build_display_parse_roundtrip():
    priv, pub, env = _display('weather turned; stay put', hold_s=45)
    d = parse(env, pub)
    assert d['verified'] is True
    assert d['flags'] == SHOW_FLAG == 0x08
    assert d['recipient_key_hash'] == _device_hash().hex()
    assert d['sender_key_id'] == hashlib.sha256(pub).hexdigest()
    assert is_display(env) and is_display(d)
    assert not is_voice(env) and not is_voice(d)

    body = parse_display(d['payload'])
    assert body['text'] == 'weather turned; stay put'
    assert body['hold_s'] == 45
    assert body['header_len'] == DISPLAY_HEADER_LEN == 6
    # wire shape: 'SHOW' | hold u16 BE | utf-8 text
    assert d['payload'][:4] == b'SHOW'
    assert struct.unpack('>H', d['payload'][4:6])[0] == 45
    assert d['payload'][6:] == b'weather turned; stay put'
    assert is_display(d['payload']) and is_display(b'SHOW' + b'\x00' * 10)


def test_unicode_and_bytes_text_roundtrip():
    priv, pub, env = _display('héllo — 世界')
    assert parse_display(parse(env, pub)['payload'])['text'] == 'héllo — 世界'
    raw = 'bytes input'.encode()
    env2 = build_display(raw, priv, _device_hash(), int(time.time()) + 3600,
                         b'\x09' * 16, hold_s=1)
    assert parse_display(parse(env2, pub)['payload'])['text'] == 'bytes input'


def test_sender_may_be_raw_seed():
    priv, _pub = _keys()
    seed = priv.private_bytes(Encoding.Raw, PrivateFormat.Raw, NoEncryption())
    env = build_display('seed-signed', seed, _device_hash(),
                        int(time.time()) + 3600, b'\x01' * 16)
    d = parse(env, priv.public_key())
    assert parse_display(d['payload'])['text'] == 'seed-signed'


def test_hold_boundaries():
    for hold in (1, DISPLAY_HOLD_MAX_S):
        _, pub, env = _display('edge', hold_s=hold)
        assert parse_display(parse(env, pub)['payload'])['hold_s'] == hold
    for hold in (0, DISPLAY_HOLD_MAX_S + 1, -1, '30', True):
        with pytest.raises(ValueError, match='hold_s'):
            _display('bad', hold_s=hold)


def test_text_limits_and_validation():
    _, _, _ = _display('x' * DISPLAY_MAX_BYTES)          # exactly at the cap
    with pytest.raises(ValueError, match='max'):
        _display('x' * (DISPLAY_MAX_BYTES + 1))
    with pytest.raises(ValueError, match='empty'):
        _display('')
    with pytest.raises(ValueError, match='str or utf-8'):
        _display(123)
    with pytest.raises(ValueError, match='UTF-8'):
        _display(b'\xff\xfe')

    priv, pub = _keys()
    with pytest.raises(ValueError, match='device key hash'):
        build_display('x', priv, b'\x00' * 31, int(time.time()) + 3600, b'\x01' * 16)
    with pytest.raises(ValueError, match='expiry'):
        build_display('x', priv, _device_hash(), int(time.time()) - 1, b'\x01' * 16)
    with pytest.raises(ValueError):
        build_display('x', priv, _device_hash(), int(time.time()) + 3600, b'bad')


def test_parse_display_rejections():
    good = DISPLAY_MAGIC + struct.pack('>H', 30) + b'hello'
    for cut in range(DISPLAY_HEADER_LEN):
        with pytest.raises(ValueError, match='truncated'):
            parse_display(good[:cut])
    with pytest.raises(ValueError, match='bad magic'):
        parse_display(b'XHOW' + good[4:])
    with pytest.raises(ValueError, match='text empty'):
        parse_display(DISPLAY_MAGIC + struct.pack('>H', 30))
    with pytest.raises(ValueError, match='hold_s'):
        parse_display(DISPLAY_MAGIC + struct.pack('>H', 0) + b'x')
    with pytest.raises(ValueError, match='hold_s'):
        parse_display(DISPLAY_MAGIC + struct.pack('>H', DISPLAY_HOLD_MAX_S + 1) + b'x')
    with pytest.raises(ValueError, match='UTF-8'):
        parse_display(DISPLAY_MAGIC + struct.pack('>H', 30) + b'\xff')
    with pytest.raises(ValueError, match='max'):
        parse_display(DISPLAY_MAGIC + struct.pack('>H', 30)
                      + b'x' * (DISPLAY_MAX_BYTES + 1))
    with pytest.raises(ValueError, match='bytes'):
        parse_display('SHOW text')


def test_is_display_is_never_true_for_other_mail():
    priv, pub = _keys()
    plain = build(b'ordinary', priv, pub, _device_hash(),
                  int(time.time()) + 3600, b'\x02' * 16)
    assert not is_display(plain) and not is_display(parse(plain, pub))
    assert not is_display(None) and not is_display(b'') and not is_display(b'SHO')
    assert not is_display({'flags': 0x04}) and not is_display({'flags': 'x'})


# ------------------------------------------------------- flag isolation / voice

def test_show_voice_combo_chunks_still_verify_and_reassemble():
    priv, pub = _keys()
    sid = os.urandom(8)
    data = os.urandom(400 * 2 + 17)              # 3 chunks
    envelopes = seal_voice(sid, CODEC_OPUS_16K, data, priv, pub, _device_hash(),
                           int(time.time()) + 3600, extra_flags=SHOW_FLAG)
    assert len(envelopes) == 3
    payloads = []
    for e in envelopes:
        d = parse(e, pub)                        # signature still mandatory + valid
        assert d['flags'] == (VOICE_FLAG | SHOW_FLAG) == 0x0C
        assert is_voice(d) and is_display(d)
        assert parse_voice(d['payload'])['session_id'] == sid.hex()
        payloads.append(d['payload'])
    asm = VoiceAssembler(sid)
    for p in reversed(payloads):
        asm.add(p)
    assert asm.reassemble() == data              # SHOW did not disturb voice


def test_plain_voice_and_plain_display_do_not_cross_flags():
    priv, pub = _keys()
    sid = os.urandom(8)
    voice = seal_voice(sid, CODEC_OPUS_16K, b'audio bytes', priv, pub,
                       _device_hash(), int(time.time()) + 3600)
    d = parse(voice[0], pub)
    assert is_voice(d) and not is_display(d) and d['flags'] == VOICE_FLAG

    _, dpub, env = _display('text only')
    dd = parse(env, dpub)
    assert is_display(dd) and not is_voice(dd)
    assert not is_voice(dd['payload'])


def test_seal_voice_extra_flags_validation():
    priv, pub = _keys()
    for bad in (-1, 256, True, 'SHOW'):
        with pytest.raises(ValueError, match='extra_flags'):
            seal_voice(b'\x01' * 8, CODEC_OPUS_16K, b'abcd', priv, pub,
                       _device_hash(), int(time.time()) + 3600, extra_flags=bad)


# ---------------------------------------------------------------- tamper

def test_show_flag_is_signed_tamper_rejected():
    priv, pub, env = _display('trust me')
    cleared = bytearray(env)
    cleared[5] = 0x00                            # clear SHOW in the signed header
    with pytest.raises(ValueError):
        parse(bytes(cleared), pub)

    plain = build(b'plain', priv, pub, _device_hash(),
                  int(time.time()) + 3600, b'\x03' * 16)
    promoted = bytearray(plain)
    promoted[5] |= SHOW_FLAG                     # try to turn plain mail into SHOW
    with pytest.raises(ValueError):
        parse(bytes(promoted), pub)

    flipped = bytearray(env)
    flipped[-1] ^= 0x01                          # corrupt the display text
    with pytest.raises(ValueError):
        parse(bytes(flipped), pub)

    tampered_hold = bytearray(env)
    # payload starts at 98 + sig_len; hold_s is bytes 4..5 of the payload
    sig_len = struct.unpack('>H', env[96:98])[0]
    off = 98 + sig_len + 4
    tampered_hold[off] ^= 0x01                   # shorter/longer hold changes hash
    with pytest.raises(ValueError):
        parse(bytes(tampered_hold), pub)


def test_show_voice_combo_flag_tamper_rejected():
    priv, pub = _keys()
    env = seal_voice(os.urandom(8), CODEC_OPUS_16K, b'abc', priv, pub,
                     _device_hash(), int(time.time()) + 3600,
                     extra_flags=SHOW_FLAG)[0]
    stripped = bytearray(env)
    stripped[5] &= ~SHOW_FLAG                    # clear SHOW from SHOW+VOICE
    with pytest.raises(ValueError):
        parse(bytes(stripped), pub)


# ------------------------------------------------- the device gate (contacts)

def test_is_display_alone_does_not_authorize_display():
    """The flag is the ask; the contacts file is the consent.

    A stranger can build a byte-perfect SHOW envelope. is_display() is True (the
    ask happened) while display_authorized() is False (the device never agreed).
    """
    stranger, stranger_pub, env = _display('stranger on your screen')
    d = parse(env, stranger_pub)
    owner_contacts = {hashlib.sha256(_keys()[1]).hexdigest()}

    assert is_display(d) is True                 # asked
    assert display_authorized(d, owner_contacts) is False   # not allowed
    assert display_authorized(d, set()) is False
    assert display_authorized(d, None) is False

    # adding the stranger's id to the device's contacts is the ONLY thing that
    # flips the decision — no field in the envelope grants it.
    owner_contacts.add(d['sender_key_id'])
    assert display_authorized(d, owner_contacts) is True
    # mapping-style contacts files work, and hex case does not matter
    assert display_authorized(d, {d['sender_key_id'].upper(): 'agent'}) is True
    assert display_authorized(d, {d['sender_key_id'][:-2]: 'agent'}) is False
    assert display_authorized(d['sender_key_id'], owner_contacts) is True
    assert display_authorized({'sender_key_id': 'not-hex'}, owner_contacts) is False
    assert display_authorized(None, owner_contacts) is False
    # verification result carries no authorization verdict to mistake for one
    assert 'authorized' not in d and 'trusted' not in d


# ---------------------------------------------------------------- MCP tools

class _FakeServer:
    def __init__(self, **kwargs):
        self.kwargs = kwargs
        self.tools = {}

    def add_tool(self, fn, name=None, description=None):
        self.tools[name or fn.__name__] = fn


def _load_mcp(tmp_path, monkeypatch):
    """Import chhk_mcp with a stub MCP runtime and an isolated state dir."""
    fake_mcp = types.ModuleType('mcp')
    fake_server = types.ModuleType('mcp.server')
    fake_server.MCPServer = _FakeServer
    fake_mcp.server = fake_server
    monkeypatch.setitem(sys.modules, 'mcp', fake_mcp)
    monkeypatch.setitem(sys.modules, 'mcp.server', fake_server)
    monkeypatch.setenv('CHHK_MCP_STATE', str(tmp_path / 'state'))
    monkeypatch.delenv('CHHK_DEVICE_HASH', raising=False)
    sys.modules.pop('chhk_mcp', None)
    return importlib.import_module('chhk_mcp')


def test_mcp_set_device_speak_and_speak_voice(tmp_path, monkeypatch):
    mod = _load_mcp(tmp_path, monkeypatch)
    try:
        device = _device_hash(0x5A)
        r = json.loads(mod.set_device('0x' + device.hex()))
        assert r['configured'] is True and r['device_hash'] == device.hex()
        assert 'CONTACTS' in r['note']
        assert json.loads(mod.my_key_id())['device_hash'] == device.hex()
        assert json.loads(mod.set_device('zz'))['error']

        sent = []
        monkeypatch.setattr(mod, '_send_udp', lambda data, host, port: sent.append(data))
        pub = mod._pub(mod._get_priv())

        out = json.loads(mod.speak('power is out; conserve', hold_s=12,
                                   check=False))
        assert out['digest'] == hashlib.sha256(sent[-1]).hexdigest()
        d = parse(sent[-1], pub)
        assert d['flags'] == SHOW_FLAG and is_display(d)
        assert d['recipient_key_hash'] == device.hex()
        body = parse_display(d['payload'])
        assert body['text'] == 'power is out; conserve' and body['hold_s'] == 12

        audio = os.urandom(400 * 2 + 9)
        v = json.loads(mod.speak_voice(data_hex=audio.hex(), check=False))
        assert v['flags'] == '0x0c' and v['chunks'] == 3 and len(v['digests']) == 3
        chunk_envs = sent[1:]
        assert len(chunk_envs) == 3
        payloads = []
        for e, digest in zip(chunk_envs, v['digests']):
            assert hashlib.sha256(e).hexdigest() == digest
            cd = parse(e, pub)
            assert cd['flags'] == VOICE_FLAG | SHOW_FLAG
            assert is_voice(cd) and is_display(cd)
            assert cd['recipient_key_hash'] == device.hex()
            payloads.append(cd['payload'])
        asm = VoiceAssembler(v['session_id'])
        for p in payloads:
            asm.add(p)
        assert asm.reassemble() == audio

        os.remove(tmp_path / 'state' / 'device.hex')
        err = json.loads(mod.speak('nobody home', deliver=False))
        assert 'set_device' in err['error']
    finally:
        sys.modules.pop('chhk_mcp', None)


def test_mcp_speak_rejects_bad_text_and_hold(tmp_path, monkeypatch):
    mod = _load_mcp(tmp_path, monkeypatch)
    try:
        mod.set_device(_device_hash().hex())
        assert 'error' in json.loads(mod.speak('x' * 513, deliver=False))
        assert 'error' in json.loads(mod.speak('x', hold_s=0, deliver=False))
        assert 'error' in json.loads(mod.speak('x', ttl_hours=0, deliver=False))
        assert 'error' in json.loads(mod.speak_voice(data_hex='', deliver=False))
        assert 'error' in json.loads(mod.speak_voice(data_hex='00', codec=9))
    finally:
        sys.modules.pop('chhk_mcp', None)
