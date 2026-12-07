# ROUND2-BRIEF.md

**CHHK Brand Sprint, Round 2. Creative Director: Claude Opus 5.5. Date: 2026-12-07.**

> **Note on the qwen4 question:** I have no verified creative-bench data for a model called "qwen4," and I won't put an invented ranking into this sprint. Before you dispatch any further research waves, pull the current leaderboard for the benchmark you trust and record the rank and date in `study/MODELS.md`.

---

## 0. Calibration fact the round-1 summary missed

The frozen ACCEPT rule is **total ≥ 55 AND no criterion < 2**. By that rule, **no round-1 artifact was accepted**:

| Artifact | Total | Floor breaches | Band (by frozen rule) |
|---|---|---|---|
| lane1-field-card | 59.2 | type 1, device 1 | REVISE |
| lane4-hero | 68.8 | device 0, button 1 | REVISE (round winner on points) |
| lane5-system-sheet | 53.2 | device 1 | REVISE |
| lane2-512 | 51.0 | motion 0, device 0 | REVISE |
| lane5-mark-idle | 25.5 | six criteria < 2 | PARK |
| lane3-wide | n/a | juror parse fail | unscored |

**Structural consequence.** Device hierarchy (w12) and motion truth (w12) apply to every artifact. A bare mark or a bare texture therefore cannot reach ACCEPT.

**CD ruling.** Do not amend the rubric mid-sprint, because that would be goalpost-moving after seeing work. ACCEPT is earned at the **system** level: the keeper hero (4a) and the lane-5 system sheet (4b) both carry device context. Bare marks and posters are scored as **diagnostics** with in-scope floors, defined per item below.

- **Open decision D1 (operator):** whether to record a scoped-artifact clause in git. My recommendation is no.

---

## 1. Verdict on Round 1

### Lane 1: field card (Morse texture leads)
- **What it is:** a 43-unit strip at full width over a 1204×448 halftone field on the same 43-column registration. The grille ribs decode as C·H·H·K, with exactly 2 dot classes (r 4.5 / 13.5) and 1 amber.
- **Strength:** this is the truest idea in the sprint. The texture *is* the signal, verifiable by eye and by machine ("protocol receipt").
- **Failure:** it literally ships Helvetica and Menlo, which explains type discipline 1.
- **Open item:** the weak H zone at thumbnail is the call sign's real rhythm. Do not fix it by cheating.

### Lane 2: walkie with cursive flag
**Verdict: the wrong story.** A grille-forward walkie icon re-tells the exact v1 error the operator corrected: CHHK is a screen-led mailbox, not a voice appliance. Beyond that:
- Separate flag fill, 5 speaker slats and a PTT tab break the one-path/zero-lift rule (rule 3, M10).
- The juror named the script "hand-drawn" while also passing G1, which is self-contradictory.
- The audit was never run, and the self-score was 21.

### Lane 3: halftone mic
- **What it is:** a 45° lattice with barrel-bowed ribs, milled slots, a port collar, and 34 displaced node dots on a seeded curve. This is the most purely *beautiful* abstract piece.
- **Contradiction:** the self-report claims two classes at 1:3, but the audit measured **3 classes, r 1.04–5.35** (a ratio of about 5.1, not 3). The node dots or the rail introduced a third size, which breaks rule 6.
- **Open items:** the rail is not decodable at poster scale, and the juror harness failed three times.
- **Status:** one revise from done.

### Lane 4: dot plane (KEEPER)
- **What it is:** a 36×23 grid with 3 quantized states (1.7/4.0/6.0), radial wavefront, 1/r decay with 40% floor, 97.8% at rest, and a single amber peak.
- **Signature move:** "the wavefront writes the call sign."
- **Gaps:**
  - The hero writes only **C·H·H**; K is relegated to the keyframe strip, which is a G2 truthfulness gap in the hero itself.
  - There is no device (0) and no type.
  - The audit fails because of script bugs, not artifact bugs.

### Lane 5: PTT button as mark
- **Strength:** engineering is excellent (bisection-solved 0.2237 radius, true normal-offset rim, 21px hinting at a 2.00px rim and 17% mid-tone).
- **Why the bare mark scored 25.5:** it is a mute rounded rectangle that carries **zero signal**.
- **Rule conflicts:**
  - The font-free "C-ring" wordmark violates rule 7 (Switzer 700 outlines).
  - The Ø38 physical part contradicts the operator's v2 spec of **one 18mm PTT**.
  - 14 amber uses on the sheet is ledger chaos.

### Which direction carries the brand
**Lane 4 carries the world** (hero and motion). **Lane 5 carries the mark**, once the mark itself transmits.

The system sentence is: *the button sends, the field carries.*
- Lane 1 becomes the print/skin direction.
- Lane 3 becomes a supporting texture and poster.
- Lane 2 is parked (see 3d).

### What the keeper must consolidate
1. The complete call sign in the hero.
2. The device in context, screen-led.
3. The lane-5 PTT rendered on that device as the mark at 1:1.
4. Lane 1's 43-column registration and receipt metadata.
5. Lane 5's sheet structure.
6. Type set per rule 7.

---

## 2. Shared engineering directives (apply to all items)

- **Single device module.** Create `engine/device.py` (or `.js`) as the parametric 2D front elevation.
  - It reads `strand-E/enclosure/params` for OLED origin, PTT centre, LED and mic positions. Workers do not invent positions.
  - The keeper, the lane-5 sheet and lane 1 all import it. Nobody redraws the device.
- **Single mark module.** Create `engine/ptt_mark.py`, the lane-5 engine. The device's PTT is rendered by this module.
- **Receipt metadata (from lane 1).** Every SVG embeds `<metadata>` containing `seed`, `params`, `unit_ms=60`, `units=43`, `decode="CHHK"` and `engine_sha`. The audit asserts that it is present.
- **Amber ledger.** Every amber element carries `data-amber="led|waiting|peak"`.
  - Any untagged amber fails the audit.
  - Any amber with a tag outside that set fails.
- **Determinism (G1).** For every artifact, render seed *s* twice and confirm byte-identical output. Render seed *s+1* and confirm it differs and still passes the audit.
- **Decoder.** Add `audit/decode.py`. It rasterizes at a given width, samples the call-sign row or rail, and returns a string. "CHHK" is required wherever stated.
- **Dependencies.** Add `fonttools` to `requirements.txt` (pinned) and install it in the sprint venv. This unblocks lane 4's audit.
- **Fontshare.** Switzer is read locally from unmodified woff2 at build time and emitted as outlines. The woff2 files are never committed (G4).

---

## 3. Work items

### 3a. CONSOLIDATE LANE 4 (keeper)

**Target artifacts:**
- `lanes/lane4/hero-v2.svg`, still frame, 2400×1720
- `lanes/lane4/hero-v2.html`, the deterministic animation renderer
- `lanes/lane4/keeper-sheet.svg`

**Canvas and device**
- Device front elevation height is 1032px (60.0% of 1720, inside the 58–64% hero band). The width follows at 52/88 → 610px.
- Place the device at x 1600–2210, vertically centred (top 344).
- The OLED is 128×64 at **2× integer scale = 256×128px**, which is 256/610 = **42.0%** of face width (G3).
- The PTT is 18mm, about 211px (34.6%W), rendered by `ptt_mark.py`.
- Face features are capped at 5: OLED, PTT, LED, mic-hole pair, engraved wordmark. The audit counts them.
- Contact shadow is projected from the 15mm depth footprint, per strand D.

**Grid**
- Pitch 32px, giving 75 columns × 53 rows with dot centres at 16 + 32k.
- Mask every dot within 32px of the device silhouette or its shadow.
- State radii scale lane 4's ratios to pitch: rest 1.24, excited 2.91, peak 4.36 (the r/p ratios of lane 4).
- Exactly 3 classes.

**Call-sign row (lane 1's registration)**
- The row occupies columns 6–48 (43 columns, one unit per column). Column 48's centre (1552) clears the device by at least one pitch.
- The row's y equals the centre of the OLED Morse rail (OLED rows 24–28, centre row 26 → device_top + oled_y + 52px). Offset the grid vertically so that a row centre lands exactly there.
- The result is that **the transmission exits the screen and continues across the field.**
- **Read order:** C at column 6 (sent first, so it has travelled furthest), K at column 48. This keeps left-to-right reading and is physically true.
- All 23 on-units must sit at excited or peak state. Decay is allowed to affect the halo rows only.
- Exactly one amber peak.

**Ink**
- Dot ink is L* ≥ 20.
- OLED glass is L* ≤ 6 and is the only element below L* 8.
- Face tone steps are ≥ 8/15/5 L*.

**Type**
- Lockup at lower-left: **CHHK in Switzer 700 outlines**, cap height 48px.
- The Morse strip sits above it, locked to the 2.795em ink width, with dot height = 0.235 × cap and the strip bottom-aligned to the baseline (rule 7).
- The receipt line (seed / unit / decode) is set in **Geist Mono** at 12px, bottom-right of the field.
- No other faces.

**Motion (`hero-v2.html`, 14,000ms loop, frame-exact, no easing anywhere)**

| Act | Time (ms) | What happens |
|---|---|---|
| A. RECEIVE | 0–4000 | Idle breath, one 4000ms sine period (15/min). The wordmark is frozen. |
| | 4000–4720 | 3 field nodes at least 380px apart light in sequence toward the device, 240ms per hop, LINEAR. |
| | 4720 | LED goes amber. |
| | 4810 | OLED shows "2 WAITING" (+90ms). The digit clicks in 3 frames with no tween. |
| B. VOICE | 6000–10000 | The PTT steps to its pressed state in 1 frame. OLED hint reads "HOLD · TALK". On release, the outbound path runs 3 hops at 240ms. |
| C. MORSE TAP | 10000–12580 | PTT taps C·H·H·K at 60ms per unit (20wpm). Each unit enters at column 48 and the row shifts left one column per 60ms, linearly. The OLED rail fills in sync. |
| | 12580–14000 | Hold. The final frame equals `hero-v2.svg`. |

- Dot state switches are 1 frame, each with a phase offset of hash(seed, i, j) × 0.15 × 60ms.

**OLED 128×64 zone map** (CD decision, flagged for strand-D review)

| Rows | Use |
|---|---|
| 0–31 | The v1 zone map, verbatim |
| 32–47 | Affordance hint: Geist Mono, cap ≥ 10px, stroke ≥ 2px at 1× |
| 48–63 | Blank |

- Never spell "new."
- Four grey levels.

**Keeper sheet (lane 5's structure), `keeper-sheet.svg` sections:**
1. Hero.
2. 8-panel keyframe strip on 43 columns.
3. The three quantized states with radii.
4. Motion timing table.
5. Device in context, inline at 36% of sheet height.
6. Three send layers (Acts A/B/C as stills).
7. Palette, type and amber ledger.
8. Receipt.

**Acceptance (all must pass)**
- G1–G5 all PASS (G3 and G5 are now in scope).
- Audit:
  - dot classes = 3 at r/p {0.039, 0.091, 0.136} ±2%
  - rest share ≥ 97.0% of unmasked dots
  - amber_uses ≤ 2, tagged `peak` and `led`
  - font outlines: Switzer only in the lockup; Geist Mono only in the receipt; `font_families` contains Geist only
- `decode.py` on the call-sign row:
  - at 2400w: "CHHK"
  - at 512w: "CHHK"
  - on the OLED rail: "CHHK"
- Face features ≤ 5. OLED/face = 0.42 ± 0.01. Device height / canvas = 0.60 ± 0.01.
- `hero-v2.html` frame log: unit interval 60ms ±1, hop 240ms ±1, LED→OLED 90ms ±1, breath period 4000ms ±10, zero eased tweens. Grep the source for `ease` and `cubic-bezier`; the expected count is 0.
- Fix the lane-4 audit bugs (strip decode, strip amber detection). The audit must pass on round-1 `hero-dotplane.svg`, except for the known K omission, before it is run on v2.

**Risk to watch.** The device can steal the eye and drop signal hierarchy to 3. The mitigation is the rail-to-row alignment above. The juror must confirm that the eye path is OLED rail → field row.

---

### 3b. REVISE LANE 5 (PTT button as mark)

**Direction chosen: THE RIM TRANSMITS.**
- **Rejected:** the amber dot (it is an event, so it can never live in the idle mark) and the C-ring letterform (it is a third type voice and breaks rule 7).
- **Kept:** the live lip, made literal. The rim *is* the call sign. The permanent mark carries the transmission. At a glance it is a button; at reading distance it is C·H·H·K.

**Geometry** (in `engine/ptt_mark.py`, preserving the existing solver)
- Outer squircle with radius 0.2237 × min. Face 0.82h, rim 0.09h. Two values only.
- The rim centreline (perimeter *P*) is divided into **50 units**: 43 for CHHK plus the 7-unit word gap needed for a closed loop. Unit length:

$$u = P/50$$

- The word gap is centred at 12 o'clock; this is unit 0. The sequence then runs clockwise C·H·H·K: on-segments are 1u or 3u long, with gaps of 1u and 3u.
- Segment ends are cut perpendicular to the centreline, with no round caps and no taper.
- 23 on-units.
- **Two-tier fallback** (rule 4, same breakpoint as the system): below 64px the rim is solid, keeping the existing hinted 2.00px at 21px. At 64px and above it is segmented (*u* ≈ 4.2px at 64, which satisfies the ≥ 2px stroke floor).

**States**

| State | Rim | Face | Amber |
|---|---|---|---|
| Idle | Ink segments | Paper | None |
| Waiting | As idle | As idle | Dot 0.10h at (0.78w, 0.22h), the only amber |
| Pressed | Fully solid ink (the lip closes) | Inset by 0.03h | None |
| Transmitting | Segments step to teal clockwise at 60ms/unit, 1-frame steps | As idle | None |

**Kill list**
- The C-ring wordmark → replace with **Switzer 700 outlines** plus the rule-7 strip.
- The Ø38 part → **18mm squircle cap**: radius 0.2237 × 18 = 4.03mm, rim 1.62mm. Morse grooves engraved 0.4mm deep on the rim; 2mm index notch at unit 0 (12 o'clock).
  - Test print: 0.4mm nozzle, 0.2mm layer.
  - Pass condition: all 23 segments are distinct by eye at 30cm.

**Amber dither rail ruling: KILL IT.**
1. A persistent rail is amber as *state*, which breaks rule 6 ("amber = event") and caps palette at 1.
2. The OLED is a monochrome module, so an amber rail on-screen is physically counterfeit (rule 9). Do not reach for the yellow/blue dual-colour module either: blue is off-palette.
3. Animated dither risks the 1px-scroll flash hazard, which is on the rejected list.

Amber therefore lives in exactly three places: the physical LED, the 0.10h waiting dot, and the dot-plane peak.

**Files**
- `lanes/lane5/mark_idle_512.svg`
- `lanes/lane5/mark_states.svg`
- `lanes/lane5/system_sheet-v2.svg`
- `lanes/lane5/ptt_cap_18mm.scad` (parametric, zero supports)
- `lanes/lane5/README.md`
- `lanes/lane5/audit.json`

**Sheet v2 sections:**
1. Bare mark at 512.
2. Four states.
3. Ladder at 21/48/96/512, with the tier switch annotated at 64.
4. Switzer lockup.
5. Device in context, inline at 36%, imported from `device.py`.
6. Three send layers as rim states: RECEIVE = waiting dot, HOLD = closed lip, TAP = segments echo dot/dash.
7. 18mm part at 1:1 with the index notch.
8. Amber ledger.

**Acceptance**
- `decode.py` on the rim of `mark_idle_512` (sampled clockwise from 12 o'clock): "CHHK".
- On-units = 23 and units = 50, with ±0.5% length error per unit.
- At 21px: rim 2.00px ±0.05, mid-tone < 35%, and no segmentation present.
- The 512 render shows nothing absent at 96 except segment-count resolution. The juror checks "nothing new appears."
- Amber: `mark_idle` = 0; sheet ≤ 6, all tagged `waiting` or `led`.
- `font_families` on the sheet = Geist only; the wordmark is outlines.
- The cap is 18.0mm in the `.scad` params; the face/rim ratio is unchanged.
- **Diagnostic target** (bare mark): juror ≥ 50, with button_as_mark = 4, signal ≥ 3, scale ≥ 3, swagger citing "the rim transmits."
- **ACCEPT target** (sheet v2): ≥ 55 and every criterion ≥ 2.

---

### 3c. LANE 3: unblock (small)

1. **Third dot class.**
   - Classes must be exactly {r, 3r}, with a radius ratio of 3.00 ±0.05.
   - Node dots reuse the 3r class and are displaced in *position only*.
   - Rail marks use the lattice cell classes, not new sizes.
2. **Rail decodability at poster scale.**
   - Render at 1920w.
   - Rail unit ≥ 6px, dash = 3.00u, gaps 1u/3u.
   - The 15 marks must decode to "CHHK" via `decode.py` at 1920w and at 960w.
3. **Missing items:**
   - `audit.json`
   - `README.md` (params, seed, what decodes where)
   - second-seed check (G1)
   - a final visual verification PNG at 1600w
4. **Juror harness.** Feed a 1600w PNG plus `audit.json`, not raw SVG. Require JSON-only output validated against the schema. On parse fail, retry once with "output only the JSON object"; on a second fail, log and escalate rather than looping.

**Acceptance**
- `dot_size_classes == 2`
- decode "CHHK" at both widths
- ink coverage 15–25%
- determinism PASS
- the juror returns valid JSON
- diagnostic target ≥ 48

No device panel is added; lane 3's destination is poster and supporting texture.

---

### 3d. LANE 2: PARK

**Decision.** The cursive merge itself is fixable at 512 (the flag hoist is about 66px). The *lane* is fundamentally wrong for three reasons:
1. It depicts a voice appliance, which contradicts the screen-led v2 correction.
2. Its multiple paths violate the single-stroke rule.
3. Cursive is a third type voice, against rule 7 ("nothing crosses tiers").

There is one further problem: below 64px the flag is about 8px tall and carries a 4-letter script, which is illegible by construction.

**Directive**
- Archive `lanes/lane2/` with a README listing these four failure reasons and the seed/params for reproducibility.
- No further iterations.
- **M10 is marked PARKED-by-CD and needs operator sign-off.**

**Revival spec** (only if the operator overrides):
- Rebuild as one open path (body + antenna + flag outline) with zero lifts and no slats or tab.
- Generate the script from a stroke-primitive pen model (arcs, loops and hooks with seeded parameters), not from bezier control points.
- Require c-aperture ≥ 0.35 × x-height and minimum skeleton clearance between glyphs ≥ 1.0 × stroke width.
- One iteration cap.

---

### 3e. LANE 1: stands alone as the PRINT/SKIN direction

**Ruling.** It already fed the keeper through the 43-column registration and the receipt metadata. It does not merge further. Its home is print and physical skin:
- the field card
- the packaging insert
- the **battery-door engraving**: the 43-unit strip, back face, outside the 5-feature face budget

**Fixes**
- **Type:** Helvetica/Menlo → Switzer 700 outlines for the name and Geist Mono for data.
- **Display name:** cap height = strip_dot_height / 0.235. This replaces the documented 3-unit deviation; rule 7 wins.
- **Device panel:** add one inline device panel at 34–38% of card height, back elevation imported from `device.py`, showing the engraved battery door. This lifts device hierarchy to ≥ 2.
- **H zone:** leave the light H zone as it is. Do not enlarge H dots, because that would create a third size.

**Acceptance**
- `font_families` contains no Helvetica or Menlo.
- dot classes = 2; amber = 1, tagged.
- the strip decodes "CHHK" at 1400w and 700w.
- determinism PASS.
- target ≥ 55 with all criteria ≥ 2, giving ACCEPT.

---

## 4. Score predictions (honest)

| Artifact | Predicted | Range | Band | Main risk |
|---|---|---|---|---|
| Keeper hero-v2 (+ html demo) | 80 | 74–87 | ACCEPT | Device steals eye; signal drops to 3 |
| Lane 5 system_sheet-v2 | 70 | 64–78 | ACCEPT | Juror under-reads the rim at sheet scale |
| Lane 5 mark_idle_512 (diagnostic) | 54 | 48–58 | REVISE by floor (device 0 structural) | Segmented rim reads "dashed border" rather than signal |
| Lane 1 field-card-v2 | 65 | 60–69 | ACCEPT | Device panel scored 1 if too small |
| Lane 3 wide-v2 (diagnostic) | 50 | 44–55 | REVISE by floor | Motion and device 0 structural |
| Lane 2 | parked | n/a | PARK | n/a |

The keeper prediction is computed as 15 + 15 + 7.5 + 9 + 9 + 5 + 7.5 + 6 + 3.75 + 5 = 82.75, discounted for juror variance.

---

## 5. Non-negotiables (workers cannot cross)

1. **G1 Generative:** every element comes from a seeded parametric engine in the repo. No hand-placed beziers. Same seed means a byte-identical file.
2. **G2 Morse truth:** every mark decodes to C·H·H·K at 1:3:1:3:7. No decorative dashes. The hero writes all four letters.
3. **G3 Screen-led:** OLED ≥ 40% of face width (target 42%). Portrait 52×88×15mm. Voice is demoted to 3 edge slots and 2 mic holes. No face grille.
4. **G4 Licence:** Fontshare is never committed, subset or converted as a file. The wordmark ships as outlines. The repo contains Geist OFL only.
5. **G5 Clarity:** one glance answers "what does the button do." The three layers must be legible, and the OLED hint zone states the gesture.
6. **No keyboard, ever.** The node is the mailbox; drafting lives on companions (chhk-mcp, CLI).
7. **Voice is a gesture:** hold PTT, speak, release = send. Morse = tap/hold. Receive = LED plus OLED.
8. **One physical PTT, 18mm,** in the thumb zone. It is the mark at 1:1.
9. **Amber is an event:** LED, waiting dot and peak dot only, and always tagged. No amber rails, fills or decoration.
10. **Dot sizes:** halftone uses 2; dot plane uses 3 quantized states. Never ramps or gradients.
11. **Motion physics:** 60ms/unit, 240ms/hop linear, LED→OLED +90ms, 3-frame digit clicks, 15 breaths/min, frozen wordmark. Zero easing where radio is linear.
12. **Device rendering:** 2D front or back elevation only. Integer OLED scaling. The screen is the darkest mass. Face features ≤ 5.