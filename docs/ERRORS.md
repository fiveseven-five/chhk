# CHHK Error Reference

Every `ValueError` the envelope/relay code can raise, what causes it, and what to do.
Extracted from source (2026-12-06) — this table is generated from the actual `raise`
statements, not aspirational.

## `chhk.envelope` — build side

| Error message | Cause | Fix |
|---|---|---|
| `bad key/nonce lengths` | `sender_pub` is not 32 bytes, or `nonce` is not 16 bytes | pass raw 32-byte public keys (`public_bytes(Encoding.Raw, PublicFormat.Raw)`) and `os.urandom(16)` |
| `expiry must be in the future` | `expires_at` ≤ current time | use `int(time.time()) + 3600` or later; check machine clock (large skews break expiry) |

## `chhk.envelope` — parse side

| Error message | Cause | Fix |
|---|---|---|
| `verify_key is mandatory` | `parse()` called with `verify_key=None` | this is the mandatory-verify design — there is no verify-later mode; always pass the sender's public key |
| `truncated` | envelope shorter than the fixed header, or sig/payload boundaries overrun | the envelope was cut off in transit — request retransmission from the upstream relay |
| `bad magic` | first 4 bytes are not `CHHK` (or a tamper flipped a magic byte) | not a CHHK envelope — do not process; check the upstream transport |
| `unsupported version` | version byte ≠ current (`1`) | sender is running an older/newer protocol version; negotiate or reject |
| `envelope expired` | `expires_at` < `now` | message arrived too late; sender must resend with a longer TTL |
| `hop limit exceeded` | `hop_count` > max hops (8) | routing loop or TTL too tight; senders should raise TTL for long chains |
| `signature verification failed` | signature doesn't cover the received bytes — tamper anywhere in the signed region, or wrong verify key | first confirm you passed the **sender's** public key; if the key is right, the envelope was tampered with — drop it |

## `chhk.relay`

The relay's receive loop catches all exceptions per-packet: a malformed or hostile packet
is **rejected and logged**, never crashing the node. The only fatal condition is an
unbindable port at startup (address in use) — free the port or change `CHHK_PORT`.

## Design note

The mandatory-verify errors above are the mechanical layer of the trust model: an
envelope either fully verifies or is dropped. There is no "best effort" mode. This is
what makes dedup-by-hash and store-and-forward safe on untrusted neighbors.
