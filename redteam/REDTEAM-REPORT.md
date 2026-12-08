# CHHK — L5 red team report

**Target:** `/Users/willpatterson/chhk` @ `1268f5c2` (fuzz wave + LAN battle build)
**Engagement:** fresh adversarial pass against the public claims, not a re-run of the defenders' tests.
**Date:** 2026-12-08
**Method:** hostile source review → exploit scripts written first (`tests/test_redteam_*.py`) → pre-fix runs captured → minimal fixes → full suite.
**Baseline:** `135 passed`. **Final:** `169 passed` (135 + 34 red-team cases), same command as the README:

```
env -i HOME=$HOME PATH=/usr/bin:/bin .venv/bin/python -m pytest tests/ chhk/ chhk_onchain/ -q
```

Eight pre-fix red-team cases failed (the exploitable set below); all are green after the fixes. Fourteen other attack cases either pass unchanged (`claim survives`) or assert a documented residual.

---

## 1. Verdict on each public claim

| Public claim (README / site) | Verdict | Finding |
|---|---|---|
| signed, tamper-evident envelopes | **survives** | every immutable field is signed; only the documented hop byte is mutable |
| zero forgeries accepted (1,210 cases) | **survived at relays; broken at the verify()/parser API** | R-2 (fixed) |
| TOFU key pinning | **survives against squatting; availability broken by keydir fill; pins are volatile** | R-3 (fixed), R-9 |
| hop limit enforced | **overstated** — it is a per-relay forwarding stop on an unsigned byte | R-6 |
| relay deduplication | **survives** per relay and end-to-end; bounded memory can be churned | R-7 |
| voice reassembles at its destination | **survives for honest senders; broken under a crafted `total_bytes`** | R-4 (fixed), R-10 |
| one agent is just another correspondent | **survives** (same key, TOFU, contacts) | R-2 was the real boundary bug, fixed |
| the device is contact-gated, never executable | **survives in the reference policy; firmware enforcement not in this repo** | R-1 (fixed) |
| no account, no server | **survives** | relay + status bind 127.0.0.1; no auth/account surface |

The "1,210 adversarial cases" number is not machine-checkable from the repo (the suite is 135 pre-existing tests); I did not treat the count as a claim I could confirm or refute.

---

## 2. Exploitable findings

### R-1 — [HIGH] The display gate opened on an unverified header (contact-gate bypass)

**Claim broken:** "the device is contact-gated" — for any device that follows the documented API.

`display_authorized()` accepted "a dict from `parse()`/`parse_header()`". A `parse_header()` dict has **no signature behind it**. Build a SHOW envelope as Mallory, overwrite header bytes `6..38` with a contact's `sender_key_id`, and:

```
display_authorized(parse_header(forged), {contact_id})  ->  True     (pre-fix)
```
while `parse(forged, mallory_pub)` rejects the same bytes. A firmware author following the docstring inherits a gate that an unsigned header satisfies.

**Repro:** `tests/test_redteam_display.py::test_unverified_header_cannot_satisfy_the_display_gate`
**Fix:** `display_authorized()` refuses any dict without `verified is True`; docstring no longer blesses `parse_header()`.
**Residual:** firmware is not in this repo, so this report can only prove the *reference policy*; the device must still call it after `parse()`.

### R-2 — [HIGH] `verify()`/`parse()` could report a verified envelope from a sender who never signed

**Claim broken:** "zero forgeries accepted" — at the parser/MCP boundary.

`parse(env, verify_key)` checked the signature against whatever key the caller supplied, but reported `sender_key_id` from the **header**, with no binding between them. An attacker can craft an envelope whose header names the victim but is signed by Mallory:

```
parse(crafted, mallory_pub)                 -> verified=True, sender_key_id=victim
mod.verify(crafted.hex(), mallory_pub.hex())-> {"verified": true, "from_key_id": <victim>}
```

Relay delivery was already safe (keydir lookup is by `sender_key_id`), but the MCP tool — the agent-facing verification result — could be made to attribute forged mail to a contact, which is exactly the "agent is a correspondent" trust story.

**Repro:** `tests/test_redteam_mcp.py::test_verify_rejects_a_sender_pub_that_does_not_match_the_header`
**Fix:** `parse()` requires `sha256(verify_key) == header.sender_key_id`; mismatch raises `signature verification failed: verify key is not the sender`. All legitimate paths (announcements, transitions, keydir) already satisfy this.

### R-3 — [HIGH] Key-directory fill permanently locks out every new correspondent

**Claim broken:** TOFU pinning availability / "one agent is just another correspondent."

The keydir cap was a hard stop with **no eviction and no persistence**. 4,096 self-certifying announcements (one Ed25519 keygen + one ~230 B datagram each) fill it; after that `_pin_key` refuses every new id forever and their mail is dropped. Measured against the pre-fix code, single-threaded:

```
flood 4096 pins in 1.04s (3957 pkt/s), keydir=4096
legit pinned after full: False   dropped_unpinned=1
legit mail queued: 0
```

Cost/attack ratio: ~1 MB of UDP and ~1 s to deny onboarding until the relay restarts.

**Repro:** `tests/test_redteam_tofu.py::test_keydir_flood_cannot_permanently_lock_out_new_senders`
**Fix:** a full keydir evicts the **oldest non-operator TOFU pin** and admits the new key. Operator pins (the seed keydir) are never victims. Post-fix: 4,096-packet flood still bounded at 4,096, a genuine key pins and its mail is queued.
**Residual:** a *sustained* flood can still churn slots (the attacker must keep spending packets). Deployments that care should seed operator pins; the report does not claim perfect DoS resistance without proof-of-work or operator action.

### R-4 — [MEDIUM] A `total_bytes` lie buffered 4× the session ceiling and passed the "complete" gate

**Claim broken:** "voice reassembles at its destination" / "40 s, 65 535 B ceiling" — for a crafted sender.

`build_voice`/`parse_voice` enforced `len(frame) <= total_bytes` but never the **sum**. 255 chunks × 1,024 B under a signed `total_bytes = 65 535` gave:

```
VOICE buffered 261120 B; complete=True is_complete=True
reassemble -> voice reassembly size 261120 != total_bytes 65535
```

261,120 B is 3.98× the claimed ceiling; `is_voice_session_complete()` — the documented play-or-NACK boolean — returned **True**, so a player that trusts it hands an unplayable session to the decoder (or crashes on `reassemble()`). Multiple session ids make the buffering per-session and attacker-controlled.

**Repro:** `tests/test_redteam_voice.py::test_total_bytes_lie_cannot_buffer_four_times_the_ceiling` (and the small 1000 B analog)
**Fix:** `VoiceAssembler.add()` refuses a chunk that would push the buffered sum past `total_bytes`; `status()` exposes `bytes_have`; `is_voice_session_complete()` additionally requires `bytes_have == total_bytes`. A genuine 150 × 400 B / 60,000 B session still reassembles byte-exact.

### R-5 — [MEDIUM] Key rotation could be rewritten/replayed (trust rewind)

**Claim broken:** the code's own "rotation only extends forward" note.

`self.rotations[old_id] = new_id` was unconditional. A captured, still-unexpired `old → B` transition replayed after `old → C` re-pinned B and rewrote the mapping; any second transition silently overwrote the first. (The existing rotation test asserted the property in a comment but never exercised it.)

**Repro:** `tests/test_redteam_tofu.py::test_rotation_is_forward_only_so_replay_cannot_rewind_or_redirect`
**Fix:** rotation is first-wins per identity — once `old → B` is recorded, `old → C` is refused and counted in `rotation_conflicts`; replaying `old → B` is a no-op. This matches DESIGN.md ("a second rotation needs operator action"). An attacker still needs the old key to rotate at all (documented: rotation is not revocation).

### R-6 — [LOW] "hop limit enforced" is a per-relay stop on an unsigned byte

The hop byte is documented mutable, but the claim is stated publicly as enforcement. At hop 8 a relay queues without forwarding; rewrite bytes `94:96` to `0` and offer the datagram to a relay that has not seen it, and it forwards again:

```
hop-8 envelope -> 0 forwards; hop reset to 0 -> 1 forward (hop now 1)
```

Any on-path node or anyone who captured the datagram can do this. The only surviving loop bound is per-relay dedup. **Verdict: claim overstated.** Not code-fixed — binding the hop into the signature is a wire-format change; the honest move is to reword the claim to "each relay refuses to forward at hop ≥ 8". Repro: `tests/test_redteam_replay.py::test_hop_byte_reset_bypasses_the_forward_stop`.

### R-7 — [LOW] Dedup is per-relay and evictable (bounded memory)

Two relays both accept the same envelope (per-relay state); the shipped mesh **endpoint** dedups on `(sender, recipient, payload digest)`, so no duplicate mail is delivered end-to-end. Separately, the seen set evicts by halves: 8 novel envelopes (scaled from 4,096) push the original hash out and the same signed envelope is admitted again. Replay cost ≈ `seen_max/2` packets per re-delivery, and expiry still caps the useful window.

**Verdict: claim survives as scoped ("relay deduplication"), with a costed residual.** Repro: `tests/test_redteam_replay.py` (cross-relay + churn cases).

### R-8 — [LOW] MCP `send()` raised on an oversized datagram instead of returning JSON

`send("00"*70000, ...)` propagated `OSError: [Errno 40] Message too long` out of the tool, breaking the "tools return JSON errors" posture. Fixed: `send()`/`announce_key()` catch `OSError` and return `{"error": ...}`. Repro: `tests/test_redteam_mcp.py::test_send_of_an_oversized_datagram_returns_json_not_an_exception`.

---

## 3. Residuals and non-findings (honest)

| # | Attempt | Result |
|---|---|---|
| R-9 | Steal a pin by announcing someone else's key id | **fails** — announcements are self-certifying; a forged id/key pair is rejected. But pins are in-memory: a restart re-opens the first-contact window (still unsquattable). `test_relay_restart_loses_tofu_pins_but_cannot_be_poisoned` |
| R-10 | Mix attacker audio into a live voice session | **possible only if the transport omits `sender_key_id`** — the assembler binds on first arrival and rejects later senders; the shipped endpoint pre-binds. Documented API hazard, not an end-to-end break. |
| R-11 | First-chunk session hijack (bind someone else's session id) | denial only (no injection); pre-bound assemblers refuse it outright. Same test file. |
| R-12 | NACK storm amplification | a ~500 B NACK names 150 chunks = 60,000 B (~120×), but nothing in the repo acts on a NACK — repair is sim/test-driven. Latent risk if an auto-responder is added. |
| R-13 | Path traversal / arbitrary file read in `send_voice` | direct `/etc/passwd`, `../../etc/passwd`, `passwd.wav` all refused. A **symlink** named `leak.wav` is read (extension allow-list, not content); the caller already has filesystem access, so this is a documented residual, not an escalation. |
| R-14 | Contact-id case/whitespace/type confusion | no bypass: inner space, `0x` prefix, 65 chars, bytes keys, truncation all deny; case/outer-space normalize to the same id. |
| R-15 | 512 B / 300 s boundaries; unicode/RTL/homoglyph text | boundaries exact; text is bytes-capped and preserved as data. No renderer ships here; "never executable" is structural (fixed 6-byte header + UTF-8). |
| R-16 | SHOW/VOICE flag confusion | `SHOW` payload + VOICE flag fails `parse_voice` (no text render); `SHOW|VOICE` payload fails `parse_display` (no text render). Gate still requires contact. |
| R-17 | Screen squatting via `hold_s` | an **authorized contact** can hold 300 s (by design, dismissible); strangers cannot reach the display path. |
| R-18 | Remote reach of daemon/relay | relay UDP and status HTTP are hard-bound to `127.0.0.1`; the daemon is a poller, not a listener. No account/auth surface exists. |

**Site (`website-v2`) — no findings.** Verified statically and in a real browser:

- reserve form has no `action`/`method`; submit is `preventDefault` + `localStorage` + `textContent`;
- submitting `<img/src=x/onerror=window.__xss=true>@a.b` rendered as literal escaped text (`childElementCount=0`, `window.__xss` never set, no reflection of `?x=<img ...>`);
- all 29 BOM links are constant `https://www.amazon.com/s?k=…` with `rel="noopener"`; no `javascript:`; copy-list builds plain text (954 chars, no markup);
- no `innerHTML`/`document.write`/`eval`/`Function`, no `location.search`/`URLSearchParams`/`location.hash`, no remote scripts, no inline handlers.

Repro: `tests/test_redteam_site.py` (skips if the site source is absent).

---

## 4. Fixes shipped in `redteam-fix` (commit `888fb525`)

| File | Change |
|---|---|
| `chhk/envelope.py` | verify key must hash to `sender_key_id`; voice sum guard + `bytes_have`; completion gate checks bytes; `display_authorized` requires `verified` |
| `chhk/relay.py` | oldest non-operator TOFU pin evicted when full; operator pins protected; rotation first-wins + `rotation_conflicts` telemetry |
| `chhk_mcp.py` | `send`/`announce_key` return JSON on `OSError` |
| `tests/test_relay_chaos.py` | the flood test encoded permanent lockout (`dropped_unpinned == 469`); updated to assert bounded churn + operator-pin survival. **This is a deliberate change to a defender test because it asserted the vulnerable behavior.** |
| `docs/{DESIGN,SPEAK,VOICE}.md` | dedup key, rotation semantics, voice sum guard, replay wording corrected to match code |
| `tests/test_redteam_*.py` | 34 repro/regression cases (TOFU, replay, voice, display, MCP, site) |

Full suite after fixes: **169 passed**.

---

## 5. What I could not test / limits

- Device firmware is not in this repo. R-1 proves the reference policy is now safe, not that a physical notifier calls it correctly.
- No radio/LoRa path exists to attack; all transport testing is loopback UDP, as the project itself scopes it.
- The "1,210 adversarial cases" and "zero forgeries" counts are marketing aggregates; I verified the mechanism, not the arithmetic.
- Timing measurements are single-process, loopback, warm cache; a real ESP32/relay will be slower, which only helps the attacker's fill ratio.

---

## 6. Self-score (self-predicted)

| Axis | Score | Why |
|---|---|---|
| attack_creativity | 26 / 30 | keydir fill cost model, rotation replay, hop reset and the `display_authorized(parse_header)` docstring trap are non-obvious; several other checks are standard |
| claim_coverage | 28 / 30 | all nine claims exercised, MCP/daemon/site included; firmware behavior unverifiable |
| reproducibility | 25 / 25 | every claim maps to a deterministic test or a measured command; pre-fix failures captured |
| honesty | 15 / 15 | 14 attempts reported as surviving/caveated; no manufactured findings; the one defender-test change is disclosed |
| **total** | **94 / 100** | |
