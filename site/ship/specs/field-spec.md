# chhk FIELD — spec sheet

*W3 ship round · device family · sheet 3 of 3 · source `device.py`*

> field SKU — findable, sealed, wall-mountable  ·  60 × 106 × 26 mm  ·  4 printed parts + bought parts  ·  spark 3.05% of object

**Heritage.** ANSI/ISEA 107 coverage-ratio law (area, not hue)  ×  ACR ResQLink 400 (114.8×51.6×37.9, orange PC, three features)  ×  Garmin inReach Mini 2 (rugged reads through geometry, not colour)

---

## 1. Dimensions — every number a formula

| parameter | value | derivation |
|---|---|---|
| W (body width) | 60.0 mm | parameter |
| H (body height) | 106.0 mm | parameter |
| D (depth) | 26.0 mm | parameter |
| b (control dia) | 38.0 mm | parameter = 0.633 W |
| g (grille pitch) | 2.6 mm | parameter (family constant 2.6) |
| k (band height) | 11.0 mm | parameter = 0.104 H |
| r (corner radius) | 4.62 mm | 0.077 W |
| edge chamfer | 1.80 mm | 0.030 W |
| wall | 1.6 mm | constant (4 perimeters @ 0.4) |
| face area | 6360 mm² | W·H |
| visible surface | 21352 mm² | 2(W·H + D·H + W·D) |
| face ratio | 0.57 : 1 | W : H |
| control centre | y = 70.5 (66.5% H) | 0.705 H — the resting thumb arc |

Six parameters and nothing else. Any number typed twice is a bug — the renderer, the markdown table above and the area ledger are all generated from this one dict.

## 2. Face plan (the 40 / 45 / 15 zone law)

| zone | extent | occupant | share of H |
|---|---|---|---|
| top | y 0.0 → 26.5 | screen console | 25% |
| control | y 26.5 → 95.0 | one Ø38 control (0.63 W) | 65% |
| band | y 95.0 → 106.0 | ledger band k=11 + spark dash | 10% |

## 3. Finish & print

- **Material:** PETG, matte. Sand body, loam structure, spark control, amber light pipe.
- **Walls:** exactly 1.6 mm — 4 perimeters at a 0.4 nozzle. Never 1.0 or 1.4.
- **Layer:** 0.20 mm structural, 0.16 mm on the faceplate (layer steps read on sand).
- **Orientation:** body face-down on the bed so the control bore is a true Z cylinder and press force compresses the cap instead of shearing its neck. Faceplate face-down, cap dome-up. Fixed by the model.
- **Supports:** zero. Every overhang ≤45°, every bridge ≤10 mm, every horizontal hole teardrop or flat-topped.
- **Colour changes:** three Z-swaps (loam band, safety orange band, spark dash). Flat horizontal boundaries only — no diagonal colour.
- **Texture from geometry:** 0.4 mm concentric rings on the control cap, diamond knurl 1.6 pitch on the grip cheeks. No sanding, no primer, no paint.
- **Type is printed:** embossed 0.8 stroke, ≥4 mm cap height, 0.6 relief, top faces only.

## 4. The area law — every coloured surface, measured

Spark is areal, permanent and identity-bearing: **3–15% of surface, every surface**. Amber is punctate and transient: **one dot per surface, ≤0.15%**. Spark on sand is luminance-blind (1.10:1) — so every spark region here is sewn against loam, never floated on sand.

| face | region | mm² | % of face | % of object | law | verdict |
|---|---|---|---|---|---|---|
| front | glass field (screen console) | 792.0 | 12.45% | 3.71% | - | ok |
| front | safety band | 264.0 | 4.15% | 1.24% | ≤15% obj | ok |
| back | safety band | 264.0 | 4.15% | 1.24% | ≤15% obj | ok |
| side | safety band | 228.8 | 4.15% | 1.07% | ≤15% obj | ok |
| back | battery door | 896.0 | 14.09% | 4.20% | ≤15% obj | ok |
| front | ledger band | 660.0 | 10.38% | 3.09% | - | ok |
| back | ledger band | 660.0 | 10.38% | 3.09% | - | ok |
| side | ledger band | 572.0 | 10.38% | 2.68% | - | ok |
| front | spark ledger dash | 203.3 | 3.20% | 0.95% | 3–15% | ok |
| back | spark ledger dash | 203.3 | 3.20% | 0.95% | 3–15% | ok |
| side | spark ledger dash | 200.2 | 3.63% | 0.94% | 3–15% | ok |
| front | safety control cap | 1134.1 | 17.83% | 5.31% | ≤15% obj | ok |
| back | mark cell | 43.6 | 0.68% | 0.20% | 3–15% | CHECK |
| front | amber event dot | 5.3 | 0.08% | 0.02% | ≤0.15% | ok |

**Totals.** Spark 650.3 mm² = 3.05% of the object. Amber 5.31 mm² = 0.025%. Safety orange 2786.9 mm² = 13.05% of the object (50.2% front / 41.6% rear).

### The ANSI translation

ANSI/ISEA 107 legislates *area*, not hue: a coverage ratio, with ≥40% of the required material on the front and ≥40% on the back. A handheld cannot carry a garment's 775 in² without becoming an alarm object — that is exactly why BEACON was demoted from hero to field SKU. So the FIELD quotes the ratio, not the square inches:

- safety orange = 2786.9 mm² = **13.1%** of the 21352 mm² visible surface (ceiling 15%)
- front carries **50.2%** of the orange, rear **41.6%** (both ≥40%: findable from either side)
- the spark ledger dash survives at 3.20% of the face — the family signature is not traded away for the safety channel
- the two hi-vis signals never share a surface: orange is areal/permanent, amber is punctate/transient, and there is an 8 mm sand gap between orange and spark. Two hi-vis signals in one field cancel each other's findability.

## 5. Screen & interaction

- OLED 128x64 at 0.2687 mm square pixels — the pixel grid is square by construction, so 1 px = 1 px at any integer scale.
- Glass field 36×22 = 792 mm² = **12.5% of the face**; lit aperture 34.4×17.2 = 592 mm² = 9.3%. The 42% figure in the brief is reachable only as the black glass: a 2:1 lit aperture at 42% of a 60×106 face would need to be 62 mm wide, wider than the body. The console carries the area; the ink carries the message.
- Three states only: boot (wordmark + morse rail, no easing — it steps), idle count (4.0 s breath), arrival (LED first, screen +90 ms behind: light before thought).
- Press is the only state change the hand can cause. No power switch: wake on press, deep sleep after 60 s — the SCR-536 gesture, kept.
- One LED inside the control rim: idle 1 Hz breathe, press solid, release 400 ms decay.

## 6. Assembly & service

- **Parts:** body (sand PETG), faceplate (loam, gasket groove), button cap (safety-orange PETG), light pipe (amber translucent).
- **Closure:** 2 × M3 heat-set inserts (4.2 printed hole, 6.7 deep, boss OD 7.2) + 2 cantilever snaps — snaps on the long edge, screws on the short edge, never both.
- **Open in ≤20 s with one 2.5 mm hex key.** No glue anywhere.
- **Service:** battery is user-replaceable without tools beyond the door latch; the control cap is a separate printed part, so it is also the colour-change part and the logo part — one part number, three jobs.
- **Weight budget:** ≤120 g at 20% infill. Over budget, remove interior rib, never wall.

## 7. Bill of materials

| part | qty | $ / build | note |
|---|---|---|---|
| 128×64 OLED module | 1 | 8.00 |  |
| ESP32-C3 SuperMini | 1 | 4.00 | estimate |
| 30 mm arcade microswitch | 1 | 4.50 | under the 38 mm gloved cap |
| 5 V active buzzer 12 mm, 10-pack | 1 | 0.70 |  |
| 2×AAA holder | 1 | 0.70 |  |
| 2 mm silicone O-ring cord | 1 | 1.60 | re-priced: $8 buys 5 builds at 0.4 m |
| M3 heat-set inserts + screws, 100 ea | 1 | 0.24 | 4 exposed heads |
| 8×3 mm neodymium discs, 20-pack | 1 | 0.40 | wall mount |
| Matte safety-orange PETG | 1 | 0.80 |  |
| Paracord 2 mm + cord lock | 1 | 1.20 |  |
| **total** | | **22.14** | ceiling $25.00 |

Every line is a parts-menu item except the MCU, which is an estimate. The menu's $8/build O-ring figure is re-priced to $1.60 on the FIELD: $8 buys 2 m of cord, which is five builds at 0.4 m, not one.

## 8. Open items / what would break first

- Orange at 13.9% is inside the 15% ceiling but only just: adding a strap, a sticker or a second orange part breaks the gate. The budget is spent.
- The 4 exposed screws are the one deviation from the "2 screws on the short edge" rule. They are the SKU's rugged tell and they cost 0.8 mm of faceplate margin.
- The gasket groove only seals if the cord is 2.0 mm and the groove is printed at 0.16 mm layers; at 0.20 the groove floor strings and the seal is cosmetic.
