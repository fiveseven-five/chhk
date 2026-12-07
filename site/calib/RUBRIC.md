# CHHK BRAND RUBRIC — FROZEN 2026-12-07 (before any lane work was seen)

Derived from study/PRINCIPLES.md (5 strands, 68 exemplars). Scale 0-4 per criterion.
Hard gates are pass/fail: fail any gate = the artifact is rejected regardless of score.
Frozen BEFORE lanes begin; changes now require an operator decision recorded in git.

## Hard gates (pass/fail, non-scoring)

- G1 GENERATIVE: every mark produced by a seeded, parametric engine (code in repo).
  Hand-tuned bezier paths = fail. Same seed + params = identical output (re-run check).
- G2 MORSE TRUTHFULNESS: every texture/mark element must decode to the C·H·H·K call
  sign or the ITU 1:3:1:3:7 timing. Decorative dashes = fail. (B: "never invent Morse")
- G3 SCREEN-LED: on any device visual, the screen is the dominant face element
  (>=40% of face width) and the object reads as a companion, not a voice appliance.
  A face-dominant grille = fail. (operator correction, v2)
- G4 LICENCE: Fontshare files never committed; wordmark ships as outlines; only
  OFL fonts in the public repo. (C rule 8)
- G5 CLARITY (M16): one glance answers "what does the button do." The three send
  layers (receive / hold-PTT voice / tap-Morse) must be legible in the artifact or
  its accompanying demo. Confused affordances = fail.

## Scored criteria (0-4, weight)

1. SIGNAL HIERARCHY (w15): the eye lands on the Morse marks first, type second,
   chrome never. 4 = marks unmistakably lead; 0 = decoration noise.
2. CRAFT OF TEXTURE (w15): texture reads as press/pop-art craft (two dot sizes, one
   ink, quantized states) not as a filter (size ramps, gradients, blur). (B rules)
3. TYPE DISCIPLINE (w10): Switzer 700 outlines for wordmark / Geist for work;
   strip dot = 0.235 cap; strip locked to ink width; no tier crossover. (C rules)
4. MOTION TRUTH (w12): animation follows protocol physics — 60ms/unit, no easing
   where radio is linear, digits click not morph, idle breathe 15/min, frozen
   wordmark. Violations of stated timing = cap 2. (D storyboard)
5. DEVICE HIERARCHY (w12): screen > button > voice; portrait handheld; battery
   door + labels zone; 5 features max on face; integer OLED scaling. (D+E v2)
6. BUTTON AS MARK (w10): one primitive, 0.2237 radius discipline, amber waiting
   dot only in its sanctioned place; the button's silhouette could be the logo.
   (A rules_button + E rules_button_hero)
7. SCALE SURVIVAL (w10): at 21px the mark still reads (antenna >=2px, notch visible,
   mid-tone <35%); at 512px nothing new appears. Render 21/48/96/512 ladder. (A)
8. PALETTE DISCIPLINE (w6): paper/ink/teal only; amber ONLY as waiting-mail event
   (LED, waiting dot, peak dot). Amber as decoration anywhere = cap 1. (v1 palette)
9. COMPOSITION (w5): device 58-64% viewport hero or 34-38% inline; screen = darkest
   mass; contact shadow projected; TE-crop allowed. (D rules)
10. SWAGGER (w5): the subjective one — memorability, radio-soul, "one signature
    move." Juror must cite WHICH move. A score without a named move = invalid.

TOTAL: 100. Thresholds are SET BY CALIBRATION, not by fiat — see calib/CALIBRATION.md
(measured 2026-12-07): ACCEPT >= 55 & no criterion < 2; REVISE 30-54.9; PARK < 30.

## Anchors (0 / 2 / 4)
- Each criterion carries a 4-anchor from the study exemplars (e.g. SIGNAL HIERARCHY 4
  = Braun T3 "grille over dial" clarity; CRAFT 4 = Lichtenstein fixed-size Ben-Day;
  DEVICE 4 = TE front-elevation hero crop; SCALE 4 = Vercel triangle at 21px).
  Anchors listed in calib/anchors.md; the juror scores against anchors, not vibes.
