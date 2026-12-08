# ASSEMBLY — chhk, built at the kitchen table

**The whole device is a recipe.** Five printed parts, one bought board, ten solder
joints, two AAA cells — twenty joints if you fit the voice kit. No glue, no screws
into bare plastic, no supports, no paint. If a step needs a tool you don't have, the
step tells you the substitution.

Three SKUs share one architecture. Read the sections that apply to yours:

| | HAIL | T3 NODE | FIELD |
|---|---|---|---|
| what it is | screen-led handheld | grille-over-disc desk node | sealed, wall-mountable field node |
| body | 56 × 95 × 19 mm | 66 × 116 × 27 mm | 68 × 118 × 27 mm |
| printed parts | 5 | 5 | 5 |
| print mass | 24.4 g | 55.2 g | 42.3 g |
| print time | 1 h 49 | 3 h 36 | 2 h 52 |
| bought parts | $20.60 | $21.50 | $26.00 |
| + voice kit | $23.50 | $24.40 | $28.90 |
| control | Ø19 thumb cap, 12 mm tact | Ø39 dial, 30 mm arcade | Ø38 gloved cap, 30 mm arcade |
| screen | 0.96″ 128 × 64 behind glass | 1.3″ 128 × 64 behind a punched window | 0.96″ 128 × 64 behind glass |
| how it opens | rear service panel, 2 × M2 | 2 × M3 at the short edge, door on the back | 4 × M3 on the face |

Print times and masses are computed from the exported meshes at the settings in §2.6 and
on a 0.4 nozzle at 6.4 mm³/s sustained. Your slicer will disagree by ±20% and it is not
wrong; it just accelerates differently.

**The device ceiling is $39** (BRAND-CHARTER §7.0: raised from $25 when voice was
accepted). Every SKU above, fully built with cells and the voice kit, sits between 53 %
and 68 % of it. The redesign wave spends the headroom; this recipe just has to stay
under the line, and §1.7 does the arithmetic.

**Voice is a separate stage and a pending re-print.** The STLs in this folder are the
W3 bodies: they have no microphone port and no speaker slots. The redesigned bodies are
landing with the $39 wave. Build the base now, fit the kit per §3.6, and read
`VOICE-KIT.md` before you drill anything.

---

## 0. Before you start

### 0.1 Tools

You need nine things. Five of them you own. Two more arrive with the voice kit.

| tool | why | if you don't have it |
|---|---|---|
| soldering iron, fine tip | 10 joints, 2 of them on a 1.27 mm pitch (20 with voice) | borrow one; a €15 temperature-controlled iron is enough |
| solder, 0.6 mm, lead-free | ~0.5 g per build | any 0.5–0.8 mm rosin-core works |
| flush cutters | leads, cord | nail clippers work once, then don't |
| 2.5 mm hex driver | the only fastener in the build | a 2.5 mm bit in any handle |
| 240 °C capable iron tip for inserts | 2–4 heat-set inserts | the same iron, turned up; a flat tip is better than a point |
| steel rule, 150 mm | checking the print is flat | any straight edge |
| tweezers | the LED legs, the cord lock, the mic gasket | fingers, slowly |
| multimeter | continuity before you power up | the first-boot checklist catches it, later and louder |
| USB-C cable + computer | flashing | any data cable, not a charge-only one |
| **1.5 mm drill bit + pin vise** | the mic port; a hand drill wanders less than a rotary tool | a 1.5 mm bit in a Dremel, with a tape depth stop |
| **1 mm closed-cell foam tape** | the mic and speaker gaskets, §3.6 | a piece of craft foam and double-sided tape; never hot glue |

Optional and worth it: a 3 mm slot screwdriver (prying the door), a 40 mm swatch of
each filament (colour check before the real print), a small clamp (holding the faceplate
while the inserts cool).

### 0.2 Time

| stage | HAIL | T3 | FIELD |
|---|---|---|---|
| print | 1 h 49 | 3 h 36 | 2 h 52 |
| inserts + dry fit | 15 min | 20 min | 25 min |
| harness | 25 min | 25 min | 30 min |
| voice kit (mic, speaker, gasket) | 8 min | 9 min | 10 min |
| flash | 10 min | 10 min | 10 min |
| close + first boot | 10 min | 15 min | 20 min |
| **total, one sitting** | **~2 h 40** | **~4 h 30** | **~4 h 05** |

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
nothing, clicks when you press it, records a memo it will carry when a second node
appears, and sleeps. That is the whole of what one node does, and it is honest.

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

### 1.1 HAIL — $23.50 with voice ($20.60 bought)

| # | part | qty | $ / build | what arrives | substitution | delta |
|---|---|---|---|---|---|---|
| 1 | 128 × 64 0.96″ OLED, I2C, SSD1306 | 1 | 8.00 | a 27 × 27 mm module, 4 pins, 3.3 V | 1.3″ SH1106 128 × 64 ($9.50): bigger glass, print the faceplate `WINDOW` at 30 × 24 | +1.50 |
| 2 | ESP32-C3 SuperMini | 1 | 4.00 | 22.5 × 18 mm, USB-C, 4 MB flash | ESP32-S3-Zero ($6.00), same footprint, build `-DCHHK_MCU=s3`; or XIAO ESP32C3 ($5.00) | +1.00 to +2.00 |
| 3 | 12 mm tactile switch, 20-pack | 1 | 0.40 | 20 switches, 6 × 6 mm body, 4.3 mm stem | any 6 mm through-hole tact; shorten the cap stem by the difference | 0 |
| 4 | 1200 mAh LiPo 3.7 V + TP4056 USB-C | 1 | 5.40 | a 6.0 mm pouch + a charge board | 2 × AAA holder + printed troughs (−$4.70) — the 2 W amp sags and clips; see §1.4 | −4.70 |
| 5 | M3 heat-set inserts + screws, 100 ea | 1 | 0.24 | 100 inserts (4.0 × 6.0) + 100 M3 × 8 | M3 × 8 self-tapping into a 2.7 mm hole: no iron, holds twice | −0.20 |
| 6 | 5 mm amber LED, 20-pack | 1 | 0.30 | 20 LEDs | 5 mm amber LED, 20-pack ($0.20) | −0.10 |
| 7 | 2 mm paracord + cord lock | 1 | 1.20 | 3 m + 2 locks | 2 mm reflective cord, or 3 mm shock cord (open the Ø5 bore to 5.6) | 0 |
| 8 | PETG-HF, 42 g | 1 | 0.90 | sand + loam + spark, two colour swaps | ASA if it lives in a car. **PLA creeps at 55 °C** | +0.10 |
| 9 | MAX9814 electret mic amp module | 1 | 1.30 | AGC 40–60 dB, 2.7–5.5 V | MAX4466 (−$0.40): no AGC, more hiss | −0.40 |
| 10 | PAM8302 class-D + 8 Ω 2 W 28 mm speaker | 1 | 1.60 | the speaker is also the buzzer | PAM8302 bare + a 28 mm driver: same money, more soldering | 0 |
| 11 | Drawer list (R, M2, VHB, heat-shrink, solder) | 1 | 0.16 | on the BOM now, not off it | — | 0 |
| | **total with voice** | | **23.50** | | | |

### 1.2 T3 NODE — $24.40 with voice ($21.50 bought)

| # | part | qty | $ / build | what arrives | substitution | delta |
|---|---|---|---|---|---|---|
| 1 | 1.3″ 128 × 64 OLED, SH1106, I2C | 1 | 9.50 | the upgrade (8.00 + 1.50); 38 × 28 window | 0.96″ 128 × 64 ($8.00): print the window 30 × 24, `PANEL_H` unchanged | −1.50 |
| 2 | ESP32-C3 SuperMini | 1 | 4.00 | as above | as above | +1.00 to +2.00 |
| 3 | 30 mm arcade microswitch | 1 | 4.50 | 30 mm body, 3.5 N, 4 mm throw | any 30 mm snap-in; ignore a 12 V lamp's leads | −1.00 |
| 4 | 2 × AAA holder with tabs | 1 | 0.70 | as above | also runs from USB-C with no cells | 0 |
| 5 | M3 heat-set inserts + screws | 1 | 0.24 | as above | as above | 0 |
| 6 | 5 mm amber LED, 20-pack | 1 | 0.30 | behind the collar lens | as above | 0 |
| 7 | PETG-HF, 54 g | 1 | 0.90 | sand + loam | as above | 0 |
| 8 | MAX9814 electret mic amp module | 1 | 1.30 | in the window cheek | as above | −0.40 |
| 9 | PAM8302 class-D + 8 Ω 2 W 40 mm speaker | 1 | 1.60 | behind the lower dot field | the field is the grille — do not close it | 0 |
| 10 | 2 × AAA alkaline cells | 2 | 0.60 | not shipped in a kit | — | 0 |
| 11 | Drawer list (R, M2, VHB, heat-shrink, solder) | 1 | 0.16 | as above | — | 0 |
| | **total with voice** | | **24.40** | | | |

### 1.3 FIELD — $28.90 with voice ($26.00 bought)

| # | part | qty | $ / build | what arrives | substitution | delta |
|---|---|---|---|---|---|---|
| 1 | 128 × 64 0.96″ OLED | 1 | 8.00 | as above | as above | 0 |
| 2 | ESP32-C3 SuperMini | 1 | 4.00 | as above | as above | 0 |
| 3 | 30 mm arcade microswitch | 1 | 4.50 | under the 38 mm gloved cap | as above | −1.00 |
| 4 | 2 × AAA holder with tabs | 1 | 0.70 | field-replaceable in the cold | as above | 0 |
| 5 | 2 mm silicone O-ring cord | 1 | 1.60 | 2 m — five builds at 0.4 m | 2 mm cord by the metre ($4/m) | 0 |
| 6 | M3 heat-set inserts + screws | 1 | 0.24 | 4 exposed heads | as above | 0 |
| 7 | 8 × 3 mm neodymium discs, 20-pack | 1 | 0.40 | 20 magnets, 10 builds' worth | 8 × 2 mm + a 1 mm printed shim | −0.10 |
| 8 | Matte safety-orange PETG-HF | 1 | 0.90 | 40 g | any orange PETG; **never paint** — the area law is measured on the part | 0 |
| 9 | 316 SS 7 mm bail + 2 rivets | 1 | 1.90 | the upgrade: metal-detectable | printed eye: free, shears at 1.2 m | −1.90 |
| 10 | 2 mm retro-reflective cord + lock | 1 | 2.40 | the upgrade: returns a torch | paracord ($1.20): returns nothing to a beam | −1.20 |
| 11 | MAX9814 electret mic amp module | 1 | 1.30 | wind-shielded capsule | as above | −0.40 |
| 12 | PAM8302 class-D + 8 Ω 2 W 36 mm speaker | 1 | 1.60 | loud enough down a hole | as above; pot the terminal in a wet build | 0 |
| 13 | 2 × AAA alkaline cells | 2 | 0.60 | not shipped in a kit | — | 0 |
| 14 | Drawer list (R, M2, VHB, heat-shrink, solder) | 1 | 0.16 | as above | — | 0 |
| | **total with voice** | | **28.90** | | | |


### 1.4 The six substitutions that actually matter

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

**The AAA holder vs HAIL's LiPo.** HAIL does not take cells any more. The voice kit's
2 W amp pulls ~350 mA peaks, and two AAA at 1.2 Ω internal resistance sag to 2.6 V — the
speaker clips at half volume. HAIL ships a 1200 mAh LiPo with a TP4056 USB-C charger
($5.40) in a 6.0 mm pouch well; the door and the AAA trough are gone with it. T3 and
FIELD keep the 57 × 25 × 14 mm holder ($0.70) and have the depth for it; the $0.70 line
stays in their BOMs.

**The inserts.** Heat-set inserts make the case openable twenty times. Self-tapping
screws into PETG make it openable twice and then it is a glued case with extra steps. The
inserts cost $0.24 for a hundred. This is the one place the BOM's cheap option is also
the right one.

**The voice kit.** Three modules for $2.90 is the pack price, and the MAX9814's AGC is
the reason not to save the $0.30 with a MAX4466: a fixed-gain electret clips when someone
laughs across the table and hisses in a quiet room, and a pocket device is used at both
distances in one afternoon. Buy the modules with 0.1″ header pins already soldered — the
C3's pads are 2.54 mm pitch, and a pre-pinned module is ten minutes off the build. In a
FIELD build, put a dab of neutral-cure silicone on the amp's screw terminal after the
speaker is in; the case is sealed, the amp is not.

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
| **2 × AAA alkaline cells** | 2 | **$1.20** | a BOM line on T3/FIELD, never shipped in a kit |
| **drawer total** | | **$0.16** | the five lines above are the BOM's own drawer line now |

So the honest all-in figure is **$23.50 for HAIL, $24.40 for T3, $28.90 for FIELD**, with
cells (where the SKU takes them), the drawer and the voice kit, on a bench that already
has an iron. The gasket foam comes in
the kit; if you substitute craft foam, add $0.04 and do not use hot glue — it stiffens
the port and it outgasses in a sealed case.

### 1.6 If you are building more than one

The pack sizes are the recipe's real economics. One order of the BOM's packs covers:

- 10 builds of buzzers (10-pack), 20 builds of switches (20-pack), 10 builds of LEDs
  (20-pack), 100 builds of inserts (100 ea), 5 builds of O-ring cord (2 m at 0.4 m),
  10 builds of magnets (20-pack), 2.5 builds of paracord (3 m at 1.2 m).
- The two things that do **not** amortise are the OLED ($8.00) and the MCU ($4.00), which
  are 73% of the HAIL BOM. That is the honest cost of a screen and a radio.
- The voice kit does not amortise either: $2.90 is three boards and a speaker, and it is
  the third-largest line on HAIL after the OLED and the MCU. A five-device household buys
  five kits; there is no twenty-pack of MAX9814s at a useful discount.

### 1.7 The $39 ceiling, checked

The ceiling is a ceiling, not a target. This table is the arithmetic that keeps the
manual honest when the redesigned SKUs land.

| SKU | base BOM | voice kit | all-in (cells + drawer) | of $39 | headroom |
|---|---|---|---|---|---|
| HAIL | $20.60 | $2.90 | $23.50 | 60 % | $15.50 |
| T3 NODE | $21.50 | $2.90 | $24.40 | 63 % | $14.60 |
| FIELD | $26.00 | $2.90 | $28.90 | 74 % | $10.10 |

At W3 the ceiling was $25 and HAIL's all-in figure was $17.70 — 71 % of the old line.
Voice was the line that broke it: $2.90 plus the enclosure changes it forces is exactly
the kind of cost the old ceiling could not absorb, which is why BRAND-CHARTER §7.0 raised
it to **$39**. The extra $14 is the redesign's to spend on radio headroom and premium
materials. This manual spends $9.50 of it (the 1.3″ panel, the LiPo, the 316 bail) and
leaves the rest: a build that costs more than $28.90 has bought something the book did
not ask for.

---

## 2. Printed parts

### 2.1 The parts

| part | HAIL | T3 NODE | FIELD | colour | layer | why it is a separate part |
|---|---|---|---|---|---|---|
| body | 9.9 g · 39 min | 15.6 g · 59 min | 16.3 g · 62 min | sand | 0.20 | the shell, the bay, the bosses |
| band | 2.2 g · 13 min | 3.2 g · 16 min | 3.6 g · 17 min | loam + spark (+ orange) | 0.20 | the colour law needs a Z axis; a ring gives it one |
| faceplate | 8.6 g · 35 min | 20.2 g · 75 min | 13.5 g · 52 min | sand (loam on FIELD) | 0.16 | apertures, the bore, the voice well, the spigot |
| cap | 1.5 g · 10 min | 13.5 g · 52 min | 6.1 g · 26 min | spark / loam / safety | 0.16 | the colour-change part and the logo part |
| door | 2.2 g · 12 min | 2.7 g · 14 min | 2.8 g · 15 min | loam (safety on FIELD) | 0.16 | a door that opens is a part; HAIL's is the LiPo service panel |

Five parts, every SKU, and the door is the one the drawing called a feature. A door that
opens is a part: fused into the body it would be an unprintable pocket, and screwed on it
would be four more fasteners. The band comes off in five seconds, which is why HAIL's
battery swap is the fastest of the three even though it is the smallest.

**Voice adds no printed part, but it does change one.** The microphone port and the
speaker slots are holes in the faceplate, not a new piece. The meshes in `stl/` are the
pre-voice plates — the re-print with those holes lands with the $39 device wave. Until
then, §3.6 has the drill positions and `VOICE-KIT.md` has the full placement table; the
masses and times above are unaffected by the holes (±0.1 g, inside the ±20 % slicer
spread).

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

`print-settings.json` carries these per part, and its `voice_kit` block carries the
placement and pin contract for the pending re-print. The short version:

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
        + voice kit: mic amp + speaker amp + 8 Ω speaker + foam tape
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

Ten joints. Twenty if you fit the voice kit. Solder them on the bench, before the
board goes into the case, with the board held in a clamp or a blob of putty.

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

        the voice kit, same harness, five more signals
        ┌──────────────────────┐
        │                 GPIO1├── MIC OUT ── MAX9814 OUT
        │                 GPIO5├── MIC SD  ── MAX9814 SD
        │                 GPIO6├── BCLK    ── MAX98357A BCLK
        │                 GPIO7├── LRC     ── MAX98357A LRC
        │                 GPIO2├── DIN     ── MAX98357A DIN
        └──────────────────────┘
   MAX9814 VDD → 3V3   MAX9814 GND → GND   MAX9814 GAIN → GND (50 dB)
   MAX98357A VIN → 3V3   MAX98357A GND → GND
   speaker 8 Ω → the amp's screw terminal, both wires, either polarity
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
| 11 | MAX9814 VDD | 3V3 | module 2.7–5.5 V; 3.3 V is the ADC's own rail |
| 12 | MAX9814 GND | GND | |
| 13 | MAX9814 OUT | GPIO1 | ADC1_CH1, direct-coupled; module sits at ~1.25 V |
| 14 | MAX9814 GAIN | GND (50 dB) or 3V3 (60 dB) | **floating is 40 dB** and it is the fault in §6 |
| 15 | MAX9814 SD | GPIO5 | high = mic live; drive low in sleep or lose 0.4 mA |
| 16 | MAX98357A VIN | 3V3 | 5 V only from the USB rail, never from cells |
| 17 | MAX98357A GND | GND | |
| 18 | MAX98357A BCLK | GPIO6 | |
| 19 | MAX98357A LRC | GPIO7 | |
| 20 | MAX98357A DIN | GPIO2 | strapping pin, sampled at reset only |
| 21 | speaker + | amp + | screw terminal, no solder |
| 22 | speaker − | amp − | |

Leave **60 mm** of slack on every lead — 80 mm on the two voice leads, which cross the
bay to reach the lower face. The harness folds once, into the channel beside the bay, and
40 mm is not enough to fold. Route the mic lead on the opposite side of the printed rib
from the speaker and buzzer leads: the buzzer's 2.7 kHz edge is the one signal in the
build that couples into an unshielded mic input.

![the harness](diagrams/harness.svg)

### 3.6 The voice kit — the well, the slots, the mic

Five minutes of soldering already done in §3.5; this stage is placement. Do it **after**
the flat test and **before** the heat-set inserts: a slipped 1.5 mm bit costs a faceplate,
not a faceplate with four hot inserts in it.

The faceplate STL in this folder carries the console and the bore, not the voice well —
cut it from the numbers below, or print the next export when it lands (`VOICE-KIT.md` §1).
The numbers are identical either way: the well is generated from `device.py`'s
`voice_well_box()`, not typed.

```
     HAIL  — well 30.9 × 10.4, top edge 39.6 from the body top, 1.6 deep
     FIELD — well 36.1 × 12.8, top edge 42.6 from the body top, 1.6 deep
     ┌──────────────────────────────────────────────┐
     │                 screen console               │
     │   ●  mic 4.2 clear   ▯▯▯▯▯▯▯▯▯ 9 or 11 slots │
     │        (loam well, 1.6 deep — the light trap) │
     │              Ø19 / Ø38 control                │
     └──────────────────────────────────────────────┘
```

1. **Rout the well** 1.6 mm deep, rounded 1.2 corners, in loam. On HAIL it sits directly
   under the console; on FIELD it sits between the console and the gloved cap. Paint it
   loam, or print the plate in sand and the inlay in loam — the well is the only dark mass
   between the console and the control, and if it reads sand the kit looks like a sticker.
2. **Cut the slots** 1.2 wide on the 2.6 family pitch (the same pitch as the T3 grille):
   9 slots × 7.6 on HAIL, 11 slots × 10.0 on FIELD, rounded ends, through-wall. The first
   slot's left edge is 7.3 mm from the well's left edge, then every 2.6 mm.
3. **Drill the mic port** Ø1.5 through the well's left cheek, centre 1.6 + 0.75 mm in from
   the well edge, 4.2 mm clear of the nearest slot. A 1.5 mm bit wanders 0.3 mm in a hand
   drill and the gasket ring is 8 mm ID — the port has somewhere to go and still seal.
4. **Deburr with a knife, not sandpaper.** Fuzz in the port is a PETG windscreen; fuzz in
   a slot whistles.
5. **Seat the speaker** on two 1.0 mm rings of the kit's foam behind the slots, not on bare
   plastic. The foam is the compliance; without it the frame rattles at 200 Hz.
6. **Gasket the mic.** 8 mm ID foam ring, compressed ~30 %, between the capsule face and
   the well floor. The port must see the capsule and nothing else.
7. **Stick the modules down** with the same foam tape, MAX9814 beside the bay wall,
   PAM8302 on the floor of the control zone. Neither module may touch the cap's travel.
8. **Check continuity** from each module pin to the joint in §3.5 before the plate goes
   on. The amp's screw terminal is the one connection that can look made and not be.

Then flash (§3.7) and run voice test V4 in `VOICE-KIT.md` §7 with the case still open.

### 3.7 Flash before you close

Do §4 now, with the case open. You need the USB port, the board has to be reachable, and
the first boot is much easier to debug when you can see the LED and hear the buzzer
without a lid on.

### 3.8 Mount the board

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

### 3.9 Cells

T3 and FIELD: drop the holder into the bay, tabs toward the board, and solder its two
leads to `BAT+` and `GND` — or, if you used PCB clips, to the same pads. FIELD: press the
O-ring cord into the groove in the rim, all the way round, and cut it 1 mm long so it
compresses rather than buckles.

HAIL: no cells. The bay takes the 1200 mAh LiPo pouch (6.0 × 34 × 52) with the TP4056
board beside it, and the USB-C charge port in the left cheek. Solder the pouch leads to
`BAT+` / `GND` on the TP4056, the board's output to the C3's 5 V pad, and check polarity
twice — a reversed pouch is a dead board, not a warranty claim.

```
        HAIL bay, seen from the back with the door out
        ┌──────────────────────┐
        │  ╭────╮   ╭────╮    │   two AAA, side by side,
        │  │cell│   │cell│    │   long axis across the width
        │  ╰────╯   ╰────╯    │
        │  ─ nickel strip ─   │   contacts on the bay's end walls
        └──────────────────────┘
```

### 3.10 Close it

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

### 3.11 The lanyard

Cut 1 m of 2 mm paracord, pass it through the Ø5 bore in the stub (HAIL, FIELD) or the
hoist loop (T3), and finish with a cord lock. The eye is 2.5 mm wall around a Ø5 bore —
it will take a fall, which is what it is for. **It is not an antenna.** The stub is a
lanyard eye and a silhouette cue; the radio is the PCB's own antenna, and no amount of
cord improves it.

---

## 4. Firmware

### 4.1 What you are flashing

The firmware is one Arduino sketch, GPL-3.0, no libraries beyond the ESP32 core,
`U8g2` for the panel, and `libopus` for voice. It does five things: draw states, read
one button, carry voice, speak ESP-NOW, and sleep.

| release | target | what changed |
|---|---|---|
| 1.0.0 | esp32c3 | first public build: boot, idle count, arrival, pair |
| 1.1.0 | esp32c3 | voice: MAX9814 ADC driver, 400 B Opus chunks, hold-to-key |

Version 1.1.0 is the version this cookbook was written against. The pin map below is the
contract; if you change it, change `board.h` and nothing else. A build without
`-DCHHK_VOICE=1` still compiles and runs the 1.0.0 feature set — no voice, and the button
falls back to tap-to-nudge so the hold gesture is never a promise the firmware cannot keep.

### 4.2 The board's pins, as used

| signal | pin | note |
|---|---|---|
| OLED SDA | GPIO8 | I²C, 400 kHz |
| OLED SCL | GPIO9 | |
| PTT | GPIO3 | `INPUT_PULLUP`, active low |
| buzzer | GPIO4 | 2.7 kHz, 90 ms on an arrival |
| amber LED | GPIO10 | PWM, 1 Hz breathe when idle |
| battery sense | GPIO0 | ADC1_CH0, optional divider |
| mic out | GPIO1 | ADC1_CH1, MAX9814 direct-coupled (~1.25 V bias) |
| mic shutdown | GPIO5 | high = mic live; **low in sleep**, not floating |
| I²S BCLK | GPIO6 | MAX98357A bit clock |
| I²S LRC | GPIO7 | MAX98357A word select |
| I²S DIN | GPIO2 | MAX98357A data; strapping pin, sampled at reset only |

### 4.3 Flash path A — a prebuilt binary (fastest)

```bash
python3 -m pip install esptool
# board in download mode: hold BOOT, tap RESET, release BOOT
esptool.py --chip esp32c3 --port /dev/tty.usbmodem1101 --baud 460800 \
  write_flash 0x0 chhk-1.1.0-esp32c3.bin
```

The release ships one merged image; flash it at `0x0` and nothing else. If your board
enumerates as `/dev/cu.usbserial-*` it has a USB-serial bridge instead of native USB;
same command, different port. If `esptool` cannot see the board, you are not in download
mode — the C3 SuperMini does not always auto-reset.

### 4.4 Flash path B — build it (you want to change something)

```bash
arduino-cli core install esp32:esp32
arduino-cli lib install U8g2
# libopus (BSD-3) is vendored in the sketch: chhk/lib/opus
arduino-cli compile -b esp32:esp32:esp32c3 \
  --build-property "build.extra_flags=-DCHHK_SKU=HAIL -DPANEL_H=64 -DCHHK_VOICE=1" \
  chhk/
arduino-cli upload -b esp32:esp32:esp32c3 -p /dev/tty.usbmodem1101 chhk/
```

`CHHK_SKU` sets the boot wordmark and the default mesh window: `HAIL`, `T3`, `FIELD`.
`PANEL_H` is 64 on HAIL and FIELD, 32 on T3. `CHHK_VOICE` is 1 when the kit is fitted;
0 compiles the 1.0.0 feature set. All three are compile-time because there is no room for
a config file and no reason to have one.

### 4.5 First serial boot

Open the monitor at 115200 and tap RESET. You should see:

```
chhk / hail / fw 1.1.0 / esp32c3
panel 128x64 ssd1306 ok
nvme: node 07, key none, peers 0
radio: ch 6, window 30000 ms, tx 11 dBm
mic: max9814 gain 50 dB, adc1 ch1 ok
voice: opus 16k mono @ 12 kbps, 400 B chunks, cap 40 s
boot: 438 ms
```

The fifth and sixth lines are the voice path reporting for duty. If `mic:` is missing the
module is not wired, its SD pin is floating, or the build lacks `-DCHHK_VOICE=1`; if
`voice:` is missing but `mic:` is there, the sketch was compiled without libopus. Neither
line is optional on a voice build — a device that keys silently is worse than one that
refuses the gesture.

If the third line says `key none`, the node is unpaired and will only talk to other
unpaired nodes on the same channel. That is the shipping state, and it is deliberate: a
device that has never been paired cannot join a paired mesh.

### 4.6 Pair a key — and why the gesture moved

The key is a 4-byte shared secret in NVS, not a certificate. It is enough to keep a
neighbour's nodes out of your mesh; it is not enough to protect a message from someone
who has your device. Do not send anything you would not put on a postcard.

**Voice took the old pairing gesture.** Before the kit, holding the button 8 s meant
`PAIR?`. A hold is now a recording, and a device that turns an 8-second voice note into a
pairing request is a device that eats the memo you were proudest of. Pairing moved to the
one unambiguous moment — power-on:

1. On the node you want to *join to*, hold the button while you insert the cells (or tap
   RESET with the button down). The screen shows `SETUP` and a 6-character code.
2. Within 90 s, do the same on the new node. It shows the same `SETUP` screen; tap its
   button once. Both show `PAIRED` and reboot.
3. Check: `nvme: node 08, key set, peers 1`.

Repeat per node. Up to 20 nodes share a key. To leave the mesh, hold at power-on, cycle to
`EXIT` with a tap, then hold 12 s: the key clears and the node goes back to `key none`.
The 12 s hold is dead time for the mic because SETUP never keys; the record gesture does
not exist in that screen.

### 4.7 PTT semantics — hold to record, release to send

| gesture | what happens | what the screen says |
|---|---|---|
| press, release < 250 ms | a tap: read / advance; nothing is recorded | normal state screen |
| hold ≥ 250 ms | mic SD high, ADC streaming (Opus 16 kHz mono @ 12 kbps), pre-roll kept, level bars + chunk counter | `KEYED`, `0:06 / 0:40` |
| hold to 36 s | three 40 ms ticks; timer pulses once a second | timer at sand 100 % |
| hold to 40 s | auto-seal, result shown, button dead until release | `KEY LIMIT` → `SENT` / `QUEUED` |
| release | seal ≤ 40 ms: encode, chunk, sign, hand to the mesh | `SENT` (peer ack) or `QUEUED` |

The record cap is **40 seconds** — 150 signed envelopes of 400 bytes at the firmware's Opus 16 kHz mono / 12 kbps voice setting (60,000 bytes, inside the envelope's 65,535-byte session ceiling with margin; 16 kbps would not fit, which is why 12 is pinned). The OLED shows the chunk budget while you talk, so the limit is visible long before it arrives. Longer than 40 s is a second press; the wire format's session ceiling is a feature, not an accident — a voice note is a letter, not a phone call.

The release **is** the send. There is no send button and no confirmation dialog; the only
decision the user makes is when to stop talking. Three rules keep the gesture honest:

- The first 250 ms is pre-roll. The mic opens at the threshold, but the ring buffer means
  the first syllable is kept — a talker does not have to lead with "uh".
- A tap is never a recording and a hold is never a menu. 250 ms is the only boundary, and
  it is the same boundary on every screen. The two exceptions are SETUP (hold = menu) and
  QUARANTINE (1 s hold = trust); neither is reachable by accident from idle.
- Amber is off while keyed. The screen is the transmit indicator; the mail lamp keeps its
  one meaning (§4.10).

If the mesh is unreachable at release, the clip seals into flash (up to 3 clips, 60 kB
each) and the screen says `QUEUED`. It transmits on the next window with one chirp.

### 4.8 The voice path — mic driver and chunked send

The driver is small enough to describe completely, which is the point of a cookbook.

**Capture (while keyed).** The C3's ADC1 reads GPIO1 in continuous mode at 16 kHz,
12-bit. A 4 kB ring holds 250 ms of pre-roll. Firmware subtracts the MAX9814's ~1.25 V
bias, applies a 60 Hz high-pass (the case is a microphone too, and it hears handling), and
hands 20 ms frames to `libopus` at 16 kHz mono. Encoding runs **after** release, not
during: the button release is a 40 ms deadline and Opus on a C3 is not. The ring is the
buffer that makes the deadline.

**Chunking (after release).** VOICE-SPEC v0, unchanged: flags bit `0x04`, then

```
'VOIC' | u8 codec | u8 chunk_index | u8 chunk_total | u16 total_bytes | 8B session | frame
```

400 B per chunk — 0.2 s of Opus 16 kHz mono at the pinned 12 kbps. A 40 s clip is 150 chunks (60,000 bytes), so the u8 index never overflows and the session fits the u16 ceiling with margin
signed mail**: a relay that drops one does not invalidate the other 119.

**Reassembly (on receive).** Collect by session id, verify each envelope on arrival, sort
by index, hash the rejoined total. A missing index N sends a CTRL NACK mail naming N; the
sender re-sends only N. Three NACKs for the same index and the item shows `UNPLAYABLE`
and counts as read, so a corrupt clip cannot pin the badge forever.

**Playback.** Tap plays; the amp is unmuted, the mic SD is forced low, and the OLED shows
the voice item — the 3 × 9 column at 5 cells plus a speaker glyph row, the state between
"reading" and "sending". Tap during playback stops it. Playback is mono, 8 Ω, ~72 dB(A)
at 30 cm; there is no headphone jack and the manual does not pretend otherwise.

**Power.** MIC_SD is driven low and the amp is muted whenever the device sleeps. The
voice path costs nothing until the button is held, which is why the runtime figures in
§4.9 still hold: a voice *note* costs a few seconds of encode, not a standby drain.

### 4.9 The mesh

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

### 4.10 The light and the sound

| state | LED | buzzer | screen |
|---|---|---|---|
| boot | one long flash | one click | wordmark + morse rail, stepped, no easing |
| idle, no peers | breathe 1 Hz | — | `chhk` + count |
| idle, peers > 0 | breathe 1 Hz, brighter | — | `chhk` + count + peer tick |
| tap | solid while held | click on press, click on release | `SEND` |
| hold ≥ 250 ms | **off** | one rising tick at 250 ms | `KEYED` + level bars |
| release after a key | off | one falling tick | `SENT` / `QUEUED` |
| voice arrival | double flash | two clicks, 2.7 kHz | voice item: 5-cell column + speaker glyph |
| voice playing | per unread only | audio from the amp | `▶` + progress blocks |
| arrival | double flash | two clicks, 2.7 kHz | count +1, spark rail |
| pairing | triple flash | two clicks | `PAIR?` / `PAIRED` |
| error | 5 fast flashes | — | `NO RADIO` |

### 4.11 Updating

Flash over USB with the case open. There is no OTA: 4 MB of flash, no partition for a
second image, and an OTA that fails on a mesh node in a field is worse than a cable.

---

## 5. First boot checklist

Twelve checks. Do them in order; each one tells you the next is worth doing.

| # | check | expected | if not |
|---|---|---|---|
| 1 | power on with cells | one long LED flash, one buzzer click, wordmark | no flash: cells backwards or the holder's tabs unsoldered |
| 2 | screen | `chhk` in warm white, count at right, spark rail at the bottom | blank but LED works: I²C swapped (SDA/SCL) or the panel is 128 × 32 — set `PANEL_H` |
| 3 | tap | `SEND`, click on press and release | no click: buzzer polarity, or a 5 V buzzer on 3 V (§1.4) |
| 4 | hold 3 s | `KEYED`, timer runs, level bars move when you speak | bars flat: MIC_SD not high, mic on the wrong ADC pin, GAIN floating (§6) |
| 5 | release | `SENT` or `QUEUED`, falling tick, LED unchanged | amber on while keyed: firmware 1.0.0, reflash 1.1.0 |
| 6 | play it back (second node, or the same node after pairing) | intelligible at 30 cm, no howl, no clipping | howl: speaker gasket missing or the mic within 20 mm of the cone (§6) |
| 7 | idle 60 s | screen sleeps, LED breathes, no heat anywhere | warm case: a short. Stop and find it |
| 8 | second node powered | both counts climb within 30 s | check `radio:` line and that both are on the same channel |
| 9 | press on node A | node B clicks and counts +1 | the mesh is up but the key differs: re-pair (§4.6) |
| 10 | walk 30 m, press | still arrives, maybe one hop | expected; 200 m line of sight is the spec |
| 11 | battery | 2.9–3.2 V at `BAT+`; 60 s asleep draws no more than the base build +0.1 mA | extra draw: MIC_SD left high or floating |
| 12 | open and close | 2 × M3 out and back in at 0.4 N·m, seam closes | a screw that will not start: the insert went in crooked; re-seat it hot |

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
| mic gain too low — level bars barely move | MAX9814 GAIN floating (40 dB), or GAIN strapped to GND when you wanted 60 | strap GAIN to GND for 50 dB or 3V3 for 60; confirm `mic:` in the boot log |
| vocoded / thin voice on playback | speaker frame on bare plastic, or a slot blocked by a burr | foam ring under the frame, knife the slots, §3.6 |
| echo / howl when playing back | speaker gasket missing, mic within 20 mm of the cone, or the amp unmuted while keyed | fit the 2.0 mm foam bead, restore the 31 mm separation, and check the half-duplex gate (§4.8) |
| clip arrives but will not play | one chunk lost and no NACK returned | check the CTRL NACK mail path; the sender re-sends index N only; 3 NACKs → `UNPLAYABLE` |
| long clip truncates near 12 s | firmware 1.0.0, or the mesh window is too wide to carry the chunks | reflash 1.1.0; set `MESH_WINDOW` to 2000 ms while testing |
| battery flat in two days | MIC_SD left floating or high in sleep | drive GPIO5 low on sleep; the kit must read 0 mA when idle |
| amp clicks when the device sleeps | amp not muted before the rail droops | mute then sleep, in that order; the 3V3 rail has no soft-start |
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
  poke it. The mic port is a 1.5 mm hole with a foam ring behind it — blow it clear, never
  push a pin through it, and never wash the device with the port facing the tap.
- **Storage.** Cells out. The mesh key survives; the boot counter does not.
- **Service loop.** The cap comes off with a fingernail, the band slides off, the door
  opens without tools on T3 and FIELD, and the two screws open the case. Every part in
  the build is replaceable with a reprint and a screwdriver. That is the whole point of
  the joint.

---

## 8. Where every number comes from

| number in this document | source |
|---|---|
| 56 × 95 × 19 / 66 × 116 × 27 / 68 × 118 × 27 mm | `device.py` `build()`, the six parameters |
| wall 1.6, clearance 0.3, bezel lip 0.6, grille Ø1.2 | `device.py` constant set (`WALL`, `CLEAR`, `LIP`, `GRILLE_D`) |
| corner radius 0.077 W, control at 0.705 H (0.679 on FIELD), band k | `device.py` `Device.__init__` |
| printed masses and times | this folder's `manifest.json`, computed from the exported meshes |
| $20.60 / $21.50 / $26.00 bought | `device.py` BOM lines minus the tagged voice group, summed |
| + $2.90 → $23.50 / $24.40 / $28.90 | `VOICE_KIT_USD` in `export.py` added once; `manifest.json` `bom_usd_with_voice` |
| $23.50 / $24.40 / $28.90 all-in | the line above; the drawer list is a BOM row now (§1.5) |
| the $39 ceiling | BRAND-CHARTER §7.0 item 3; `CEILING_USD` in `export.py` |
| mic GPIO1, SD GPIO5, I²S GPIO6/7/2 | `VOICE_KIT["pins"]` in `export.py` → `print-settings.json` |
| 400 B chunks, 40 s cap @ 12 kbps (150 envelopes) | VOICE-SPEC v0 + 40S amendment; `CLIP_MAX_MS` in the firmware |
| 42% glass, 23.5% lit (HAIL) | `device.py` `_ledger` and the spec sheet's own note |
| the 3–15% spark law, 0–0.15% amber | BRAND-CHARTER §4, measured in `area-ledger.json` |
| grille 380 holes at 2.6 pitch | `grille_pts()` in this folder, from `device.g` |
| band swap heights | `band_swaps()` in `export.py`, from `k` and `dash_h` |

If a number here disagrees with `device.py`, `device.py` is right and this page is a bug.
`python3 export.py --check` re-derives the manifest and fails if a quoted mass or total
has drifted.
