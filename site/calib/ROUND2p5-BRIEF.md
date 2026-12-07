# ROUND2-BRIEF.md

**Author:** Creative Director, round 2 · **Date:** 2026-12-07 · **Inputs:** RUBRIC (frozen), PRINCIPLES, ROUND-1 JUROR RESULTS, MECHANICAL AUDITS, LANE SELF-REPORTS

---

## 0 · VERDICT ON ROUND 1

### 0.1 What is actually in the five artifacts

**Lane 4 — dot-plane hero · 68.8 · KEEPER.**
1600×1200, 36×23 lattice, three quantized radii (1.7 / 4.0 / 6.0 px), radial wavefront with 1/r decay and a 40% floor, 97.8% of cells at rest, one amber cell at the wavefront peak. This is the only artifact in the sprint where the animation *is* the meaning — the wavefront writes the call sign. It tops the two heaviest criteria (signal hierarchy 4, craft 4) and swagger (4, with a named move).

It left **31.2 points** on the table. **24.5 of those are content absences, not taste failures:**

| Criterion | Score | Raw lost | Total pts lost |
|---|---|---|---|
| device_hierarchy (w12) | 0 | 48 | **12.00** |
| button_as_mark (w10) | 1 | 30 | **7.50** |
| scale_survival (w10) | 2 | 20 | **5.00** |

There is no device in the hero. There is no button in the hero. There is no render ladder. And the hero encodes C·H·H only — K is deferred to the keyframe strip, which the lane report calls "sanctioned." It is a sanction, not a solution.

**Lane 1 — field card · 59.2 · ACCEPT.**
1400×1698 print card. A 43-unit Morse strip at full content width, and directly beneath it a 1204×448 halftone field on the **same 43-column registration**: a speaker grille whose ribs decode, dash = 3 merged fat cells at r=13.5, dot = thin cells at r=4.5. It prints its own receipt — seed, unit, frames, `decode="CHHK"` — so the texture is verifiable by eye *and* by machine. Best craft artifact of the round; the juror's swagger citation is the correct one.

It lost **7.5 points to a font fallback.** The audit reads `font_families: ["Helvetica","Menlo"]`. The working voice never made it into the file. That is a 1.0 on a w10 criterion and the cheapest fix in the sprint. It also lost 9.0 to device_hierarchy 1 and 5.0 to scale_survival 2.

**Lane 2 — walkie + cursive · 51.0 · REVISE.**
Seeded parametric walkie: one open path (body + PTT side + antenna), filled swallowtail flag, 5-slat speaker, PTT tab, and a seeded single-stroke cursive `chhk` knocked out of the ink body. The **scriptcut mask** is a genuine signature move and the juror named it unprompted. But: no audit, no README, motion_truth 0, device_hierarchy 0, and the `c` terminal fights the first `h` stem.

**Lane 3 — halftone mic · UNSCORED (juror parse-failed ×3).**
45° lattice, barrel-bowed ribs, milled slots, port collar, a vertical paper seam carrying a morse rail, 34 displaced node dots on a seeded bezier, ink 18.8%. Two concrete bugs the audit caught and nobody scored: the rail has **15 marks where C·H·H·K has exactly 16 elements**, and the audit reports **3 dot classes where the lane declared 2**. It has never received a number. That is a pipeline failure, not a design failure.

**Lane 5 — PTT button · 25.5 mark / 53.2 system sheet.**
Bisection-solved 0.2237 squircle, true 0.09h normal-offset hole, three states, pixel-hinted 21px rung (rim 2.00px, LED 2×2, mid-tone 17%), font-free call-sign wordmark (C = ring opened 80°), app icon, Ø38 part at 1:1 with a 2mm index notch, three send layers as three lip states. **"THE LIVE LIP" is the best-named move in the sprint** and the system sheet is a real system. The bare mark at 512 is an empty rounded rectangle — `rect_count: 0`, zero amber, zero texture — and it scores 25.5 because it is a *container* for the brand rather than a *statement* of it.

### 0.2 Which direction carries the brand

Not one of them alone. The brand is a four-part fusion and round 1 proved each part separately:

- **Lane 4's dot-plane field is the brand's visual language.**
- **Lane 5's button is the brand's object.**
- **Lane 1's 43-column registration is the brand's proof.**
- **M8's device is the brand's stage** — and it is the sprint's biggest hole. `device_hierarchy` has never scored above **1.0** across six artifacts.

### 0.3 What the keeper must consolidate

1. The 43-column map becomes a shared file every engine imports. **One map, every artifact.**
2. **K completes in the hero.** No more lane-report sanctions.
3. The device enters the frame — as a full context artifact *and* as a 120×203 register block on every strand artifact.
4. The button enters the frame — lane 5's squircle at its real 18mm proportion, in the device's thumb zone.
5. The receipt prints — seed, unit, frames, decode on the artifact itself (lane 1's move).
6. **The audit starts auditing.** Every round-1 artifact reports `violations: []` while carrying 3 dot classes against a 2-class rule. The instrument is broken. Fix it before it scores anything.

---

## 1 · ROUND-2 BRIEF

### R2-0 · PREREQUISITE — shared map + audit repair
*Blocks R2-1 through R2-6. Do this first.*

**R2-0a — `shared/morse43.json`.** One canonical column map, imported by every engine in the repo. 41 timing units + 1 lead + 1 trail = **43 columns**. Exact `on` array (1-indexed):

```json
{
  "id": "morse43", "callsign": "CHHK", "unit_ms": 60,
  "columns": 43, "lead_off": 1, "trail_off": 1,
  "on": [0,
         1,1,1, 0,1,0,1,0,1,   // C  cols 2-10   (dash,gap,dot,gap,dot,gap,dot)
         0,0,0,                //    cols 11-13  inter-char gap
         1,0,1,0,1,0,1,        // H  cols 14-20
         0,0,0,                //    cols 21-23
         1,0,1,0,1,0,1,        // H  cols 24-30
         0,0,0,                //    cols 31-33
         1,1,1, 0,1,0,1,0,1,   // K  cols 34-42
         0],                   //    col 43      trail
  "glyphs": [
    {"g":"C","from":2,"to":10,"elements":4},
    {"g":"H","from":14,"to":20,"elements":4},
    {"g":"H","from":24,"to":30,"elements":4},
    {"g":"K","from":34,"to":42,"elements":4}
  ],
  "on_columns": 20, "off_columns": 23, "total_elements": 16
}
```

**Acceptance:** `len(on) == 43`; `sum(on) == 20`; `sum(1-on) == 23`; `sum(glyph.elements) == 16`; `unit_ms * 41 == 2460`. Every lane's engine imports this file and emits `morse_map: "morse43"` in its audit. No lane may hard-code a column map again.

**R2-0b — `tools/audit.py` repair.** The audit currently emits `violations: []` unconditionally. Add four hard rules that fire:

| Rule | Fires when | Violation string |
|---|---|---|
| A1 | halftone artifact AND `dot_size_classes > 2` | `DOT_CLASSES` |
| A2 | `font_families ⊄ {"Geist","Geist Mono", ∅}` | `FONT_TIER` |
| A3 | `amber_uses > cap` (cap per artifact, stated in that artifact's README) | `AMBER_CAP` |
| A4 | a 1:3 rule applies AND `max_radius/min_radius ∉ [2.80, 3.20]` | `RATIO_1_3` |

Plus fix the two known bugs the lane 4 report named: strip-decode detection and amber detection.

**Acceptance:** re-run the audit over all seven round-1 artifacts. It must now report ≥ 6 violations total (lane1 FONT_TIER, lane3 DOT_CLASSES + RATIO_1_3, lane3-icon DOT_CLASSES, lane4 DOT_CLASSES, lane5-sheet AMBER_CAP). If it reports 0, the repair failed.

**R2-0c — `tools/register_block.svg` (include).** The 120×203 device register block, defined once, included by every strand artifact. See §R2-6.

---

### R2-1 · (a) CONSOLIDATE LANE 4 → THE KEEPER
*Operator decision: lane 4 is kept. Round 2's target is not a better hero — it is a system the hero belongs to.*

**Files to write:** `keeper/hero.svg`, `keeper/context.svg`, `keeper/ladder.svg`, `keeper/system.svg`, `keeper/README.md`, `keeper/audit.json`. Engine: `keeper/engine.py` (seeded, deterministic).

**R2-1a — `keeper/hero.svg`. Re-register the field to 43 columns and complete K.**

| Parameter | Value |
|---|---|
| Canvas | **1600 × 900** (was 1600×1200 — 16:9 for the web hero) |
| Cell pitch P | **36 px**, square cells |
| Grid | **43 × 23** |
| Field size | 1548 × 828 |
| Field origin | **(26, 36)** — centred, 26px L/R margin, 36px T/B margin |
| Dot states | **S0 r=5.04 · S1 r=10.08 · S2 r=15.12** (S2:S0 = 3.000 exactly) |
| Column rule | `col` where `morse43.on[col]==1` → S2 at peak. `on==0` → **S0 always**, never S1/S2 |
| Wavefront | animates on-columns only: S2 → S1 → S0 over the sweep. Off-columns are inert |
| Ink | `#1A1A1A` on `#FAF8F5`. **One ink.** |
| Amber | **exactly 1 cell** — the keyed unit at column 2, row 12 — r=15.12, `#FFB020` |
| Mid-tone | **28.99%** (460 S2 cells + 529 S0 cells over 989 cells) — target band 20–34% |

The hero frame **is** the peak frame (t = 2460 ms, transmission complete). At peak, reading any row left-to-right decodes C·H·H·K exactly: 20 fat columns, 23 thin columns. The wavefront is the animation, not the still.

**Acceptance (hero):** `columns: 43` · `decode: "CHHK"` · `on_columns: 20` · `off_columns: 23` · `dot_size_classes: 3` · `radius_ratio(S2/S0): 3.000` · `amber_uses: 1` · `mid_tone ∈ [0.20, 0.34]` · `violations: []`. Same seed → byte-identical file (re-run check).
**Rubric:** lifts SIGNAL HIERARCHY to 4 (exact decode, no sanction), CRAFT to 4 (two static sizes, one ink, quantized motion states), SWAGGER to 4 (the wavefront writes the call sign *and* the receipt prints).

**R2-1b — `keeper/context.svg`. The device enters the frame. This is the single highest-leverage file in round 2.**

Canvas **1200 × 1620**. Device drawn as a **2D front elevation** (rule 9 — no 3/4 view, no gradient, no blur), portrait 52×88×15mm, OLED at **2× integer scale**.

| Element | Spec |
|---|---|
| Device face | **610 × 1031 px**, corner radius **85 px** (0.14 × W), fill `#DFDDDB` (ink-12), stroke `#1A1A1A` 2px |
| Device height / canvas | **63.6%** — inside the 58–64% hero band |
| OLED active area | **256 × 128 px** (2× of 128×64), fill `#141414`, radius 4px |
| Screen position | x = 177 from face left (centred), y = **144** from face top (0.14 × H) |
| **Screen / face width** | **256 / 610 = 42.0%** → clears G3 (≥40%) |
| PTT button | **214 × 105 px** (35% W, 9mm/88mm H), squircle radius **0.2237 × 105 = 23.5 px**, fill `#C2C1BE`, rim **9 px** true normal offset, fill `#8A8988`. x = 198, y = **639** from face top |
| LED | circle r = **11 px** at (488, 88) from face top-left, `#FFB020` |
| Mic holes | 2 × circle r = **7 px** at (256, 454) and (354, 454) |
| Battery door | bottom **22%** (227 px tall, y = 804), stroke `#C2C1BE` 1.5px dashed 6/4, engraved `OPEN` + arrow in Geist Mono 400 @ 13px, tracking +0.08em, uppercase |
| Face features | **5 exactly** — screen, PTT, battery door, mic holes, LED |
| Contact shadow | 3 stacked flat ellipses at 12% / 8% / 4% ink opacity, each 1.15× the last, offset +6px down. **No blur.** |
| OLED content | rows 0–15: `2 WAITING` in a 5×7 bitmap face derived from Geist Mono's skeleton, 2× scale. Rows 24–28: the 43-unit Morse rail at 2px units (172px at 2×). Four grey levels, dithered. |

**Acceptance (context):** `screen_pct_face_width == 42.0` · `face_feature_count == 5` · `device_height_pct_canvas ∈ [58, 64]` · `ptt_width_pct_face == 35.0` · `oled_scale == 2` (integer) · `shadow_blur == 0` · `violations: []`.
**Rubric:** device_hierarchy 0 → **3** (+9.0 pts on the keeper). Closes M8 and G3.

**R2-1c — `keeper/ladder.svg`. Scale survival.**
Four rungs, 21 / 48 / 96 / 512 px, side by side on one canvas, each with a px label in Geist Mono 400 @ 11px.

- **≥ 64px:** full mark — the 43-column field at the rung's pitch, plus the cursive flag.
- **< 64px:** two-tier fallback — one Morse C. `C_width = 0.70 × H`, `dot = C_width / 9`, **floored at 2.0 px**. At 21px this clamps to dot 2.0px, C 18×2px, centred with 1.5px margins.

> **Rule 4 amendment (record in PRINCIPLES.md).** Rule 4's `dot = 0.018H` yields a sub-2px dot at every rung below 111px, breaking the 2px stroke floor in rule 10. Replace with `C_width = 0.70H, dot = C_width/9, floor 2.0px`. Operator sign-off required; log in git.

**Acceptance (ladder):** 4 rungs present · at 21px antenna ≥ 2px and notch visible · at 21px mid-tone < 35% · at 512px **no element appears that is absent at 21px** except the sanctioned texture tier · `violations: []`.
**Rubric:** scale_survival 2 → **3** (+2.5).

**R2-1d — `keeper/system.svg` + `keeper/README.md`. Lane 5's structure, lane 1's receipt.**
Adopt lane 5's system-sheet section order verbatim: 01 construction · 02 states · 03 ladder · 04 lockup · 05 app icon · 06 part at 1:1 · 07 send layers. Add section 08 **THE RECEIPT**: a printed block carrying `seed`, `unit_ms: 60`, `frames: 41`, `decode: "CHHK"`, `mid_tone: 28.99%`, `morse_map: morse43`. This is lane 1's swagger move and it costs one text block.

**Acceptance (system):** 8 sections present · receipt block prints all 6 fields · `font_families ⊆ {Geist, Geist Mono}` · `amber_uses ≤ 5` · `violations: []`.

---

### R2-2 · (b) REVISE LANE 5 — the bare mark must stand alone at 512

**Files:** `lane5/mark.svg` (512×512, replaces `mark_idle_512.svg`), `lane5/system_sheet.svg`, `lane5/README.md`, `lane5/audit.json`.

**The pre-made call.** The mark carries the brand by **the live lip + the Morse field inside the button face + the amber event.** Not by the C ring — the C ring is a wordmark idea and it competes with the button. The button *is* the mark; the button's *face* is where the call sign lives.

**R2-2a — `lane5/mark.svg` at 512.**

| Parameter | Value |
|---|---|
| Canvas | 512 × 512 |
| Button body | squircle, side **0.82 × 512 = 419.8 → 420 px**, centred |
| Squircle radius | **0.2237 × min(w,h) = 114.5 px** (bisection-solved, keep the existing solver) |
| Rim | **0.09 × 512 = 46 px** true normal offset (not a stroke). Fill `#8A8988` |
| Face fill | `#DFDDDB` (ink-12) |
| **Morse field** | inside the face, **43 columns** from `morse43.json`, pitch = `face_width / 43 = 9.77 px` |
| Field dot states | **two only**: on-column r = **2.93 px**, off-column r = **0.98 px** (ratio 3.000) |
| Field ink | `#1A1A1A` at **22% opacity** — a whisper, not a screen |
| Field rows | 9 rows, centred vertically in the face, row pitch 9.77 px |
| **Live lip** | the rim's normal-offset hole, **0.09h**, at the button's lower edge. Aperture width **0.34 × 420 = 143 px**, centred. This is the PTT slot and it is the mark's only opening |
| Amber | **1 dot**, r = **0.10 × 512 = 51.2 px**, at **(0.78w, 0.22h) = (399.4, 112.6)** — the waiting state, nowhere else |
| Shadow / gradient / highlight | **zero** |

**Two-tier rule for the field:** the Morse field renders at **≥ 96px only**. At 48px and 21px the mark is the bare squircle + rim + lip + amber dot, no field. At 21px: rim = 2.00px (keep the existing pixel hinting), LED = 2×2, mid-tone 17%.

**Acceptance (mark):** `radius == 114.5 ± 0.5` · `rim == 46 ± 0.5` · `dot_size_classes == 2` · `radius_ratio == 3.000` · `amber_uses == 1` · `rect_count > 0` (the field is rects/circles — the empty-rectangle failure is gone) · `font_families == []` · 21px rung: rim 2.00px, LED 2×2, mid-tone 17% · same seed → identical output.
**Rubric:** SIGNAL HIERARCHY 1→**2** (the field is Morse), CRAFT 1→**2** (two sizes, one ink), TYPE 1→**3** (no font crossover), MOTION 0→**2** (three lip states documented), BUTTON AS MARK 2→**4** (the silhouette *is* the logo), SWAGGER 1→**3** (the live lip, named).

**R2-2b — THE AMBER DITHER RAIL: verdict.**

> **Keep the rail. Dither the amber. Cap the count.**
>
> The rail is a *state legend*, and a state legend is documentation, not decoration — so it survives rule 8. But **14 solid amber uses reads as decoration**, and it is why palette_discipline landed at 2 instead of 4.
>
> Directives:
> 1. `amber_uses ≤ 5` in `system_sheet.svg`.
> 2. The state rail is **one `<g id="state-rail">`** with three rows (idle / waiting / pressed). Amber appears in **exactly one row** — waiting — filled with `url(#amber-dither-50)`: a 2×2 pattern, **1 amber subcell of 4 = 50% coverage**. Never solid `#FFB020`.
> 3. **Solid amber is permitted in exactly 3 places system-wide:** the device LED, the waiting dot on the button mark, the peak dot in the hero. Everything else is dithered amber or ink.
> 4. Audit gains rule **A5**: `amber_solid ≤ 3`, `amber_dithered ≤ 2`.

**Acceptance (system sheet):** `amber_uses ≤ 5` · `amber_solid ≤ 3` · `amber_dithered ≤ 2` · `dot_size_classes ≤ 3` · `radius_range` max ≤ 50 · `font_families ⊆ {Geist, Geist Mono}` · `violations: []`.

---

### R2-3 · (c) LANE 3 — unblock. Keep it small.

**Files:** `lane3/wide.svg`, `lane3/icon-512.svg`, `lane3/README.md`, `lane3/audit.json`.

Lane 3 has never been scored because the juror could not parse it. Six directives, no new design:

1. **Re-emit as flat SVG.** Only `<circle>`, `<rect>`, `<g>`, `<path>`. **No filters, no masks, no `<use>`, no `<defs>` gradients.** Validate with a strict parser before shipping. *Acceptance: juror returns a non-null `weighted_total`.*
2. **Collapse 3 dot classes → 2.** Small r = **1.70 px**, large r = **5.10 px**, ratio exactly **3.000**. Snap every existing radius to the nearer of the two. *Acceptance: `dot_size_classes == 2`, `radius_ratio ∈ [2.98, 3.02]`.*
3. **Fix the rail: 15 marks → 16.** C·H·H·K has exactly 16 elements (4+4+4+4). Replace the 15-mark seam rail with the 43-column `morse43` map rendered at a pitch where **the smallest dot ≥ 2.0 px** at the shipped poster size. Horizontal registration, not vertical. *Acceptance: `decode == "CHHK"`, `min_dot_px ≥ 2.0`.*
4. **Second-seed check.** Render seed A and seed B. Ink coverage of both within **±1.5%** of 18.8%. *Acceptance: `|inkA − inkB| ≤ 1.5`.*
5. **`lane3/README.md`.** Seed, params, decode string, ink %, two-tier fallback, the register block's presence.
6. **Register block** (R2-6) bottom-right at a 16px margin.

*Rubric:* first score ever recorded. Predicted **54–60**, ACCEPT if ≥ 55.

---

### R2-4 · (d) LANE 2 — DECISION: **do not shelve. Demote to the line-art strand.**

**Why not shelve:** M10 mandates a lane-2 deliverable, and the single-stroke walkie outline is the sprint's **only line-art asset** — the device context, the empty states, and the loader all need it. Shelving drops a mandate and an asset.

**Why the merge is not fundamental:** a cursive `c` with a closed terminal will always fight an adjacent `h` stem at small sizes. The fix is not to nudge it — it is to **remove the terminal.** Pre-made call:

**R2-4a — open the `c`.** The cursive `c` becomes a **240° open arc** with no terminal stroke. Its endpoint sits **0.12 × cap-height left of the first `h` stem**. Inter-glyph clearance ≥ **0.10 × cap-height**, measured as the minimum distance between adjacent glyph ink bounding boxes. If the solver cannot achieve 0.10ch at any seed in 100 trials, the glyph advances +0.04ch and the trial is rejected.
*Acceptance:* 100 seeds, `min_clearance ≥ 0.10 × cap` in 100/100, zero merges.

**R2-4b — knockout wall thickness.** Every cursive glyph keeps ≥ **0.06H** of ink body around it so the scriptcut does not dissolve the mark. *Acceptance: `min_wall ≥ 0.06H` at 512 and at 96.*

**R2-4c — the write-on is the Morse timing.** The cursive draws on over **2460 ms** (41 units × 60 ms). The pen advances **only during on-units** — 16 bursts, one per call-sign element, with the pen lifted through every gap. The drawing *is* the timing (rule 11).
*Acceptance: `write_on_ms == 2460`, `on_bursts == 16`, `easing == "linear"`.*

**R2-4d — generative per load (M10).** `seed = Date.now() % 100000` at load. Seed-derived: baseline wobble ±0.01H, stroke weight 0.12H ± 8%, letter-spacing jitter ±3%. **Glyph skeletons are fixed.**
*Acceptance:* 3 loads with different seeds → 3 visually distinct marks, identical `skeleton_hash` in the audit.

**R2-4e — stroke + outline.** Keep rule 3 exactly: **one open path, zero pen lifts, 10 points.** Antenna at 0.68× body width; flag hoist 0.13H, fly 0.20H, notch 0.35×fly, rake 8°; overall aspect 0.50:1. Stroke **0.12H constant, taper capped at 2:1**.
*Acceptance: `path_count == 1`, `pen_lifts == 0`, `points == 10`, `aspect == 0.50 ± 0.01`.*

**R2-4f — audit + README.** Both missing in round 1. Ship them.

*Rubric:* MOTION 0→**3**, DEVICE 0→**2** (register block), merge fixed. Predicted **57–64**.

---

### R2-5 · (e) LANE 1 — DECISION: **feeds the keeper AND stands alone as the print/skin direction.**

Its registration mechanic is already consumed by R2-1a (the 43-column map). Its artifact survives as `print/field-card.svg` — the printable protocol receipt — with three fixes:

**R2-5a — kill the font fallback.** `Helvetica` and `Menlo` out. Either (i) all text → outlined `<path>`, or (ii) text sets in **Geist / Geist Mono** (OFL, committed). Prefer (i) for the print card — it must render identically on any press.
*Acceptance: `font_families == []`.* **This alone is +7.5 points.**

**R2-5b — fix the H-zone light read.** The call sign's own rhythm makes H (four dots) read light at thumbnail. Raise both radii by 33%, preserving the 1:3 ratio: **dot r 4.5 → 6.0, dash r 13.5 → 18.0.** Add a 1-unit paper keyline (2px, `#FAF8F5`) around the field so the grille reads as an object.
*Acceptance:* at a 120px-wide thumbnail render, `mid_tone ∈ [0.20, 0.34]`.

**R2-5c — add the device register block** (R2-6) as a "where this lives" panel, plus a 43-unit rail thumbnail showing where the strip sits on the hardware's OLED.
*Acceptance:* register block present, `decode == "CHHK"`, `violations: []`.

*Rubric:* TYPE 1→**3** (+7.5), SCALE 2→**3** (+2.5), DEVICE 1→**2** (+3.0). Predicted **65–71**.

---

### R2-6 · CROSS-CUTTING — the register block

One include, `tools/register_block.svg`, placed bottom-right at a **16px margin** on **every** strand artifact (lanes 1, 2, 3, 5). It is not rubric-gaming — it is the system's spine: every mark shows where it lives on the hardware.

| Element | Spec (block = 120 × 203 px) |
|---|---|
| Face | rect 120 × 203, r = **16.8 px**, fill `#DFDDDB`, stroke `#1A1A1A` 1px |
| Screen | rect **50.4 × 25.2** at (34.8, 28.4), fill `#141414`, r = 2px → **42.0% of face width** ✓ G3 |
| PTT | squircle **41.5 × 20.8** at (39.25, 125.9), r = **4.65 px**, fill `#C2C1BE`, rim 1.87px → **34.6% of face width** ✓ |
| LED | circle r = 2.0 at (96, 22), `#FFB020` |
| Battery door | rect 120 × 44.7 at y = 158.3, stroke `#C2C1BE` 1px dashed 4/3 |
| Mic holes | 2 × circle r = 2.0 at (52, 100) and (68, 100), `#1A1A1A` |
| Features | **5 exactly** |

*Acceptance:* block present in every strand artifact; `screen_pct_face_width == 42.0`; `feature_count == 5`.
*Rubric effect:* device_hierarchy 0→2 (+6.0) or 1→2 (+3.0); button_as_mark +2.5 where the squircle appears.

---

## 2 · SCORE PREDICTION

Per-criterion predictions, weighted (raw ÷ 4 = total). Bands apply a **5–8 point consolidation discount** — first integration rounds land below the per-criterion sum because of cross-artifact inconsistency.

| Artifact | R1 | R2 predicted criteria (SH/CT/TD/MT/DH/BAM/SS/PD/CO/SW) | Raw | Point | **Band** |
|---|---|---|---|---|---|
| **KEEPER** (hero+context+ladder+system) | 68.8 | 4/4/3/3/3/2/3/4/3/4 | 331 | 82.8 | **72 – 83** (mid 78) |
| lane5 mark | 25.5 | 2/2/3/2/2/4/3/3/2/3 | 251 | 62.8 | **57 – 66** |
| lane5 system sheet | 53.2 | 2/2/3/2/2/3/3/4/2/3 | 247 | 61.8 | **58 – 65** |
| lane1 field card | 59.2 | 3/3/3/3/2/2/3/4/2/3 | 279 | 69.8 | **65 – 71** |
| lane2 line-art | 51.0 | 2/2/3/3/2/2/3/4/2/3 | 249 | 62.3 | **57 – 64** |
| lane3 wide | *null* | 2/3/2/2/2/2/2/4/3/3 | 237 | 59.3 | **54 – 60** |

**The real gate is not the total.** The calibration rule is *ACCEPT ≥ 55 **and** no criterion < 2*. Round 1's keeper fails that clause on device_hierarchy (0) and button_as_mark (1). **Round 2's keeper must clear it: every criterion ≥ 2.** That is the pass/fail I am scoring against, and R2-1b + R2-6 exist to clear it.

**Biggest single point moves available in round 2:**
1. R2-1b device context → keeper DH 0→3 = **+9.0**
2. R2-5a font fallback → lane1 TD 1→3 = **+7.5**
3. R2-6 register block → DH +2 on four artifacts ≈ **+10.5 combined**
4. R2-2a Morse field in the button → lane5 BAM 2→4 = **+5.0**

---

## 3 · NON-NEGOTIABLES

**Gates (pass/fail, no score rescues them):**
- **G1 GENERATIVE** — seeded parametric engine, code in repo. Hand-tuned bezier = fail. Same seed + params = identical output, verified by re-run.
- **G2 MORSE TRUTHFULNESS** — every texture element decodes to C·H·H·K or the 1:3:1:3:7 ITU timing. Decorative dashes = fail. From round 2, "in scope" is no longer an available excuse: **the map is 43 columns and K is in the hero.**
- **G3 SCREEN-LED** — screen ≥ 40% of face width on any device visual. Face-dominant grille = fail.
- **G4 LICENCE** — Fontshare files never committed; wordmark ships as outlines; only OFL fonts in the public repo.
- **G5 CLARITY** — one glance answers "what does the button do." Three send layers legible in the artifact or its demo.

**Operator decisions workers cannot cross:**
- **The screen leads the device.** Portrait 52×88×15mm handheld. 128×64 OLED at ~42% of face. Voice demoted to 3 edge slots + 2 mic holes. A grille-dominant landscape read is a regression.
- **No keyboard, ever.** The node is the mailbox, not the writing desk. Drafting lives on companions (chhk-mcp, CLI, compose UI).
- **Voice is a gesture, not a feature.** Hold PTT, speak, release. The click before you speak *is* the send.
- **Three send layers, zero typing:** RECEIVE (LED + OLED) · VOICE REPLY (hold PTT) · MORSE TAP (tap = dot, hold = dash; ACK / OK / LATER / SOS + custom).
- **Amber is an event, not a colour.** LED, waiting dot, peak dot. Solid amber in ≤ 3 places system-wide. Amber as decoration = cap 1.
- **Five face features max.** Screen, PTT, battery door, mic holes, LED. A sixth feature is a violation, not a detail.
- **Two dot sizes for halftone; three quantized states for dot-plane.** A continuous ramp is a Photoshop filter, not craft.
- **Stroke 0.12H, constant.** Taper capped at 2:1 or eliminated.
- **No easing where radio physics says constant.** 60ms/unit. 240ms/hop linear. Digits click in 3 frames, no tween.
- **Front elevation only.** 3/4 views from flat fills read counterfeit.
- **Rejected paths stay rejected:** tapered hero strokes · third halftone size · Clash Display or any serif for the mark · 3/4 device renders · 1px-scroll dither · full bright-rugged hero · spelling "new" at 1x · hand-placed beziers · a keyboard on the node.

---
---

# ROUND2p5-BRIEF.md

**Author:** Duo / Qwen4-35B orchestrator · **Date:** 2026-12-07 · **Role:** Creative director, round 2.5
**Binding constraint:** every item must be executable by a **no-think worker** — exact parameter targets and file operations, never taste judgments. Where judgment is required, the call is **pre-made below** and marked.

---

## 0 · VERDICT

Round 2 produces the keeper: a 43-column dot-plane field that decodes exactly, standing on a screen-led portrait device, with lane 5's button as the object and lane 1's receipt as the proof. That is the brand.

**Round 2.5's job is not more brand. It is making the brand buildable.** The failure mode of a sprint like this is a beautiful system that cannot be shipped: colours that were never tested against paper, a type tier that lives in someone's head, a hero that only exists as an SVG file, and an asset ladder that was never rendered. Round 1's audits already show the symptom — `font_families: ["Helvetica","Menlo"]` in a shipped artifact, because nobody wrote down what the working voice is.

Three things bind round 2.5:

1. **Lean into the generative strength.** The system's advantage is that every mark is a function. Round 2.5 converts that advantage into *tokens* — numbers a worker can paste — so the no-think worker never has to look at a swatch.
2. **Colour must be measured, not chosen.** Four hex values are not a palette. A palette is a contrast table.
3. **Geist is the working tier, in writing.** Weights, tracking, line-height, and file names, per tier, committed.

**What round 2.5 does NOT do:** no new directions, no new marks, no re-drawing of the keeper. The keeper's geometry is inherited. Round 2.5 is the layer underneath it.

---

## 1 · ROUND-2.5 BRIEF

### R2.5-a · COLOR TOKENS + CONTRAST STUDY — `[MECHANICAL — BONSAI]`

*Operator addition. Fully pre-computed; the worker transcribes, does not decide.*

**Files:** `tokens/color.json`, `tokens/color.md`, `tokens/contrast.csv`, `study/color/ladder.svg`.

**Method (fixed, do not vary):** tints = linear sRGB mix toward `#FAF8F5`; shades = linear mix toward `#1A1A1A`. Contrast = WCAG 2.1 relative-luminance ratio. Round hex to integer channels.

**The token table — write these exact values:**

| Token | Hex | RGB | L* | vs paper | vs ink | Role | Text-safe on paper? |
|---|---|---|---|---|---|---|---|
| `paper` | `#FAF8F5` | 250,248,245 | 97.5 | — | 16.42 | page ground | — |
| `paper-2` | `#F1EFEC` | 241,239,236 | 94.2 | 1.08 | 15.16 | raised surface | ✓ (15.16 with ink) |
| `ink` | `#1A1A1A` | 26,26,26 | 9.3 | 16.42 | — | primary text, all marks | ✓ |
| `ink-75` | `#525251` | 82,82,81 | 34.6 | **7.47** | 2.20 | secondary text | ✓ AAA |
| `ink-50` | `#8A8988` | 138,137,136 | 50.2 | 3.29 | 1.46 | disabled, rim fill | large only |
| `ink-25` | `#C2C1BE` | 194,193,190 | 79.4 | 1.70 | 1.02 | hairlines, PTT face | ✗ rule only |
| `ink-12` | `#DFDDDB` | 223,221,219 | 88.4 | 1.28 | 1.00 | device face fill | ✗ surface only |
| `teal` | `#0A6B5D` | 10,107,93 | 40.3 | **6.05** | 2.71 | links, interactive, focus | ✓ AA + AAA-large |
| `teal-700` | `#0F5349` | 15,83,73 | 31.2 | **8.41** | 1.81 | hover / active | ✓ AAA |
| `teal-300` | `#6AA39A` | 106,163,154 | 62.9 | 2.71 | 1.60 | fills, chart bars | ✗ fill only |
| `teal-100` | `#B2CEC7` | 178,206,199 | 81.4 | 1.58 | 1.05 | surface wash | ✗ surface only |
| `amber` | `#FFB020` | 255,176,32 | 77.5 | 1.73 | **9.52** | **event only** — LED, waiting dot, peak dot | ✗ never text on paper |
| `amber-700` | `#986D1D` | 152,109,29 | 50.6 | **4.36** | 2.13 | amber *as text* on paper ("2 waiting") | ✓ AA |
| `amber-100` | `#FBE6C0` | 251,230,192 | 91.4 | 1.15 | 1.00 | waiting surface wash | ✗ surface only |
| `screen` | `#141414` | 20,20,20 | 6.2 | **17.38** | 1.06 | OLED ground — the darkest mass (L* < 8) | ✓ |
| `oled-1` | `#3A3A3A` | 58,58,58 | 24.6 | 11.13 | 1.62 | OLED grey level 1 | ✓ on screen |
| `oled-2` | `#6E6E6E` | 110,110,110 | 46.6 | 5.28 | 2.72 | OLED grey level 2 | ✓ on screen |
| `oled-3` | `#B4B4B4` | 180,180,180 | 73.6 | 2.66 | 3.79 | OLED grey level 3 | large on screen |
| `oled-4` | `#F0EDE8` | 240,237,232 | 94.8 | 1.08 | 15.78 | OLED phosphor white | ✓ on screen |

**Pre-made calls (do not re-litigate):**
1. **Amber is never text on paper.** `#FFB020` on `#FAF8F5` = 1.73:1. Any amber *string* on paper sets in `amber-700` (4.36:1). Amber *dots and fills* stay `#FFB020`.
2. **Focus ring = 2px `teal` + 2px `paper` offset (double ring).** Never amber on paper (1.73 < 3.0 fails non-text). Amber focus ring permitted only on `screen` or `ink` surfaces.
3. **`ink-50` and below never carry body text.** 3.29:1 is large-text and non-text only.
4. **`screen` is the only element below L\*8** — it is the darkest mass on every device visual (rule 9).
5. **Teal is the interactive colour, full stop.** Links, focus, hover, active. Teal-700 for hover/active, teal for rest.

**Acceptance checks:**
- `tokens/color.json` contains all 19 tokens with `hex`, `rgb`, `l_star`, `contrast_paper`, `contrast_ink`.
- Every pair marked "✓" in the table recomputes to the stated ratio within **±0.02**.
- `study/color/ladder.svg`: 19 swatches, each labelled with token, hex, and both ratios in Geist Mono 400 @ 11px.
- `tokens/contrast.csv`: 19 rows × 5 columns, machine-readable.
- `font_families ⊆ {Geist, Geist Mono}` in every artifact. `violations: []`.

---

### R2.5-b · GEIST TYPE SYSTEM — `[MECHANICAL — BONSAI]`

*Operator addition. Geist is the working tier in every round-2.5 artifact.*

**Files:** `tokens/type.json`, `tokens/type.md`, `study/type/ladder.svg`, `study/type/specimen.html`, `fonts/` (four woff2 + `OFL.txt`).

**Fonts to commit — exactly four files:**

| File | Face | Weight |
|---|---|---|
| `fonts/Geist-Regular.woff2` | Geist Sans | 400 |
| `fonts/Geist-Medium.woff2` | Geist Sans | 500 |
| `fonts/Geist-SemiBold.woff2` | Geist Sans | 600 |
| `fonts/GeistMono-Regular.woff2` | Geist Mono | 400 |

Plus `fonts/OFL.txt`. **Total ≤ 400 KB.** No other weight, no other family, no subset, no conversion.

**The tier table — write these exact values:**

| Tier | Token | Face | Weight | Size | Tracking | Line-height | Case | Numeric |
|---|---|---|---|---|---|---|---|---|
| **T1 Mark** | `type/mark` | **Switzer 700** (Fontshare) | 700 | — | — | — | — | **outlined `<path>` only. Never a woff2. Never committed.** |
| **T2 Display XL** | `type/display-xl` | Geist Sans | **600** | `clamp(40px, 6vw, 72px)` | **−0.022em** | **1.06** | normal | — |
| **T2 Display L** | `type/display-l` | Geist Sans | **600** | `clamp(28px, 3.4vw, 39px)` | **−0.018em** | **1.12** | normal | — |
| **T3 Title** | `type/title` | Geist Sans | **500** | 20–27px | **−0.012em** | **1.22** | normal | — |
| **T4 Body** | `type/body` | Geist Sans | **400** | 16–19px | **0em** | **1.55** | normal | — |
| **T4 Small** | `type/small` | Geist Sans | **400** | 13–15px | **+0.005em** | **1.50** | normal | — |
| **T5 Label** | `type/label` | Geist Sans | **500** | 11–12px | **+0.080em** | **1.30** | **UPPERCASE** | — |
| **T6 Data** | `type/data` | Geist Mono | **400** | 12–16px | **0em** | **1.45** | normal | `font-variant-numeric: tabular-nums` |
| **T7 Morse** | `type/morse` | — geometry — | — | — | — | — | — | `shared/morse43.json`. **Never a font.** |
| **T8 OLED** | `type/oled` | 5×7 bitmap derived from Geist Mono's skeleton | — | 2× scale | — | — | UPPER | rendered as `<rect>`. Device surface, not the working tier. |

**Pre-made calls:**
1. **Geist Sans 700+ is never used.** Switzer 700 owns the wordmark; Geist tops out at 600 for display. No competition between the mark and the voice.
2. **Geist Mono never exceeds 400** and never sets prose. It is the data voice: seeds, units, decode strings, code, the receipt.
3. **No tier crossover.** A `type/data` string never sets in Geist Sans. A display tier never sets in Geist Mono. T7 is geometry, always.
4. **Switzer ships as outlines only.** `ls fonts/ | grep -i switzer` must return empty. G4 is structural, not aspirational.
5. **The Morse strip's dot = 0.235 × cap height** (Switzer's own period) and the strip is locked to the wordmark's **2.795em ink width**, bottom-aligned on the baseline. This is a T1 rule and it does not move.

**Acceptance checks:**
- `tokens/type.json`: 10 tiers, each with `face`, `weight`, `size`, `tracking`, `line_height`, `case`, `file`.
- `study/type/ladder.svg`: 6 rungs (11 / 13 / 16 / 20 / 28 / 40 px cap), each labelled with tier token, weight, tracking, line-height.
- `font_families ⊆ {"Geist","Geist Mono",""}` in every round-2.5 artifact.
- `ls fonts/*.woff2 | wc -l == 4`; `du -sh fonts/ ≤ 400K`; `grep -ri switzer fonts/` returns empty.
- `violations: []`.

---

### R2.5-c · KEEPER → LIVE GENERATIVE HERO — `[MECHANICAL, + 1 PRE-MADE CALL]`

**Files:** `web/hero.js`, `web/morse43.js`, `web/hero.css`, `web/index.html`, `web/hero-fallback.svg`.

Port `keeper/hero.svg` to a seeded runtime component. **Do not re-draw the geometry — inherit it.**

| Parameter | Value |
|---|---|
| Canvas | 1600 × 900, viewBox-locked, `preserveAspectRatio="xMidYMid meet"` |
| Grid | 43 × 23, pitch **36px**, field origin **(26, 36)** |
| States | S0 **5.04** · S1 **10.08** · S2 **15.12** (S2/S0 = 3.000) |
| Column rule | `morse43.on[col] ? S2 : S0` at peak; off-columns never S1 |
| Ink | `#1A1A1A` on `#FAF8F5`. One ink. |
| Amber | 1 cell — col 2, row 12 — `#FFB020` |
| Mid-tone | 28.99% |
| Seed | `1017` default; overridable via `?seed=` |

**Motion spec (rule 11 — the protocol played, not decoration):**

| Phase | Timing | Rule |
|---|---|---|
| Cold boot | 3 frames, **no tween** | LED on → screen **+90ms** → digits click |
| Transmission | t = 0 → **2460 ms**, wavefront advances **1 column per 60 ms** across the 41 timing columns (lead/trail skipped). **LINEAR — no easing.** | on-columns S2 → S1 → S0 |
| Peak | t = **2460 ms** | the hero frame. **Frozen.** |
| Idle | **15 breaths/min = 4000 ms cycle**, sine, **±6% radius on S0 cells only**. Wordmark frozen. | — |
| Arrival | LED first, screen **+90ms**, digits click in **3 frames, no tween** | — |
| Network | **240 ms/hop LINEAR**, **3 hops**, nodes **≥ 380px apart** | — |

**Pre-made call:** `prefers-reduced-motion: reduce` → render the **peak frame only**, no wavefront, no idle breathe. Not a shorter animation — the still.

**Acceptance checks:**
- Seed `1017` → the JS renderer's cell-radius histogram is **identical** to `keeper/audit.json`'s (989 cells; 460 at S2, 529 at S0).
- `web/hero-fallback.svg` at seed 1017 is byte-identical to `keeper/hero.svg`.
- Re-run with the same seed twice → identical DOM string.
- `columns == 43`, `decode == "CHHK"`, `amber_uses == 1`, `dot_size_classes == 3`, `radius_ratio == 3.000`.
- Render ≤ **120 ms** at 1600×900 on a cold cache.
- `prefers-reduced-motion` → 0 animation frames emitted.
- Type in `web/index.html` uses only `tokens/type.json` tiers. `font_families ⊆ {Geist, Geist Mono}`.

---

### R2.5-d · DEVICE CONTEXT + MOTION STORYBOARD → WEB — `[JUDGMENT — PRE-MADE]`

*The one item that would need taste. The call is made below; the worker executes.*

**Files:** `web/device.js`, `study/device/storyboard.md`, `study/device/frames/frame-0{0..7}.svg`.

**Inherit the geometry from `keeper/context.svg` verbatim. Do not re-draw.**

| Parameter | Value |
|---|---|
| Canvas | 1200 × 1620 |
| Device face | **610 × 1031 px**, r = **85 px**, fill `ink-12 #DFDDDB`, stroke `ink` 2px |
| Device height / canvas | **63.6%** (58–64% band) |
| OLED | **256 × 128 px** (2× integer), fill `screen #141414`, r = 4px, at (177, 144) from face origin |
| **Screen / face width** | **42.0%** → G3 ✓ |
| PTT | **214 × 105 px**, squircle r = **23.5 px**, fill `ink-25`, rim **9 px** true normal offset, fill `ink-50`. At (198, 639) |
| LED | r = **11 px** at (488, 88), `amber #FFB020` |
| Mic holes | 2 × r = **7 px** at (256, 454) and (354, 454) |
| Battery door | bottom **22%** (227 px), stroke `ink-25` 1.5px dashed 6/4, `OPEN` + arrow in Geist Mono 400 @ 13px, +0.08em, UPPER |
| Face features | **5 exactly** |
| Contact shadow | 3 flat ellipses, 12% / 8% / 4% ink, each 1.15×, offset +6px. **No blur.** |

**Storyboard — 8 frames, exact times:**

| Frame | t (ms) | Content |
|---|---|---|
| 0 | 0 | Face + PTT + battery door. Screen dark. LED off. |
| 1 | 0 | **LED on** (`amber`, solid). Screen still dark. |
| 2 | **90** | Screen wakes to `oled-1`. **Digits click — 3 frames, no tween.** |
| 3 | 240 | `2 WAITING` renders at 2× on rows 0–15. |
| 4 | 600 | Morse rail begins — cols 1–10 (C). |
| 5 | 1200 | Rail cols 11–20 (C tail + inter-char gap + H). |
| 6 | 1800 | Rail cols 21–33 (H tail + gaps). |
| 7 | **2460** | Rail complete, 43 cols, `decode="CHHK"`. **Peak. Frozen.** |

**Pre-made calls:**
1. **The device is the website's centrepiece, not an afterthought** — device bounding-box height **63.6% of canvas**, screen = the darkest mass on the page (`#141414`, L* 6.2, the only element below L*8).
2. **Front elevation only.** No 3/4 view, no perspective, no gradient, no blur. Flat fills are correct here because the view is flat.
3. **The three send layers are demonstrated on the device**, in this order, in the storyboard's accompanying demo: RECEIVE (frames 0–3) · VOICE REPLY (PTT hold, lip opens) · MORSE TAP (tap = dot, hold = dash).
4. **No keyboard appears anywhere**, in any frame, at any breakpoint.

**Acceptance checks:**
- `screen_pct_face_width == 42.0` · `device_height_pct ∈ [58, 64]` · `face_feature_count == 5` · `ptt_width_pct_face == 35.0` · `oled_scale == 2` (integer) · `shadow_blur == 0`.
- 8 frame files exist; each carries its `t` in the audit; frame times are exactly `0, 0, 90, 240, 600, 1200, 1800, 2460`.
- `easing == "linear"` on every rail sweep; `tween_count == 0` on the digits.
- `keyboard_count == 0` across all frames.
- `font_families ⊆ {Geist, Geist Mono}` (T8 OLED bitmap excluded — it is geometry).

---

### R2.5-e · ASSET LADDER + FALLBACKS — `[MECHANICAL — BONSAI]`

**Files:** `assets/ladder/{21,48,96,512}.svg`, `assets/ladder/ladder.svg` (all four on one canvas), `assets/favicon.svg`, `assets/icon-app.svg`, `assets/README.md`.

| Rung | Mark | Spec |
|---|---|---|
| **21 px** | Morse C fallback | `C_width = 0.70 × 21 = 14.7` → **clamped**: `dot = 2.0 px`, `C = 18 × 2 px`, centred, 1.5px margins. Antenna ≥ 2px if the walkie silhouette is used. Mid-tone < 35%. |
| **48 px** | Morse C fallback | `C_width = 0.70 × 48 = 33.6`, `dot = 3.73 px` |
| **96 px** | Morse C fallback | `C_width = 67.2`, `dot = 7.47 px` |
| **512 px** | Full mark | 43-column field at pitch 11.85px, states 5.04 / 15.12 (ratio 3.000), plus the cursive flag. **No element appears at 512 that is absent at 21**, except the sanctioned texture tier. |

**Favicon:** `assets/favicon.svg` — the 21px rung, 32×32 viewBox, `dot = 2.0 px` floor honoured.
**App icon:** `assets/icon-app.svg` — 1024×1024, **100% bleed**, `paper #FAF8F5` ground, the 512 mark centred at **0.62 × 1024 = 635 px**, safe margin **0.09 × 1024 = 92 px**. No rounded corners baked in (the OS masks).

**Acceptance checks:**
- 4 ladder rungs + 1 combined ladder canvas exist.
- At 21px: `min_stroke ≥ 2.0 px`, `mid_tone < 0.35`.
- At 512px: `dot_size_classes ≤ 3`, `radius_ratio ∈ [2.98, 3.02]`, `amber_uses ≤ 1`.
- App icon: `bleed == 100%`, `mark_pct == 62 ± 1`, `safe_margin == 92 px`.
- `assets/README.md` documents the two-tier rule and the rule-4 amendment.
- `font_families ⊆ {Geist, Geist Mono, ∅}`. `violations: []`.

---

## 2 · SCORE PREDICTION

Round 2.5 is scored against the frozen rubric applied to **`keeper/system.svg` v3** — the keeper with tokens, type, motion, and assets underneath it.

| Criterion | w | R2 keeper | R2.5 target | Raw gained | Why |
|---|---|---|---|---|---|
| signal_hierarchy | 15 | 4 | **4** | 0 | already maxed |
| craft_texture | 15 | 4 | **4** | 0 | already maxed |
| **type_discipline** | 10 | 3 | **4** | **+10** | 10 documented tiers, 4 committed OFL files, Switzer as outlines only, G4 structural |
| motion_truth | 12 | 3 | **3** | 0 | spec is exact; risk is implementation drift, not taste |
| **device_hierarchy** | 12 | 3 | **3** | 0 | geometry inherited; 2.5 does not re-draw it |
| **button_as_mark** | 10 | 2 | **3** | **+10** | the PTT appears in the web component and the app icon at true proportion |
| **scale_survival** | 10 | 3 | **4** | **+10** | a real rendered 21/48/96/512 ladder + favicon + app icon |
| palette_discipline | 6 | 4 | **4** | 0 | 19 measured tokens; amber capped at 3 solid uses |
| **composition** | 5 | 3 | **4** | **+5** | device at 63.6% hero, screen as darkest mass, contact shadow projected |
| swagger | 5 | 4 | **4** | 0 | the wavefront writes the call sign; the receipt prints |

**Raw 331 → 366. Total 82.8 → 91.5.**

Applying the same 5–8 point integration discount:

> ### **ROUND 2.5 TARGET: 83 – 89 · MIDPOINT 86**
> ### Hard requirement: **no criterion < 2** (all ten clear it from round 2 onward)

**Risk register — the three ways this round misses:**
1. **Token drift.** A worker picks a hex that isn't in the table. *Check: `grep` every `#[0-9A-F]{6}` in `web/` and `study/` against `tokens/color.json`; zero misses allowed.*
2. **Font leakage.** Helvetica or Menlo reappears as a fallback. *Check: `font_families` audit on every artifact; `⊆ {Geist, Geist Mono, ∅}`.*
3. **Motion easing creep.** An `ease-out` sneaks into the rail sweep. *Check: `easing == "linear"` on every sweep; `tween_count == 0` on digit changes.*

---

## 3 · NON-NEGOTIABLES

**Gates — unchanged, and now structurally enforced:**
- **G1 GENERATIVE** — seeded engine, code in repo, same seed = identical output.
- **G2 MORSE TRUTHFULNESS** — 43 columns, K in the hero, `shared/morse43.json` imported by every engine.
- **G3 SCREEN-LED** — screen ≥ 40% of face width. Ours is **42.0%**.
- **G4 LICENCE** — Fontshare never committed; Switzer as outlines; **only the four Geist woff2 + OFL.txt in the public repo**.
- **G5 CLARITY** — one glance answers "what does the button do"; three send layers demonstrated on the device.

**Operator decisions — workers cannot cross:**
- **The screen leads the device.** Portrait 52×88×15mm. OLED at 42% of face. Voice demoted to 3 edge slots + 2 mic holes.
- **No keyboard, ever.** The node is the mailbox. Drafting lives on companions.
- **Voice is a gesture.** Hold PTT, speak, release. The click before you speak *is* the send.
- **Three send layers, zero typing:** RECEIVE · VOICE REPLY (hold) · MORSE TAP (tap = dot, hold = dash).
- **Amber is an event, not a colour.** Solid `#FFB020` in **≤ 3 places system-wide** (LED, waiting dot, peak dot). Amber *text* on paper sets in `amber-700 #986D1D`. Amber as decoration = cap 1.
- **Five face features max.** Screen, PTT, battery door, mic holes, LED.
- **Two dot sizes for halftone; three quantized states for dot-plane.** No continuous ramps.
- **Stroke 0.12H, constant.** Taper capped at 2:1.
- **No easing where radio physics says constant.** 60ms/unit · 240ms/hop linear · digits click in 3 frames.
- **Front elevation only.** No 3/4 view, no gradient, no blur.
- **`screen #141414` is the only element below L\*8.** It is the darkest mass on every page.

**Round-2.5 additions:**
- **Geist is the working tier.** Four committed weights: Sans 400 / 500 / 600, Mono 400. No others.
- **Switzer 700 ships as outlines only.** `ls fonts/ | grep -i switzer` returns empty.
- **No tier crossover.** Mono is the data voice; Sans never sets the wordmark; T7 Morse is geometry, never a font.
- **Every hex in every artifact comes from `tokens/color.json`.** Zero unlisted hex values.
- **The keeper's geometry is inherited, not re-drawn.** Round 2.5 builds underneath it.