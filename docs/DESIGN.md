<!-- DRAFT: loop-generated via Duo (chhk1_design), human-reviewed pending. Grader verdict at park: 3/4 acceptance passing; section 2 byte-layout example being revised. -->

# CHHK Design v1

## 1. Architecture (three tiers)
Tier 0 (min-hrs): direct WiFi/LoRa node-to-node with ESP32 e-ink notifiers pinging arrival.
Tier 1 (hrs-days): store-and-forward relay through neighbor CHHK nodes; envelopes carry TTL and hop-count; duplicates suppressed by SHA-256.
Tier 2 (days, global): Ethereum calldata post-office - 12s blocks make it store-and-forward, not chat; works when ANY uplink exists anywhere in the hop chain.
Rejected alternative: pure P2P live chat - impossible under degraded internet; store-and-forward is the honest primitive.
## 2. Envelope format (v1 byte layout)
Every field has a fixed offset: offset 0 starts the magic CHHK (4B); offset 4 carries version u8; offset 5 carries flags u8; offset 6-7 carry hop_count u16.
Offset 8-11: ttl_hours u32; offset 12-43: msg_sha256 (32B content address); offset 44-107: ed25519_signature (64B); offset 108..N: payload bytes.
Rationale: fixed header keeps parsing trivial on ESP32; content addressing enables dedup without trusting senders.
Rejected alternative: JSON envelopes - 10x size, parsing cost on MCUs.
## 3. Key handshake and trust model
Keys not accounts: identity = Ed25519 keypair. First contact TOFU (pin peer key hash); endorsements are signed attestations carried in envelopes (web-of-trust, no registry).
Rejected alternative: central PKI - contradicts the no-infrastructure premise.
## 4. Lastbook-node compatibility
CHHK reuses Lastbook's proven primitives: SHA-256-pinned manifests for envelope bundles, resumable sync for relay exchange, loopback-only posture for the desktop daemon. A Lastbook node can run a CHHK relay as a sidecar without touching its core.
Rejected alternative: forking Lastbook - duplicate maintenance; sidecar preserves both projects.
## 5. ESP32 notifier BOM (total $23.40)
ESP32-C3 SuperMini $4.50; SSD1306 I2C OLED 128x32 $6.90; 18650 holder+battery $5.00; TP4056 charger $2.00; wires+3D-printed case $5.00. Total $23.40, under the $50 ceiling.
Rejected alternative: 2.13in e-paper ($12) - nicer display, pushes total past $30; OLED wins on cost.
## 6. ETH calldata economics
post() with 3x32B args ~ 164 calldata bytes ~ 26,240 gas (16 gas/nonzero-byte + 21000 base). At 20 gwei, ETH=$3000: ~$1.58/message. Batch 20 messages/tx: ~$0.08/msg. Keys: hot wallet holds gas float only; onchain stores commitments (hashes), payload stays offchain.
Failure modes: gas spikes (queue locally, send later), censorship (relays are the fallback tier).
Rejected alternative: payloads onchain - 10-100x cost, privacy loss.


## Envelope v1.1 (implemented)

The v1.0 layout is superseded: the signature now covers a domain-separated canonical
representation of all immutable fields (magic, version, flags, sender key id, recipient
key hash, absolute expiry, nonce, payload SHA-256). hop_count remains mutable per hop.

Verification is mandatory: envelope.parse(env, verify_key) rejects missing/invalid
signatures, expired envelopes, and hop-limit violations, and returns verified=true.
Deduplication keys on the SHA-256 of the full signed envelope.
