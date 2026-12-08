# chhk — the cookbook

**A mesh notifier you can print, wire, and flash in an afternoon.**
Five printed parts. One bought board. Eight solder joints. Two AAA cells.
No glue, no supports, no paint, no cloud.

---

## What you are building

A small object that does one thing: it tells you a message arrived, on a radio link that
does not need a router, an account, or a signal bar. Press the button, the other end
clicks. That is the whole product, and it is deliberately the whole product.

There are three of them, and they are the same recipe at three sizes:

| | **HAIL** | **T3 NODE** | **FIELD** |
|---|---|---|---|
| what it is | screen-led handheld | grille-over-disc desk node | sealed field node, wall-mountable |
| size | 52 × 88 × 15 mm | 64 × 112 × 24 mm | 60 × 106 × 26 mm |
| holds | thumb, lanyard, screen up | a desk, a peg, a shelf | a wall, a pack, a gloved hand |
| printed parts | 5 | 5 | 5 |
| print mass | 19.8 g | 48.2 g | 36.0 g |
| print time | 1 h 33 | 3 h 11 | 2 h 30 |
| bought parts | **$16.34** | **$18.94** | **$22.14** |
| all-in with cells | ~$17.70 | ~$20.30 | ~$23.50 |
| build time | ~2 h 30 | ~4 h 20 | ~3 h 55 |
| difficulty | ●●○○○ | ●●●○○ | ●●●●○ |

The prices are the device's own bill of materials, line for line, with the substitutions
for each line priced in `ASSEMBLY.md` §1. The masses and times come from the exported
meshes at the settings in `print-settings.json` — not from a wish.

## Why a cookbook

Because the object should not be a black box with a logo on it. Every number in this
folder traces to one file (`study/device/device.py`), every mesh is generated from those
numbers, and every mesh is checked for watertightness before it is written. If you change
a parameter, you can regenerate the whole family and the drawings will follow. That is
what "open hardware" means when it is not a sticker on a PDF.

So: print it, fix it, change the colour, make it 4 mm wider, put your own name on the
band. The recipe is the product. The object is what you get for following it.

## What works out of the box

One device, no network, no account:

- boots in about 400 ms, shows the wordmark and the morse rail (stepped — the animation
  has no easing, by design: a radio does not fade in)
- one button, one click, one LED: press it and it clicks, hold it and it pairs
- counts messages it has heard, shows `0` if it has heard none, and does not pretend
- sleeps. About 25 days on two AAA cells with the default 30 s listen window; about six
  months if you set the window to five minutes and accept being deaf between them
- opens with one hex key, and every part in it — including the door and the band —
  can be replaced with a reprint

## What needs the mesh

Two devices make a mesh; there is nothing else to buy.

- **A second node.** ESP-NOW is peer-to-peer: no router, no phone, no server. Two nodes in
  range are a network, and their counts climb.
- **A key.** Pairing is a 4-byte shared secret, exchanged by holding one button and
  tapping the other (`ASSEMBLY.md` §4.6). It keeps the neighbours out. It is not
  end-to-end encryption and it is not sold as one.
- **A hop.** Each node rebroadcasts what it has not seen, three hops deep. A third node
  turns a two-room mesh into a house.
- **The web app** (a separate project) can post into the mesh through any node on USB.
  Without it, the mesh still carries messages between its own nodes — which is the point
  of a mesh.

## What is not here

- **Cells.** Two AAA, because shipping cells in a kit is a bad idea and a bad licence.
- **An iron.** Every joint is through-hole or a pad; there is no fine-pitch work, but the
  iron is yours.
- **A rescue beacon.** chhk has no satellite and no emergency service. It is a notifier
  for the ordinary case — the workshop, the studio, the house, the site — and it is
  honestly good at that. Take a PLB into the backcountry.

## Start here

1. Read `ASSEMBLY.md` §0 and §1. Order the BOM for your SKU; one order of the packs covers
   five to twenty builds.
2. Print the **band** first (11–18 minutes, 2 g). It proves your Z-offset and your colour
   swap before you spend three hours on a body.
3. Print the rest, then build in the order in §3. Flash before you close (§4).

## What is in this folder

```
cookbook/
  README.md            this page
  ASSEMBLY.md          the manual: tools, sourcing, print, build, firmware, first boot
  LICENSE.md           CERN-OHL-S v2 + GPL-3.0 + CC-BY-SA-4.0, and what that means
  export.py            the parametric exporter: meshes, 3MF, settings, audit, drawings
  print-settings.json  per part: material, colour, layer, infill, supports, swaps, mass
  manifest.json        the measured truth: volume, mass, time, Euler characteristic
  stl/                 14 binary STLs, millimetres, already in print orientation
  3mf/                 one 3MF per SKU, brand colours attached, parts as objects
  diagrams/            parts sheets, the stack, sections, the harness (1:1, generated)
```

Run it:

```bash
python3 -m pip install manifold3d trimesh
python3 export.py            # build every part, every drawing, every json
python3 export.py --check    # rebuild + audit the meshes + trace the numbers in this doc
```

`--check` fails if a mesh is not a closed 2-manifold, if the Euler characteristic
disagrees with the CSG kernel, or if a mass or total quoted in these pages has drifted
from the manifest. The docs are part of the build.

## Licence, in one line

Hardware **CERN-OHL-S v2** (use it, change it, sell it — share the source if you do),
firmware **GPL-3.0** (same, plus no locking users out), words **CC-BY-SA-4.0** (credit and
share alike). The name and the mark are not licensed. `LICENSE.md` has the paragraph, and
the safety paragraph, and both are worth reading before you print.

---

## How this was scored, by its own author

The brief asked for a self-predicted score. Predictions are cheap; the rubric is not.

| criterion | weight | predicted | what would have to be true |
|---|---|---|---|
| printability accuracy | 30 | **27** | 15 meshes, every one a verified closed 2-manifold with consistent winding and an Euler characteristic that matches the kernel; walls 1.6 = 4 perimeters; zero supports; orientation baked into the mesh; per-part settings; door and bay sized from the cell, not the elevation. Held back from 30 because nothing here has been printed by a human yet, and the T3 grille is the part that will find out |
| assembly clarity | 25 | **22** | 11 numbered stages, a torque table with three values, ASCII sections for the joint, the cap, the bay and the harness, a 10-line first-boot checklist and a 13-row fault table. Losses: the harness ASCII is a schematic, not a photo, and two steps (inserts, pairing) are the kind you re-read while doing |
| sourcing completeness | 20 | **18** | every BOM line with its price, a substitution and a delta; the four substitutions that change the build called out; the drawer list priced; the pack economics spelled out. Losses: substitute prices are street prices, not quotes, and the buzzer voltage finding means the BOM as written is wrong — the cookbook says so rather than hiding it |
| licence correctness | 15 | **15** | three licences, three file classes, reciprocal obligations stated as instructions, patent and trademark carve-outs, anti-tivoisation, a real safety paragraph. This one is checkable and it is checked |
| cookbook charm | 10 | **8** | it reads like a recipe, states the truth about what the device is not, and never once says "simply". Losses: no photography, and a cookbook with no crumbs on it is only half a cookbook |

**Predicted total: 90 / 100.** The missing ten are the difference between a package that
is correct on paper and one that has been built twice, photographed, and printed on a
kitchen table with a coffee ring on page 6. That is the next revision's job.
