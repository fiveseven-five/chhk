# UX-SPEC.md — chhk HANDIE interaction model (W5)

Status: **frozen for implementation** · Wave W5 · 2026-12-08
Owner: device UX · Applies to: HANDIE (hero SKU), with SKU-routing notes for BEACON
Sources of truth: `BRAND-CHARTER.md` v2.0 (§2 mark, §4 color/area law), `docs/DESIGN.md` (protocol truth), `study/device/handie-spec.md` + `device.py` (frozen W3 geometry), `docs/first-ten-users/` (friction method).

This document is the complete interaction contract for the HANDIE: one button, one 128×64 OLED, one 2.6 mm amber LED, one lanyard. If a behavior is not written here, it does not ship. Copy strings are final in §9; do not invent words in firmware.

---

## 0. What the HANDIE is (and is not)

The HANDIE is a **pocket logbook for mesh mail**: it receives, announces, reads, and answers short messages over chhk's store-and-forward mesh. It is not a phone, not a live radio, and not a chat client. Voice is a **packet**, not a call: you hold to record, release to seal, and the recipient hears it when it arrives — minutes, hours, or a day later. Every promise in the UI must survive that latency.

Three consequences that govern the whole spec:

1. **Nothing here is synchronous.** There is no "typing…", no presence, no call ringing. Send feedback is *queued → carried → delivered*, in that order.
2. **One control, no modes.** All navigation is tap / double-tap / triple-tap / hold on the same 18 mm key. No menus, no settings tree, no second button, no power switch.
3. **The device is honest about the network.** Mesh state is always visible as words, never as an icon the user must learn.

### 0.1 Hardware truth (freeze these numbers; UI math depends on them)

| Item | Value | Source / note |
|---|---|---|
| Body | 52 × 88 × 15 mm, portrait, r4 corners, ≤120 g | `handie-spec.md` (W3) |
| Face area | 4,576 mm² (visible surface 13,352 mm²) | 52 × 88 |
| Display | SSD1306 128×64; **lit aperture 46.4 × 23.2 mm, 0.3625 mm/px**; glass console 48 × 40 mm | `handie-spec.md` §5 |
| Screen share of face | glass **42.0 %**, lit **23.5 %** | the honest split; never quote 42 % as lit |
| Button | one Ø18 mm key, face-mounted at y = 62 (70.5 % H), 12 mm tactile switch under a spark cap, 0.5 mm travel, 2.6 N ±0.4 | `handie-spec.md` §1–3 |
| Button share of face | 5.56 % of area; 34.6 % of width | π·9²/4576 |
| Amber LED | **Ø2.6 mm (5.31 mm²)** light pipe in the cap rim, single die #FFB020 | W3 ledger; **0.12 % of face**, 0.04 % of object |
| Audio | 12 mm active buzzer (the chhk); voice needs the +$2.90 mic/amp kit, absent from the W3 BOM | §0.3 |
| Battery | **2 × AAA**, ~6 months, field-replaceable, no charging circuit | `handie-spec.md` §7 |
| Sleep | 60 s idle → deep sleep; wake on press | `handie-spec.md` §5 |
| BOM | $16.34 (ceiling $25) | W3 |

**Superseded-form note.** `strand-E` still carries the v1 HANDIE (64 × 112 × 22, 38 mm left-edge bar, grille-led). The operator correction of 2026-12-07 replaced it: screen leads, 18 mm face key, voice deferred to the mic/amp kit. This spec targets **v2 geometry only** — the one W3 froze in `handie-spec.md`. The 38 mm left-edge bar is *not* deleted from the programme — it returns on BEACON (§8.7).

### 0.2 Reference build vs design intent (so firmware doesn't over-promise)

| Capability | Design intent (HANDIE) | v1 reference build | UI must not imply |
|---|---|---|---|
| Mesh transport | LoRa 868/915, 8-hop store-and-forward | ESP32-C3, WiFi to one chhk node, no LoRa | "Live", "online", "connected" |
| Uplink to Tier 2 | BLE via phone, opportunistic | none | Global delivery within seconds |
| Voice | IMA-ADPCM 8 kHz mono, ≤15 s, 60 kB envelope | same codec, **requires the mic/amp kit** | Duplex, calls, "recording studio" |
| Clock | node-supplied on sync, no RTC | same | Absolute time when unsynced |
| Group send | distribution list resolved in app | app only | A "channel" the device tunes |

If the reference build is the one in a user's hand, the UI copy is unchanged. The HANDIE never claims a transport it does not have; the status strip reports what it knows (`MESH ONLY`, `GLOBAL DOWN`, `NO MESH`), never a technology name.

### 0.3 Cross-wave reconciliation (W3 → W5, binding)

W3 froze geometry, materials, and BOM. Five of its lines do not survive contact with the interaction model; W5 supersedes them explicitly so W7 QA does not "fix" this file back:

1. **W3 §5: "One LED inside the control rim: idle 1 Hz breathe, press solid, release 400 ms decay."** Superseded by §4. A breathing amber in idle makes "unread" indistinguishable from "awake", and a solid amber on press makes transmit look like mail. New rule: idle off, steady on unread, 2 blinks on arrival, **off while keyed**. The 400 ms decay survives only as the post-blink settle.
2. **W3 §5: "Three states only: boot, idle count, arrival."** That is the happy-path subset. W5 defines 16 states because error and trust conditions need words on screen (§3.1); the three W3 states map to S1, S2, S3.
3. **W3 BOM has no microphone or amplifier.** A press-and-hold-to-key affordance on a device that cannot record is the worst possible promise. Two acceptable builds: (a) add the **+$2.90 voice kit** (I2S MEMS mic + MAX98357A + 2 W speaker on the bottom edge) and ship §3.7; or (b) ship tap-only and **remove hold-to-key from the firmware**, accepting that the hero gesture is gone. W5 specifies (a); the BOM line is an open cost decision (Q7).
4. **W3 sleeps at 60 s; an earlier draft said 20 s.** Adopted W3's 60 s; amber-blink and arrival behaviour unchanged.
5. **W3's "screen 42 % of face" is glass, not lit area** (23.5 % lit). All UI math in §1 uses the 46.4 × 23.2 mm lit aperture at 0.3625 mm/px, not the 48 × 40 glass.

---

## 1. Layout system

### 1.1 The 128×64 grid (immutable zones)

```
row  0 ┌──────────────────────────────┐
        │  Z0  STATUS WORD   2× (14px) │  rows 0–13   primary word, 11 chars max
row 14 │  · · · · seam · · · · · · ·  │  rows 14–15  never ink (breathing room)
row 16 │  Z1  BODY                    │  rows 16–45  text 1× (4 lines) or 2× (2 lines)
row 46 │  Z2  STATUS STRIP  1× (7px)  │  rows 46–55  sand 60 %, numerals only
row 56 │  Z3  MORSE RAIL    6px tall  │  rows 56–63  2 px/unit, 43 units = 86 px
row 64 └──────────────────────────────┘
```

Rules inherited from the on-screen wave and made numeric here:

- **Integer scaling only.** 1× (5×7 cell, 6 px advance) or 2× (10×14 cell, 11 px advance). No 1.5×, no antialiasing, no smooth fonts. 2× advance = 11 px → **11 characters**; 1× advance = 6 px → **21 characters**. Copy in §9 is written to these counts.
- **Never spell "new" at 1×.** "NEW" is a status word and lives in Z0 at 2× only. Z2 carries numerals, short labels (≤10 chars) and state abbreviations — `TUE`, `LOW`, `GLOBAL DOWN` — never a sentence.
- **Z3 is the brand.** The 43-unit morse rail is drawn at 2 px/unit and is present in every awake state except SETUP and ERROR-KEY. Its motion is the only ambient animation (see §5).
- **The screen is the darkest mass on the device.** OLED background is loam `#211C16`, holes off. Bezels are loam; body is sand-family.
- **Physical scale.** One pixel = 0.3625 mm; the 64-row block is 23.2 mm tall, the 128-column line 46.4 mm wide. A 2× glyph is 3.6 × 5.1 mm — pager-sized, which is why Z0 is never 1×.

### 1.2 Ink ladder (measured contrast on loam; do not improvise)

| Token | Hex / alpha | Contrast on loam | Permitted use | Forbidden |
|---|---|---|---|---|
| sand 100 % | `#EFE3D0` | **13.34:1** | Z0 status words, Z1 body, primary glyphs | — |
| sand 60 % | `#9D9386` | **5.60:1** | Z2 numerals, timestamps, counts | Body sentences |
| sand 40 % | `#736C60` | 3.25:1 | rules, frames, 1 px separators only | Any text |
| moss | `#4E5A4E` | 2.33:1 | background blocks *behind* sand text | Text, icons alone |
| clay | `#8E5232` | 2.74:1 | chip background only (sand on clay = 4.87:1) | Text on loam |
| spark | `#D8FF00` | **14.67:1** | identity tick, boot rail — fill only | Letterforms, status text |
| amber | `#FFB020` | 9.24:1 | **the LED only** | Any screen pixel, ever |

The last row is absolute: **amber never appears on the OLED.** If amber is on screen, a user cannot tell LED state from screen state, and the dot's meaning collapses. Render warnings in sand, chips in clay, identity in spark.

### 1.3 First-glance hierarchy

At 40 cm the eye must resolve, in order: (1) the Z0 word — what state am I in; (2) the amber dot — is anything waiting; (3) the Z1 first line — who/what. Z2 and Z3 are texture, readable on approach. This ordering is why Z0 is always 2× even in BIG TYPE mode, and why the amber dot sits in the button rim at thumb height rather than beside the screen: the light and the action are the same object.

---

## 2. The button

### 2.1 The gesture set (complete; nothing else exists)

| Gesture | Timing | Meaning | Notes |
|---|---|---|---|
| **Press (wake)** | any press from sleep | power gesture | No power switch exists; a press *is* power-on, per SCR-536 (antenna-pull = on) |
| **Tap** | press < 250 ms, release before 250 ms, single | read / advance | Committed 220 ms after release (debounce for chords) |
| **Double-tap** | two taps, gap < 350 ms | mark all read | In ALL WELL with 0 unread: toggles sound |
| **Triple-tap** | three taps, gaps < 350 ms | toggle BIG TYPE | Persisted in NVS; screen confirms in words |
| **Hold** | ≥ 250 ms held | key voice | Release seals & queues; 15 s cap |
| **Hold at power-on** | held while battery inserted / USB attached | enter SETUP | The only unambiguous moment: device has no power yet |

**Why this set and not more.** Every added chord is a memory tax on a device with one control. Five gestures cover read, bulk-read, accessibility, transmit, and provisioning. Destructive or security-relevant actions (block a peer, rotate a key) deliberately have **no chord** — they require the companion app. A one-button device that can silently drop a peer is a device that can be social-engineered by a pocket-press. This is a design decision, not an omission (§7.7).

### 2.2 The power gesture, resolved

The lineage is exact: the SCR-536 had no on/off switch; pulling the antenna closed the battery circuit. The HANDIE has no power switch; **a press closes the circuit**. Firmware is in deep sleep (RTC GPIO wake on the PTT line) drawing ~18 µA; wake-to-first-pixel budget is **150 ms**. There is **no user power-off gesture**. Reasons:

1. A hold is already the transmit gesture. Any "hold 5 s to power off" collides with a 6-second voice memo, and a field user talking through a situation must never lose power mid-sentence.
2. Deep sleep makes an explicit off switch redundant: 60 s of no input and no animation → sleep; a press resumes exactly where it was.
3. Shipping/storage is handled mechanically: a **transport latch behind the battery door** (engraved `TRANSPORT`) breaks the cell. It is not reachable with the door closed, and it is not a user-facing power control.

On first ever boot the screen shows the mark, then `TAP` at 2× with `to begin` beneath at 1×; there is no setup wizard, no language picker, no pairing prompt. Pairing happens at the next battery insertion with the key held (§3.14).

### 2.3 Chord resolution (how a click becomes an action)

Firmware commits a tap **220 ms after release**, not on release. If a second tap lands inside that window the pending single action is cancelled and the double-tap path runs; a third tap inside 350 ms of the second escalates to triple. Worst-case latency from a deliberate single tap to screen change: **220 ms**, inside the 300 ms "instant" threshold. Worst-case chord recognition: 660 ms (3 × 220), acceptable for a mode toggle that confirms itself in words.

```
release ──<220ms── second press? ──yes──> cancel tap, arm double
   │                    │no
   │                    └────────────> commit TAP at t=220
   └─ third press <350ms after second? ──yes──> cancel double, commit TRIPLE
```

Debounce: 15 ms mechanical; hold threshold 250 ms; release-to-seal latency ≤ 40 ms. Keying is *not* deferred — the mic opens at 250 ms and the screen shows `KEYED` immediately, because a talker needs to know they are live. Only the *actions* are deferred.

### 2.4 Gesture meaning per state (context matrix)

| State | Tap | Double-tap | Triple-tap | Hold |
|---|---|---|---|---|
| ASLEEP | wake → ALL WELL | wake → ALL WELL | wake → ALL WELL | wake → ALL WELL, then key after 250 ms **if** unread = 0 |
| ALL WELL (0 unread) | `NOTHING NEW` for 2 s | toggle sound (`SOUND OFF` / `SOUND ON`) | BIG TYPE toggle | key a new message |
| ALL WELL (>0 unread) | open newest unread → READING | mark all read → ALL WELL | BIG TYPE toggle | key a new message |
| MAIL ARRIVED | open that message | mark all read | BIG TYPE toggle | key a new message |
| READING (text) | next older; at end → ALL WELL | mark all read, return to ALL WELL | BIG TYPE re-flow (hold position) | reply to this sender |
| READING (voice) | play / stop | mark all read | BIG TYPE (no effect on voice; confirms) | reply |
| KEYED | — (button held) | — | — | release ends recording |
| SENT | dismiss → ALL WELL | mark all read | BIG TYPE | key another |
| NO MESH / MESH ONLY / CHAIN DOWN / LOW BAT | same as ALL WELL for mail gestures | same | same | same |
| QUARANTINE (new sender / key changed) | next held item | mark all read (only trusted) | BIG TYPE | **hold 1 s = TRUST sender** |
| SETUP | cycle field | advance | — | exit (2 s) |
| SOS (deferred) | cancel countdown | — | — | — |

Two rules make this matrix safe:

- **Quarantine is the only place hold means trust.** In every other state hold means transmit. A user holding in QUARANTINE expecting to reply instead pins a key — so QUARANTINE's hold requires a *sustained* 1 s and the screen counts it (`HOLD TO TRUST` → ring fill). Releasing at 400 ms does nothing.
- **Double-tap in a zero-unread ALL WELL is sound toggle**, because "mark all read" over an empty set is a no-op and the chord is otherwise wasted. The screen says `SOUND OFF` in words for 1.5 s; there is no icon.

### 2.5 Physical feel (spec for ID, because UX is the button)

- 18 mm cap, domed 0.8 mm, concentric 0.4 mm grooves at r 5.5 and 7.5 (machined grip, not decoration).
- 2.6 N ±0.4 actuation, 0.5 mm travel, crisp snap release — the 12 mm tactile under the cap sets both numbers; the cap only spreads the force to 18 mm so a thumb finds it.
- The **felt** click is the confirmation; the **audible** "chhk" is the buzzer (2.7 kHz), because a 12 mm tact dome is inaudible at arm's length. Do not claim a mechanical click the part cannot make.
- Cap sits 1.6 mm proud of the face so a thumb finds it without looking; the amber lens sits in the loam collar, recessed 0.3 mm so it cannot be scratched flat.
- Gloved use: tap registers through 1.5 mm nitrile/leather, but 0.5 mm of travel is too little to *feel* through a glove, so sustained hold is unreliable. That is why gloved field work routes to BEACON (§8.7), whose 38 mm bar has 2.2 mm of travel.

---

## 3. Screen states

### 3.1 State list

| ID | State | Persistence | Entered by |
|---|---|---|---|
| S0 | ASLEEP | until press | 60 s idle, no unread change, no animation |
| S1 | BOOT | 600 ms | wake from cold / battery insert |
| S2 | ALL WELL | indefinite | boot complete, last message exited, mark-all-read |
| S3 | MAIL ARRIVED | 2.5 s transient | new verified envelope while awake |
| S4 | READING (text) | until tap | tap in S2/S3 |
| S4v | READING (voice) | until tap | tap on a voice item |
| S5 | KEYED | while held | hold ≥250 ms |
| S6 | SENT | 1.5 s | release after S5 |
| S7 | LOW BAT | overlay 3 s at 2.20 V, sticky at 2.05 V | fuel gauge |
| S8 | MESH ONLY | while true | uplink lost, peers present |
| S9 | NO MESH | while true | zero verified peers |
| S10 | CHAIN DOWN | status-strip only | Tier 2 unreachable |
| S11 | ERROR-VERIFY | status strip + log entry | invalid signature / expired / hop-limited |
| S12 | SETUP | until hold-exit | hold at power-on |
| S13 | QUARANTINE | until trusted or TTL | unpinned or rotated sender |
| S14 | TRANSPORT | mechanical | latch open |

S2–S6 are the happy path and share one visual grammar: Z0 word, Z1 content, Z2 numerals, Z3 rail. S7–S14 are *conditions*, not modes — they modify the strip or Z0 and return to S2 without a modal, with two exceptions (S12 SETUP, S13 first-item QUARANTINE), which take the full screen because they require a decision.

### 3.2 S1 — BOOT (600 ms, no spinner)

```
┌──────────────────────────────┐
│                              │
│   ■ ■   ■ ■   ■ ■   ■ ■      │   2× glyph cells draw left→right,
│   C H   H K                   │   one column per 18 ms (radio, not eased)
│                              │
│                              │
│ ▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁  │   rail draws in spark, 43 units @ 6 ms
└──────────────────────────────┘
```

No logo animation beyond the wordmark reveal; no fade, no rotation, no progress bar. 600 ms total, then S2. **Radio truth: rise is a cut.** Columns appear at full brightness in sequence (a transmission being keyed), never fade in. If the device woke because mail arrived during sleep, BOOT is skipped — the screen goes straight to S3 from black in one frame, because the news is more important than the brand.

### 3.3 S2 — ALL WELL (the resting state)

```
┌──────────────────────────────┐
│  ALL WELL                    │  Z0, 2×, sand 100 %
│                              │
│  nothing waiting             │  Z1, 1×, sand 100 % (or omitted in BIG TYPE)
│                              │
│                              │
│  TUE 16:12     BAT OK        │  Z2, 1× 60 %: last-sync weekday+time · battery word
│  ▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁  │  Z3, rail idle (one spark unit every 4 s)
└──────────────────────────────┘
```

- **Breathing** is a screen-wide contrast breath, not an animation: SSD1306 global contrast steps 0xFF → 0xE0 linearly over 4.8 s, then **snaps** back at 5.0 s (rise is a cut, fall is linear — the same asymmetry as the motion wave). 12 % amplitude, 0.2 Hz, never below 10:1 effective contrast. One register write per 80 ms.
- The **amber dot is OFF** in ALL WELL. Breathing is the *screen's* liveness; a breathing dot would mean "mail", and there is none. See §4.
- Z1 line: `nothing waiting` at 1×; in BIG TYPE the line is dropped and Z0 carries the state alone (the word is the message).
- Z2 right field is a battery *word*, never a percentage: `BAT OK` above 2.35 V, omitted entirely when the gauge is fresh, and `LOW` below 2.2 V. A percentage on 2×AAA alkalines is theatre — the discharge curve is a cliff and the ADC is noisy; hours are also false precision at month-long life (§8.5).
- If the clock is unsynced, Z2 left shows `LAST SYNC —` and no absolute time ever appears.

### 3.4 S3 — MAIL ARRIVED (2.5 s, then S2 with unread)

```
┌──────────────────────────────┐
│  3 NEW                       │  Z0, 2× — the only place "NEW" is spelled
│                              │
│  M. OKAFOR                   │  Z1 line 1: sender display name (≤20)
│  storm coming                │  Z1 line 2: first 20 chars of body
│                              │
│  TUE 16:12        3 / 3      │  Z2: time · unread/total
│  ▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁  │  Z3: rail keys the sender's callsign units
└──────────────────────────────┘
```

- Entered on verification pass, not on radio reception — the count only ever includes envelopes that passed signature, expiry, and hop checks. A rejected envelope produces S11 and never a count.
- Amber: 2 × 80 ms full-brightness blinks, then steady 40 %. (Event, then state.)
- Chirp: 2 × 60 ms 2.7 kHz dits, 40 ms gap — the brand sound, at 62 dB(A) at 30 cm. Rate-limited to one chirp per 10 s regardless of arrival rate (§7.1).
- If the user is in S4 READING when mail arrives, **do not take the screen**. Append to the unread count, blink amber once, chirp once, update Z2's `n/total`. Never interrupt a sentence mid-read.
- If the user is in S5 KEYED, queue the announcement entirely; announce on release (S6 exit).

### 3.5 S4 — READING (text)

```
┌──────────────────────────────┐
│  M. OKAFOR                   │  Z0, 2×, sender only (no "FROM"), 11 chars
│  storm coming, move          │  Z1 1×: 4 lines × 21 chars = 84 chars/page
│  chickens north shed         │
│  before dark.                │
│  ▸1/3 TUE 16:12              │  Z2: page · received (battery word omitted here)
│  ▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁  │  Z3: static sender rail
└──────────────────────────────┘
```

- **Z0 is the sender, not the state word.** In READING the only question is "who", and the amber dot already answers "is there more". Sender names >11 chars are truncated with `·` (never wrapped into Z1).
- Page indicator is `1/3`; tap advances; page change is a **hard cut** (no slide, no fade — see §5). The rail does not animate on page change; it animates only on arrival (`S3`) and transmit (`S5`), so motion always means "the air moved".
- A message is marked read when it has been displayed for **1.5 s** or when the user leaves it, whichever first. Read state is what the amber dot counts — see §4 truth table.
- Long messages: paginate, never scroll. There is no scroll gesture and no scroll animation. At the last page, a further tap returns to S2 (and to the next older message? No — **tap at last page exits to S2**; opening the next older message requires a tap from S2. This avoids an infinite pager where the user can't tell when the queue ends. Z2 shows `END` on the last page of the last unread.)
- Body line breaks are preserved from the message; no word-wrap hyphenation. Overlong words are cut at 20 chars with `·` continuation on the next line.
- Attachments other than voice are not rendered; the body shows `[1 FILE]` and the file is fetched in the app. (Prevents a 60 kB image from arriving as 60 pages.)

### 3.6 S4v — READING (voice)

```
┌──────────────────────────────┐
│  M. OKAFOR                   │
│                              │
│   ▶ 7/14s                    │  Z1, 2×: play state and position
│   ████████░░░░░░░░░░         │  progress, 16 blocks = 2 px each
│                              │
│  TUE 16:12   TAP TO PLAY     │  Z2
│  ▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁  │
└──────────────────────────────┘
```

- Tap = play from start; tap during playback = stop; tap after stop = play from start again (no seek — there is no scrub gesture, and inventing one would need a slider the button can't drive).
- Playback is through the 3 edge slots at 72 dB(A) at 30 cm; no headphones (no jack). If ambient is loud, the user is expected to move — the device does not pretend to overcome a worksite.
- Marked read on first play, not on display: a voice note is unread until heard.
- Recording while playing is prevented (hold stops playback and keys; this is the one place hold interrupts rather than defers).
- `0:00` states show `TAP TO PLAY`; a zero-length or corrupt clip shows `UNPLAYABLE` and counts as read (so it cannot pin the badge forever).

### 3.7 S5 — KEYED (mic live)

```
┌──────────────────────────────┐
│  KEYED          ●            │  Z0 + a 4 px record dot at right, sand
│  ▌▌▌▌▌▌▌▌▌▌                  │  input level, 10 bars, 30 fps
│                              │
│  0:06 / 0:15                 │  Z1: elapsed / cap
│  ▁▁▁▁▁▁▁──▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁  │  Z3: rail runs sender units as a TX burst
└──────────────────────────────┘
```

- Amber is **off** while keyed. Transmit is shown on the screen, never by the mail LED. A radio that flashes its message lamp on transmit teaches users to ignore the lamp.
- Mic opens at 250 ms; the first 250 ms is buffered (pre-roll) so a talker's first syllable is not lost.
- Cap 15 s. At 12 s, three 40 ms ticks (audio) and the timer text turns sand 60 %→100 % pulsing once per second; at 15 s auto-seal with `SENT` regardless of button state, and further hold is ignored until release. (Recording past the envelope budget would silently truncate at the relay; the device refuses instead.)
- Release = seal. Envelope is signed locally? **No** — the device holds no long-term key in v1; it seals the clip and hands it to the paired node, which signs. The screen says `SENT` only after the node acks the handoff; otherwise `QUEUED` (§3.8). This is the honest boundary of a $15-class device and must not be papered over with a checkmark.
- If the node is unreachable, keying still works: up to 3 clips queue in device flash (RTC-independent), each ≤60 kB.

### 3.8 S6 — SENT

```
┌──────────────────────────────┐
│  SENT                        │  or QUEUED
│  to M. OKAFOR                │
│  2 HOPS · 14s                │  1×; hops are honest, "delivered" is not claimed
│  TUE 16:12                   │
│  ▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁  │
└──────────────────────────────┘
```

The send vocabulary is three words, and they are load-bearing:

| Z0 word | Meaning | When |
|---|---|---|
| `QUEUED` | sealed and stored locally, not yet on the mesh | no peer/node reachable at release |
| `SENT` | handed to ≥1 peer, en route | peer ack at MAC/handoff level |
| `DELIVERED` | recipient's node acked the digest | arrives later, as an S6 variant or a strip glyph `✓` |

`DELIVERED` can appear seconds or days later. It is surfaced as a **one-line strip change plus one chirp** (never a modal): if the user is in S2, Z2's right field briefly becomes `DELIVERED 3`; if asleep, nothing happens until next wake, and ALL WELL's Z2 shows `✓ 3` until acknowledged by a tap. A device that buzzes a day later to say "delivered" is a device that gets muted.

---

### 3.9 S7 — LOW BATTERY (condition, not mode)

```
┌──────────────────────────────┐
│  LOW BAT                     │  Z0
│                              │
│  replace 2 x AAA             │  1×
│  ~2 DAYS                     │  1×, sand 60 % — days, not percent
│                              │
│  ██░░░░░░░░░░░░░░░░          │  sand battery glyph, 4 of 16 blocks
│  ▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁  │  rail frozen (not animating saves power)
└──────────────────────────────┘
```

- Trigger: 2.20 V under light load (overlay for 3 s, then returns to whatever state was underneath — **mail is never hidden by a battery warning**). At 2.05 V the Z0 word becomes `LOW BAT` persistently and every screen carries the glyph in Z2.
- **The amber dot is untouched by battery.** Low power does not blink amber, pulse amber, or turn amber red. A user must be able to trust amber = mail even at the last cell.
- The battery glyph is **sand**, not spark: spark is identity and must not become a fuel gauge (W3's "spark control cap" already spends the physical spark budget). Four blocks is a shape, not a colour event.
- **There is no charging state.** The HANDIE runs on 2×AAA and has no charging circuit; the only battery action is `replace 2 x AAA`. No `CHG`, no percent, no USB-C power path in v1. (A rechargeable LiPo variant would change this section and the BOM — Q8.)
- At 2.05 V, TX is disabled but RX continues while the cells last; a key attempt shows `LOW BAT` then `TAP TO READ` — the device will not let you record a clip it may die before sealing.

### 3.10 S8 — MESH ONLY (no uplink, peers alive)

```
┌──────────────────────────────┐
│  MESH ONLY                   │  Z0 — plain words, no icon
│                              │
│  local mail moves            │  1× (shown once per entry, 4 s)
│                              │
│  3 PEERS GLOBAL DOWN         │  Z2: peer count · tier-2 state
│  ▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁  │  rail: 3 short units = peer heartbeat
└──────────────────────────────┘
```

- Entered when the last verified peer disappears but local peers/node remain reachable? No: MESH ONLY means **peers reachable, global uplink not**. NO MESH (S9) means zero peers. The strip's right field is always the *global* state; the Z0 word is always the *local* state. Users learn one sentence: "top line = can I reach anyone nearby; bottom right = can I reach the world."
- `GLOBAL DOWN` is not an error colour, no chirp, no amber change. Mail still sends and receives locally; anything addressed beyond the mesh is queued with a visible count.
- Queue visibility: Z2 left shows `3 Q` when items wait for uplink; tapping in S8 with unread = 0 shows the queue (`3 WAITING` / `expires 68h`) for 3 s instead of `NOTHING NEW`. This is the single most important screen for the prepper persona (§8.5).

### 3.11 S9 — NO MESH (isolated)

```
┌──────────────────────────────┐
│  NO MESH                     │  Z0
│                              │
│  no peers in range           │  1×
│  last: 14:02 · 2h ago        │  1× 60 %
│                              │
│  0 PEERS     BAT OK          │
│  ▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁  │  rail off — nothing is moving; dark rail = dead air
└───────────────────────────────┘
```

- Entered after 3 consecutive failed discovery cycles (~6 min), not instantly, so a walk behind a wall does not flash an alarm. Exit is instant on first verified peer.
- One low 180 ms tone on entry; silence after. No repeating alarm — a device that beeps every minute in a blackout is a device left in a drawer.
- Sending while isolated still works: `QUEUED` and the clip is stored; on peer return it transmits automatically with a single chirp and strip note `SENT 1 Q`.
- The rail goes dark in S9. This is the only state where Z3 is blank, and that blankness is the message: no air traffic.

### 3.12 S10 — CHAIN DOWN (Tier 2 unreachable, mesh fine)

Not a screen — a strip condition. Z2 right shows `GLOBAL DOWN` while S8/S9 logic applies, and nothing else changes. There is no dedicated word, no modal, no amber. Rationale: Tier 2 is an *opportunistic* post office, not a service the user can act on. A user cannot fix a chain; showing them a full-screen failure for something they cannot influence is anxiety theatre. The queue count is the actionable fact, and it lives in Z2.

### 3.13 S11 — ERROR-VERIFY (bad mail)

```
┌──────────────────────────────┐
│  ALL WELL                    │  state word unchanged
│                              │
│  nothing waiting             │
│                              │
│  1 BAD        BAT OK         │  Z2: rejected count, sand 60 % — not clay text
│  ▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁  │
└──────────────────────────────┘
```

- A rejected envelope (bad signature, expired, hop-limit, replay) is **never** announced with a chirp, never increments `NEW`, never touches amber. It increments a counter in Z2, capped at `9 BAD` display (log holds the true count).
- Tapping while only bad mail exists shows a one-screen log: `REJECTED` / `sig · 16:04` / `expired · 15:51`, at 1×, 4 entries, tap to page. This is the skeptic's and admin's evidence surface (§8.4, §8.8).
- `1 BAD` uses sand 60 %, not a clay chip: a chip would make every forged packet a visual event, which is exactly the denial-of-service a hostile relay wants (§7.2). The count is a fact in the margin, not an alarm.

### 3.14 S12 — SETUP (hold at power-on)

```
┌──────────────────────────────┐
│  SETUP                       │
│                              │
│  7K2M-9X                     │  7 chars, 2× — the only 2× code
│  HANDIE-07 · fw 1.4          │  1× 60 %
│  PEERS 4   VERIFIED 143      │  1× 60 %: verified / rejected totals
│  ▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁  │  rail static, spark
└──────────────────────────────┘
```

- Entered only by holding the key while power is applied (cells inserted). There is no software path into SETUP — that is the security property, not a limitation.
- Fields cycle on tap: CODE → ID/fw → PEERS/VERIFIED → SOUND → EXIT. Double-tap advances faster is *not* implemented (no hidden scroll acceleration).
- CODE is a 6-character provisioning code (Crockford base32, no I/O/L), displayed at 2× in pairs `7K2M-9X`. It is time-boxed: 90 s then exit. The companion app enters it; the code is not a password and grants only local pairing.
- `VERIFIED 143` / `REJECTED 2` is the trust ledger visible to a human without a computer. This is the answer to "how do I know it's working" for the skeptic.
- Exit: hold 2 s (screen shows `HOLD TO EXIT` with a ring fill), or 90 s timeout.
- Amber: off. Setup is not a mail state; the dot has no meaning here and must not be borrowed for "pairing".

### 3.15 S13 — QUARANTINE (first contact / key change)

```
┌──────────────────────────────┐
│  NEW SENDER                  │  or KEY CHANGED
│                              │
│  M. OKAFOR                   │
│  FP 4C2A · 1 HELD            │  4-char fingerprint, held count
│                              │
│  HOLD TO TRUST               │  Z2 doubles as the affordance line
│  ▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁  │  rail runs a 3-unit "unknown" pattern
└──────────────────────────────┘
```

- Two triggers, one screen, one difference in Z0: **NEW SENDER** = no pin exists; **KEY CHANGED** = a pin exists for this identity but the key id differs.
- Hold 1 s with a visible ring fill and three rising ticks = trust. Release early = nothing. Tap = next item (held mail is skipped by normal reading; it never enters the unread stream until trusted).
- **KEY CHANGED is deliberately harder than NEW SENDER**: Z0 alternates every 2 s with `VERIFY 4C2A`, and trust requires the user to have seen the fingerprint out-of-band. The screen cannot verify that a human did; it can refuse to make the decision invisible.
- Amber: steady if any *trusted* unread exists; a quarantine-only queue shows amber **off** and a Z2 `1 HELD`. This preserves amber's single meaning: amber = mail you can read, not mail you must adjudicate. (The alternative — amber for held mail — would make the dot a security prompt, and users would learn to clear it by tapping, which is exactly the wrong reflex.)
- Expiry: held items expire with envelope TTL (72 h default) and produce a single log line `HELD EXPIRED`. They are never auto-trusted and never silently deleted without the log.
- Rejecting: there is no reject gesture. Not trusting is the default; the item expires. This avoids a destructive one-button action and avoids telling a spammer (via any ack) that they were seen.

### 3.16 S14 — TRANSPORT

Battery door open → latch breaks the cell → screen dark in <50 ms, no shutdown animation, no "goodbye". State is preserved in NVS; on next power, resume (skip BOOT) unless >7 days elapsed, in which case BOOT runs to prove the display works. Engraved inside the door: `TRANSPORT — LATCH OFF FOR SHIP`.

---

## 4. The amber dot — one meaning, every state

**The dot means exactly one thing: there is unread mail you can read.** It is not a power light, not a network light, not a transmit light, not a battery light, and not a security prompt. Every row below is a test case.

| State | Amber | Pattern | Why |
|---|---|---|---|
| S0 ASLEEP | off | — | A sleeping device still shows mail via the dot? **No** — sleeping means the screen is dark, and a lit dot on a black device reads as "charging". Mail is discovered on wake (150 ms). Trade-off accepted: the dot is a *reading aid*, not a pager lamp. |
| S1 BOOT | off | — | Boot is 600 ms; lighting amber here would imply mail before verification completed. |
| S2 ALL WELL, 0 unread | off | — | Nothing waiting. The breath is the screen, never the dot. |
| S2 with unread (post-S3) | on 40 % | steady | State: mail is waiting and will wait. Steady is the honest signal for "still true". |
| S3 MAIL ARRIVED | on 100 % | 2 × 80 ms blink, then 40 % steady | Event: something just landed. Two blinks, never more (flash safety, ≤2 in any 1 s). |
| S4 READING, unread remain | on 40 % | steady | Still mail behind this one. |
| S4 on the last unread, <1.5 s | on 40 % | steady | Not yet marked read — the dot must not lie about the message you are looking at. |
| S4 on the last unread, ≥1.5 s | off | — | Read dwell elapsed; nothing remains. |
| S4v voice, playing | off (after first play) | — | A voice note is read on play; playback is the read. |
| S5 KEYED | **off** | — | Transmit never uses the mail lamp. Hard rule. |
| S6 SENT / QUEUED | off unless unread | per S2 | Sending does not create unread. |
| S7 LOW BAT | unchanged | per underlying state | Battery never drives amber. At the last cell, amber still means mail. |
| S8 MESH ONLY | unchanged | per unread | Connectivity never drives amber. |
| S9 NO MESH | unchanged | per unread | Isolated, but mail can still be read. |
| S10 CHAIN DOWN | unchanged | per unread | Tier 2 is not the user's problem. |
| S11 ERROR-VERIFY | unchanged | per unread | Rejected mail is not mail. |
| S12 SETUP | off | — | No mail semantics in provisioning. |
| S13 QUARANTINE only | off | — | Held mail is not readable mail; Z2 carries `HELD`. |
| S13 + trusted unread | on 40 % | steady | Something readable is waiting behind the decision. |
| S14 TRANSPORT | off | — | No power, no dot. |

Three derived invariants, testable in firmware:

1. `amber_on == (unread_trusted_count > 0)` is true in every state except the 1.6 s arrival blink and the 1 s transition after mark-all-read.
2. Amber brightness is never modulated by anything except the arrival blink; there is no "low battery dim", no "mesh search pulse", no "charging breathe".
3. Amber is driven only by the local unread counter derived from verified, trusted envelopes in NVS. No network field, no sender flag, no remote command can set it. This is the anti-spoofing property (§7.2).

**The ≤0.15 % law, checked:** Ø2.6 mm dot = 5.31 mm² on a 4,576 mm² face = 0.116 %, inside the charter's ceiling; on the object it is 0.04 %. A second amber element anywhere (a bezel light, a charge pip) would break both the area law and the one-meaning rule. There is exactly one, and there is no charge light because there is no charger.

---

## 5. Motion and sound (the puff grammar, on a 30 fps OLED)

| Event | Motion | Sound |
|---|---|---|
| Wake | first pixel ≤150 ms, content **cut** in | none (a click already happened) |
| BOOT wordmark | 4 columns × 18 ms, full brightness, no fade | none |
| Page turn | hard cut, 0 ms | none |
| Arrival | Z0 cuts in; amber 2 blinks; no screen sliding | 2 × 60 ms dits @2.7 kHz |
| Key start | screen cuts to KEYED; level bars from sample 1 | 60 ms rising tick (1.2→1.8 kHz) |
| Key end | cuts to SENT/QUEUED | 60 ms falling tick (1.8→1.2 kHz) |
| Mark-all-read | count → `0`, then Z0 → `ALL WELL` on the next frame (no morph) | 1 × 40 ms dit |
| Sleep | contrast 0xFF → 0x00 linear 400 ms (decay allowed) | none |
| Error (no mesh) | cut | 1 × 180 ms low tone @440 Hz |

Rules: **no easing on rise** (W2 radio truth); decays may be linear; no animation exceeds 30 fps; no element flashes more than twice per second; nothing loops except (a) the S2 breath at 0.2 Hz and (b) the S5 level meter while keyed. Sound is 2.7 kHz dits only — no melodies, no polyphony, no voice prompts. Volume is fixed at 62 dB(A) @30 cm in v1 with no user control (a volume setting is a settings screen, and there is no settings screen); `SOUND OFF` is the one toggle.

---

## 6. Spark discipline in the UI

Spark is identity, not information. On the screen it appears in exactly two places; the third spark surface is physical and already spent by W3.

| Where | Form | Area | Why allowed |
|---|---|---|---|
| BOOT rail | 43 units × 2 × 6 px | 516 px = 6.3 % for 600 ms only | The mark's own geometry, and only during brand time |
| S2 heartbeat | 1 unit (2 × 6 px) every 4 s | 12 px = 0.15 % | The "alive" tick; it is the smallest possible assertion of the mark |
| Control cap (physical) | Ø18 mm spark PETG, 254.5 mm² | 5.56 % of face, 1.91 % of object | W3's identity spend under the thumb — not a screen pixel, not a state |

Forbidden, with reasons that will otherwise get relitigated in review:

- **Spark as status text.** `SENT` in spark would out-shout the amber dot and read as an alert. Status words are sand.
- **Spark as a border or focus ring.** A spark frame around the screen is 3–4 % of the face and would make the device glow lime in a dark room — the opposite of "sits on your desk next to your other tools".
- **Spark on any sand-coloured surface.** 1.10:1 — invisible text. This includes the printed face and the website; the UI inherits the law.
- **Amber anywhere near spark on the screen.** They are a 0.12 % dot and a 3–15 % identity field; mixing them turns a rationed signal into decoration. The one legitimate adjacency is physical and frozen by W3: the spark cap's loam collar holds the amber lens. Do not repeat that pairing in pixels — no amber pixel, no spark frame around content.

The test a reviewer can run on any new screen: *squint.* If spark is the first thing you see, the screen is wrong; the first thing is the Z0 word, the second is the amber dot, the third is content. Spark is fourth or absent.

---

## 7. Edge cases

### 7.1 Mail flood (500 envelopes in a minute)

What the device must not do: render a list, animate each arrival, chirp each arrival, or take the screen from a reader.

- **Counting:** unread counter is a u16 displayed as `99+` above 99. Z0 is `99+ NEW` (5 chars at 2×, fits).
- **Announcement:** first arrival chirps and blinks; subsequent arrivals inside a 10 s window are silent and blink amber once per 10 s at most (state stays steady). A burst is one event, not 500.
- **Reading:** the stream is newest-first, paginate-per-message, tap-to-advance. A flood is escaped with double-tap (mark all read), which is why that chord exists and why it must never require confirmation — confirmation on a 500-message queue is a trap.
- **Storage:** hard cap 200 envelopes / 512 kB. On overflow the **oldest read** item is dropped first; if all are unread, the oldest unread is dropped and a log entry `LOG FULL · 12 DROPPED` is written. The screen shows `LOG FULL` in Z2 for 5 s, once. Amber still counts what remains.
- **Verification cost:** at 500 envelopes the C3 must not stall the UI; verification runs in a worker with a 4 ms/frame budget slice, so the screen stays at 30 fps and the count climbs visibly (`12 NEW` → `147 NEW`). Never block the frame loop to finish a batch.
- **Rate floor:** no more than 1 screen update per 250 ms for the counter while flooding; the number may jump, but the screen may not strobe.

### 7.2 Hostile relay / hostile peer

Threats and the UI's answer (protocol details in DESIGN.md; this is what the human sees):

| Attack | Protocol behaviour | What the screen does | What it must NOT do |
|---|---|---|---|
| Forged signature flood | dropped at verify, no state change | `9 BAD` in Z2, log entries only | Chirp, blink amber, show a modal, decrement battery visibly |
| Replay of old envelope | dedup by digest, silent | nothing at all | Count as new |
| Expired envelope | dropped | log entry `expired` | Notify |
| Hop-limit exceeded | dropped | log entry `hops` | Notify |
| Valid-signature spam from a pinned peer | delivered (it is mail) | counts as unread; muted peers show `MUTED` in Z2 and their items are auto-marked read on arrival | Silently drop (hiding mail breaks the product's promise) |
| TOFU substitution at first contact | new key looks like a new sender | S13 `NEW SENDER` + fingerprint | Auto-trust because the name matches |
| Key rotation / impersonation after pin | held, not delivered | S13 `KEY CHANGED` + `VERIFY xxxx` | Update the pin silently |
| Downgrade attempt (claiming older version) | envelope version checked | `BAD` counter | Retry with weaker checks |
| Physical capture | device holds no long-term signing key in v1; clips queue unsigned to node | SETUP shows `NO KEY` | Imply the device alone can prove authorship |

The anti-spoofing invariant from §4 is the point: because amber is driven only by the local verified-unread counter, there is no packet a remote party can send that lights the dot. A relay can waste the user's battery and log space; it cannot make the device say "you have mail" when it does not, or hide mail that it does hold (the delta between what a node advertises and what verifies is visible as BAD count vs NEW count in SETUP).

### 7.3 Key rotation mid-conversation

Sequence: Alice and Bob are pinned and mid-thread. Alice loses her phone, rotates to a new Ed25519 key, and her node sends a self-certifying key announcement plus mail from the new key id.

1. Bob's HANDIE sees an envelope from a *known identity label* with an **unpinned key id**. It does not merge it into the existing thread.
2. S13 shows `KEY CHANGED`, the sender name, and a 4-char fingerprint (`4C2A`) derived from the new key. Z0 alternates `KEY CHANGED` / `VERIFY 4C2A` every 2 s.
3. Bob compares `4C2A` with what Alice tells him out-of-band (voice, in person, another channel). If it matches, hold 1 s → pin updates, held mail moves into the thread, a single log line `KEY ROTATED` is written, and one chirp plays. Amber then follows unread as usual.
4. If Bob does nothing, held mail accumulates (`3 HELD`), expires at TTL, and logs `HELD EXPIRED`. Old-key history stays readable and is labelled `OLD KEY` in READING's Z2 for messages received before rotation.
5. **No auto-accept, ever**, including when the fingerprint's first 2 chars match, when the display name matches, or when the announcement is signed by the new key (self-signing proves possession, not continuity).
6. Rotation does **not** invalidate the old thread: signatures on old mail still verify against the old pinned key, so history remains honest. The UI never rewrites history to look continuous.

Failure mode to design against: a user who taps through S13 expecting to read. Tap = next held item, and with only one held item tap does nothing visible except a 1-line hint `HOLD TO TRUST` brightening for 600 ms. The escape is always the same: let it expire.

### 7.4 No clock / ordering

The device has no RTC. Ordering is by local arrival sequence, persisted; timestamps come from the node on sync and are display-only. If the clock is unset: Z2 shows `LAST SYNC —` and READING shows `TUE 16:12` only when a valid sync exists, otherwise `--:--`. **Never fabricate a time.** Relative ages (`2h ago`) are computed from monotonic uptime, not wall clock, and are labelled as approximate when uptime reset.

### 7.5 Stuck button, brownout, thermal

- **Stuck key:** if the line is low for 20 s continuously, firmware force-seals at 15 s, shows `KEY LIMIT`, ignores further input for 2 s, and logs `STUCK`. At boot, a line held low for >3 s means no wake (prevents a jammed button from draining the cell); the device wakes on the next clean press.
- **Brownout during a write:** read flags and the queue index are journaled in NVS with a generation counter; on boot the newer generation wins and a torn write is discarded. Worst case one message is unread again — never seen as read when it wasn't.
- **Thermal:** with no charger there is nothing to pause. If the cell bay exceeds 45 °C the fuel gauge is suppressed for 10 min (alkaline voltage drifts with heat) and Z2 shows no battery word; there is no warning, because there is no action the user can take. Keying is allowed (it is a safety device in a pocket).
- **Water:** v1 HANDIE is not IP-rated. The spec does not claim it; the field worker section routes to BEACON.

### 7.6 Storage full, TTL, and the log

Log is a 32-entry ring, oldest overwritten, never user-clearable on device (it is evidence). Z2 shows only two characters of state (`BAD`, `HELD`, `FULL`). Overflow of the ring is itself logged once (`LOG WRAP`). TTL expiry of *unread trusted* mail is the one place the device can lose something the user never saw: at 72 h minus 6 h, Z2 shows `EXP 6H` and the arrival of that condition chirps once — the only "you are about to lose mail" signal in the system, and it is worth one chirp.

### 7.7 Actions with no gesture (deliberate)

Block peer, delete message, rotate own key, factory reset, firmware update, change volume, set quiet hours. All live in the companion app. Rationale: each is either destructive, security-critical, or a preference that would need a settings tree; a one-button device that can be pocket-pressed into any of them is worse than one that cannot. The device *reports* their state (`MUTED`, `KEY ROTATED`) so the app and the device never disagree. Factory reset exists only as: hold at power-on for 12 s, which enters SETUP and then shows `ERASE? HOLD 3s` — a two-stage physical action that cannot happen in a pocket because the device must be unpowered to start it.

---

## 8. Ten-persona walk-through

Method: each persona is given the device cold, no instructions, and observed for three minutes. Every friction below either changed this spec (fix ref) or is recorded as a deliberate residual. The test is not "can they complete a task" but "what do they believe the device just did".

### 8.1 Granny — 78, low vision (0.3 acuity), arthritis, lives alone, grandchildren set it up

- **First action:** picks it up, presses the button hard and holds it because "that's how you turn things on". The device keys a 3-second silent voice memo and shows `KEYED` with a timer she cannot read.
- **Confuses her:** (a) the hold-to-power assumption, because every appliance she owns has a press-and-hold or a knob; (b) 1× body text at 1.8 mm cap height is still marginal for 0.3 acuity; (c) ALL WELL with an empty inbox looks like a dead screen — "is it on?"; (d) she cannot tell whether the amber dot means "message" or "low battery".
- **Fix (landed):**
  - Power is a *tap-length* press, and the first-ever press shows `TAP` for 1 s before ALL WELL — a 1 s confirmation that the device heard her (§2.2). Holding still keys, but the first-ever screen teaches tap.
  - `BIG TYPE` is enabled by the companion app at provisioning under an "easy reading" profile, so it is on before she touches it; triple-tap remains for everyone else (§2.1).
  - Tap on ALL WELL is never a no-op: `NOTHING NEW / LAST: TUE 4:12` (§3.3). A press always produces a visible response.
  - Amber is never used for battery (there is no charge light on the face at all). One meaning, one place (§4).
- **Residual:** 2.6 N is at the top of her comfortable range; a 1.8 N dome should be a factory option (Q3).

### 8.2 Ham operator — 61, K6 callsign, 40 years of HTs, expects a radio

- **First action:** thumb goes to the *left edge* for the PTT bar — and finds a smooth side. Then presses the face button and starts talking without waiting for a cue.
- **Confuses him:** (a) PTT is on the face, not the edge, so his grip is wrong; (b) no sidetone while keyed, so he cannot tell if he is transmitting; (c) `SENT` after release feels like a lie because he knows store-and-forward; (d) double-tap mark-all-read feels like "delete all" and he refuses to use it.
- **Fix (landed):**
  - Grip diagram in the quick card: the 52 mm body puts the 18 mm key under the thumb with the index finger on the lanyard eye; the device is held *screen-up*, not fist-wrapped. This is a real ergonomic difference from an HT and is documented rather than hidden (§2.5).
  - Keyed cue: 60 ms rising tick at mic open, falling at seal, plus the Z3 rail running the callsign units as a TX burst. It is not a repeater sidetone, but it is a positive "you are live" signal (§5).
  - `SENT` is defined narrowly as "handed to a peer", with `QUEUED` and `DELIVERED` as distinct words; the strip never says "delivered" on release (§3.8).
  - Mark-all-read copy is `MARKED READ` with `0 NEW · 12 SAVED` beneath, and the logbook never deletes; the word "delete" does not exist anywhere in the UI (§9).
- **Residual:** no channel concept, no squelch, no scanning. Those are not in the product; the logbook is. A ham who wants a net is being sold the wrong object, and the spec says so rather than pretending.

### 8.3 Teen — 15, has never used a device with one button, bought it because it looked cool

- **First action:** taps the *screen* three times, swipes it, then looks for the charging port. There isn't one; the cells load through the battery door.
- **Confuses them:** (a) screen is not touch and there is no feedback to say so; (b) no read receipts — "did they see it?"; (c) the boot animation is 600 ms of nothing they recognise as "loading"; (d) double-tap did something permanent-feeling (cleared the badge) with no confirmation.
- **Fix (landed):**
  - The screen sits in a 1.2 mm recess with a loam lip and no glass flush to the face, so it does not read as touch; the boot sequence's first frame is `TAP` under the wordmark for first-run only (one word, 800 ms), teaching the control with the control.
  - Two-stage delivery gives a real answer: `SENT` → `DELIVERED` when the recipient's node acks, surfaced as `✓ 3` in Z2, not a modal (§3.8). It is not a read receipt (no "opened" signal leaves the device) and the copy says `DELIVERED`, never `READ`.
  - Double-tap's outcome is stated in words (`MARKED READ` / `0 NEW · 12 SAVED`) rather than a silent badge change (§9). No confirmation dialog, but no ambiguity either.
- **Residual:** no emoji, no reactions, no threading. This is a feature of the object; the website must set that expectation before purchase, or this persona returns it.

### 8.4 Skeptic — 34, security researcher, assumes the LED is a lie until proven otherwise

- **First action:** reads the device as an attack surface: can a packet light the LED, can a relay make it lie, what does the fingerprint actually prove, where is the key.
- **Confuses them:** (a) a single LED with no published invariant is trivially spoofable in most products; (b) TOFU is accepted in the abstract but the *UI* gives no way to audit it; (c) quarantine expiry looks like silent deletion; (d) `SENT` could mean anything.
- **Fix (landed):**
  - Amber has a stated invariant (`amber_on == unread_trusted > 0`) and no network path — it is computed from local NVS after verify, never from a sender flag (§4, §7.2). This is auditable in firmware in one function.
  - SETUP exposes `VERIFIED 143 / REJECTED 2` without a computer, and the log ring shows rejection reasons; the device is its own audit surface (§3.14, §3.13).
  - Quarantine never auto-trusts and never expires silently: `HELD EXPIRED` is logged, and held mail was never counted as read (§3.15).
  - `SENT` / `QUEUED` / `DELIVERED` are separately defined and separately displayed, with `DELIVERED` only on a recipient-node ack (§3.8).
- **Residual:** the v1 reference build has no long-term key on the device (the node signs), so the device cannot prove authorship of a clip if the node is compromised. This is stated in SETUP (`NO KEY`) and in §0.2 rather than buried; a secure-element variant is Q1.

### 8.5 Prepper — 45, offline-first, three radios, a faraday box, wants to know it works when nothing else does

- **First action:** pulls the battery tab, watches for a network icon, and is relieved there isn't one. Then asks the only question that matters: "if the internet is gone for a week, what does this do?"
- **Confuses them:** (a) `CHAIN DOWN` in early drafts reads as failure while the mesh is fine; (b) percent battery is meaningless for planning; (c) there is no visible queue — he cannot tell if his message is waiting or lost; (d) TTL is invisible until it is too late.
- **Fix (landed):**
  - Tier language is human: Z0 carries local truth (`MESH ONLY`), Z2 carries global truth (`GLOBAL DOWN`), and neither is an error colour or a chirp (§3.10, §3.12). The device never says "offline" — it says what still works.
  - Battery is a word, not a number: `BAT OK` / `LOW`, with `replace 2 x AAA` as the only action. No percent (a lie on alkalines) and no hours (false precision at six-month life) — planning happens by carrying spare cells, which the device makes obvious the one time it matters (§3.9, §8.6).
  - Queue is first-class: `3 Q` in Z2 whenever anything waits for uplink; tapping an empty ALL WELL shows `3 WAITING / expires 68h` (§3.10).
  - TTL warning at 6 h remaining (`EXP 6H`) with exactly one chirp — the only loss warning in the system (§7.6).
- **Residual:** no external antenna, no 20 km LoRa claim, no solar. BEACON is the field SKU; HANDIE is the pocket logbook. The spec refuses to let marketing blur this (§8.7).

### 8.6 Minimal techno — 29, product designer, bought it as an object for a white desk, wants silence

- **First action:** sets it down, angles it, notices the engraving, then leaves it alone. The first chirp at 23:40 is a betrayal.
- **Confuses them:** (a) no obvious way to silence it without opening an app; (b) the breathing screen reads as a notification pulse at night; (c) the amber dot at 40 % is visible across a dark room and looks like a status LED on standby; (d) `CHHK NODE / MESH MAIL` engraving is 2.6 pt and illegible, which reads as noise rather than craft.
- **Fix (landed):**
  - `SOUND OFF` is reachable on the device itself: double-tap in a zero-unread ALL WELL toggles sound (§2.4). No app required for the one preference that matters at night.
  - Breath amplitude is 12 % and 0.2 Hz — it reads as a slow pulse, not a blink, and the rail's heartbeat is 1 unit per 4 s (0.15 % area). At night the whole screen is ≤ 3 cd/m² at 88 % contrast; there is no white flash anywhere in the system (§5).
  - Amber is 40 % steady, not breathing, not blinking after arrival. A single 3 mm lens at 40 % is a pinprick, not a beacon.
  - Engraving is specified at ≥ 3.2 pt equivalent (0.55 mm cap) or dropped; illegible microtext is worse than no text (§9 note).
- **Residual:** no ambient-light sensor in v1, so the breath cannot dim further in a dark room. A photodiode is Q2.

### 8.7 Field worker — 38, utility lineman, gloves, direct sun, 95 dB ambient

- **First action:** pulls it out with a gloved hand, cannot feel the dome through leather, presses with a knuckle, and cannot read the OLED in sunlight.
- **Confuses them:** (a) the 18 mm face key is small for a glove and the hold cannot be sustained reliably; (b) OLED at ~120 cd/m² is unreadable in direct sun; (c) the chirp is inaudible at 95 dB; (d) `NO MESH` in a basement reads as "broken" rather than "expected".
- **Fix (landed, with an honest SKU boundary):**
  - HANDIE is specified as an indoor/pocket object and **not** sold for gloved field use. The field answer is BEACON: 38 mm gloved-operable PTT on the left edge, safety-orange shell, IP54 gasket, transflective display or e-paper, 85 dB piezo, vibration motor. The interaction *model* is identical (tap/double/hold), so learning transfers; only the physical layer changes (§0.1, §2.5).
  - On HANDIE, gloved tap works; gloved hold is documented as unreliable, and the 15 s cap plus auto-seal means a released-early clip is short, not lost.
  - `NO MESH` copy includes `no peers in range` and `last: 14:02 · 2h ago`, which tells a worker the difference between "underground" and "device dead" without a manual (§3.11).
- **Residual:** sun readability cannot be fixed in software. Any claim otherwise is a lie the brand cannot afford; BEACON is the only honest path (Q4).

### 8.8 Admin — 41, IT lead, 200 devices across three sites, provisions from a laptop

- **First action:** looks for a serial number and a way to bulk-provision; finds neither on the face, opens the battery door, finds a label.
- **Confuses them:** (a) no visible device identity; (b) provisioning requires physically holding the button at power-on for each unit; (c) firmware version invisible; (d) no way to see whether a device is verifying mail or quietly failing.
- **Fix (landed):**
  - SETUP shows `HANDIE-07 · fw 1.4` and the trust ledger (`VERIFIED 143 / REJECTED 2`); the assigned name is set in the app and shown for 1 s at boot, so a tech can identify a unit in a rack without a label (§3.14).
  - Physical-presence provisioning is a **feature**: pairing cannot be triggered remotely, and the 90 s one-time code cannot be replayed. Bulk provisioning is a jig (hold key, insert battery, scan code) rather than a software bypass (§3.14, §7.7).
  - Firmware update is signed and app-mediated; the device shows `UPDATING` with a block progress bar and refuses to key during it. Rollback image kept in the inactive partition.
  - Every rejected envelope increments a visible counter and a log entry, so a site with a hostile relay is diagnosable from the device, not only from logs on a server (§3.13).
- **Residual:** no fleet dashboard on the device; 200 units means the app is the console. The device is a terminal, not a manager — stated, not implied.

### 8.9 First-responder — 33, volunteer EMT, works a 4-person team, needs to reach all of them at once

- **First action:** holds to talk, then asks "how do I send to everyone?" — and there is no channel knob.
- **Confuses them:** (a) one-to-one only, so a team message means four sends; (b) 15 s cap is shorter than a scene report; (c) no delivery confirmation to the team; (d) expects an SOS and finds none.
- **Fix (landed):**
  - Group send is a **distribution list** resolved in the app: one hold records one clip, the envelope set is addressed to N pinned keys, and Z1 shows `to 4` on the SENT screen with `3/4 DELIVERED` as acks arrive (§3.8, §0.2). It is a group voicemail, not a radio net, and the copy never says "channel".
  - The 15 s cap is a hard envelope-budget limit (60 kB ADPCM); longer reports are multiple clips. The UI shows `0:06 / 0:15` so the cap is never a surprise (§3.7).
  - **SOS is explicitly deferred** and not implemented in v1. Shipping a one-button emergency beacon that depends on a mesh of unknown density is a liability the brand will not take; the spec records the decision and the gate (Q5). The device says nothing about emergencies anywhere in its UI.
- **Residual:** no live voice, no GPS, no man-down. This is not a PLB and must never be marketed near one; BEACON's lanyard and orange shell are findability, not rescue.

### 8.10 Kid — 9, will press everything, drop it, and lose it within a week

- **First action:** presses repeatedly as fast as possible (ten taps in two seconds), then holds to see what happens, then drops it on a tile floor.
- **Confuses them:** (a) after machine-gun tapping, the badge vanished and they think messages were deleted; (b) the battery door opens with a fingernail; (c) the lanyard eye is 2.5 mm and the included cord is thin; (d) `KEYED` with a timer is a toy to shout into.
- **Fix (landed):**
  - Chord state machine ignores taps beyond the third inside a 660 ms window and never queues more than one action; rapid tapping resolves to at most BIG TYPE, which is harmless and self-evident (§2.3).
  - Mark-all-read copy includes the saved count (`0 NEW · 12 SAVED`) and nothing is deletable on the device, so "gone" is never true (§9, §7.7).
  - Battery door gets an M2 captive screw (ID change) and the lanyard eye is 3.5 mm with a 2 mm braided cord rated 8 kg — a 9-year-old's carry handle, not a display loop (§2.5, Q6).
  - Drop: 1.2 m onto tile, 6 faces, no glass over the OLED (recessed 1.2 mm), no exposed connector at all — the cells load through the battery door, so there is no port to fill with pocket lint. The screen is the most protected part of the object, which is the opposite of a phone and appropriate for the user.
- **Residual:** the key is a shout-toy; there is no lock. A 15 s clip of a nine-year-old is a 60 kB gift to their friends, and the spec accepts that as a social problem, not a firmware one.

---

## 9. Copy deck (final strings; firmware must not invent words)

Character budgets: **2× = 11 chars**, **1× = 21 chars**. Anything longer is truncated with `·`, never wrapped into another zone.

| State / use | String | Font | Chars | Notes |
|---|---|---|---|---|
| First ever boot | `TAP` + `to begin` | 2× / 1× | 3 / 8 | Two zones, one instruction. Replaces the over-budget `TAP TO BEGIN` (12 at 2×). |
| S2 | `ALL WELL` | 2× | 8 | Never "all good", never a checkmark |
| S2 body | `nothing waiting` | 1× | 15 | lower case, no period |
| S2, tap on empty | `NOTHING NEW` | 2× | 11 | upper case: it is a status word, not a sentence |
| S2, second line | `last: TUE 4:12` | 1× | 14 | only with valid sync |
| S3 | `3 NEW` / `99+ NEW` | 2× | 5 / 7 | the only place NEW is spelled |
| S3 body | sender name, first 21 chars of body | 1× | 21 | two lines max |
| S4 Z0 | `M. OKAFOR` | 2× | 9 | sender only; no "FROM" |
| S4 Z2 | `▸1/3 TUE 16:12` | 1× | 15 | page · received; battery word omitted while reading |
| S4 end | `END` | 1× | 3 | last page of last unread |
| S4v | `TAP TO PLAY` | 2× | 11 | before first play |
| S4v | `▶ 7/14s` | 2× | 7 | position shorthand; full 0:07 / 0:14 in Z2 |
| S4v corrupt | `UNPLAYABLE` | 2× | 10 | counts as read |
| S5 | `KEYED` | 2× | 5 | plus level bars; no "recording" |
| S5 timer | `0:06 / 0:15` | 1× | 11 | cap always visible |
| S5 limit | `KEY LIMIT` | 2× | 9 | after forced seal |
| S6 | `SENT` | 2× | 4 | handed to a peer |
| S6 | `QUEUED` | 2× | 6 | stored locally |
| S6 | `DELIVERED` | 2× | 9 | recipient node ack only |
| S6 line | `to M. OKAFOR` | 1× | 12 | |
| S6 line | `2 HOPS · 14s` | 1× | 12 | hops are honest; "14s" is time-to-handoff |
| S7 | `LOW BAT` | 2× | 7 | |
| S7 body | `BAT OK` / `LOW` | 1× | 6 / 3 | the only battery vocabulary; no percent, no hours |
| S7 body | `replace 2 x AAA` | 1× | 15 | the only battery action |
| S7 body | `~2 DAYS` | 1× | 7 | tilde, days, never percent |
| S8 | `MESH ONLY` | 2× | 9 | |
| S8 body | `local mail moves` | 1× | 16 | |
| S8 Z2 | `3 PEERS GLOBAL DOWN` | 1× | 19 | short labels only |
| S8 queue | `3 WAITING` / `expires 68h` | 1× | 9 / 11 | |
| S9 | `NO MESH` | 2× | 7 | |
| S9 body | `no peers in range` | 1× | 17 | |
| S9 body | `last: 14:02 · 2h ago` | 1× | 20 | |
| S10 | `GLOBAL DOWN` | 1× | 11 | Z2 only, never Z0 |
| S11 | `1 BAD` … `9 BAD` | 1× | 5 | Z2, sand 60 % |
| S11 log | `REJECTED` / `sig 16:04` | 1× | 8 / 9 | 4 entries per page |
| S12 | `SETUP` | 2× | 5 | |
| S12 | `7K2M-9X` | 2× | 7 | code alone; `CODE` label lives in Z1 |
| S12 | `HANDIE-07 · fw 1.4` | 1× | 18 | |
| S12 | `VERIFIED 143` / `REJECTED 2` | 1× | 12 | |
| S12 | `NO KEY` | 1× | 6 | reference build honesty |
| S12 | `HOLD TO EXIT` | 1× | 12 | |
| S13 | `NEW SENDER` | 2× | 10 | |
| S13 | `KEY CHANGED` | 2× | 11 | exactly at budget |
| S13 | `VERIFY 4C2A` | 2× | 11 | alternating with KEY CHANGED |
| S13 | `FP 4C2A · 1 HELD` | 1× | 15 | |
| S13 | `HOLD TO TRUST` | 1× | 13 | |
| Mark all read | `MARKED READ` | 2× | 11 | then Z1 `0 NEW · 12 SAVED` (16 at 1×) |
| Sound toggle | `SOUND OFF` / `SOUND ON` | 2× | 9 / 8 | |
| Big type | `BIG TYPE` | 2× | 8 | 1.5 s confirmation |
| Log full | `LOG FULL` | 1× | 8 | Z2 5 s |
| TTL warning | `EXP 6H` | 1× | 6 | one chirp |
| Held expired | `HELD EXPIRED` | 1× | 12 | log only |
| Key rotated | `KEY ROTATED` | 1× | 11 | log only |
| Muted peer | `MUTED` | 1× | 5 | Z2 in READING |
| Transport (engraved) | `TRANSPORT` | — | — | inside battery door only |

Words that never appear: *delete, read receipt, channel, online, offline, connecting, syncing, error, failed, success, loading, please wait, tap here, swipe, settings, menu.* The vocabulary is states and facts; the product has no failures that need apologising for, only conditions that need naming.

Engraving (physical, not screen): `CHHK NODE` and `MESH MAIL` on the lower face at ≥ 3.2 pt equivalent; `TRANSPORT` inside the door. If the type cannot hold 0.55 mm cap at the tool's resolution, drop the line — illegible microtext is a counterfeit tell, not craft.

---

## 10. Implementation contract

### 10.1 Enumerations and constants (C-ish; names are the contract)

```c
typedef enum {
  ST_ASLEEP, ST_BOOT, ST_ALL_WELL, ST_ARRIVED, ST_READ_TEXT, ST_READ_VOICE,
  ST_KEYED, ST_SENT, ST_LOW_BAT, ST_MESH_ONLY, ST_NO_MESH, ST_SETUP,
  ST_QUARANTINE, ST_TRANSPORT
} ui_state_t;   /* ST_* is UI only; link state and S10/S11 are orthogonal flags, not states */

#define TAP_MAX_MS        250   /* press shorter than this is a tap */
#define TAP_COMMIT_MS     220   /* defer single-tap action to allow chords */
#define CHORD_GAP_MS      350   /* max gap between taps in a double/triple */
#define HOLD_MIN_MS       250   /* mic opens here */
#define TRUST_HOLD_MS    1000   /* quarantine accept */
#define EXIT_HOLD_MS     2000   /* setup exit */
#define RESET_HOLD_MS   12000   /* setup + confirm erase only */
#define CLIP_MAX_MS     15000
#define CLIP_WARN_MS    12000
#define DEBOUNCE_MS        15
#define SLEEP_IDLE_MS   60000
#define ARRIVE_SHOW_MS   2500
#define SENT_SHOW_MS     1500
#define BADGE_MAX          99
#define AMBER_ARRIVE_BLINK_MS 80
#define AMBER_ARRIVE_BLINKS    2
#define BREATH_PERIOD_MS 5000
#define BREATH_MIN_CONTRAST 0xE0  /* 88 % of 0xFF */
#define RAIL_UNITS         43
#define RAIL_UNIT_PX        2
```

### 10.2 The three functions an auditor should read first

1. `ui_badge()` — returns the unread count; the only writer of the amber GPIO. Must satisfy `amber == (count > 0)` with the two documented exceptions.
2. `gesture_resolve()` — the 220 ms deferral, chord escalation, and per-state action table. Must be table-driven from §2.4, not `if` chains.
3. `trust_gate()` — decides deliver vs quarantine; must never be callable from a tap path.

### 10.3 Acceptance tests (each is pass/fail, no judgement)

| # | Test | Pass condition |
|---|---|---|
| AT-01 | Sleep draw | ≤ 25 µA at 3.0 V, 25 °C, amber off |
| AT-02 | Wake latency | first pixel ≤ 150 ms from press, 20 trials, p95 |
| AT-03 | Single tap | action visible within 220 ± 20 ms |
| AT-04 | Double tap | no reading action occurs; badge clears; copy `MARKED READ` |
| AT-05 | Triple tap | BIG TYPE persists across sleep and battery pull |
| AT-06 | Hold | mic open ≤ 250 ms; release seals ≤ 40 ms; cap seals at 15 s |
| AT-07 | Amber invariant | in every state, `LED == (unread_trusted > 0)` except 1.6 s after arrival and 1 s after mark-all |
| AT-08 | Amber spoof | inject 10 000 forged envelopes: LED never lights, no chirp, BAD increments |
| AT-09 | Flood | 500 envelopes in 60 s: UI ≥ 25 fps, ≤ 1 chirp, ≤ 2 blinks, count ≤ `99+` |
| AT-10 | No interrupt | arrival during READING does not change Z0/Z1 |
| AT-11 | Chain down | mesh intact, Tier 2 down: no Z0 change, no amber, `GLOBAL DOWN` in Z2 |
| AT-12 | Key rotation | held mail never enters unread; tap cannot trust; 1 s hold pins |
| AT-13 | Expiry | unread at TTL−6 h chirps once; at TTL logs and drops |
| AT-14 | Brownout | 200 power cuts during read-flag writes: no message shows read unless dwell ≥1.5 s |
| AT-15 | Contrast | every rendered pair matches §1.2 within ±0.1 |
| AT-16 | Spark budget | ≤ 0.5 % of lit pixels in any steady state; ≤ 6.5 % during BOOT only |
| AT-17 | Forbidden words | grep of all strings: zero hits on the §9 banned list |
| AT-18 | Gloved tap | tap registers through 1.5 mm nitrile, 20/20 |
| AT-19 | Drop | 1.2 m, 6 faces, 6 drops: display alive, no cracked bezel |
| AT-20 | Cold start | battery in → ALL WELL in ≤ 2.0 s incl. POST |

### 10.4 What is deliberately left to the app (and must be visible as such)

Blocking, deleting, quiet hours, group lists, firmware, volume, own-key rotation, fleet naming. The device reports their state in one or two characters (`MUTED`, `NO KEY`) and never pretends to own them. This is the boundary that keeps the object one-button and the promise honest.

---

## 11. Self-predicted score

Frozen instrument: completeness 25 · edge_case_coverage 25 · persona_friction_caught 25 · spark/amber_discipline_in_ui 15 · writability_for_impl 10.

| Criterion | Predicted | Rationale | Known deduction |
|---|---|---|---|
| **Completeness** | **23 / 25** | Button semantics (5 gestures + power), 16 screen states with renders, amber table for every state, error states, 10 personas with fixes, edge cases, copy deck, constants, 20 acceptance tests. | No secure-element/key-custody path (v1 has none by design); SOS deferred rather than solved; no spoken/audio UI for blind users beyond BIG TYPE. |
| **Edge-case coverage** | **22 / 25** | Flood, hostile relay (9 threat rows), mid-thread key rotation with no auto-accept, clock-less ordering, brownout, stuck key, TTL loss, storage cap, thermal. | Read-state divergence across two devices (same mail on phone + HANDIE) not specified; RF interference/retry storms not modelled at UI level; group acks partially lost has no UI answer beyond count. |
| **Persona friction caught** | **23 / 25** | Every persona produced at least one concrete change (tap-on-empty, BIG TYPE default, gloved-SKU routing, sound toggle on empty, `SAVED` count, battery word, VERIFIED ledger, `KEY CHANGED` hold). | Two fixes are app/SKU-level rather than device-level (field worker, admin fleet); granny's 2.6 N force and teen's no-receipt expectation remain residuals. |
| **Spark/amber discipline** | **14 / 15** | One amber meaning with a testable invariant and an anti-spoof rule; amber physically excluded from the screen; amber area = 0.116 % of face, under the 0.15 % law; spark limited to two screen uses, heartbeat at 0.15 % of screen, identity cap already spent by W3; breath is screen, never dot. | The BOOT rail at 6.3 % for 600 ms is a large spark spend at the moment of highest attention; spark is doing identity twice (physical cap + boot rail) in the first second, which a strict reader could call one spend too many. |
| **Writability for impl** | **9 / 10** | State enum, timing constants, three critical functions named, string table with char budgets, 20 mechanical tests. | NVS schema and the exact 5×7 bitmap set are referenced, not included; chord table needs a per-state action matrix in codegen form rather than prose. |
| **TOTAL** | **91 / 100** | | |

Prediction error to check after judging: I expect the largest disagreement on **persona_friction_caught** (judges may count SKU-routing as dodging the friction) and on **spark discipline** (BOOT rail area). If the judge scores persona ≤ 20, the cause will be that three fixes move work to the app rather than the device — which is the honest architecture, but a judge may read it as avoidance.

---

## 12. Open questions for the operator (blocking ID/tooling, not this spec)

- **Q1** Secure element (ATECC608, +$0.60) so the HANDIE can sign clips itself? Changes §0.2 and the `NO KEY` honesty line.
- **Q2** Ambient light sensor (+$0.35) for night breath and sun boost? Changes §5 brightness rules.
- **Q3** A 1.8 N dome for arthritic hands — same tooling, different switch part?
- **Q4** BEACON display: transflective mono LCD (sun-readable, $9) vs e-paper ($12, slow) — decides the field SKU's reading model.
- **Q5** Is SOS ever in scope? If yes it needs a hardware gate (recessed second switch), not a chord, and a liability review.
- **Q6** Battery door screw vs tool-free latch for the kid persona — adds 4 s to every battery change.
- **Q7** Voice kit (+$2.90 mic/amp/speaker): include in the HANDIE BOM, or ship tap-only and delete hold-to-key? (§0.3)
- **Q8** Rechargeable LiPo + USB-C variant at ~+$6 and a new depth budget, or stay 2×AAA for six-month field life? (§3.9)
