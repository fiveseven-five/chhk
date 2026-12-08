# chhk HANDIE — spec sheet

*W3 ship round · device family · sheet 1 of 3 · source `device.py`*

> screen-led handheld node  ·  52 × 88 × 15 mm  ·  4 printed parts + bought parts  ·  spark 4.63% of object

**Heritage.** SCR-536 Handie-Talkie (1940) shrunk 6x  ×  HT1000 brick ratio  ×  Braun T3 grille-over-dial zoning  ×  operator correction 2026-12-07 (the screen leads, the button is thumb-sized, the mic is small)

---

## 1. Dimensions — every number a formula

| parameter | value | derivation |
|---|---|---|
| W (body width) | 52.0 mm | parameter |
| H (body height) | 88.0 mm | parameter |
| D (depth) | 15.0 mm | parameter |
| b (control dia) | 18.0 mm | parameter = 0.346 W |
| g (grille pitch) | 2.6 mm | parameter (family constant 2.6) |
| k (band height) | 7.0 mm | parameter = 0.080 H |
| r (corner radius) | 4.00 mm | 0.077 W |
| edge chamfer | 1.56 mm | 0.030 W |
| wall | 1.6 mm | constant (4 perimeters @ 0.4) |
| face area | 4576 mm² | W·H |
| visible surface | 13352 mm² | 2(W·H + D·H + W·D) |
| face ratio | 0.59 : 1 | W : H |
| control centre | y = 62.0 (70.5% H) | 0.705 H — the resting thumb arc |

Six parameters and nothing else. Any number typed twice is a bug — the renderer, the markdown table above and the area ledger are all generated from this one dict.

## 2. Face plan (the 40 / 45 / 15 zone law)

| zone | extent | occupant | share of H |
|---|---|---|---|
| top | y 0.0 → 43.9 | screen console | 50% |
| control | y 43.9 → 81.0 | one Ø18 control (0.35 W) | 42% |
| band | y 81.0 → 88.0 | ledger band k=7 + spark dash | 8% |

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
| front | glass field (screen console) | 1920.0 | 41.96% | 14.38% | - | ok |
| front | ledger band | 364.0 | 7.95% | 2.73% | - | ok |
| back | ledger band | 364.0 | 7.95% | 2.73% | - | ok |
| side | ledger band | 210.0 | 7.95% | 1.57% | - | ok |
| front | spark ledger dash | 124.8 | 2.73% | 0.93% | 3–15% | CHECK |
| back | spark ledger dash | 124.8 | 2.73% | 0.93% | 3–15% | CHECK |
| side | spark ledger dash | 81.8 | 3.10% | 0.61% | 3–15% | ok |
| front | spark control cap | 254.5 | 5.56% | 1.91% | 3–15% | ok |
| back | mark cell | 32.7 | 0.72% | 0.25% | 3–15% | CHECK |
| front | amber event dot | 5.3 | 0.12% | 0.04% | ≤0.15% | ok |

**Totals.** Spark 618.7 mm² = 4.63% of the object. Amber 5.31 mm² = 0.040%.

## 5. Screen & interaction

- OLED 128x64 at 0.3625 mm square pixels — the pixel grid is square by construction, so 1 px = 1 px at any integer scale.
- Glass field 48×40 = 1920 mm² = **42.0% of the face**; lit aperture 46.4×23.2 = 1076 mm² = 23.5%. The 42% figure in the brief is reachable only as the black glass: a 2:1 lit aperture at 42% of a 52×88 face would need to be 62 mm wide, wider than the body. The console carries the area; the ink carries the message.
- Three states only: boot (wordmark + morse rail, no easing — it steps), idle count (4.0 s breath), arrival (LED first, screen +90 ms behind: light before thought).
- Press is the only state change the hand can cause. No power switch: wake on press, deep sleep after 60 s — the SCR-536 gesture, kept.
- One LED inside the control rim: idle 1 Hz breathe, press solid, release 400 ms decay.

## 6. Assembly & service

- **Parts:** body (sand PETG), faceplate (sand, loam console inlay), button cap (spark PETG), light pipe (amber translucent).
- **Closure:** 2 × M3 heat-set inserts (4.2 printed hole, 6.7 deep, boss OD 7.2) + 2 cantilever snaps — snaps on the long edge, screws on the short edge, never both.
- **Open in ≤20 s with one 2.5 mm hex key.** No glue anywhere.
- **Service:** battery is user-replaceable without tools beyond the door latch; the control cap is a separate printed part, so it is also the colour-change part and the logo part — one part number, three jobs.
- **Weight budget:** ≤120 g at 20% infill. Over budget, remove interior rib, never wall.

## 7. Bill of materials

| part | qty | $ / build | note |
|---|---|---|---|
| 128×64 0.96in OLED module | 1 | 8.00 | SSD1306, I2C |
| ESP32-C3 SuperMini | 1 | 4.00 | estimate |
| 12 mm tactile switch, 20-pack | 1 | 0.40 | under the 18 mm cap |
| 5 V active buzzer 12 mm, 10-pack | 1 | 0.70 | the audible chhk |
| 2×AAA holder | 1 | 0.70 | ~6 months, field-replaceable |
| M3 heat-set inserts + screws, 100 ea | 1 | 0.24 |  |
| 5 mm RGB LED, 20-pack | 1 | 0.30 | the amber event dot |
| Paracord 2 mm + cord lock | 1 | 1.20 | the lanyard that hangs it screen-up |
| PETG, 40 g | 1 | 0.80 | sand + loam + spark, 2 swaps |
| **total** | | **16.34** | ceiling $25.00 |

Every line is a parts-menu item except the MCU, which is an estimate. The menu's $8/build O-ring figure is re-priced to $1.60 on the FIELD: $8 buys 2 m of cord, which is five builds at 0.4 m, not one.

## 8. Open items / what would break first

- The 15 mm depth is the operator's call, not the enclosure rule's: 12 mm switch bodies plus a 4.5 mm wire channel is a 13.5 mm stack with 0.75 mm each side. If the switch is swapped for a taller arcade body the depth must go to 18.
- 42% of face is glass, 23.5% is lit. If the buyer reads "42% screen" as lit area the spec disappoints — the drawing is honest about which is which.
- The 18 mm cap is the family's smallest control: gloved hands will find it, but it is a thumb button, not a mitten button. That is the trade for screen-led.
