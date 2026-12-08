"""Probe: payload-digest dedup drops distinct mail; relay status lacks digests."""
import os, sys, time, socket, hashlib
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'chhk'))
import envelope as E
from relay import Relay
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat

def freeport():
    s=socket.socket(socket.AF_INET,socket.SOCK_DGRAM); s.bind(('127.0.0.1',0)); p=s.getsockname()[1]; s.close(); return p

def kp():
    k=Ed25519PrivateKey.generate(); return k, k.public_key().public_bytes(Encoding.Raw,PublicFormat.Raw)

a,ap=kp(); b,bp=kp()
keydir={hashlib.sha256(ap).hexdigest():a.public_key(), hashlib.sha256(bp).hexdigest():b.public_key()}
port=freeport(); r=Relay(port,keydir=keydir); time.sleep(0.25)
# Alice -> Carol and Bob -> Carol, identical body
env_a=E.build(b'hello',a,ap,b'\x22'*32,int(time.time())+3600,os.urandom(16))
env_b=E.build(b'hello',b,bp,b'\x22'*32,int(time.time())+3600,os.urandom(16))
r.sock.sendto(env_a,('127.0.0.1',port)); time.sleep(0.25)
r.sock.sendto(env_b,('127.0.0.1',port)); time.sleep(0.25)
st=r.status()
print('seen after two distinct senders, same body:', st['seen'], '->', 'BUG (loss)' if st['seen']==1 else 'ok')
print('status has digests key:', 'digests' in st, '('+str(st.keys())+')')
r.sock.close()
