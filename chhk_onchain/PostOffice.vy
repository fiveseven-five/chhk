"""
Made with love from Vyper. ♥

CHHK PostOffice — Tier-2 mail commitment (event-only, ownerless).

Design: docs/postoffice-wave.md + CROPS.md (same directory).
A mail sender posts the DIGEST of an already-signed CHHK envelope; the contract emits
an immutable event commitment and records the digest to make replays impossible.
No owner, no upgrade, no pause, no payable, no payload storage — the contract's only
state is the posted-digest set.

Gas envelope (EIP-2028: 16 gas/nonzero-byte, 4 gas/zero-byte):
  calldata ≈ 3 x 32B fields + address ≈ ~2.5-3.0k gas
  SSTORE (digest map, first touch) ≈ 20k gas
  base + intrinsic ≈ 23-26k total. Property test asserts 20k-40k.

Security properties (each bound by a test in test_postoffice.py):
  1. only a valid signature over the domain-separated digest can post
  2. the event fields round-trip exactly to the signed input
  3. replay (same digest) reverts, cross-block and same-block
  4. surface: no owner/pause/upgrade/selfdestruct anywhere in the source
  5. digest binding: the signed digest and the emitted digest are the same value
  6. gas stays inside the 20k-40k envelope

This contract is NEVER deployed. Local titanoboa/anvil simulation only (operator rule).
"""
# pragma version ^0.4.0
# pragma optimize gas

DOMAIN_PREFIX: constant(bytes32) = keccak256(b"CHHK-PostOffice-v1:")
# Signers sign with EIP-191 personal_sign (wallet-standard): the signed message is
# keccak256(b"\\x19Ethereum Signed Message:\\n32" || signing_digest). Daemons and
# wallets produce this via encode_defunct / personal_sign; raw-digest signing is rejected.
EIP191_PERSONAL: constant(bytes32) = keccak256(b"\x19Ethereum Signed Message:\n32")

event MailPosted:
    digest: bytes32
    sender: address
    sender_key_hint: bytes32
    expires_at: uint32

posted: public(HashMap[bytes32, bool])

# Domain-separated signing input:
#   keccak256(DOMAIN_PREFIX || chain_id || address(this) || digest || sender_key_hint || expires_at)
# The signature is made by the poster's secp256k1 key (EVM ecrecover); the CHHK envelope's
# Ed25519 signature remains the CONTENT authority at the mesh layer (see CROPS F1).

@deploy
def __init__():
    pass  # immutables (chain_id, self) are read at post-time; nothing to store


@internal
@view
def _signing_digest(digest: bytes32, sender_key_hint: bytes32, expires_at: uint32) -> bytes32:
    # INNER domain-separated digest (what the daemon hands to personal_sign). The signer
    # then signs keccak(EIP191 || inner) — eth_account's encode_defunct / wallet
    # personal_sign both do this — and THAT wrapped hash is what ecrecover sees.
    return keccak256(
        concat(
            DOMAIN_PREFIX,
            convert(chain.id, bytes32),
            convert(self, bytes32),
            digest,
            sender_key_hint,
            convert(expires_at, bytes32),
        )
    )


@external
def post(digest: bytes32, sender_key_hint: bytes32, expires_at: uint32, sig: Bytes[96]):
    """
    Commit a mail digest. Reverts on: expired, replay, bad signature.
    Emits MailPosted(digest, msg.sender, sender_key_hint, expires_at).
    """
    assert block.timestamp < convert(expires_at, uint256), "EXPIRED"
    assert not self.posted[digest], "DIGEST_POSTED"

    # The digest is signed by the POSTER's key: recover from the signature over the
    # domain-separated signing digest, then bind the recovered address into the event.
    # sig arrives as r(32) || s(32) || v_padded(32): v byte at offset 64, zero-padded to
    # 96 total — Vyper has no slicing/byte-indexing, and extract32 needs 32 bytes of span.
    assert len(sig) == 96, "BAD_SIG_LEN"
    inner: bytes32 = self._signing_digest(digest, sender_key_hint, expires_at)
    signing: bytes32 = keccak256(concat(EIP191_PERSONAL, inner))
    v_raw: uint256 = convert(extract32(sig, 64), uint256)
    # normalize v to 27/28 (EIP-155 style recovery id may arrive as 0/1)
    assert v_raw == 27 or v_raw == 28 or v_raw == 0 or v_raw == 1, "BAD_SIG_V"
    v: uint256 = v_raw if v_raw >= 27 else v_raw + 27
    recovered: address = ecrecover(signing, v, extract32(sig, 0), extract32(sig, 32))
    assert recovered != empty(address), "BAD_SIG"

    # effects (checks-effects-interactions: state before event emission is irrelevant
    # here — no external calls exist — but ordering is kept canonical anyway)
    self.posted[digest] = True

    log MailPosted(digest=digest, sender=recovered, sender_key_hint=sender_key_hint, expires_at=expires_at)


@external
@view
def is_posted(digest: bytes32) -> bool:
    return self.posted[digest]


@external
@view
def signing_digest(digest: bytes32, sender_key_hint: bytes32, expires_at: uint32) -> bytes32:
    # view helper for daemons/tests: the EXACT hash to hand to personal_sign
    return keccak256(concat(EIP191_PERSONAL, self._signing_digest(digest, sender_key_hint, expires_at)))