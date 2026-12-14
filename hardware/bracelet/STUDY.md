# The chhk Bracelet Study - the wrist-form design brief
## 2026-12-14. The operator directive: think of the device as a
## bracelet, study it, make sure it can be created at a kitchen
## table, and get 5 design loops moving.

## 1. The fit math (the jewelry discipline, measured)

The wrist is not round: the average ratio is 1.40:1
(width-to-thickness). The bangle's obstacle is the KNUCKLES, not
the wrist (the knuckle circumference runs 2.5-4.5cm larger). The
numbers (the silversmith tables):

| Wrist circ. | Open cuff inner (maj x min) | Equiv round bangle | Cuff gap |
|---|---|---|---|
| 16.0-17.0cm (med) | 64.5 x 46.1mm | 58-61mm | 26-29mm |
| 17.2-18.2cm (lg) | 69.0 x 49.3mm | 62-65mm | 27-30mm |

The rules: the closed slip-on clears the knuckle circle
(knuckleCirc/pi) and sits loose at the wrist; the CUFF sizes to
the wrist directly (the gap lets it pass) and reads modern/
architectural; the hinged bangle closes to the wrist but owns a
mechanism. THE CHHK CHOICE: the open CUFF (no knuckle problem,
no mechanism, the side-entry gap 26-29mm, formed on the oval
mandrel) - the architectural read suits chhk.

## 2. The material: TPU 95A (the Lattice precedent)

Futurewave's Lattice: a TPU mesh bracelet printed as a single
piece, "the look of jewelry", the electronics in a rigid module
the band holds. The precedents validate the direction.

The print numbers (the direct-drive FDM, kitchen table):
- 225C nozzle / 50C bed / 25mm/s / 0-1mm retraction
- 2-3 walls, 20% gyroid (the walls set the stiffness; the gyroid
  has no crossings)
- min wall 1.0-1.2mm; the single-line wall tears
- print straps/bands FLAT (the layer bonds are the Z-notches;
  the fold lines cross the hinge axis)
- round every inside corner that flexes (the radius >= the wall
  thickness) - the tears start at the sharp corners
- the clearance table (TPU): 0.30mm slide, 0.50 loose; the
  print-in-place fuses at PLA clearances

## 3. The electronics package
- The 22mm watch-band standard (the lugs) = the off-the-shelf
  compatibility + the established scale
- The module in the band (the InterBand precedent): a rigid
  feature bead holds the PCB + the battery; the band carries the
  load
- The charging: the pogo pins on the cradle (the m-watch
  precedent: magnets + the pogo back-contacts)
- The PCB reality: the thickness 0.8-1.2mm, the bend zones
  separated from the component zones

## 4. The kitchen-table verdict
YES: the TPU band prints on any direct-drive FDM printer (the
Bambu A1 class ~$300), no post-processing beyond the support
removal (design for no supports: 45deg max, flat face on the
bed). The rigid module prints in PETG/ASA on the same printer.
The assembly: the module snaps/presses into the band seat. The
total BOM: filament + the 22mm module + the battery. The
kitchen-table test passes.

## 5. The design direction (the 5 loops)
The bracelet = the TPU cuff-band (the lattice/slot pattern for
the breathability) + the rigid feature bead (the chhk module:
the e-ink strip, the capture button, the LoRa antenna). The
jewelry rubric extends: the wrist proportion (the band width
6-12mm), the terminal gap quality (the cuff gap finished, not a
raw cut), the feature bead as the focal stone (the pendant's
button lesson transfers).

## The five loops
- LOOP 1: the plain cuff band (the fit proof: the oval, the gap,
  the spring)
- LOOP 2: the slot lattice (the breathability + the flex tuning)
- LOOP 3: the feature bead (the module seat + the button + the
  strip)
- LOOP 4: the integrated loop (the band + the bead, one piece)
- LOOP 5: the texture pass (the protocol rhythm, the finish
  quality)
Each loop: the Sculta script -> eval --strict --critique -> the
render -> the critique -> the findings -> the next. All committed
to ~/chhk/hardware/bracelet/gen{N}/.
