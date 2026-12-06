# CHHK

*Like the click before you speak on a radio.*

CHHK is a store-and-forward mesh mail protocol for when the internet degrades or disappears:
neighbors' nodes relay signed message envelopes hop by hop, a tiny e-ink notifier tells you
a message is waiting, and — when *any* uplink exists anywhere in the chain of hops — Ethereum
calldata acts as the long-haul post office (LA ↔ Mexico City ↔ London coordination).

**Design principles** (inherited from the offline-resilience ecosystem — Lastbook's engineering
culture is the reference point):

1. **Verify everything.** Content-addressed, SHA-256-pinned, resumable. Trust nothing you didn't hash.
2. **Loopback posture.** The desktop daemon speaks only to localhost; the mesh never reaches into your machine.
3. **Keys, not accounts.** No usernames, no registries; identities are keypairs, messages are signed envelopes.
4. **Async by design.** Minutes (direct hop) to hours (relays) to days (ETH calldata fallback). Never pretend to be chat.
5. **Text first.** Voice is a phase-2 experiment (base-station TTS → device playback), not a promise.
6. **Cheap hardware path.** The last-mile indicator is an ESP32 + e-ink board assembled at home from a shopping list, 3D-printed case.

## Architecture (design spike in progress)

```
Tier 0 (min-hrs):   direct WiFi/LoRa node-to-node, CHHK-notifier pings
Tier 1 (hrs-days):  store-and-forward hops through neighboring CHHK nodes
Tier 2 (days):      Ethereum calldata post office for cross-ocean coordination
```

See `docs/` for the design spike output: envelope format, key handshake, relay rules,
Lastbook-node compatibility analysis, ESP32 notifier BOM, ETH fallback economics.

## Status

Pre-design. The CHHK build runs through the Duo loop (~/teamloop, private) as a series of
dependency-gated tasks; public artifacts (design docs, protocol spec, hardware BOM) land here.

## License

MIT (planned).
