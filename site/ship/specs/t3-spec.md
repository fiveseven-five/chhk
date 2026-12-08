# chhk T3 NODE — spec sheet

*W3 ship round · device family · sheet 2 of 3 · source `device.py`*

> grille-over-disc desk node  ·  64 × 112 × 24 mm  ·  4 printed parts + bought parts  ·  spark 3.51% of object

**Heritage.** Braun T3 pocket radio, 1958 (83×152×41, MoMA 595.1965): a field of round holes over one broad disc, nothing else  ×  iPod wheel at 0.59 W  ×  chhk build box 64×112

---

## 1. Dimensions — every number a formula

| parameter | value | derivation |
|---|---|---|
| W (body width) | 64.0 mm | parameter |
| H (body height) | 112.0 mm | parameter |
| D (depth) | 24.0 mm | parameter |
| b (control dia) | 38.0 mm | parameter = 0.594 W |
| g (grille pitch) | 2.6 mm | parameter (family constant 2.6) |
| k (band height) | 8.4 mm | parameter = 0.075 H |
| r (corner radius) | 4.93 mm | 0.077 W |
| edge chamfer | 1.92 mm | 0.030 W |
| wall | 1.6 mm | constant (4 perimeters @ 0.4) |
| face area | 7168 mm² | W·H |
| visible surface | 22784 mm² | 2(W·H + D·H + W·D) |
| face ratio | 0.57 : 1 | W : H |
| control centre | y = 79.0 (70.5% H) | 0.705 H — the resting thumb arc |

Six parameters and nothing else. Any number typed twice is a bug — the renderer, the markdown table above and the area ledger are all generated from this one dict.

## 2. Face plan (the 40 / 45 / 15 zone law)

| zone | extent | occupant | share of H |
|---|---|---|---|
| top | y 0.0 → 44.8 | dot grille + OLED behind | 40% |
| control | y 44.8 → 103.6 | one Ø38 disc (0.59 W) | 52% |
| band | y 103.6 → 112.0 | ledger band k=8.4 + spark dash | 8% |

## 3. Finish & print

- **Material:** PETG, matte. Sand body, loam structure, spark control, amber light pipe.
- **Walls:** exactly 1.6 mm — 4 perimeters at a 0.4 nozzle. Never 1.0 or 1.4.
- **Layer:** 0.20 mm structural, 0.16 mm on the faceplate (layer steps read on sand).
- **Orientation:** body face-down on the bed so the control bore is a true Z cylinder and press force compresses the cap instead of shearing its neck. Faceplate face-down, cap dome-up. Fixed by the model.
- **Supports:** zero. Every overhang ≤45°, every bridge ≤10 mm, every horizontal hole teardrop or flat-topped.
- **Colour changes:** two Z-swap pauses (loam at the console/band, spark at the cap). Flat horizontal boundaries only — no diagonal colour.
- **Texture from geometry:** 0.4 mm concentric rings on the control cap, diamond knurl 1.6 pitch on the grip cheeks. No sanding, no primer, no paint.
- **Type is printed:** embossed 0.8 stroke, ≥4 mm cap height, 0.6 relief, top faces only.

## 4. The area law — every coloured surface, measured

Spark is areal, permanent and identity-bearing: **3–15% of surface, every surface**. Amber is punctate and transient: **one dot per surface, ≤0.15%**. Spark on sand is luminance-blind (1.10:1) — so every spark region here is sewn against loam, never floated on sand.

| face | region | mm² | % of face | % of object | law | verdict |
|---|---|---|---|---|---|---|
| front | glass field (screen console) | 2288.0 | 31.92% | 10.04% | - | ok |
| front | tuning disc | 1134.1 | 15.82% | 4.98% | - | ok |
| front | ledger band | 537.6 | 7.50% | 2.36% | - | ok |
| back | ledger band | 537.6 | 7.50% | 2.36% | - | ok |
| side | ledger band | 403.2 | 7.50% | 1.77% | - | ok |
| front | spark ledger dash | 195.5 | 2.73% | 0.86% | 3–15% | CHECK |
| back | spark ledger dash | 195.5 | 2.73% | 0.86% | 3–15% | CHECK |
| side | spark ledger dash | 166.7 | 3.10% | 0.73% | 3–15% | ok |
| front | spark scale arc (270 deg) | 191.3 | 2.67% | 0.84% | 3–15% | CHECK |
| back | mark cell | 49.6 | 0.69% | 0.22% | 3–15% | CHECK |
| front | amber event dot | 5.3 | 0.07% | 0.02% | ≤0.15% | ok |

**Totals.** Spark 798.6 mm² = 3.51% of the object. Amber 5.31 mm² = 0.023%.

## 5. Screen & interaction

- OLED 128×32 (4.01:1 strip) sits **3.0 mm behind** the grille. Only the 46% open area passes light, so the type is set at 3× (cap ≈ 5.9 mm on the panel) — anything smaller shreds into the dot field.
- Read-through is the point: the object is a Braun grille that happens to be a screen.
- Three states only: boot (wordmark + morse rail, no easing — it steps), idle count (4.0 s breath), arrival (LED first, screen +90 ms behind: light before thought).
- Press is the only state change the hand can cause. No power switch: wake on press, deep sleep after 60 s — the SCR-536 gesture, kept.
- One LED inside the control rim: idle 1 Hz breathe, press solid, release 400 ms decay.

## 6. Assembly & service

- **Parts:** body (sand PETG), faceplate (sand + loam grille surround), button cap (loam PETG), light pipe (amber translucent).
- **Closure:** 2 × M3 heat-set inserts (4.2 printed hole, 6.7 deep, boss OD 7.2) + 2 cantilever snaps — snaps on the long edge, screws on the short edge, never both.
- **Open in ≤20 s with one 2.5 mm hex key.** No glue anywhere.
- **Service:** battery is user-replaceable without tools beyond the door latch; the control cap is a separate printed part, so it is also the colour-change part and the logo part — one part number, three jobs.
- **Weight budget:** ≤120 g at 20% infill. Over budget, remove interior rib, never wall.

## 7. Bill of materials

| part | qty | $ / build | note |
|---|---|---|---|
| 128×32 0.91in OLED strip | 1 | 8.00 | read through the grille |
| ESP32-C3 SuperMini | 1 | 4.00 | estimate |
| 30 mm arcade microswitch | 1 | 4.50 | 3.5 N, 4 mm throw, under a 38 mm cap |
| 5 V active buzzer 12 mm, 10-pack | 1 | 0.70 |  |
| 2×AAA holder | 1 | 0.70 | desk node can also run from USB-C |
| M3 heat-set inserts + screws, 100 ea | 1 | 0.24 |  |
| PETG, 52 g | 1 | 0.80 |  |
| **total** | | **18.94** | ceiling $25.00 |

Every line is a parts-menu item except the MCU, which is an estimate. The menu's $8/build O-ring figure is re-priced to $1.60 on the FIELD: $8 buys 2 m of cord, which is five builds at 0.4 m, not one.

## 8. Open items / what would break first

- Reading type through 46% open holes costs roughly half the luminance and all of the sub-3px detail. The 3x type floor is load-bearing; a 2x wordmark will test as mush at arm's length.
- A 38 mm disc on a 64 mm body leaves 13 mm cheeks — fine on a desk, tight for a gloved hand. This SKU is a desk node, and the FIELD carries the glove job.
- The grille plate is the body's front face; a print failure there is a whole-body reprint. Print the plate first as a coupon.
