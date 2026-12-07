
import boa
from eth_account import Account
from eth_account.messages import encode_defunct
from eth_utils import keccak
c = boa.load("chhk_onchain/PostOffice.vy")
acct = Account.create()
d = b"\x11"*32; hint = b"\x22"*32; exp = 4200000000
wrapped = c.signing_digest(d, hint, exp)   # now returns the wrapped (recover) hash
signed_ = acct.sign_message(encode_defunct(wrapped))
# eth_account wraps AGAIN: keccak(EIP191||wrapped). So to sign the RAW wrapped hash we
# must use sign_hash-equivalent: eth_account's Account._sign_hash or eth_keys:
from eth_keys import keys
pk = keys.PrivateKey(acct.key)
sig = pk.sign_msg_hash(wrapped)  # signs the raw hash directly, v in {0,1}
v = sig.v + 27
sig96 = sig.r.to_bytes(32,"big") + sig.s.to_bytes(32,"big") + b"\x00"*31 + v.to_bytes(1,"big")
with boa.env.prank(acct.address):
    c.post(d, hint, exp, sig96)
ev = [l for l in c.get_logs() if getattr(l, "digest", None) == d][-1]
print("recovered:", ev.sender, "signer:", acct.address, "match:", ev.sender == acct.address)
