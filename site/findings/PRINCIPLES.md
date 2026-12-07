# CHHK Brand Sprint — PRINCIPLES (synthesis of 5 strands, 2026-12-07)

Derived from strands A (logo construction), B (texture craft), C (type), D (machine
in context), E (physical device). Every rule traced to its strand. This file is the
input to the rubric — the rubric is frozen AFTER this, BEFORE any lane work is scored.

## The one idea
**The Morse transmission is the brand.** The encoding of C·H·H·K (1:3:1:3:7 ITU
timing) is the single generative source: it drives the strip, the halftone cells,
the ASCII run-lengths, the dot-plane excitations, the OLED rail, the boot animation,
and the physical button's blink grammar. Texture is never decoration; every mark must
decode back to the call sign. (B: ITU-R M.1677; Morse typeface exemplar)

## Twelve build rules

1. **All marks are functions.** Whitney's W is a runtime-filled polyline; CBS Eye is
   3 radii + 2 centres; Mastercard is one parameter. Every CHHK mark is a seeded
   function of named parameters — no hand-drawn paths, ever. (A)

2. **Stroke is 0.12H, constant, never tapered.** Swoosh's 7.7:1 taper dies at 21px;
   cap taper at 2:1 or eliminate it. Deutsche Bank's 0.14 ratio is the safe floor.
   (A: Nike, Deutsche Bank exemplars)

3. **The walkie outline is one open path, zero pen lifts.** 10 points: body + antenna
   + flag sharing one stroke (V&A deletion rule). Antenna at 0.68x body width; flag
   hoist 0.13H, fly 0.20H, notch 0.35xfly, rake 8°. Overall aspect 0.50:1. (A)

4. **Two-tier fallback is Morse, not smaller type.** Full mark with cursive script
   only at >=64px; below that the script becomes one Morse C at dot 0.018H. (A)

5. **The button is one rounded-rect primitive.** Radius 0.2237xmin (60% squircle),
   ban 0.03-0.09h; two values max (face 0.82h, rim 0.09h); at 21px the rim is the
   only depth cue — no shadow, gradient, or highlight. Amber dot 0.10h at (0.78w,
   0.22h) = waiting, nowhere else. (A; E: physical button 0.58-0.62W matches)

6. **Texture carries the Morse timing, exactly.** Dot=1 cell/unit/char/dot,
   dash=3, gaps 1/3/7. Two dot sizes only (1 and 3) — a third size is a filter,
   not pop-art craft (Lichtenstein). Dot-plane stepping is quantised (3 states),
   phase-hashed 0-15%, radial wavefront, 1/r decay with 40% floor, idle 97% at
   rest, amber = event not state. (B)

7. **Type is the transmitter; marks are the signal.** Switzer 700 (never 900)
   wordmark as SVG outlines; Geist Sans/Mono as the working voice (OFL, committable).
   Morse strip: dot = 0.235 x cap height (Switzer's own period), strip locked to
   the wordmark's 2.795em ink width, bottom-aligned on the baseline. Mono is the
   data voice only; nothing crosses tiers. (C)

8. **Licence hygiene is structural.** Fontshare: self-hosted unmodified woff2,
   never subset/converted/committed — wordmark ships as outlines. Public repo
   carries only Geist woff2 + OFL notice. (C)

9. **The device renders as a 2D front elevation.** 3/4 views from flat fills read
   counterfeit. Face tones step >=8/15/5 L*; screen is THE darkest mass (one
   element below L*8); contact shadow projected from footprint. Detail budget:
   5 face features max. Integer-scaled OLED only (3x = 384px). (D)

10. **The OLED is a 4.01:1 strip with immutable zones.** Rows 0-15 primary /
    16-23 reserved seam / 24-28 Morse rail (2px units, 43 units for CHHK) / 29-31
    blank. Nothing below 10px cap or 2px stroke; never spell 'new' at 1x; three
    states only; four grey levels, dithered. (D)

11. **Animation is the protocol played, not decoration.** Boot = cold steps then
    the real 20wpm transmission (drawing IS the timing); idle = 15 breaths/min
    sine with frozen wordmark; arrival = LED first, screen +90ms, digits click
    (3 frames, no tween); network = 240ms/hop LINEAR, 3 hops, nodes >=380px apart.
    No easing where radio physics says constant. (D)

12. **The physical object is the logo at 1:1.** Body 64x112x22 (handheld box,
    generation refused outside 58-72/96-132/18-25); button 38mm = 0.59W = MIL
    gloved-hand minimum; silhouette = circle + keying flat + index notch; cap is
    the accent part = the mark; click audible at 1m. Enclosure: 6 named parameters,
    walls 1.6mm, zero supports, four parts, hi-vis <=15% (BEACON is the field SKU,
    not the hero). (E)

## Rejected paths (recorded so the loop doesn't rediscover them)
- Tapered hero strokes (Nike rule broken at small size)
- Third halftone dot size / continuous ramps (Photoshop-filter read)
- Clash Display or any serif for the mark (competes with Morse dots / wrong register)
- 3/4-view device renders from flat fills (counterfeit read)
- 1px-scroll dither animation (flash hazard)
- Full bright-rugged hero device (alarm register; BEACON stays field SKU)
- Spelling 'new' on the OLED at 1x (below stroke floor)
- Hand-placed bezier marks (Airbnb class — impossible to generate)
