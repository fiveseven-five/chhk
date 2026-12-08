"""Throwaway adversarial probe for relay (hop count, storm threads) + mcp path read."""
import os, sys, time, socket, hashlib, threading
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'chhk'))
import envelope as E
from relay import Relay
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat

def freeport():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); s.bind(('127.0.0.1', 0))
    p = s.getsockname()[1]; s.close(); return p

priv = Ed25519PrivateKey.generate()
pub = priv.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)
kid = hashlib.sha256(pub).hexdigest()
pa, pb = freeport(), freeport()
a = Relay(pa, peers=[pb], keydir={kid: priv.public_key()})
b = Relay(pb, peers=[], keydir={kid: priv.public_key()})
time.sleep(0.3)
env = E.build(b'hi', priv, pub, b'\x22'*32, int(time.time())+3600, os.urandom(16))
a.sock.sendto(env, ('127.0.0.1', pb))
time.sleep(1.0)
# what b stored: hop count of the received copy
if b.queue:
    d, raw = b.queue[0]
    print('relay stored hop_count =', d['hop_count'], '(original 0)')
    print('forwarder incremented hop?', 'BUG' if d['hop_count'] == 0 else 'PASS')
else:
    print('no queue entry')

# thread storm: fire 400 chunks at relay a (with no peers to avoid forward cost)
before = threading.active_count()
sid = os.urandom(8)
for i in range(60):
    data = os.urandom(400*40)
    for e in E.seal_voice(sid, 1, data, priv, pub, b'\x22'*32, int(time.time())+3600)[:10]:
        a.sock.sendto(e, ('127.0.0.1', pa))
time.sleep(1.5)
print('threads before/after storm:', before, threading.active_count())

# path traversal in mcp source reader
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
try:
    import chhk_mcp
    data, meta = chhk_mcp._read_voice_source('/etc/hosts', '')
    print('read /etc/hosts via path:', len(data), 'bytes ->', 'BUG (arbitrary file read)' if data else 'empty')
except Exception as e:
    print('path read blocked:', type(e).__name__, e)
