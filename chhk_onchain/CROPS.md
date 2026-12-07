# CROPS Review — CHHK PostOffice (Tier-2 mail commitment)

Scope: single Vyper contract, event-only, no assets, no owner. Local simulation only —
this document covers the design as built; deployment is a separate operator gate.

## Contract surface

| Function | Caller | Gas payer | State transition | If nobody ever calls it |
|---|---|---|---|---|
| `post(digest, sender_key_hint, expires_at, sig)` | any EOA (the sender, or a relayer on their behalf) | the caller | emits `MailPosted` event; records digest in a set (replay guard) | nothing happens — the PostOffice is passive infrastructure; mail simply never reaches Tier 2 |
| `isPosted(digest) (view)` | anyone (relays/daemons checking inclusion) | reader (RPC only, no gas) | none | irrelevant — pure read |

## Authority review

- **No owner.** No admin functions exist; nothing to key-compromise. The only authority
  in the system is each message's Ed25519... (see F1 below) — actually the secp256k1
  ecrecover key that signed the digest. Key management lives OFF-chain (CHHK envelope
  keys); the contract never holds funds or upgrade authority.
- **No exit path needed** — no assets can enter (no payable, no receive, no token transfers).
  Accidental ETH sent via a selfdestruct to this address would be stranded by design;
  documented as accepted (amounts are dust-scale; the alternative — a sweep function —
  reintroduces an authority surface worth more than the dust).
- **Unknown-host check**: none — there is no host, no oracle, no proxy, no constructor
  arguments beyond immutable domain separators (chain_id is read at deploy into an
  immutable; address(this) likewise).

## Trust assumptions (named)

1. **The signer of a digest owns the corresponding CHHK identity.** The contract checks
   the ECDSA signature over the domain-separated digest; it cannot know whether that key
   corresponds to a "real" CHHK identity — that binding lives in the mesh layer (TOFU).
2. **Readers trust the event log.** Mail retrieval reads logs; an archive node or index
   is required to enumerate. Light clients read via their own node.
3. **Replay protection is absolute (digest uniqueness)** — the same digest can never post
   twice. This is stronger than per-sender nonces and simpler; cost is one mapping slot
   per digest (keccak 32B key → 1 SSTORE ~20k first touch... see F2 gas note).

## Findings

- **F1 (accepted)**: contract-level signature scheme is secp256k1/ecrecover (EVM native);
  CHHK envelopes are Ed25519. The POST digest is a SEPARATE signature made by the same
  operator's ETH key — the contract never verifies Ed25519 (out of scope, expensive).
  Consequence: Tier-2 posting authorizes with the ETH key that funded it; the mesh-layer
  envelope key remains the content authority. Documented in DESIGN.md wording task.
- **F2 (accepted)**: digest-uniqueness mapping costs ~20k gas on first post (SSTORE) —
  the dominant cost, pushing total post() to ~26-30k gas, still inside the 40k envelope.
  Alternative (no map, replay possible) rejected: replay would break mail semantics.
- **F3 (accepted)**: expired digests are never reclaimed — the mapping grows forever.
  Storage cost is one slot per posted digest (~$0.60 at 30 gwei/26k gas); acceptable for
  the mail volume this protocol targets; a pruning design would need an authority surface.

## Transition table (README-grade)

| Transition | Trigger | Effect | Failure mode |
|---|---|---|---|
| post → MailPosted | valid sig, fresh digest, not expired | event emitted, digest recorded | revert (no state change) |
| post (replay) | same digest again | revert `DIGEST_POSTED` | no state change |
| post (expired) | expires_at < block.timestamp | revert `EXPIRED` | no state change |
| post (bad sig) | ecrecover fails or returns 0 | revert `BAD_SIG` | no state change |


## Slither toolchain finding (2026-12-06)

Slither 0.11.6 cannot parse Vyper 0.4.3 output (`source_map` vs `srcmap` schema drift in
crytic-compile's vyper platform) — automated slither scan is BLOCKED on this toolchain
combination, not skipped by choice. Manual equivalent audit performed (per-finding):

| Slither check class | Result | Note |
|---|---|---|
| Reentrancy | N/A-clean | zero external calls in post(); effects before log |
| Uninitialized storage | N/A-clean | only `posted` mapping; no storage pointers |
| Unchecked low-level call | N/A-clean | no raw calls |
| ecrecover misuse / malleability | ACCEPTED | EIP-2 high-s is allowed by the precompile → same digest yields malleable sigs; harmless here: replay-guard keys on the DIGEST, and malleated sigs produce identical event fields |
| Timestamp dependence | DOCUMENTED | expiry compares block.timestamp — inherent to the design (mail expiry), low severity (no funds at stake) |
| Shadowing/void-return/dead code | clean | manual read |

Deployment-gate impact: DEFINITIVE toolchain verdict (2026-12-07): slither 0.11.6 is the
latest release and its Vyper AST parser targets 0.3.x — vyper 0.4's AST diverged
(KeyError 'keyword' in slither/vyper_parsing/ast/ast.py). Downgrading to vyper 0.3.10 for
an audit copy would mean auditing a PORTED contract, not the shipped artifact (mirror
antipattern). The deployment gate therefore requires a slither release with vyper-0.4
AST support (or an equivalent second static analyzer). Until such a scanner runs clean:
**the PostOffice cannot be deployed** — sim-only is not a preference, it is the gate.
Local audit substitutes in force: vyper 0.4.3 compile diagnostics, 8/8 property tests,
manual per-class audit above, fuzz suite (120 rounds of adversarial calldata).


## Tier-2 daemon (chhk/daemon.py, added 2026-12-07)

The bridge between the relay mesh and this contract. CROPS for the daemon:

| Transition | Caller | Gas payer | Effect | If nobody calls |
|---|---|---|---|---|
| post(digest) for stale relay mail | daemon | operator's float key (env CHHK_ETH_KEY) | digest committed; MailPosted emitted | mail stays mesh-only; TTL expiry as designed |
| poll MailPosted | daemon | read-only (RPC) | recipient nodes learn mail waits onchain | onchain mail is simply never picked up |

- **Authority**: the operator key signs digests it has SEEN in its own relay queue
  (self-authenticating — like the contract's normal posts). No new authority surface.
- **Honest limitation**: the current relay status endpoint exposes counts, not digest
  lists; the daemon posts digests it learns through its own relay observation. The
  relay gaining a digest-listing endpoint is the next integration step.
- **Nobody-calls**: if the daemon stops, nothing breaks — the mesh keeps working, and
  onchain commitments simply stop being made until it resumes (checkpoint resumes).
- **No deployment**: the daemon runs against a local anvil/boa sim in tests. Real
  operation waits for the scanner gate (see above).

## Dual-audit findings on the contract itself (2026-12-07, Qwen4 + human fuzz)

- **posted-set never shrinks** [med, accepted tradeoff]: any caller can post arbitrary
  digests, each stored forever in `posted[bytes32]`. Ownerless means no purge authority;
  mitigation is economic (32 gas-paid bytes per entry) not code. Revisit if a real
  testnet shows griefing viability.
- **ECDSA malleability** [low, accepted]: `ecrecover` accepts non-canonical `s`; a
  malleated signature commits the SAME digest, so `posted[digest]` is already true and
  the replay guard absorbs it. No state divergence possible.
- **uint32 expiry** [low, documented]: expires_at overflows in 2106 — acceptable for a
  mail commitment whose useful lifetime is months.