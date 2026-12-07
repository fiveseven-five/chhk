# PostOffice spec-hardening wave (2026-12-06, pre-DAG)

Manual research wave per the agreed Paragon-style process. Every finding lands as
[SPEC-CHANGE], [ACCEPTANCE-CHECK], [REJECTED-ALT], or [OPEN]. Nothing here is advisory.

## Verified claims (sourced)

1. **Vyper formal verification** [CLAIM-VERIFIED]: Vyper's *compiler* has a machine-checked
   correctness proof — Sequent/Verifereum, HOL4, 2.92M lines, 88,078 theorems, zero unproven
   assumptions (sequent.inc/news/vyper-compiler-proof). Scope: single-module Vyper contracts
   compile to EVM behavior matching the language's formal semantics.
   [SPEC-CHANGE] DESIGN.md must say "Vyper's compiler is machine-check-verified (Sequent,
   HOL4)" — never "Vyper is formally verified" (per-contract proofs are a different thing
   we are NOT claiming). Task chhk7 must carry this wording check as an acceptance needle.
2. **Calldata gas** [CLAIM-VERIFIED]: EIP-2028 (final): 16 gas/nonzero byte, 4 gas/zero byte.
   A mostly-nonzero 32-byte field costs ~512 gas. PostOffice post() with ~4 x bytes32 fields
   + header ≈ 2.5–3.5k gas calldata + 21k base + calldata intrinsic ≈ 26–30k gas total.
   [ACCEPTANCE-CHECK] chhk7 gas test must assert estimated cost within [20k, 40k] — catches
   both 10x overestimates (26k→260k) and structural regressions.
   [REJECTED-ALT] SSTORE-based storage of messages: 20k gas/slot vs calldata's one-time
   16/byte — calldata/event-only is strictly cheaper for mail (message read from logs).
   [REJECTED-ALT] L2 post: cheaper but adds a trust/bridge dependency; L1 keeps the
   "any uplink" property — revisit only if gas proves limiting in sim.

## Property enumeration (what must be TRUE of the PostOffice)

[ACCEPTANCE-CHECK] each of these becomes a mechanical test in chhk7's spec:
1. **Only the declared sender can post for their key** — ecrecover over a domain-separated
   digest; wrong-signature posts revert (probe: wrong_key_rejected analog).
2. **Event commitment completeness** — every successful post() emits an event whose fields
   round-trip to exactly what the sender signed (round-trip property).
3. **Replay resistance** — the same signed digest posted twice must revert (nonce or
   digest-unique map; test both same-block and cross-block).
4. **No owner/upgrades/pause/assets** — the contract has no owner, no upgrade path, no
   payable fallback, no pause (bytecode/surface assertion test).
5. **Digest binding** — the event's message hash equals the signed digest (tamper test:
   post with mismatched payload/digest must revert).
6. **Gas envelope** — total post() cost stays under 40k gas in sim (EIP-2028 math above).
7. **Slither clean** — high/medium findings = FAIL (ethskills rule, already binding).

## Rejected alternatives (named, with reasons)

- Pure P2P live chat over ETH: latency class wrong (12s blocks ≠ chat).
- Storing payloads onchain: 10-100x cost for data the relays already carry.
- Central relayer contract with owner key: violates keys-not-accounts (design principle 3).
- Optimistic inclusion proofs / ZK: complexity now, no failure we have today.

## Open (do NOT spec yet)

- [OPEN] Key rotation & TOFU onchain anchoring — needs the Tier-2 recovery design first.
- [OPEN] Multi-chain (Base vs L1) — blocked on private-RPC availability for the loop.
- [OPEN] Vyper version pin — confirm 0.4.3 in ~/chhk/.venv matches the audit trail before
  the contract task runs (version drift = different semantics).
