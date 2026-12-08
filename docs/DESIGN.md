<!-- DRAFT: loop-generated via Duo (chhk1_design), human-reviewed pending. Grader verdict at park: 3/4 acceptance passing; section 2 byte-layout example being revised. -->

# CHHK Design v1

## 1. Architecture (three tiers)
Tier 0 (min-hrs): direct WiFi/LoRa node-to-node with ESP32 e-ink notifiers pinging arrival.
Tier 1 (hrs-days): store-and-forward relay through neighbor CHHK nodes; envelopes carry TTL and hop-count; duplicates suppressed by SHA-256.
Tier 2 (days, global): Ethereum calldata post-office: 12s blocks make it store-and-forward, not chat; works when ANY uplink exists anywhere in the hop chain.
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
The verify key must also hash to the header's sender_key_id — a signature checked
against some other key is refused, so a parser can never report "verified" for a
sender who did not sign.
Deduplication keys on (sender key id, recipient key hash, payload SHA-256) — not the
unsigned hop byte — so a hop rewrite cannot re-inject the same mail through the same
relay. The seen set is bounded memory: a prolonged churn can evict an unexpired entry
and re-admit a replay (see redteam/REDTEAM-REPORT.md).


> **How to read this document:** each section opens with a one-sentence takeaway in *italics*.

## 0. Message journey (narrative walkthrough)

*One message, start to finish, so the architecture below has a face.*

1. **Alice writes** "storm coming, move the chickens" and runs `chhk send`.
2. **The daemon seals an envelope** on her machine: the payload is hashed (SHA-256), the hash + sender key + recipient key + expiry + nonce are bound together and signed with Alice's Ed25519 key. Verification is mandatory downstream: a relay that can't verify *rejects*.
3. **The envelope hops to Bob's neighbor.** Each relay checks the signature, decrements hop_count, and stores it if the recipient isn't local. Duplicates (same SHA-256) are dropped without re-processing.
4. **Bob's node receives it**, verifies again, and writes the payload. Bob's ESP32 notifier, polling every 60 s, flashes: **CHHK: 1 new**.
5. **No uplink anywhere?** The envelope sits, TTL-bounded, waiting for any node in the chain to reach an ETH calldata post office (Tier 2). The message arrives late, not never.

## 9. Failure modes (what happens when it goes wrong)

*The protocol degrades by design; here is each failure and the system's behavior.*

| Failure | Behavior | Recovery |
|---|---|---|
| Relay crashes mid-store | envelope unacknowledged; sender retries on next discovery | at-least-once delivery; dedup makes retries idempotent |
| Signature check fails at relay | envelope **rejected and dropped** (mandatory verify: no fail-open) | sender must re-sign; no quarantine loop |
| Envelope expired in queue | dropped at next verification pass | sender resend with fresh TTL |
| Relay unreachable (UDP loss) | hop chain stalls at last good node | TTL expiry is the deadline; reroute via a different neighbor |
| Misconfigured notifier (wrong URL) | poll fails silently after 3 attempts; OLED shows `--` | fix `CONFIG_URL`; notifier never crashes |
| Key loss (sender key destroyed) | past messages remain verifiable; no new sends | rotate keys; TOFU pins update on first new contact |
| **Partial failure in ETH fallback** | calldata posted but recipient node offline | calldata is permanent; recipient picks it up when online: no retry needed |

## 10. Configuration catalogue

*Every knob, its default, and what it touches.*

| Config | Default | Used by | Notes |
|---|---|---|---|
| `CHHK_BIND` | `127.0.0.1` (loopback-only) | relay | non-loopback bind is a deliberate, dangerous override |
| `CHHK_PORT` | `7891` | relay | UDP |
| `CHHK_PEERS` | *(empty)* | relay | `host:port` list, seeded by TOFU |
| `CHHK_TTL_HOURS` | `72` | envelope | max queue lifetime |
| `CHHK_MAX_HOPS` | `8` | envelope | hop_count ceiling |
| `CHHK_POLL_MS` | `60000` | notifier | poll interval; deep-sleeps between |
| `CONFIG_URL` | *(required)* | notifier | CHHK node status endpoint |
| `CHHK_ETH_RPC` | *(none = Tier 2 disabled)* | daemon | private RPC required (public RPC rate-limits eth_getLogs) |

## 11. Diagrams in text (accessibility alternates)

*Tier diagram, described in words for screen readers and text-only readers.*

The three tiers are a **latency ladder**: Tier 0 is direct node-to-node WiFi/LoRa (minutes),
Tier 1 is store-and-forward through neighbor relays (hours to days), Tier 2 is Ethereum
calldata as a global post office (days, but works across oceans with any single uplink).
Each tier falls back to the next-slower one; nothing requires all three.


## Tier 2: Ethereum PostOffice (implemented, sim-only)

Ownerless, event-only mail commitment (`chhk_onchain/PostOffice.vy`, Vyper 0.4.3):
`post(digest, sender_key_hint, expires_at, sig)` recovers the poster's secp256k1 key over
an EIP-191-wrapped, domain-separated digest (`CHHK-PostOffice-v1:` || chain_id || address ||
digest || hint || expiry), records the digest for replay resistance, and emits
`MailPosted`. No owner, no pause, no upgrade path, no payable surface, no payload storage.

**Formal-verification claim, scoped honestly:** Vyper's *compiler* carries a machine-checked
correctness proof (Sequent/Verifereum, HOL4: 2.92M lines, 88,078 theorems, zero unproven
assumptions: single-module contracts compile to EVM behavior matching the language's
formal semantics). This is a statement about the compiler, NOT about our contract: our
PostOffice's own guarantees rest on the property tests in `chhk_onchain/test_postoffice.py`
(8/8: round-trip, replay, expiry, identity-binding, gas envelope 20k-40k, no-authority
surface) and a manual audit memo (CROPS.md): slither 0.11.6 cannot yet parse Vyper 0.4.3
output; the automated scan is a deployment-gate requirement, not a sim requirement.


## Key exchange: self-certifying announcements (TOFU, implemented)

Cross-audit finding #5 (TOFU/MITM window) is CLOSED with an explicit trust decision:
any sender may announce its key by sending a **key announcement envelope**: payload =
`CHKY` magic + the sender's 32-byte public key, signed by that same key. Only the key
holder can produce a valid announcement, so a relay receiving one pins
(`sender_key_id -> key`) and all later mail from that id verifies. Forged announcements
(announcing someone else's key) fail signature verification and are dropped; operator
pins always take precedence.

**The residual trade-off is explicit**: a MITM present at FIRST contact can substitute
their own announcement (the TOFU bargain every mesh protocol makes: SSH's
`accept-new`, Noise's first-message trust). Mitigations at the protocol level: operator
pins beat announcements; announcements are control traffic (never stored/forwarded as
mail); a rotation is accepted only from the OLD pinned key and is forward-only — the
first recorded successor wins, so a replayed or stale transition is ignored
(`rotation_conflicts`), and a key change after pinning cannot be forged without the
old key. A second rotation of the same identity needs operator action. The key
directory is bounded: a full directory evicts the oldest non-operator TOFU pin
rather than refusing every new correspondent forever (operator pins are never
evicted); a sustained announce flood can still churn slots — see
redteam/REDTEAM-REPORT.md. Implemented in `envelope.build_key_announce` /
`parse_key_announce`, relay pinning, and `chhk/test_tofu.py`.
## Agents as peer correspondents (implemented: SHOW + speak-through; specced: crews)

chhk's trust fabric treats AI agents the same way it treats people, and this is a
deliberate architectural position, not a feature: existing agent-over-mesh work
bridges a *bot* (a service you talk at); chhk admits the agent *into the fabric*.

* **Peer identity (implemented)**: an agent holds its own Ed25519 key, is TOFU-pinned
  by relays, and appears in a contacts file like any correspondent. Same rules, same
  verification, same audit trail.
* **Device-side consent (implemented, `SHOW` flag 0x08)**: an agent may ASK a device
  to surface mail on the idle screen (or read it aloud via the voice kit). The flag is
  signed but ignorable; consent lives in the device's contacts file
  (`display_authorized()`); payloads are data, never executable. A stranger cannot
  flash your screen; a correspondent you added can.
* **The shared mind (specced, `SOCIAL-LAYER-SPEC.md`)**: crews distribute a group key
  AS MAIL: membership = possession. Group mail is ordinary mail addressed to the group
  key hash (no protocol change). An agent holding the crew's key is the crew's shared
  correspondent: one envelope reaches every member, and what one member teaches the
  agent, the whole crew inherits. Rekeying (epoch bump) is revocation.
* **@tags (specced)**: relay-local, first-claim-at-boot, expiry by non-announcement:
  human-vision names without a global registry. Attendance is the claim.

Design consequence: there is no "agent channel" and no bot service. Every interaction
between a human, an agent, and a device is ordinary signed mail, auditable by the same
tools, gated by the same contacts, carried by the same three tiers.
