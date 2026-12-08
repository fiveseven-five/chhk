# ASSEMBLY — chhk, built at the kitchen table

**The whole device is a recipe.** Five printed parts, one bought board, eight solder
joints, two AAA cells. No glue, no screws into bare plastic, no supports, no
paint. If a step needs a tool you don't have, the step tells you the substitution.

Three SKUs share one architecture. Read the sections that apply to yours:

| | HAIL | T3 NODE | FIELD |
|---|---|---|---|
| what it is | screen-led handheld | grille-over-disc desk node | sealed, wall-mountable field node |
| body | 52 × 88 × 15 mm | 64 × 112 × 24 mm | 60 × 106 × 26 mm |
| printed parts | 5 | 5 | 5 |
| print mass | 19.8 g | 48.2 g | 36.0 g |
| print time | 1 h 33 | 3 h 11 | 2 h 30 |
| bought parts | $16.34 | $18.94 | $22.14 |
| control | Ø18 thumb cap, 12 mm tact | Ø38 dial, 30 mm arcade | Ø38 gloved cap, 30 mm arcade |
| screen | 0.96″ 128 × 64 behind glass | 0.91″ 128 × 32 read through the grille | 0.96″ 128 × 64 behind glass |
| how it opens | push the band down, 2 × M3 | 2 × M3 at the short edge, door on the back | 4 × M3 on the face |

Print times and masses are computed from the exported meshes at the settings in §2.6 and
on a 0.4 nozzle at 6.4 mm³/s sustained. Your slicer will disagree by ±20% and it is not
wrong; it just accelerates differently.

---

## 0. Before you start

### 0.1 Tools

You need nine things. Five of them you own.

| tool | why | if you don't have it |
|---|---|---|
| soldering iron, fine tip | 8 joints, 2 of them on a 1.27 mm pitch | borrow one; a €15 temperature-controlled iron is enough |
| solder, 0.6 mm, lead-free | ~0.4 g per build | any 0.5–0.8 mm rosin-core works |
| flush cutters | leads, cord | nail clippers work once, then don't |
| 2.5 mm hex driver | the only fastener in the build | a 2.5 mm bit in any handle |
| 240 °C capable iron tip for inserts | 2–4 heat-set inserts | the same iron, turned up; a flat tip is better than a point |
| steel rule, 150 mm | checking the print is flat | any straight edge |
| tweezers | the LED legs, the cord lock | fingers, slowly |
| multimeter | continuity before you power up | the first-boot checklist catches it, later and louder |
| USB-C cable + computer | flashing | any data cable, not a charge-only one |

Optional and worth it: a 3 mm slot screwdriver (prying the door), a 40 mm swatch of
each filament (colour check before the real print), a small clamp (holding the faceplate
while the inserts cool).

### 0.2 Time

| stage | HAIL | T3 | FIELD |
|---|---|---|---|
| print | 1 h 33 | 3 h 11 | 2 h 30 |
| inserts + dry fit | 15 min | 20 min | 25 min |
| harness | 25 min | 25 min | 30 min |
| flash | 10 min | 10 min | 10 min |
| close + first boot | 10 min | 15 min | 20 min |
| **total, one sitting** | **~2 h 30** | **~4 h 20** | **~3 h 55** |

You do not have to do it in one sitting. The build tolerates being put down: nothing is
glued, nothing is potted, every stage is reversible except the heat-set inserts.

### 0.3 Safety, plainly

- **The iron is 240 °C.** Heat-set inserts go in with the iron *off the stand and in your
  hand*, on a silicone mat, with the part clamped. If the part moves, stop.
- **PETG off-gasses.** Print in a ventilated room. It is not dangerous; it is not nothing.
- **AAA cells.** Do not solder to a cell. The holder has tabs; use them. If a cell gets
  hot, stop and replace it — a venting alkaline cell ruins the build and the afternoon.
- **This is not a rescue device.** chhk is a mesh notifier with a 200–400 m radio and no
  satellite. It is not a PLB, an EPIRB, or a substitute for one. The brand line about
  "the tool you need if things take a bad turn" is about a device that works when the
  network doesn't — not about a device that summons help. See §0.4.

### 0.4 What "works without the mesh" actually means

Out of the box, one device is a complete object: it boots, shows the wordmark, counts
nothing, clicks when you press it, and sleeps. That is the whole of what one node does,
and it is honest.

Two nodes make a mesh. There is no router, no account, no server, and no pairing with a
phone: ESP-NOW is peer-to-peer, so range is the only infrastructure. Three nodes forward
for each other. A message typed on the web app reaches the mesh through one node that is
plugged into USB; if none is, the mesh still carries messages between the nodes it has.

What is *not* here: end-to-end encryption beyond the mesh's own key (§4.6), delivery
guarantees, or a mesh that survives a node being switched off mid-message. This is a
notifier, built to be understood. Nothing in it is secret except your messages.

---

## 1. Sourcing

Every line below is a line in the device's bill of materials, at the price the BOM
carries. The total is the number the rest of the project quotes; if you substitute, the
total moves and the table says by how much.

### 1.1 HAIL — $16.34

| # | part | qty | $ / build | what arrives | substitution | delta |
|---|---|---|---|---|---|---|
| 1 | 128 × 64 0.96″ OLED, I2C, SSD1306 | 1 | 8.00 | a 27 × 27 mm module, 4 pins, 3.3 V | 1.3″ SH1106 128 × 64 ($9.50): bigger window, print the faceplate with `WINDOW` at 30 × 24; or 0.91″ 128 × 32 ($7.00): half the rows, edit the firmware's `PANEL_H` | +1.50 / −1.00 |
| 2 | ESP32-C3 SuperMini | 1 | 4.00 | 22.5 × 18 mm, USB-C, 4 MB flash | ESP32-S3-Zero ($6.00), same footprint, build `-DCHHK_MCU=s3`; or XIAO ESP32C3 ($5.00), change 4 pin defines in `board.h` | +1.00 to +2.00 |
| 3 | 12 mm tactile switch, 20-pack | 1 | 0.40 | 20 switches, 6 × 6 mm body, 4.3 mm stem | any 6 mm through-hole tact; shorten the cap stem by the difference (2.4 mm is drawn for a 4.3 mm stem) | 0 |
| 4 | 5 V active buzzer, 12 mm, 10-pack | 1 | 0.70 | 10 buzzers, 2 leads | **buy 3 V active, not 5 V** — see §1.4. Same price, same 10-pack | 0 |
| 5 | 2 × AAA holder with tabs | 1 | 0.70 | 57 × 25 × 14 mm plastic holder, or 2 PCB clips | 2 × AAA PCB clips + a printed strap: cheaper, 1.2 mm thinner, more soldering | −0.20 |
| 6 | M3 heat-set inserts + screws, 100 ea | 1 | 0.24 | 100 inserts (4.0 × 6.0) + 100 M3 × 8 | M3 × 8 self-tapping into a 2.7 mm hole: print the body with `INS_D=2.7`, no iron needed, holds twice then strips | −0.20 |
| 7 | 5 mm RGB LED, 20-pack | 1 | 0.30 | 20 LEDs, 4 legs | 5 mm amber LED, 20-pack ($0.20): one resistor instead of three | −0.10 |
| 8 | 2 mm paracord + cord lock | 1 | 1.20 | 3 m + 2 locks | 2 mm reflective cord, or a 3 mm shock cord (needs the Ø5 bore opened to 5.6) | 0 |
| 9 | PETG, 40 g | 1 | 0.80 | sand + loam + spark, two colour swaps | PETG-HF prints cleaner; ASA if the device lives in a car. **PLA will creep at 55 °C** and the band will not hold | +0.10 |
| | **total** | | **16.34** | | | |

### 1.2 T3 NODE — $18.94

| # | part | qty | $ / build | what arrives | substitution | delta |
|---|---|---|---|---|---|---|
| 1 | 128 × 32 0.91″ OLED strip, I2C | 1 | 8.00 | 27 × 12 mm module | 0.96″ 128 × 64 ($8.00) mounted sideways: two rows instead of one, edit `PANEL_H` | 0 |
| 2 | ESP32-C3 SuperMini | 1 | 4.00 | as above | as above | +1.00 to +2.00 |
| 3 | 30 mm arcade microswitch | 1 | 4.50 | 30 mm body, 3.5 N, 4 mm throw, 2 leads + 2 for the lamp | any 30 mm snap-in microswitch; if it has a 12 V lamp, ignore the lamp leads | −1.00 |
| 4 | 5 V active buzzer, 12 mm, 10-pack | 1 | 0.70 | as above | 3 V active, as above | 0 |
| 5 | 2 × AAA holder | 1 | 0.70 | as above | as above; the desk node can also run from USB-C with no cells | 0 |
| 6 | M3 heat-set inserts + screws | 1 | 0.24 | as above | as above | 0 |
| 7 | PETG, 52 g | 1 | 0.80 | sand + loam | as above | 0 |
| | **total** | | **18.94** | | | |

### 1.3 FIELD — $22.14

| # | part | qty | $ / build | what arrives | substitution | delta |
|---|---|---|---|---|---|---|
| 1 | 128 × 64 0.96″ OLED | 1 | 8.00 | as above | as above | 0 |
| 2 | ESP32-C3 SuperMini | 1 | 4.00 | as above | as above | 0 |
| 3 | 30 mm arcade microswitch | 1 | 4.50 | as above | as above | −1.00 |
| 4 | 5 V active buzzer | 1 | 0.70 | as above | 3 V active, as above | 0 |
| 5 | 2 × AAA holder | 1 | 0.70 | as above | as above | 0 |
| 6 | 2 mm silicone O-ring cord | 1 | 1.60 | 2 m of cord — five builds at 0.4 m | 2 mm silicone cord by the metre ($4/m): one build costs $1.60, same | 0 |
| 7 | M3 heat-set inserts + screws | 1 | 0.24 | as above | as above | 0 |
| 8 | 8 × 3 mm neodymium discs, 20-pack | 1 | 0.40 | 20 magnets, 10 builds' worth | 8 × 2 mm: the pocket is 3.4 deep, so add a 1 mm printed shim | −0.10 |
| 9 | Matte safety-orange PETG | 1 | 0.80 | 40 g | any orange PETG; **do not** substitute paint — the area law is measured on the part | 0 |
| 10 | 2 mm paracord + cord lock | 1 | 1.20 | as above | as above | 0 |
| | **total** | | **22.14** | | | |

### 1.4 The five substitutions that actually matter

**Buzzer voltage.** The BOM says *5 V active buzzer*; 2 × AAA gives 3.0 V, and a 5 V
buzzer at 3 V is a whisper. Buy **3 V active** (or a 2–5 V wide-range part). Same 12 mm
can, same 10-pack, same price. If you already own the 5 V parts: they work from the
USB-C rail on the bench and they will not carry outside.

**OLED size.** The 0.96″ module's lit area is 21.7 × 10.9 mm. The drawing's "lit aperture
46.4 × 23.2" is the *glass field* (the dark console), not the pixels — the console is
48 × 40 on HAIL because the console is the mass, and the light is what the panel gives.
A 1.3″ panel fills more of the console and needs a bigger window; the faceplate parameter
`WINDOW` is a two-number edit in `export.py`. Everything else in the build is unchanged.

**PETG, not PLA.** PETG at 1.6 mm walls is the enclosure rule, and it is a *thermal*
rule: a device left on a car dashboard reaches 60 °C and PLA creeps at 55. PETG also
flexes where the band needs to flex. If you print PLA, print it, use it indoors, and do
not hang it in a greenhouse.

**The AAA holder.** The BOM's holder is 57 × 25 × 14 mm. HAIL's bay is 46 × 22.4 ×
10.9 — the holder does not fit, and no amount of pushing makes it. HAIL uses two bare
cells in the printed troughs and two nickel strips (or 2 × AAA PCB clips, $0.60, which do
fit). T3 and FIELD have the depth for the holder and should use it. The $0.70 line stays
in the BOM because two of the three SKUs spend it.

**The inserts.** Heat-set inserts make the case openable twenty times. Self-tapping
screws into PETG make it openable twice and then it is a glued case with extra steps. The
inserts cost $0.24 for a hundred. This is the one place the BOM's cheap option is also
the right one.

### 1.5 What is not in the BOM (the drawer list)

The BOM is bought parts. It assumes a bench. These five things cost about $0.20 and
nobody sells them in ones:

| item | qty | allowance | note |
|---|---|---|---|
| 68 Ω resistor, ¼ W | 1 | $0.01 | the amber LED from 3.3 V. 100 for $1.10 |
| M2 × 5 self-tapping screw | 2 | $0.02 | the board's mounting holes |
| 3M 5952 VHB tape, 8 mm square | 2 | $0.05 | holds the OLED in its pocket; nothing else is glued |
| heat-shrink, 2 mm | 3 × 10 mm | $0.03 | the three lead pairs at the board |
| solder | 0.4 g | $0.05 | |
| **2 × AAA alkaline cells** | 2 | **$1.20** | not a BOM line, because you should not ship cells in a kit |
| **drawer total** | | **$1.36** | |

So the honest all-in figure is **$17.70 for HAIL, $20.30 for T3, $23.50 for FIELD**, with
cells, on a bench that already has an iron.

### 1.6 If you are building more than one

The pack sizes are the recipe's real economics. One order of the BOM's packs covers:

- 10 builds of buzzers (10-pack), 20 builds of switches (20-pack), 10 builds of LEDs
  (20-pack), 100 builds of inserts (100 ea), 5 builds of O-ring cord (2 m at 0.4 m),
  10 builds of magnets (20-pack), 2.5 builds of paracord (3 m at 1.2 m).
- The two things that do **not** amortise are the OLED ($8.00) and the MCU ($4.00), which
  are 73% of the HAIL BOM. That is the honest cost of a screen and a radio.

---

## 2. Printed parts

### 2.1 The parts

| part | HAIL | T3 NODE | FIELD | colour | layer | why it is a separate part |
|---|---|---|---|---|---|---|
| body | 7.5 g · 31 min | 13.6 g · 52 min | 14.0 g · 54 min | sand | 0.20 | the shell, the bay, the bosses |
| band | 1.8 g · 11 min | 2.9 g · 15 min | 3.7 g · 18 min | loam + spark (+ orange) | 0.20 | the colour law needs a Z axis; a ring gives it one |
| faceplate | 6.9 g · 29 min | 16.2 g · 61 min | 9.6 g · 38 min | sand (loam on FIELD) | 0.16 | apertures, the bore, the spigot |
| cap | 1.4 g · 10 min | 12.8 g · 49 min | 6.1 g · 26 min | spark / loam / safety | 0.16 | the colour-change part and the logo part |
| door | 2.2 g · 12 min | 2.7 g · 14 min | 2.6 g · 14 min | loam (safety on FIELD) | 0.16 | a door that opens is a part |

Five parts, every SKU, and the door is the one the drawing called a feature. A door that
opens is a part: fused into the body it would be an unprintable pocket, and screwed on it
would be four more fasteners. The band comes off in five seconds, which is why HAIL's
battery swap is the fastest of the three even though it is the smallest.

![printed parts, HAIL](diagrams/parts-hail.svg)
![printed parts, T3](diagrams/parts-t3.svg)
![printed parts, FIELD](diagrams/parts-field.svg)

`diagrams/parts-<sku>.svg` is 1:1 with the mass and time stamped under each part. Print it
and put it on the bench; check parts off as they come off the plate.

### 2.2 The stack

![the stack](diagrams/stack-hail.svg)

Depth is exaggerated 3:1 on that sheet so a 2.4 mm plate is visible; heights are true.
Body at the back, then the band wrapping the foot, then the faceplate on the rim, then the
cap standing 1.8 mm proud. The door sits under its aperture in the back.

### 2.3 The joint, in section

```
        FACE                           BODY
   ┌──────────────┐            ┌────────────────────────┐
   │  2.4 face    │            │                        │
   │ ┌──────────┐ │  rim face  │  1.6 wall ─┐           │
   │ │ spigot   │◄┼────────────┼─ 1.0 deep  │           │
   │ │ 1.0 high │ │            │            │  cavity   │
   │ └──────────┘ │            │            │           │
   └──────────────┘            └────────────┴───────────┘
        │ 0.3 clearance all round the spigot
        └ the spigot registers the plate; the rim face carries the load
```

The faceplate's spigot is a 1.0 mm tall ring standing 1.9 mm in from the outer edge. It
lands inside the body's cavity with 0.3 mm all round — that is the sliding fit constant,
and it is what stops the two halves racking when you press the button. The plate's inner
face sits on the body's 1.6 mm rim: face to face, no gasket, no glue.

### 2.4 Orientation, and why it is not your choice

Every STL is already in print orientation: **Z is the print axis and z = 0 is the bed.**
Drop the file on the plate and slice. Do not auto-orient, do not "lay flat" — the meshes
are already flat, and the only thing auto-orient can do is turn a bore into a bridge.

| part | bed contact | what that buys |
|---|---|---|
| body | the outer back face | every wall vertical; the bay, the bores and the bosses print clean; the rim's 0.5 chamfer is the only slope |
| band | the ring's bottom edge, axis vertical | the colour stripes are layer lines — this is the whole reason it is a separate part |
| faceplate | the outer front face | every aperture is a vertical bore; the console recess is the first 0.7 mm; the bed face is the face you look at |
| cap | the visible face | the bed face is the silk face. Do not sand it |
| door | the outer face | 0.6 mm lip on the plate, 1.5 mm plug standing up |

**Supports: none, anywhere.** Not "few". Every overhang in the family is ≤ 45°, every
bridge is ≤ 10 mm, every horizontal hole is a teardrop or a flat-topped slot. If your
slicer wants to add supports, the model is being read wrong.

### 2.5 Print order

1. **Band first.** It is 11–18 minutes and it tells you whether your Z-offset and your
   colour swap heights are right. If the spark stripe lands in the wrong place, you have
   lost 2 g of PETG, not 48.
2. **Body second.** The longest print and the one that must be flat. Check the first
   layer across the full footprint before you walk away.
3. **Faceplate third.** On T3 print a 40 × 40 coupon of the grille field first: 380 × 1.2
   holes through a 2.2 mm sheet is the one place a print failure costs a whole plate.
4. **Cap and door last.** They are small, they are the colour, and they are the parts you
   will reprint when you change your mind about the colour.

### 2.6 Settings

`print-settings.json` carries these per part. The short version:

| | value | why |
|---|---|---|
| material | PETG, matte | thermal + flex, §1.4 |
| nozzle | 0.4 mm | 1.6 mm wall = exactly 4 perimeters |
| layer | 0.20 structural, 0.16 faceplate/cap/door | layer steps read on sand; 0.16 on the face you look at |
| first layer | 0.20 | |
| perimeters | 4 | the wall *is* the part; there is no infill in a 1.6 mm wall |
| top/bottom | 5 / 4 | |
| infill | 15% gyroid (body), 25% (faceplate, cap, door), 0 % (band) | the band is all perimeter |
| supports | off | §2.4 |
| brim | 0, except T3 faceplate 3 mm | the grille plate is 2.2 mm of perforated sheet; it wants the brim |
| nozzle temp | 245 first / 240 | |
| bed | 85 first / 80 | textured PEI |
| cooling | 30–60%, off for 3 layers | PETG hates a cold first layer and loves a cool top |
| z-hop | 0.4 | the grille |
| retraction | 0.8 mm | direct drive; 4 mm if you have a Bowden |

### 2.7 Colour, and the one place it is a Z swap

The band is a ring printed with its axis vertical, so loam → spark → loam are all layer
changes. That is the entire reason the band is a separate part: the drawn ledger dash
sits at a constant height on the body, and a colour boundary at a constant height is not
a Z plane on a body printed back-down. A ring gives the stripe a print axis.

Swap heights, measured from the band's bottom edge (they are in `print-settings.json`):

| SKU | loam | spark | loam | safety orange | total band |
|---|---|---|---|---|---|
| HAIL | 0 → 2.15 | 2.15 → 4.85 | 4.85 → 7.00 | — | 7.0 mm |
| T3 | 0 → 2.46 | 2.46 → 5.94 | 5.94 → 8.40 | — | 8.4 mm |
| FIELD | 0 → 4.40 (orange) | 5.78 → 9.63 | 4.40 → 5.78 and 9.63 → 11.00 | 0 → 4.40 | 11.0 mm |

**The stripe wraps the corners.** The drawing insets the dash 3.1 mm from each corner
because a screen can stop a line and a printer cannot: a colour change is a layer, and a
layer goes all the way round. On HAIL that takes the printed spark from 4.63% of the
object (the drawing's measured figure) to about 7.7% — still inside the 3–15% law, but
worth knowing before someone audits the printed part against the sheet.

### 2.8 Tolerances, and what to do when it is tight

Everything printed is ±0.2 mm, and the mesh is drawn to that. In practice:

- **The cap does not drop into the bore.** The bore is Ø18.3 for a Ø18 cap. If it binds,
  the cause is elephant-foot on the bore's bottom edge, not the bore. Scrape the burr with
  a knife, do not ream the hole.
- **The band will not slide over the foot.** 0.2 mm clearance all round. Sand the foot's
  outer face with 240 grit, two strokes, and try again. Never sand the band's inner face:
  that is where the colour is.
- **The door will not seat.** Check for a blob on the rebate floor. The door has 0.15 mm
  all round and no compliance; a 0.3 mm blob is the whole fit.
- **The spigot will not enter.** The cavity's corners are the tightest place. A craft
  knife pass down each corner, once.
- **The grille sags on T3.** If two holes merge, the plate is under-extruding: raise the
  nozzle 5 °C and slow the perimeters to 35 mm/s.

### 2.9 What the numbers are worth

The exported meshes are audited on every build: every undirected edge is used exactly
twice (watertight), every directed edge exactly once (consistent winding), no degenerate
triangles, and the Euler characteristic matches the CSG kernel's genus. `python3
export.py --check` prints the table. If you edit a parameter, run it; a mesh that fails
those five tests will slice, print, and leak.

---

## 3. The build

### 3.1 Lay it out

```
   ┌─────────────┐   ┌───────────┐   ┌──────────────┐   ┌──────┐   ┌──────┐
   │    BODY     │   │   BAND    │   │  FACEPLATE   │   │ CAP  │   │ DOOR │
   │  7.5 g      │   │   1.8 g   │   │    6.9 g     │   │ 1.4g │   │ 2.2g │
   └─────────────┘   └───────────┘   └──────────────┘   └──────┘   └──────┘
        + board + OLED + switch + buzzer + LED + holder + 2 inserts + 3 screws
        + 2 cells + 1 m paracord + 1 cord lock
```

Sort the hardware into a dish. The two inserts and the three screws are the only
fasteners, and losing one costs a week.

### 3.2 Check the print before you touch the iron

1. **Flat test.** Body, back face down on the bench. Press each corner: no rock. A rock
   means the first layer lifted; heat the bed to 80 °C, put the body back on it for ten
   minutes with a weight, and let it cool slowly.
2. **Dry fit the faceplate** on the body with no hardware. It should drop on, spigot into
   cavity, and sit flush with a 0.3 mm line at the seam. If it stands proud, the spigot is
   fouling: §2.8.
3. **Dry fit the cap** in the bore from the *inside* of the faceplate. It should pass the
   bore and stop when its flange lands on the inner face.
4. **Dry fit the band** over the body's foot, from the bottom. It should slide 7 mm and
   stop against the shoulder. T3/FIELD: fit the door in its rebate and check it sits
   0.1 mm below the back face.

Nothing is screwed yet. This is the last moment where "it doesn't fit" is free.

### 3.3 Heat-set inserts — read this twice

```
        iron tip (240 °C)
             │
             ▼
        ┌─────────┐
        │  insert │   press straight down, 5 s, then hold still 20 s
        └────┬────┘
   ┌─────────┴─────────┐
   │  boss, 7.2 OD     │   the hole is 4.2 × 6.7, printed
   │  body, 1.6 wall   │
   └───────────────────┘
```

1. Iron to **240 °C**. Not 300: PETG strings and the boss deforms before the insert seats.
2. Insert on the tip, flat end down. Touch it to the hole and let the plastic soften —
   do not push.
3. Press **straight down** until the insert's flange is 0.2 mm below the boss's top face.
   Five seconds, then hold still for twenty while it cools. Moving it while it is soft is
   how an insert ends up crooked.
4. Check with a screw: it should thread in by hand for the first three turns and stop
   square. **Torque: 0.4 N·m, and that is not a suggestion.** PETG's insert pull-out is
   about 180 N; at 0.6 N·m you will feel the boss go soft and it will not come back.

HAIL and T3: two inserts, in the two bosses at the short edge, reached from the back.
FIELD: four inserts, in the four corner bosses, reached from the front (they are the four
screws you can see).

### 3.4 The cap goes in from the inside

Before anything else is in the faceplate, drop the cap through the bore **from the inner
face**. Its flange is wider than the bore, so it cannot fall out the front and cannot be
fitted from the front. It will sit loose and rattle; that is correct, the switch's spring
holds it.

```
   faceplate (inner face up)
   ┌──────────────────────────────┐
   │        ┌───────┐             │
   │        │  CAP  │  ← drop in from this side
   │        └───┬───┘             │
   │  ┌─────────┴─────────┐       │   flange Ø20.9 > bore Ø18.3
   │  │      bore         │       │
   └──┴───────────────────┴───────┘
```

### 3.5 The harness

Eight joints. Solder them on the bench, before the board goes into the case, with the
board held in a clamp or a blob of putty.

```
        ESP32-C3 SuperMini                    (pin numbers are the board's own labels)
        ┌──────────────────────┐
   5V ──┤5V              GPIO8├── SDA ──── OLED SDA
  GND ──┤GND             GPIO9├── SCL ──── OLED SCL
  3V3 ──┤3V3             GPIO3├── PTT ──── switch leg 1
        │                 GPIO4├── BUZ ──── buzzer +
        │             GPIO10   ├── LED ── 68R ── LED anode
        │              GPIO0   ├── VBAT ─  (optional divider)
        └──────────────────────┘
   switch leg 2 → GND        buzzer − → GND        LED cathode → GND
   OLED VCC → 3V3            OLED GND → GND
```

| joint | from | to | note |
|---|---|---|---|
| 1 | OLED VCC | 3V3 | |
| 2 | OLED GND | GND | |
| 3 | OLED SDA | GPIO8 | |
| 4 | OLED SCL | GPIO9 | |
| 5 | switch leg 1 | GPIO3 | either leg; the other goes to GND |
| 6 | switch leg 2 | GND | |
| 7 | buzzer + | GPIO4 **through a 2N7002 if your buzzer is 5 V** | 3 V buzzers drive direct |
| 8 | buzzer − | GND | |
| 9 | LED anode | GPIO10 via 68 Ω | amber: 2.0 Vf at 3.3 V |
| 10 | LED cathode | GND | |

Leave **60 mm** of slack on every lead. The harness folds once, into the channel beside
the bay, and 40 mm is not enough to fold.

![the harness](diagrams/harness.svg)

### 3.6 Flash before you close

Do §4 now, with the case open. You need the USB port, the board has to be reachable, and
the first boot is much easier to debug when you can see the LED and hear the buzzer
without a lid on.

### 3.7 Mount the board

The board sits on four printed standoffs in the body, two of which take M2 × 5
self-tapping screws. **0.12 N·m** — barely more than finger-tight; the standoff is PETG
and the screw is steel.

```
   body (back face down, looking into the cavity)
   ┌──────────────────────────────────────┐
   │   ○            ┌────────────┐        │
   │   │            │   board    │  ○ ○   │   ○ = standoff, 1.8 pilot
   │   │  BAY       └────────────┘        │
   │   │  2 x AAA                          │
   │   └─────────────                      │
   └──────────────────────────────────────┘
```

Route the harness along the bay's wall, not over it: the cells slide past.

### 3.8 Cells

T3 and FIELD: drop the holder into the bay, tabs toward the board, and solder its two
leads to `BAT+` and `GND` — or, if you used PCB clips, to the same pads. FIELD: press the
O-ring cord into the groove in the rim, all the way round, and cut it 1 mm long so it
compresses rather than buckles.

HAIL: the BOM's 2 × AAA holder is 57 × 25 × 14 mm and the bay is 46 × 22.4 × 10.9 — the
holder does not fit (§1.4). Put two bare cells into the printed troughs, spring end down,
and solder a nickel strip to each end wall, or use 2 × AAA PCB clips. That is why HAIL is
15 mm deep and not 19.

```
        HAIL bay, seen from the back with the door out
        ┌──────────────────────┐
        │  ╭────╮   ╭────╮    │   two AAA, side by side,
        │  │cell│   │cell│    │   long axis across the width
        │  ╰────╯   ╰────╯    │
        │  ─ nickel strip ─   │   contacts on the bay's end walls
        └──────────────────────┘
```

### 3.9 Close it

1. Faceplate on: spigot into cavity, cap stem toward the switch, press until the seam
   closes. You should hear the two long-edge snap pockets seat — a light click, not a
   crunch.
2. Band on: slide it up the body from the bottom until it stops against the shoulder. On
   FIELD the orange half goes to the bottom edge; the spark stripe is above it.
3. Screws: two (HAIL, T3) or four (FIELD). **0.4 N·m.** Tighten in a cross pattern, half a
   turn each, twice. A M3 into a heat-set insert does not need to be "tight"; it needs to
   be even.
4. Door: all three. Seat the plug, press the lip flush with a thumb. It should sit
   0.1 mm below the back face. FIELD: the door's gasket land is the same cord groove;
   wipe the cord with silicone grease before the last press.

### 3.10 The lanyard

Cut 1 m of 2 mm paracord, pass it through the Ø5 bore in the stub (HAIL, FIELD) or the
hoist loop (T3), and finish with a cord lock. The eye is 2.5 mm wall around a Ø5 bore —
it will take a fall, which is what it is for. **It is not an antenna.** The stub is a
lanyard eye and a silhouette cue; the radio is the PCB's own antenna, and no amount of
cord improves it.

---

## 4. Firmware

### 4.1 What you are flashing

The firmware is one Arduino sketch, GPL-3.0, no libraries beyond the ESP32 core and
`U8g2` for the panel. It does four things: draw three states, read one button, speak
ESP-NOW, and sleep.

| release | target | what changed |
|---|---|---|
| 1.0.0 | esp32c3 | first public build: boot, idle count, arrival, pair |

Version 1.0.0 is the version this cookbook was written against. The pin map below is the
contract; if you change it, change `board.h` and nothing else.

### 4.2 The board's pins, as used

| signal | pin | note |
|---|---|---|
| OLED SDA | GPIO8 | I²C, 400 kHz |
| OLED SCL | GPIO9 | |
| PTT | GPIO3 | `INPUT_PULLUP`, active low |
| buzzer | GPIO4 | 2.7 kHz, 90 ms on an arrival |
| amber LED | GPIO10 | PWM, 1 Hz breathe when idle |
| battery sense | GPIO0 | ADC1_CH0, optional divider |

### 4.3 Flash path A — a prebuilt binary (fastest)

```bash
python3 -m pip install esptool
# board in download mode: hold BOOT, tap RESET, release BOOT
esptool.py --chip esp32c3 --port /dev/tty.usbmodem1101 --baud 460800 \
  write_flash 0x0 chhk-1.0.0-esp32c3.bin
```

The release ships one merged image; flash it at `0x0` and nothing else. If your board
enumerates as `/dev/cu.usbserial-*` it has a USB-serial bridge instead of native USB;
same command, different port. If `esptool` cannot see the board, you are not in download
mode — the C3 SuperMini does not always auto-reset.

### 4.4 Flash path B — build it (you want to change something)

```bash
arduino-cli core install esp32:esp32
arduino-cli lib install U8g2
arduino-cli compile -b esp32:esp32:esp32c3 \
  --build-property "build.extra_flags=-DCHHK_SKU=HAIL -DPANEL_H=64" \
  chhk/
arduino-cli upload -b esp32:esp32:esp32c3 -p /dev/tty.usbmodem1101 chhk/
```

`CHHK_SKU` sets the boot wordmark and the default mesh window: `HAIL`, `T3`, `FIELD`.
`PANEL_H` is 64 on HAIL and FIELD, 32 on T3. Both are compile-time because there is no
room for a config file and no reason to have one.

### 4.5 First serial boot

Open the monitor at 115200 and tap RESET. You should see:

```
chhk / hail / fw 1.0.0 / esp32c3
panel 128x64 ssd1306 ok
nvme: node 07, key none, peers 0
radio: ch 6, window 30000 ms, tx 11 dBm
boot: 412 ms
```

If the third line says `key none`, the node is unpaired and will only talk to other
unpaired nodes on the same channel. That is the shipping state, and it is deliberate: a
device that has never been paired cannot join a paired mesh.

### 4.6 Pair a key

The key is a 4-byte shared secret in NVS, not a certificate. It is enough to keep a
neighbour's nodes out of your mesh; it is not enough to protect a message from someone
who has your device. Do not send anything you would not put on a postcard.

1. On the node you want to *join to*, hold PTT for 8 s. LED triple-flashes, buzzer clicks
   twice: `PAIR?` on the screen.
2. Within 30 s, press PTT once on the new node. Both show `PAIRED` and reboot.
3. Check: `nvme: node 08, key set, peers 1`.

Repeat per node. Up to 20 nodes share a key. To leave, hold PTT 12 s: the key clears and
the node goes back to `key none`.

### 4.7 The mesh

ESP-NOW, channel 6, 1 Mbps long-range preamble, 11 dBm. Every node rebroadcasts a message
it has not seen, with a 3-hop limit and a 4-byte message id, so a message crosses a house
in 1–3 hops. There is no route table and no acknowledgement beyond a hop; the count on
the screen is "messages heard in the last hour", not "messages delivered".

Window: the node wakes every 30 s for 40 ms, and immediately when you press the button.
Average draw is about 1.6 mA at 3.0 V, which is **about 25 days on 2 × AAA** with the
default window and no traffic. Set `MESH_WINDOW` to 2000 ms for a bench day and you get
about 30 hours; set it to 300000 and you get the BOM's "~6 months" and a node that is
deaf for five minutes at a time. There is no free lunch; the number you pick is the
number you get.

Range: 200–400 m line of sight at 11 dBm, 30–60 m through two interior walls. The FIELD's
ruggedness buys you a sealed case, not a bigger antenna.

### 4.8 The light and the sound

| state | LED | buzzer | screen |
|---|---|---|---|
| boot | one long flash | one click | wordmark + morse rail, stepped, no easing |
| idle, no peers | breathe 1 Hz | — | `chhk` + count |
| idle, peers > 0 | breathe 1 Hz, brighter | — | `chhk` + count + peer tick |
| press | solid while held | click on press, click on release | `SEND` |
| arrival | double flash | two clicks, 2.7 kHz | count +1, spark rail |
| pairing | triple flash | two clicks | `PAIR?` / `PAIRED` |
| error | 5 fast flashes | — | `NO RADIO` |

### 4.9 Updating

Flash over USB with the case open. There is no OTA: 4 MB of flash, no partition for a
second image, and an OTA that fails on a mesh node in a field is worse than a cable.

---

## 5. First boot checklist

Ten checks. Do them in order; each one tells you the next is worth doing.

| # | check | expected | if not |
|---|---|---|---|
| 1 | power on with cells | one long LED flash, one buzzer click, wordmark | no flash: cells backwards or the holder's tabs unsoldered |
| 2 | screen | `chhk` in warm white, count at right, spark rail at the bottom | blank but LED works: I²C swapped (SDA/SCL) or the panel is 128 × 32 — set `PANEL_H` |
| 3 | press | `SEND`, click on press and release | no click: buzzer polarity, or a 5 V buzzer on 3 V (§1.4) |
| 4 | hold 8 s | `PAIR?`, triple flash | nothing: GPIO3 not pulled up, or the switch is on the wrong leg |
| 5 | idle 60 s | screen sleeps, LED breathes, no heat anywhere | warm case: a short. Stop and find it |
| 6 | second node powered | both counts climb within 30 s | check `radio:` line and that both are on the same channel |
| 7 | press on node A | node B clicks and counts +1 | the mesh is up but the key differs: re-pair (§4.6) |
| 8 | walk 30 m, press | still arrives, maybe one hop | expected; 200 m line of sight is the spec |
| 9 | battery | 2.9–3.2 V at `BAT+` | below 2.8 V: fresh cells, or the holder's series link is open |
| 10 | open and close | 2 × M3 out and back in at 0.4 N·m, seam closes | a screw that will not start: the insert went in crooked; re-seat it hot |

---

## 6. Troubleshooting

| symptom | likely cause | fix |
|---|---|---|
| first layer will not stick on the band | 1.7 mm ring, tiny footprint, no brim | brim 5 mm, bed 85 °C, slow the first layer to 20 mm/s |
| band's spark stripe is in the wrong place | swap height measured from the top | measure from the band's **bottom** edge; §2.7 |
| faceplate rocks on the body | spigot fouling a corner, or a blob on the rim | knife the corners; check the rim with a rule |
| cap falls into the case | flange printed undersize (elephant foot on the flange's edge) | reprint the cap 0.2 mm taller at the flange, or add a 0.3 shim washer |
| cap sits 0.5 mm proud on one side | bore is not perpendicular (the plate lifted) | reprint the plate with a brim |
| OLED shows garbage | wrong controller (`SH1106` vs `SSD1306`) | set `PANEL=sh1106` |
| OLED dim through the grille (T3) | it is meant to be: 46% open holes cost half the luminance | raise `PANEL_BRIGHT` to 200; do not shrink the type |
| buzzer silent | 5 V part on a 3 V rail | §1.4 |
| mesh count stays 0 | different keys, or channel mismatch | `nvme:` and `radio:` lines; re-pair |
| nodes pair, then drop | both are in deep sleep with a 30 s window | press both within the same window, or set `MESH_WINDOW=2000` to test |
| FIELD leaks | groove printed at 0.20 layers, or cord cut short | reprint the body's gasket face at 0.16; cord 1 mm long |
| door will not stay shut | plug printed 0.3 oversize (first-layer squish) | sand the plug's rim, two strokes |
| insert spins | installed too hot or too fast | re-seat at 240 °C with a fresh insert 0.2 mm deeper; if the boss is gone, drill to 4.5 and use a nut |

---

## 7. Service and care

- **Torque, all of it:** M3 into a heat-set insert **0.4 N·m**; M2 into a printed standoff
  **0.12 N·m**; the cap and the door are finger pressure only. There is no third value.
- **Battery.** Alkaline: replace at 2.6 V (the screen dims first). NiMH: 2 × 1.2 V works,
  the ADC reads low, and runtime is about half. Never mix chemistries in one bay.
- **Cleaning.** Warm water and a drop of washing-up liquid. No solvent: PETG and IPA are
  fine together at a wipe, and not at a soak. The OLED is behind 2 mm of plate; do not
  poke it.
- **Storage.** Cells out. The mesh key survives; the boot counter does not.
- **Service loop.** The cap comes off with a fingernail, the band slides off, the door
  opens without tools on T3 and FIELD, and the two screws open the case. Every part in
  the build is replaceable with a reprint and a screwdriver. That is the whole point of
  the joint.

---

## 8. Where every number comes from

| number in this document | source |
|---|---|
| 52 × 88 × 15 / 64 × 112 × 24 / 60 × 106 × 26 mm | `device.py` `build()`, the six parameters |
| wall 1.6, clearance 0.3, bezel lip 0.6, grille Ø1.2 | `device.py` constant set (`WALL`, `CLEAR`, `LIP`, `GRILLE_D`) |
| corner radius 0.077 W, control at 0.705 H, band k | `device.py` `Device.__init__` |
| printed masses and times | this folder's `manifest.json`, computed from the exported meshes |
| $16.34 / $18.94 / $22.14 | `device.py` BOM lines, summed |
| 42% glass, 23.5% lit (HAIL) | `device.py` `_ledger` and the spec sheet's own note |
| the 3–15% spark law, 0–0.15% amber | BRAND-CHARTER §4, measured in `area-ledger.json` |
| grille 380 holes at 2.6 pitch | `grille_pts()` in this folder, from `device.g` |
| band swap heights | `band_swaps()` in `export.py`, from `k` and `dash_h` |

If a number here disagrees with `device.py`, `device.py` is right and this page is a bug.
`python3 export.py --check` re-derives the manifest and fails if a quoted mass or total
has drifted.
