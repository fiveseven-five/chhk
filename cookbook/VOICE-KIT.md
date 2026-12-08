# VOICE-KIT — the addendum, and the re-print that is still coming

**Status: voice is in the product; the geometry is not in this folder yet.**
The cover in `stl/` is the W3 cover: no microphone port, no speaker slots. A voice
build needs both. This page says exactly where they go, how the kit wires, and what to
do tonight if you are building before the re-print lands.

The device-redesign wave (BRAND-CHARTER §7.0, ceiling **$39**) is re-running the
parametric bodies with the voice kit in the geometry. When it lands, `study/device/`
gets the regenerated spec sheets, `export.py` regenerates the STLs, and this folder's
meshes pick up the ports automatically. **Until those sheets change, treat every mesh
here as pre-voice**, and treat the placement table below as the contract the re-print
must satisfy — the numbers will not move, only the solids will gain the holes.

---

## 1. What the kit is, and what it costs

One line in the BOM, **$2.90**, three pieces. It is a kit because a bare electret and
a speaker do not make a voice path; the two amplifier modules are the path.

| piece | part | $ | why this one |
|---|---|---|---|
| microphone | MAX9814 electret mic amplifier module | 1.20 | electret capsule, AGC, and a 40/50/60 dB gain strap on one board. The AGC is what stops a shout from clipping and a whisper from vanishing |
| amplifier | MAX98357A I2S mono class-D module | 1.30 | the ESP32-C3 has no DAC. I2S in, 3 W into 4 Ω, no codec driver, no MCLK |
| speaker | 8 Ω 1 W, 20 mm frame, 100 mm leads | 0.40 | fits the lower face beside the cap; 8 Ω is what the MAX98357A wants at 3.3 V |
| | **kit, one build** | **2.90** | |

Bought separately the three run about $3.40 with shipping; the kit price is the
pack-price, the same convention as every other line in §1 of `ASSEMBLY.md`.

**Substitutions that work.** MAX4466 module (no AGC, $0.90) — saves $0.30, and you will
hear the difference the first time someone speaks two feet from the device. PAM8302
analog amp ($1.10) — saves $0.20, costs you the I2S pin pair and adds an RC filter on
the C3's LEDC output; only do this if the MAX98357A is out of stock. A 4 Ω speaker is
louder and draws more; at 3.3 V the difference is about 3 dB(a), not worth the current.

---

## 2. Placement — the numbers the re-print must hold

All dimensions from the faceplate's outer face, in the plane of the face. The cap is
Ø18 at 0.705 H (y = 62 mm from the bottom on HAIL). Both acoustic parts sit **below the
cap centre line**, in the 37 mm control zone, so neither fights the screen console.

| feature | value | note |
|---|---|---|
| microphone port | Ø1.5 through the faceplate | a 1.5 mm bit, not a 2 mm: the port is a Helmholtz neck and oversizing it lifts the bass |
| mic port, from the right edge | 6.0 mm | mirrored position keeps the port away from the thumb's resting arc |
| mic port, below cap centre | 12.0 mm | 50 mm above the bottom edge on HAIL |
| speaker | Ø15 seat, 20 mm frame | a shallow 1.2 mm rebate on the inner face, open to the slots |
| speaker, from the left edge | 9.0 mm | centre-to-centre to the mic: **31 mm** |
| speaker, below cap centre | 12.0 mm | same line as the mic; the pair reads as deliberate |
| speaker slots | 3 × 12 × 1.6, 2.6 pitch | through the faceplate, over the speaker's centre third |
| mic gasket | 1.0 mm closed-cell foam, 8 mm ID ring | compresses 30 %, seals the port to the capsule |
| speaker gasket | 2.0 mm foam bead around the chamber | seals the back wave; without it the bass cancels through the case |

```
        faceplate, inner face up, bottom edge at the bottom
        ┌──────────────────────────────────────────────┐
        │                 screen console               │
        │                                              │
        │   ╭───────╮                    ○             │  ○ = Ø1.5 mic port
        │   │speaker│   (Ø18 cap sits between them)    │  ╭─╮ = Ø15 speaker seat
        │   ╰───────╯                    │             │
        │  ▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬     │  slots in the sand face
        └──────────────────────────────────────────────┘
             31 mm centre-to-centre: enough that the mic hears the room,
             not the speaker
```

**Why 31 mm and not 20.** The MAX9814 at 50 dB has usable sensitivity at 30 cm; at
20 mm from a 72 dB speaker it hears the speaker at roughly the same level as the talker,
and every playback becomes a feedback loop. 31 mm plus the foam ring plus the
half-duplex gate in firmware (§5.3) is the acoustic budget. It is not a studio; it is a
pocket logbook, and the echo row in the fault table is the honest residual.

---

## 3. Wiring — five signals and power

The voice kit uses the pins the base build leaves free. Nothing in the existing harness
moves.

| joint | from | to | note |
|---|---|---|---|
| 11 | MAX9814 VDD | 3V3 | module is 2.7–5.5 V; 3.3 V is quieter and is the ADC's own rail |
| 12 | MAX9814 GND | GND | |
| 13 | MAX9814 OUT | GPIO1 (ADC1_CH1) | direct-coupled; the module sits at ~1.25 V, mid-rail for the ADC |
| 14 | MAX9814 GAIN | GND (50 dB) or 3V3 (60 dB) | float = 40 dB and is the "mic gain too low" fault in §6 of the manual |
| 15 | MAX9814 SD | GPIO5 | high = mic live. Drive it **low in sleep** or the kit costs ~0.4 mA continuously |
| 16 | MAX98357A VIN | 3V3 | 5 V is louder; the C3 board's 5 V pin is only live on USB |
| 17 | MAX98357A GND | GND | |
| 18 | MAX98357A BCLK | GPIO6 | |
| 19 | MAX98357A LRC | GPIO7 | |
| 20 | MAX98357A DIN | GPIO2 | strapping pin, sampled at reset only; the amp never drives it at boot |
| 21 | speaker + | amp + terminal | screw terminal, no solder |
| 22 | speaker − | amp − terminal | |

```
        ESP32-C3 SuperMini                        voice kit
        ┌──────────────────────┐
  3V3 ──┤3V3             GPIO1├── MIC OUT ── MAX9814 OUT
  GND ──┤GND             GPIO5├── MIC SD  ── MAX9814 SD
        │                 GPIO6├── BCLK    ── MAX98357A BCLK
        │                 GPIO7├── LRC     ── MAX98357A LRC
        │                 GPIO2├── DIN     ── MAX98357A DIN
        └──────────────────────┘
   MAX9814 VDD → 3V3   MAX9814 GND → GND   GAIN → GND (50 dB)
   MAX98357A VIN → 3V3   MAX98357A GND → GND
   speaker 8 Ω → the amp's screw terminal (both wires, either polarity)
```

Route the mic lead **away from** the speaker leads and the buzzer lead: the buzzer's
2.7 kHz edge is the one signal in the build that couples into an unshielded mic input.
The harness channel on the bay wall takes both, one on each side of the printed rib.

---

## 4. Building tonight, before the re-print

You need three holes the mesh does not have. Do them after the flat test and before the
heat-set inserts, so a slip costs a plate, not an insert.

1. Print the faceplate as-is. Mark the mic centre at 6 mm from the right edge, 12 mm
   below the cap centre; mark the speaker centre at 9 mm from the left edge, same line.
2. Centre-punch both. Drill the mic port **1.5 mm**, from the outer face, with a backing
   block — a 1.5 mm bit wander of 0.3 mm moves the port off the gasket ring.
3. Drill the three speaker slots 1.6 mm on 2.6 pitch, then join each pair with a craft
   knife to make 12 mm slots. A slot is a series of holes you have not joined yet.
4. Deburr both faces with a knife, not sandpaper: fuzz in the port is a microphone
   windscreen made of PETG.
5. Seat the speaker in a 1.2 mm-deep ring of foam, not against bare plastic. The foam is
   the compliance; without it the frame rattles at 200 Hz.

The re-print will move these operations into the mesh. When `study/device/` shows the
new spec sheets, delete this section from your head and print the new plate.

---

## 5. What the firmware does with it

### 5.1 Keying

- **Hold ≥ 250 ms = record.** The mic's SD pin goes high at the threshold, the ADC
  starts streaming at 16 kHz, and the screen cuts to `KEYED` with the level bars. The
  first 250 ms are kept in a pre-roll ring so the first syllable survives the threshold.
- **Release = send.** The ring is closed, encoded, chunked, sealed and handed to the
  mesh. Release-to-seal is ≤ 40 ms. There is no "send" button and no confirmation dialog;
  the release *is* the send.
- Cap 15 s. At 12 s the ticks warn; at 15 s the device auto-seals, shows `SENT` or
  `QUEUED`, and ignores the button until release. A clip that would be truncated at the
  relay is refused on the device instead.

### 5.2 The chunked envelope

VOICE-SPEC v0, unchanged: flags bit `0x04`, payload `VOIC` + codec (1 = Opus 16 kHz,
2 = µ-law 8 kHz) + chunk index + chunk total + total bytes (u16) + 8-byte session id +
frame. **400 B per chunk** fits every relay MTU posture; a 400 B chunk is about 125 ms
of Opus at 25.6 kbps, so 15 s is at most 120 chunks. Every chunk is individually signed
mail, not a fragment of one signature: a relay can drop one and the rest still verify.

### 5.3 Playback and echo

- A voice item is read on **first play**, not on display. Tap plays from the start, tap
  stops, tap again restarts.
- **Half duplex is a firmware invariant:** the mic's SD pin is low whenever the amp is
  unmuted. The device cannot record and play at once, which is also why the 31 mm
  spacing is enough.
- Missing chunk N produces a CTRL NACK mail; the sender re-sends N only. Three NACKs for
  the same index and the item shows `UNPLAYABLE` and counts as read.

### 5.4 First boot adds two lines

```
mic: max9814 gain 50 dB, adc1 ch1 ok
voice: opus 16k, 400 B chunks, cap 15 s
```

If the first line is missing, the kit is not wired or the module's SD pin is floating.
If the second is missing, the build was made without `-DCHHK_VOICE=1`.

---

## 6. Cost, with the ceiling

| SKU | base BOM | voice kit | with voice | all-in with cells | of the $39 ceiling |
|---|---|---|---|---|---|
| HAIL | $16.34 | $2.90 | **$19.24** | $20.60 | 53 % |
| T3 NODE | $18.94 | $2.90 | **$21.84** | $23.20 | 59 % |
| FIELD | $22.14 | $2.90 | **$25.04** | $26.40 | 68 % |

The ceiling is **$39**, raised from $25 in BRAND-CHARTER §7.0 so the redesigned SKUs can
carry the voice kit, better radio headroom and premium materials. This recipe sits well
inside it; the headroom is the redesign's to spend, not this manual's. If the re-print
adds a speaker chamber wall or a metal grille, the print mass moves and `manifest.json`
is the number that wins.

---

## 7. Acceptance checks (pass/fail, no judgement)

| # | check | pass |
|---|---|---|
| V1 | mic port | Ø1.5 ±0.1, gasket ring seals to the capsule, no light through the seam |
| V2 | speaker | 3 slots open, foam bead compressed 30 %, no rattle at 200 Hz |
| V3 | key | SD high ≤ 250 ms after press; low ≤ 40 ms after release |
| V4 | loopback | speak 30 cm away, play back on the same device: intelligible, no howl |
| V5 | chunk | 15 s clip = ≤ 120 chunks, every chunk verifies, reassembled hash matches |
| V6 | loss | drop chunk 7 of 20: receiver NACKs, sender re-sends 7, play completes |
| V7 | sleep | 60 s idle: MIC_SD low, amp muted, draw unchanged from the base build ±0.1 mA |
| V8 | echo | playback at full volume with the mic live is impossible (half-duplex gate) |

---

## 8. Licence note

The voice path adds one dependency: an Opus encoder/decoder. `libopus` is BSD-3-Clause
with a royalty-free patent grant, and BSD-3 is compatible with this project's GPL-3.0
firmware. The caveat is in `LICENSE.md` §3: some distributions ship Opus under
GPL-2.0-only, and **GPL-2.0-only cannot be combined with GPL-3.0**. Use the upstream
`libopus` (BSD) or the Xiph reference build, not a GPL-2.0-only fork, and the firmware
stays GPL-3.0 as shipped. The µ-law fallback (codec 2) is a table, not a library, and
carries no additional licence at all.
