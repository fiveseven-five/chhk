# DUAL AUDIT — 2026-12-07 (round: daemon, rotation, MCP servers)

Three auditors crossed: (1) human-driven property fuzz (5 batteries), (2) Qwen4-35B
reasoning audit of the four new surfaces, (3) Bonsai executor attempts (parked — see
note at bottom). Every finding triaged against the real code before action.

## Fuzz batteries (human auditor)

| Battery | Target | Result |
|---|---|---|
| F1 checkpoint | 300 corrupt/typed-wrong checkpoint files | CLEAN after hardening (load_checkpoint validates shape) |
| F2 forgery | 500 mutated/wrong-signer/truncated transitions + announces | 279 rejected, 0 accepted, 0 crashes |
| F3 chhk-mcp verify | 400 fuzzed envelope hexes into the MCP verify tool | CLEAN, 0 mutated accepted |
| F4 duo-mcp submit | hostile task names/goals | **1 real crash found** (long task name → OSError on disk write) — FIXED: name≤64, goal≤4000, validated before write |
| F5 hostile status | 10 malformed relay-status payloads into watch_and_post | **3 real crashes found** (non-dict JSON, non-string digests, bad hex) — FIXED: defensive parse, malformed relay can't kill the daemon |

## Qwen4 findings (reasoning audit) — triaged

| # | Finding | Verdict |
|---|---|---|
| 1 | daemon `post_digest` returns True unconditionally → unlanded digests marked committed | **REAL (high) — FIXED**: now verifies `is_posted` before claiming success |
| 2 | daemon `first_seen` checkpointed but never reloaded | **REAL (high) — FIXED**: reloaded from `st["first_seen"]` + posted entries; restart no longer resets stale timers |
| 3 | relay `_forward` sleeps inside the listener thread | **REAL (high) — FIXED**: forwards run off-thread; a slow peer can't stall receiving |
| 4 | relay TOFU pin keyed by header id, not announced key | **FALSE POSITIVE**: `parse_key_announce` already rejects id≠sha256(announced); probed live |
| 5 | relay seen-set eviction lexicographic; queue never trimmed | **REAL (med) — FIXED**: insertion-ordered eviction (oldest dropped) + queue cap |
| 6 | daemon sim cursor = digest count, not block head | **REAL (med) — FIXED**: cursor = sim head |
| 7 | daemon RPC poll reads `topics[1]` — MailPosted has NO indexed params | **REAL and worse than stated (high) — FIXED**: production inbound parsed nothing; now reads topic0-verified `data` field |
| 8 | chhk-mcp agent keyfile unvalidated | **REAL (med) — FIXED**: length check + clear error before regenerate |
| 9 | chhk-mcp seal: no ttl_hours range check | **REAL (med) — FIXED**: 1..8760 |
| 10 | PostOffice: non-expiring digest set, ECDSA malleability, uint32 expiry | **ACCEPTED TRADEOFFS (documented in CROPS.md)**: ownerless means no purge authority; malleated sig commits the same digest (replay-guarded); uint32 outlives mail relevance |

**Score: 10 findings raised, 8 real (all fixed), 1 false positive (probed), 1 accepted-tradeoff set documented.**
The standout: the MailPosted event-layout bug would have made production inbound
silently parse nothing — sim tests passed because titanoboa returns structured events,
not raw logs. Only reasoning about the ABI caught it.

## Bonsai executor audit attempts

Two loop runs (chhk10_dual_audit) parked: the no-think executor read all four files but
never wrote the audit artifacts (monologue-free but writeless). Lesson recorded: audit
tasks need write-first step scaffolding, or belong at the orchestrator layer. The
cross-check value was preserved by crossing human-fuzz × Qwen4-reasoning instead.


## Duo reviewer residual pass

Duo's orchestrator reviewed the FIXED code for gaps the audit missed. Found 4 residual
low-severity risks; 3 fixed + live-verified (ttl coercion, check_status guard, chmod
race), 1 accepted (verify's error conflation — cosmetic, documented). The dual-audit
loop closed: human fuzz → Qwen4 reasoning audit → fixes → Duo residual review → fixes.
