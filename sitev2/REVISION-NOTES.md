# website-v2 — REVISION NOTES (the factory gauntlet, 2026-12-07)

Operator: "The website feels really strong. The copy isn't perfect but it's an excellent
starting place. A real series of devices will feel amazing here. I don't think it would
pass the factory rubric though."

This revision ran the full factory gauntlet. **14 findings, all fixed below.**

## 1 · Guidelines audit (accessibility + standards)
- **Contrast failures fixed**: clay-on-loam 2.74:1 and #7A6952-on-sand 4.17:1 both failed —
  replaced with AA-checked tokens (.72/.62 alpha inks).
- **Invisible input focus** — now a visible 2px focus ring (verified via keyboard Tab walk).
- Added: safe-area insets, 44px touch targets, mobile menu, skip link, semantic HTML fixes,
  OG/twitter meta, apple-touch icon, favicon.svg, `prefers-reduced-motion` handling,
  print stylesheet.

## 2 · Copy rewrite (the dual register)
- Hero headline: **"A field radio for the internet's bad day"** promoted to the lead.
- "Smoke signals for a world that keeps dropping the line" **retired** — the operator
  flagged the "signal the app" collision; "Smoke Signal" removed site-wide as a name.
- Hero subheading tightened; AI-tic cadence cut in the agents section.

## 3 · Slop audit (human-design-gate poison pills — ALL removed)
Section numbering 01–07 · all italics/`<em>` · mono-caps breadcrumbs · bordered containers ·
fake ticket/log chrome · glassmorphism · CSS gradients · the oversized spark panel.
One sans family, 4 hero type sizes, no dividers, 7 UI inks.
The mark is now spark-on-loam at ~5% ink — inside the area law.

## 4 · Facts audit (every number traced or marked)
- **"122k fuzz / 10-of-10" was false** — replaced with the audit's real numbers:
  5 batteries, 1,210+ cases, 0 accepted forgeries, 10 findings / 8 real / fixed.
- **"12 nodes" relabelled simulated** everywhere it appears.
- **BOM corrected**: the invented $23.40 line-item list replaced with the real $14.97
  parts sheet (BOM.md); ~$23 all-in explicitly labelled an estimate; the 0.91in OLED
  claim dropped.
- Gas 26,240 traced to DESIGN.md and labelled modelled at 20 gwei / $3k ETH.

## 5 · Device series (operator: "a real series of devices will feel amazing here")
The hardware section is rebuilt as a family: full-bleed dark stage with **Hail**, **T3
Node**, and **Field** drawn to scale from the device specs; three role cards; the BOM
note; the breathing-light line. A real product line slots straight in.

## Scores
- Site rubric self-predicted: **93/100** (first_impression 23, register_fidelity 19,
  copy_voice 14, performance 15, spark_discipline 14, completeness 8)
- Human-design-gate self-audit: **9.0/10** (Design 9.2, Usability 9.3, Creativity 8.9,
  Content 9.2) — zero poison pills remaining.

## Honest residuals
- The self-audit is a self-audit — the human-design-gate score should be verified by
  a second instrument before "shipped" is claimed.
- The type wave was in flight during this revision: the hero wordmark is still the
  placeholder display face and swaps the moment the type locks.
- "Hail" rename applied post-hoc (4 references) — a final copy pass should catch any
  register drift from the rename.
