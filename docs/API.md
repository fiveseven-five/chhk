# CHHK API Reference

Rendered from the public docstrings of `chhk/envelope.py` and `chhk/relay.py` (v1.1).
Signatures verified against source (2026-12-06).

## `chhk.envelope`

Seals and opens CHHK message envelopes. All crypto is Ed25519 (`cryptography` package).

### `build(msg, priv_key, sender_pub, recipient_key_hash, expires_at, nonce, flags=0) -> bytes`

Builds a complete, signed v1.1 envelope.

| Parameter | Type | Meaning |
|---|---|---|
| `msg` | `bytes` | the message content (arbitrary bytes) |
| `priv_key` | `Ed25519PrivateKey` | sender's signing key |
| `sender_pub` | `bytes` (32) | sender's raw public key (written into the header as the sender key id) |
| `recipient_key_hash` | `bytes` (32) | SHA-256 of the recipient's public key |
| `expires_at` | `int` | absolute UNIX expiry (seconds) |
| `nonce` | `bytes` (16) | fresh random nonce (replay defense) |
| `flags` | `int` | header flags byte (default 0) |

Returns the full envelope wire bytes.

### `parse(env, verify_key, now=None) -> dict`

**Mandatory verification — no fail-open path.** Parses, verifies, and enforces expiry
and hop limits; raises on any failure.

| Parameter | Type | Meaning |
|---|---|---|
| `env` | `bytes` | the envelope wire bytes |
| `verify_key` | `Ed25519PublicKey` | the sender's public key (from TOFU pin) |
| `now` | `int` or `None` | override current time (tests inject time; default `time.time()`) |

Returns a dict with at least: `payload` (message bytes), `verified` (`True` — else it
raised), and the parsed header fields.

Raises `ValueError` (see [`ERRORS.md`](ERRORS.md)) on: bad magic, bad version, expired,
hop-limit exceeded, tamper anywhere in the signed region, truncated envelope.

### Signature coverage (v1.1)

`_sign_input(version, flags, sender_key_id, recipient_key_hash, expires_at, nonce)` —
the signature covers a **domain-separated** canonical byte string over every immutable
header field plus the payload hash. `hop_count` is the only unsigned field: it is
decremented per hop *by design*; everything else is tamper-evident.

### Exhaustive tamper test

`test_envelope.py` flips **every header byte** (0–97, excluding the two hop bytes) and
asserts each flip is rejected — 97 of 98 positions authenticated.

## `chhk.relay`

UDP store-and-forward relay node.

### `Relay(port, peers=())`

Creates a relay listening on UDP `port` (reference deployments bind loopback only —
**loopback posture**: the mesh never reaches into your machine). `peers` is the seeded
neighbor list, grown by TOFU.

### Internal surface

| Method | Role |
|---|---|
| `_listen()` | receive loop: verify → dedup (SHA-256 of full envelope) → decrement hop → deliver locally if recipient matches, else `_forward()` |
| `_forward(data)` | pass a verified envelope to the next peer |
| `status()` | snapshot of pending envelopes (the notifier polls a node exposing this) |
| `status_server` / `do_GET` | tiny HTTP status endpoint the ESP32 notifier polls |

All loop errors are caught and logged; the relay never crashes on a malformed packet —
it rejects and continues.

See `test_relay.py` for a two-relay end-to-end loopback test demonstrating the full path.
