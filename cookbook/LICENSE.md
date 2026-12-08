# LICENSE — what you may do with this, in one page

**In one paragraph.** The hardware — every STL, 3MF, the parametric `export.py`, the print
settings and the drawings that describe them — is licensed **CERN-OHL-S v2**, the strongly
reciprocal open-hardware licence: use it, change it, manufacture it, sell what you make,
but if you pass a device (or the design) to anyone else you must give them the same
freedoms and the complete Source to do it, under the same licence. The firmware is
**GPL-3.0**: same deal for software, with the extra rule that you cannot lock a device
down against the user installing their own build. The prose and diagrams — this manual,
the README, the licence text you are reading — are **CC-BY-SA-4.0**: quote them, remix
them, teach from them, credit the source and share alike. The three licences are stacked
because the three things are different: a shape is not a program and a program is not a
paragraph. None of them license the **name or the mark** — "chhk", the C1 rising column
and the Spark palette stay with their owner, and a kit you sell under your own name is
your own name's problem, not a brand licence.

---

## 1. What is under which licence

| path | what it is | licence | SPDX |
|---|---|---|---|
| `stl/*.stl` | 14 printable meshes | CERN-OHL-S v2 | `CERN-OHL-S-2.0` |
| `3mf/*.3mf` | the same meshes, coloured | CERN-OHL-S v2 | `CERN-OHL-S-2.0` |
| `export.py` | the parametric source: every number | CERN-OHL-S v2 | `CERN-OHL-S-2.0` |
| `print-settings.json` | manufacturing instructions | CERN-OHL-S v2 | `CERN-OHL-S-2.0` |
| `manifest.json` | measured geometry audit | CERN-OHL-S v2 | `CERN-OHL-S-2.0` |
| `diagrams/*.svg` | drawings generated from the model | CERN-OHL-S v2 | `CERN-OHL-S-2.0` |
| firmware (separate repo) | the Arduino sketch | GPL-3.0-only | `GPL-3.0-only` |
| `ASSEMBLY.md`, `README.md`, `LICENSE.md` | prose, tables, ASCII art | CC-BY-SA-4.0 | `CC-BY-SA-4.0` |

Design files and their generated drawings are one work: the SVGs are outputs of
`export.py`, so they travel with it under the hardware licence. The prose is a different
work, and CC-BY-SA is the licence that actually fits prose.

## 2. CERN-OHL-S v2, in the shape of the questions people ask

**Can I print one for myself?** Yes. Printing for your own use is not distribution and
carries no obligations at all.

**Can I sell kits or finished devices?** Yes. CERN-OHL-S is not non-commercial. If you
do, you must:

1. give every recipient the **complete Source** — the STLs *and* the means to make them
   (here: `export.py` plus the parameter values you used), the print settings, and the
   licence text;
2. licence your modifications under CERN-OHL-S v2 as well;
3. keep the notices and the warranty disclaimer intact;
4. tell them where to get the Source (a URL, a USB stick, a printed sheet — the licence
   does not care, only that it is available at no extra charge beyond the cost of
   delivery).

**Can I keep my changes private?** Only if you never distribute a product or the design.
The "S" is for *strongly* reciprocal: shipping hardware made from a modified design
triggers the source obligation. If you want a permissive hardware licence for a derivative
of your own, start from the original design instead of this one, or contact the copyright
holder for a separate licence.

**What about patents?** CERN-OHL-S v2 includes a patent licence from contributors for
their contributions. It does not give you a licence to anyone else's patents, and it does
not promise that practising the design avoids them.

**Is it OSI-approved?** No. OSI approves software licences; CERN-OHL is an open *hardware*
licence, written for design files and manufacturing, and it is recognised by the Open
Source Hardware Association. That is exactly why the firmware is not under it.

## 3. GPL-3.0, in three lines

- Distribute a binary (or a device with the firmware on it) and you must offer the
  corresponding source to the recipient.
- Your modifications stay GPL-3.0 if you distribute them.
- **Anti-tivoisation:** if you ship a device that runs this firmware, you must not use
  technical measures (signed boot, locked flash) to stop the recipient installing their
  own build. chhk ships unlockable by design: the USB-C port is a programming port.

### 3.1 The voice DSP note (Opus, and the one build that breaks this)

Voice adds a codec to the firmware, and a codec is the usual place a licence stack quietly
becomes wrong. The rule for this project:

- **`libopus` is BSD-3-Clause**, with a royalty-free patent grant from the IETF Opus
  process. BSD-3 is compatible with GPL-3.0, so linking it does not change the firmware's
  licence. This is the build that ships.
- **Some distributions ship Opus under GPL-2.0-only** (older Debian packaging, some
  vendor forks). GPL-2.0-only and GPL-3.0 cannot be combined: if you link one of those
  builds, the resulting firmware is not distributable under either licence. Use upstream
  `libopus` or the Xiph reference build, and the question does not arise.
- **The µ-law fallback is a table, not a library.** Codec 2 in the envelope is 256
  bytes of constants and no third-party code, so a build with `-DCHHK_VOICE=0` or a
  µ-law-only build carries no additional licence at all.
- **The recordings are yours.** The firmware does not upload audio anywhere; a voice note
  is chunks in the mesh and bytes in flash. There is no service, no account, and no
  telemetry, so there is no data-processing licence to grant.

If you fork the firmware with a different codec, the codec's licence is now your firmware's
licence problem. Put its SPDX line in the file that includes it, and check compatibility
before you distribute — the same rule as every other dependency in §7.

## 4. CC-BY-SA-4.0, in two lines

Credit the source (a link to this folder, and "chhk open hardware" is enough), and if you
publish a modified version of the manual, publish it under CC-BY-SA-4.0 too. Teaching from
it, printing it, translating it, putting it in a zine: all fine, attribution and share-alike
are the only conditions.

Creative Commons themselves recommend against using CC licences for software or hardware;
that is why the split above exists rather than one licence for everything.

## 5. What is *not* licensed

- **The name "chhk"** and any confusingly similar mark.
- **The C1 rising column mark** and its scale ladder.
- **The Spark palette** as a brand identity (`#EFE3D0`, `#211C16`, `#8E5232`, `#4E5A4E`,
  `#D8FF00`, plus the amber event channel).
- **The three SKU names** (HAIL, T3 NODE, FIELD) as product names.

You may say truthfully that your device "is built from the chhk open hardware design". You
may not call your product chhk, or use the mark on it, or imply endorsement. If you want
to sell kits under the name, that is a conversation, not a licence.

## 6. No warranty, and the safety paragraph that is not boilerplate

THE DESIGN AND EVERY FILE IN THIS FOLDER ARE PROVIDED "AS IS", WITHOUT WARRANTY OF ANY
KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF
MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL
THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY,
WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION
WITH THE DESIGN OR THE USE OR OTHER DEALINGS IN THE DESIGN.

Two things that matter more than the capitals:

1. **chhk is not a rescue device.** It is a mesh notifier with a 2.4 GHz radio and a
   200–400 m line-of-sight range. It has no satellite link, no emergency service, no
   acknowledgement, and no guaranteed delivery. Do not take it into terrain, water or
   weather where a failure is a life. Take a PLB.
2. **Cells and heat.** Alkaline cells vent and leak; do not solder to them, do not
   reverse-charge them, do not leave them in a hot car. PETG softens around 80 °C and
   creeps at 60 °C. The device is designed to be opened, which means it is not sealed
   against immersion except on FIELD, and FIELD's seal is only as good as the cord you
   pressed into the groove.

If you sell a device built from this design you are the manufacturer. EMC, radio
compliance (the module's certification does not cover your enclosure), battery transport
rules, and product safety are yours, not the design's.

## 7. How to mark files

Put the SPDX line in the first comment of every source file you add, and keep the ones
that are here:

```python
# SPDX-License-Identifier: CERN-OHL-S-2.0
# Copyright (c) 2026 chhk open hardware contributors
```

```cpp
// SPDX-License-Identifier: GPL-3.0-only
```

```markdown
<!-- SPDX-License-Identifier: CC-BY-SA-4.0 -->
```

Binary meshes cannot carry a header; the licence travels in this file, in the folder
README, and in the `manifest.json` `license` fields.

## 8. The full texts

- CERN-OHL-S v2 — <https://ohwr.org/cern_ohl_s_v2.txt>
- GPL-3.0 — <https://www.gnu.org/licenses/gpl-3.0.txt>
- CC-BY-SA-4.0 — <https://creativecommons.org/licenses/by-sa/4.0/legalcode>

Ship the texts next to the files you ship. A licence you did not include is a licence the
recipient cannot rely on.
