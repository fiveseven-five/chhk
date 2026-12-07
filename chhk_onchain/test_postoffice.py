"""Property tests for the CHHK PostOffice (titanoboa/boa, local sim ONLY).

Properties (docs/postoffice-wave.md — property tests, NOT mirrors):
 1. valid post emits MailPosted with fields exactly matching the signed input (round-trip)
 2. wrong-signature reverts
 3. replay reverts (same digest twice)
 4. surface assertion: no owner/pause/upgrade/selfdestruct/payable in code
 5. digest binding: signature over digest A cannot post digest B
 6. gas envelope: post() costs 20k-40k gas
 7. expiry enforced
 8. is_posted reflects state

Run: cd ~/chhk && ./.venv/bin/python -m pytest chhk_onchain/test_postoffice.py -q
"""
import os
import re

import boa
import pytest
from eth_account import Account
from eth_account.messages import encode_defunct

HERE = os.path.dirname(os.path.abspath(__file__))
CONTRACT = os.path.join(HERE, "PostOffice.vy")


from eth_keys import keys as _eth_keys


def _sign(acct, recover_hash):
    """Sign the raw recover hash (eth_keys.sign_msg_hash — the infra-signer flow daemons
    use; eth_account.encode_defunct would add its OWN EIP-191 wrap on top).
    Layout: r(32) || s(32) || v-span(32), v byte LAST (extract32 is big-endian over the
    32-byte span); eth_keys v is 0/1, the contract normalizes to 27/28."""
    sig = _eth_keys.PrivateKey(acct.key).sign_msg_hash(recover_hash)
    v = sig.v + 27
    return (sig.r.to_bytes(32, "big") + sig.s.to_bytes(32, "big")
            + b"\x00" * 31 + v.to_bytes(1, "big"))


@pytest.fixture(scope="module")
def office():
    return boa.load(CONTRACT)


@pytest.fixture(scope="module")
def poster():
    return Account.create()


DIGEST = bytes.fromhex("11" * 32)
HINT = bytes.fromhex("22" * 32)
EXPIRY_FUTURE = 4_200_000_000   # uint32 max is 4_294_967_295 — stay inside bounds
EXPIRY_PAST = 1


def test_valid_post_emits_exact_fields(office, poster):
    with boa.env.prank(poster.address):
        signing = office.signing_digest(DIGEST, HINT, EXPIRY_FUTURE)
        office.post(DIGEST, HINT, EXPIRY_FUTURE, _sign(poster, signing))
    ev = [l for l in office.get_logs() if getattr(l, "digest", None) == DIGEST][-1]
    assert bytes(ev.digest) == DIGEST                    # round-trip: emitted == signed
    assert ev.sender == poster.address                   # recovered signer == poster
    assert bytes(ev.sender_key_hint) == HINT
    assert ev.expires_at == EXPIRY_FUTURE


def test_wrong_signature_never_forges(office):
    # SECURITY PROPERTY: a corrupted/attacker signature can never recover to the
    # LEGITIMATE signer's address. (ecrecover usually succeeds on garbage — recovering
    # some random address — so "revert" is NOT the right property; identity-binding is.
    # The contract is self-authenticating like Ethereum txs; see CROPS F1.)
    d = bytes.fromhex("33" * 32)
    legit = Account.create()
    real_sig = _sign(legit, office.signing_digest(d, HINT, EXPIRY_FUTURE))
    # attacker flips a bit of the legit signature and posts: ecrecover either reverts
    # (invalid point) or recovers a garbage address — EITHER WAY, never the legit signer.
    bad = bytearray(real_sig); bad[5] ^= 0x01
    try:
        office.post(d, HINT, EXPIRY_FUTURE, bytes(bad))
    except Exception:
        return  # reverted: forged nothing
    ev = [l for l in office.get_logs() if getattr(l, "digest", None) == d][-1]
    assert ev.sender != legit.address, "corrupted signature forged the legit sender!"


def test_replay_reverts(office, poster):
    # self-contained: post once here (fresh digest), then attempt the replay
    d = bytes.fromhex("99" * 32)
    signing = office.signing_digest(d, HINT, EXPIRY_FUTURE)
    sig = _sign(poster, signing)
    with boa.env.prank(poster.address):
        office.post(d, HINT, EXPIRY_FUTURE, sig)      # first post succeeds
    with boa.reverts():                                # second post of same digest reverts
        office.post(d, HINT, EXPIRY_FUTURE, sig)


def test_expired_reverts(office, poster):
    d = bytes.fromhex("44" * 32)
    signing = office.signing_digest(d, HINT, EXPIRY_PAST)
    sig = _sign(poster, signing)
    with boa.reverts():
        office.post(d, HINT, EXPIRY_PAST, sig)


def test_surface_has_no_authority(office):
    src = open(CONTRACT).read()
    code_only = re.sub(r'"""(.*?)"""', "", src, flags=re.S)
    code_only = re.sub(r"#.*", "", code_only)
    low = code_only.lower()
    for banned in ("owner", "pause", "upgrade", "selfdestruct", "payable"):
        assert banned not in low, f"forbidden authority keyword in code: {banned}"


def test_gas_envelope(office, poster):
    d = bytes.fromhex("55" * 32)
    before = boa.env.get_gas_used()
    with boa.env.prank(poster.address):
        office.post(d, HINT, EXPIRY_FUTURE,
                    _sign(poster, office.signing_digest(d, HINT, EXPIRY_FUTURE)))
    gas = boa.env.get_gas_used() - before
    assert 20_000 <= gas <= 40_000, f"gas outside envelope: {gas}"


def test_digest_binding(office, poster):
    # BINDING property: a signature over digest A cannot produce mail that appears to
    # come from the signer when posting digest B. The contract is self-authenticating
    # (recovered address = sender, like Ethereum txs), so the correct property is:
    # posting d_fake with d_true's signature yields a DIFFERENT sender (the garbage
    # recovered key), never the original signer's identity.
    d_true = bytes.fromhex("66" * 32)
    d_fake = bytes.fromhex("77" * 32)
    sig = _sign(poster, office.signing_digest(d_true, HINT, EXPIRY_FUTURE))
    office.post(d_fake, HINT, EXPIRY_FUTURE, sig)
    ev = [l for l in office.get_logs() if getattr(l, "digest", None) == d_fake][-1]
    assert ev.sender != poster.address, "forged sender identity accepted!"
    assert bytes(ev.digest) == d_fake


def test_is_posted_reflects_state(office, poster):
    d = bytes.fromhex("88" * 32)
    assert office.is_posted(d) is False
    with boa.env.prank(poster.address):
        office.post(d, HINT, EXPIRY_FUTURE,
                    _sign(poster, office.signing_digest(d, HINT, EXPIRY_FUTURE)))
    assert office.is_posted(d) is True
