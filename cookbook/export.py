#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
chhk cookbook export  —  parametric printable parts for the device family
=========================================================================
Extends  study/device/device.py  (the single parametric source: six parameters
per SKU) into *printable* solids.  No device dimension is retyped here: every
number is read from the Device object or derived from the constant set that
device.py owns (WALL 1.6, CLEAR 0.3, LIP 0.6, GRILLE_D 1.2, ...).

What it emits, per SKU
----------------------
  stl/<sku>-<part>.stl     binary STL, millimetres, already in PRINT orientation
  3mf/<sku>.3mf            every printed part of one SKU, brand colours attached
  print-settings.json      per part: material, colour, layer, infill, supports
  manifest.json            masses, times, volumes, Euler characteristic, audit
  diagrams/*.svg           figures referenced by ASSEMBLY.md

Print orientation lives in the model
------------------------------------
Z is the print axis and z=0 is the bed for every part.  A slicer that ignores
every note still lays each part down the way it was drawn, because flat is what
the mesh already is (strand-E rule: orientation fixed by the model).

Dependencies
------------
  python3 -m pip install manifold3d trimesh
    manifold3d  CSG whose output is guaranteed manifold
    trimesh     only for the independent second opinion in --check

Usage
-----
  python3 export.py                 build everything
  python3 export.py --check         build + audit meshes + trace doc numbers
  python3 export.py --only hail     one SKU
"""

import argparse
import hashlib
import importlib.util
import json
import math
import os
import struct
import sys
import zipfile

from manifold3d import Manifold, CrossSection, JoinType, OpType

HERE = os.path.dirname(os.path.abspath(__file__))
DEVICE_PY = os.path.abspath(os.path.join(HERE, "..", "study", "device", "device.py"))
STL_DIR = os.path.join(HERE, "stl")
TP_DIR = os.path.join(HERE, "3mf")
DIA_DIR = os.path.join(HERE, "diagrams")

# -----------------------------------------------------------------------------
# the parametric source
# -----------------------------------------------------------------------------
_spec = importlib.util.spec_from_file_location("chhk_device", DEVICE_PY)
devmod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(devmod)
HAIL, T3, FIELD = devmod.build()
SKUS = {"hail": HAIL, "t3": T3, "field": FIELD}

WALL = devmod.WALL          # 1.6   four perimeters at a 0.4 nozzle
CLEAR = devmod.CLEAR        # 0.3   sliding fit
LIP = devmod.LIP            # 0.6   bezel lip over glass
GRILLE_D = devmod.GRILLE_D  # 1.2   round hole
SAND, LOAM, SPARK = devmod.SAND, devmod.LOAM, devmod.SPARK
SAFETY, AMBER = devmod.SAFETY, devmod.AMBER

PETG_DENSITY = 1.27         # g/cm^3
FLOW_MM3_S = 6.4            # sustained volumetric flow: 0.4 nozzle, 0.2 layer
LAYER, LAYER_FACE = 0.20, 0.16
SEG = 48

# -----------------------------------------------------------------------------
# the voice kit (BRAND-CHARTER s7.0 item 2: voice ACCEPTED, +$2.90)
# Sourcing is cookbook-level, not device.py-level: the device wave is re-running
# its BOM against the $39 ceiling in parallel.  When that lands, device.py gains
# the line and these numbers move with it; until then this is the one place the
# kit is priced, and trace_docs holds the docs to it.
# -----------------------------------------------------------------------------
VOICE_KIT_USD = 2.90        # MAX9814 mic amp + MAX98357A amp + 8 ohm speaker
CEILING_USD = 39.00         # charter s7.0 item 3: ceiling raised $25 -> $39
VOICE_KIT = {
    "status": "accepted; the STLs in this folder are PRE-VOICE (no mic port, "
              "no speaker slots) and the re-print is pending with the $39 "
              "device-redesign wave. VOICE-KIT.md carries the placement table.",
    "price_usd": VOICE_KIT_USD,
    "ceiling_usd": CEILING_USD,
    "contains": [
        "MAX9814 electret microphone amplifier module (AGC, 40/50/60 dB gain strap)",
        "MAX98357A I2S mono class-D amplifier module (3 W into 4 ohm)",
        "8 ohm 1 W speaker, 20 mm frame, 100 mm leads",
    ],
    "pins": {
        "MIC_OUT": "GPIO1 (ADC1_CH1), direct-coupled, module biases at ~1.25 V",
        "MIC_SD": "GPIO5 (high = mic live, driven low in sleep)",
        "I2S_BCLK": "GPIO6",
        "I2S_LRC": "GPIO7",
        "I2S_DIN": "GPIO2 (strapping pin, sampled only at reset)",
        "AMP_VIN": "3V3",
        "SPEAKER": "8 ohm on the amplifier's screw terminal",
    },
    "placement_mm": {
        "mic_port_d": 1.5,
        "mic_port_from_right_edge": 6.0,
        "mic_port_below_cap_centre": 12.0,
        "speaker_d": 15.0,
        "speaker_from_left_edge": 9.0,
        "speaker_below_cap_centre": 12.0,
        "mic_to_speaker_centre": 31.0,
        "speaker_slots": "3 x 12 x 1.6 through the faceplate, 2.6 pitch",
        "gasket": "1.0 mm closed-cell foam ring, 8 mm ID at the mic; "
                  "2.0 mm bead around the speaker chamber",
    },
    "reprint_pending": True,
}

# -----------------------------------------------------------------------------
# per-SKU constants (each one derived, never typed twice)
# -----------------------------------------------------------------------------
FACE_T = {"hail": 2.4, "t3": 4.2, "field": 2.6}   # faceplate print height
BAND_IN = WALL + 0.3        # body foot inset under the band sleeve
BAY_DEPTH = 10.9            # 10.5 cell + 0.4 of door lip
CELL_D, CELL_L = 10.5, 44.5  # AAA, IEC R03


def derive(d):
    """Everything a builder needs, computed once from the Device object."""
    W, H, D = d.W, d.H, d.D
    tf = FACE_T[d.sku]
    o = dict(W=W, H=H, D=D, tf=tf, hb=D - tf, k=d.k, r=d.r,
             yb=-H / 2.0 + d.k, wall=WALL, b=d.b, br=d.br, disc=d.disc,
             ins_d=4.2, ins_h=6.7, boss_d=7.2, eye_d=5.0,
             sw=d.sw, sh=d.sh, grille=bool(d.grille), screw_points=d.screws,
             keyhole=d.keyhole, magnets=d.magnets, orange=d.orange_band,
             dash_h=d.dash_h, dash_w=0.88 * W)
    # door: cell-derived, not elevation-derived.  Two AAA cells are
    # 44.5 x 21.0; a door that cannot pass the cell is not a door.
    model_door = d.door
    if d.door:
        dw, dh, dcol = d.door
    else:
        dw, dh, dcol = 46.0, 22.4, LOAM
    # a door that cannot pass the cell is not a door: 44.5 x 21.0 + clearance
    dw = max(dw, CELL_L + 1.2)
    dh = max(dh, 2 * CELL_D + 1.4)
    o.update(dw=dw, dh=dh, dcol=dcol, door_model=(model_door[0], model_door[1])
             if model_door else None)
    o["door_y"] = H / 2.0 - 0.30 * H          # door centre, 0.30 H from the top
    # module pockets: the bought panel, not the drawing's lit aperture
    o["mod"] = {"hail": (27.6, 27.6), "t3": (27.6, 27.6), "field": (27.6, 27.6)}[d.sku]
    o["win"] = {"hail": (23.4, 12.6), "t3": None, "field": (23.4, 12.6)}[d.sku]
    return o


# -----------------------------------------------------------------------------
# 2D geometry
# -----------------------------------------------------------------------------
def rrect(w, h, r, seg=10, cx=0.0, cy=0.0):
    """CCW rounded rectangle, no repeated first point."""
    r = max(0.05, min(r, w / 2.0 - 0.01, h / 2.0 - 0.01))
    pts = []
    for ccx, ccy, a0 in ((w / 2 - r, h / 2 - r, 0.0),
                         (-w / 2 + r, h / 2 - r, 90.0),
                         (-w / 2 + r, -h / 2 + r, 180.0),
                         (w / 2 - r, -h / 2 + r, 270.0)):
        for i in range(seg + 1):
            a = math.radians(a0 + 90.0 * i / seg)
            pts.append((cx + ccx + r * math.cos(a), cy + ccy + r * math.sin(a)))
    return pts


def cs(pts):
    return CrossSection([[(float(x), float(y)) for x, y in pts]])


def slab(y0, y1, x=400.0):
    """A big rectangle in Y; used to clip cross-sections at a Y boundary."""
    return cs([(-x / 2, y0), (x / 2, y0), (x / 2, y1), (-x / 2, y1)])


def pr(csx, h, z=0.0):
    return Manifold.extrude(csx, float(h)).translate((0, 0, float(z)))


def box(w, h, dep, x=0.0, y=0.0, z=0.0):
    return Manifold.cube((float(w), float(h), float(dep)), True).translate(
        (float(x), float(y), float(z + dep / 2.0)))


def cyl(dia, h, x=0.0, y=0.0, z=0.0, seg=SEG, axis="z"):
    m = Manifold.cylinder(float(h), dia / 2.0, -1.0, seg)
    if axis == "x":
        m = m.rotate((0, 90, 0))
    elif axis == "y":
        m = m.rotate((90, 0, 0))
    return m.translate((float(x), float(y), float(z)))


def offset(csx, delta):
    return csx.offset(delta, JoinType.Miter, 2.0, SEG)


def chamfered(csx, h, cb=0.4, ct=0.4, z=0.0):
    """Extrude a convex outline with 45-degree edge breaks.

    A chamfer is the convex hull of the outline at two heights; the outlines
    here are convex, so the hull is exactly the frustum and stays manifold.
    """
    cb = min(cb, h / 3.0)
    ct = min(ct, h / 3.0)
    core = pr(csx, h - cb - ct, z + cb)
    if cb > 0.02:
        core = core + Manifold.batch_hull([pr(csx, 0.02, z),
                                          pr(offset(csx, -cb), 0.02, z + cb)])
    if ct > 0.02:
        core = core + Manifold.batch_hull([pr(csx, 0.02, z + h - ct),
                                          pr(offset(csx, -ct), 0.02, z + h)])
    return core


def ring_cs(csx, w):
    return csx - offset(csx, -w)


# -----------------------------------------------------------------------------
# audit
# -----------------------------------------------------------------------------
def mesh_arrays(m):
    """Vertex arrays with coincident vertices welded.

    The kernel emits one vertex per triangle corner in places; the surface is
    manifold, the *index list* is not welded.  Welding at 1e-6 mm is what a
    slicer does before it tests watertightness, so the audit does it too.
    """
    me = m.to_mesh()
    v, t, seen = [], [], {}
    for tri in me.tri_verts:
        idx = []
        for j in tri:
            p = (round(float(me.vert_properties[j][0]), 6),
                 round(float(me.vert_properties[j][1]), 6),
                 round(float(me.vert_properties[j][2]), 6))
            if p not in seen:
                seen[p] = len(v)
                v.append(p)
            idx.append(seen[p])
        t.append(tuple(idx))
    return v, t


def audit_mesh(m, name, bed_min=35.0):
    """Closed-2-manifold audit and Euler characteristic.

      1. every undirected edge used exactly twice        -> watertight
      2. every directed edge used exactly once           -> consistent winding
      3. no degenerate triangle
      4. chi = V - E + F, genus = (2 - chi) / 2, cross-checked against the
         CSG kernel's own genus
      5. positive volume, z_min = 0, first-layer contact area
    """
    v, t = mesh_arrays(m)
    edges, directed = {}, set()
    degen = dup_dir = 0
    area_bed = 0.0
    for (i, j, k) in t:
        if i == j or j == k or i == k:
            degen += 1
            continue
        a, b, c = v[i], v[j], v[k]
        ux, uy, uz = b[0] - a[0], b[1] - a[1], b[2] - a[2]
        wx, wy, wz = c[0] - a[0], c[1] - a[1], c[2] - a[2]
        nx, ny, nz = uy * wz - uz * wy, uz * wx - ux * wz, ux * wy - uy * wx
        ar2 = math.sqrt(nx * nx + ny * ny + nz * nz)
        if ar2 < 1e-9:
            degen += 1
            continue
        if abs(a[2]) < 1e-6 and abs(b[2]) < 1e-6 and abs(c[2]) < 1e-6 and nz < 0:
            area_bed += 0.5 * ar2
        for e in ((i, j), (j, k), (k, i)):
            key = (e[0], e[1]) if e[0] < e[1] else (e[1], e[0])
            edges[key] = edges.get(key, 0) + 1
            if e in directed:
                dup_dir += 1
            directed.add(e)
    V, E, F = len(v), len(edges), len(t)
    bad = sum(1 for n in edges.values() if n != 2)
    chi = V - E + F
    genus = (2 - chi) / 2.0
    vol = m.volume()
    bb = m.bounding_box()
    fails = []
    if bad:
        fails.append("%d non-manifold edges" % bad)
    if dup_dir:
        fails.append("%d inconsistent edges" % dup_dir)
    if degen:
        fails.append("%d degenerate triangles" % degen)
    if chi % 2 != 0:
        fails.append("odd chi %d" % chi)
    if abs(genus - m.genus()) > 1e-9:
        fails.append("genus mesh %.2f kernel %d" % (genus, m.genus()))
    if vol <= 0:
        fails.append("non-positive volume")
    if abs(bb[2]) > 1e-4:
        fails.append("min z %.4f" % bb[2])
    if area_bed < bed_min:
        fails.append("bed contact %.1f < %.1f mm2" % (area_bed, bed_min))
    return {"part": name, "vertices": V, "edges": E, "faces": F,
            "euler_characteristic": chi, "genus": round(genus, 3),
            "kernel_genus": int(m.genus()), "non_manifold_edges": bad,
            "inconsistent_directed_edges": dup_dir,
            "degenerate_triangles": degen,
            "volume_cm3": round(vol / 1000.0, 3),
            "bbox_mm": [round(x, 2) for x in bb],
            "bed_area_mm2": round(area_bed, 1),
            "status": str(m.status()).split(".")[-1], "fails": fails}


# =============================================================================
# PARTS
# =============================================================================
def body(d):
    """Rear shell: cup + foot + door aperture + bay + bosses + fittings."""
    o = derive(d)
    W, H, hb, wall = o["W"], o["H"], o["hb"], o["wall"]
    full = cs(rrect(W, H, o["r"]))
    foot = offset(full, -BAND_IN)
    yb = o["yb"]
    # upper block: the full outline, bed to rim.
    upper = chamfered(full ^ slab(yb, H / 2 + 10), hb, cb=0.0, ct=0.5)
    # foot: inset on all four sides so the band sleeve (a closed loop in XZ)
    # can slide over it from below.  Its own front/back faces sit BAND_IN in.
    lower = chamfered(foot ^ slab(-H / 2 - 10, yb + 0.001), hb - 2 * BAND_IN,
                      cb=0.4, ct=0.4, z=BAND_IN)
    m = upper + lower
    # cavity: one continuous void, inset one wall from whichever block it is in
    m = m - pr(offset(full, -wall) ^ slab(yb, H / 2 + 10), hb + 2.0, wall)
    m = m - pr(offset(foot, -wall) ^ slab(-H / 2 - 10, yb + 0.001), hb,
               BAND_IN + wall)

    # --- battery bay: through the back wall, cell-shaped
    by, dh, dw = o["door_y"], o["dh"], o["dw"]
    bay = rrect(dw, dh, 1.4, 8, 0.0, by)
    m = m - pr(cs(bay), BAY_DEPTH + 0.2, -0.1)
    # two cradle troughs so the cells sit in a print, not on a wire
    for sy in (-CELL_D / 2 - 0.15, CELL_D / 2 + 0.15):
        m = m - cyl(CELL_D + 0.4, dw, 0, by + sy, -0.1, seg=SEG, axis="x")
    # --- door aperture + shoulder rebate
    m = m - pr(cs(rrect(dw + 0.3, dh + 0.3, 1.5, 8, 0.0, by)), 2.2, -0.1)
    m = m - pr(cs(rrect(dw + 2.8, dh + 2.8, 1.7, 8, 0.0, by)), 0.7, -0.1)

    # --- speaker: 3 slots through the left cheek, mic: 2 bores in the top edge
    # slot/mic depth is measured from the body's rim, not from D: the front
    # 2.4-4.2 mm belongs to the faceplate.
    for i in range(3):
        sy = H / 2.0 - (0.44 * H + i * 3.2)
        m = m - box(4.0, 2.2, 1.5, -W / 2 + 0.4, sy, hb - 3.6 - 0.75)
    for sx in (-1.2, 1.2):
        m = m - cyl(1.1, 6.0, sx, H / 2 - 4.0, hb - 3.6, seg=12, axis="y")

    # --- antenna stub / hoist loop, bored vertically: prints as a clean hole
    if d.stub:
        sw_, sh_ = d.stub
        ex = -W / 2 + 0.135 * W + sw_ / 2.0
        m = m + pr(cs(rrect(sw_, sh_ + 4.0, 2.0, 6, ex, H / 2 + sh_ / 2 - 2.0)), 7.0,
                   (o["D"] - 7.0) / 2.0)
        m = m - cyl(o["eye_d"], 12.0, ex, H / 2 + sh_ / 2 - 2.0, -2.0, seg=36)
    if d.hoist:
        ww, hh = 0.30 * W, 0.055 * H
        m = m + pr(cs(rrect(ww, hh + 4.0, 2.0, 6, 0, H / 2 + hh / 2 - 2.0)), 7.0,
                   (o["D"] - 7.0) / 2.0)
        m = m - cyl(o["eye_d"], 12.0, 0, H / 2 + hh / 2 - 2.0, -2.0, seg=36)

    # --- closure
    if d.screws == 4:                    # FIELD: 4 inserts, screws from the front
        pts = [(sx, H / 2.0 - sy) for sx in (-0.115 * W, 0.115 * W)
               for sy in (0.10 * H, 0.86 * H)]
    else:                                # HAIL/T3: 2 inserts on the short edge
        pts = [(sx, -H / 2.0 + o["k"] + 4.6) for sx in (-(W / 2 - 6.5), W / 2 - 6.5)]
    bosses = [cyl(o["boss_d"], 9.0, sx, sy, wall - 0.2, seg=28) for (sx, sy) in pts]
    m = m + Manifold.batch_boolean(bosses, OpType.Add)
    for (sx, sy) in pts:                 # heat-set seat, 6.7 deep, open to the rim
        m = m - cyl(o["ins_d"], o["ins_h"], sx, sy, hb - o["ins_h"], seg=28)
    if d.screws != 4:
        # screws pass through the back wall: counterbored, 1.2 deep
        for (sx, sy) in pts:
            m = m - cyl(3.4, 3.0, sx, sy, -0.1, seg=20)
            m = m - cyl(6.2, 1.2, sx, sy, -0.1, seg=24)

    # --- FIELD fittings: keyhole, wall magnets, gasket groove in the rim face
    if d.keyhole:
        ky = H / 2.0 - 0.105 * H
        m = m - cyl(8.0, 4.0, 0, ky, -0.1, seg=36)
        m = m - box(4.0, 8.0, 4.0, 0, ky + 4.0, -0.1)
    if d.magnets:
        for sx in (-0.24 * W, 0.24 * W):
            m = m - cyl(8.2, 3.4, sx, -H / 2 + 0.20 * H, wall - 0.1, seg=28)
    if d.sku == "field":
        groove = ring_cs(offset(full, -0.55), 1.2)
        m = m - pr(groove, 1.0, hb - 1.0)

    # --- wall-mount screw lug? none: the band carries the bottom edge
    return m


def band(d):
    """The ledger band: a closed loop in XZ, extruded along Y.

    Printed flat, its axis is vertical, so loam -> spark -> loam (and FIELD's
    ANSI orange) are all Z swaps.  A ring is the only geometry in this family
    whose brand colour law can be a layer stack.  It also laps the body's foot,
    so it is the drop bumper and the colour band in one part.
    """
    o = derive(d)
    W, H, D, k = o["W"], o["H"], o["D"], o["k"]
    t = BAND_IN - 0.2                       # 1.7 wall, 0.2 clearance inside
    r_in = 0.4          # near-square inside corners clear the foot's 2.1 radius
    loop = cs(rrect(W, D, 1.2)) - cs(rrect(W - 2 * t, D - 2 * t, r_in))
    m = pr(loop, k).rotate((-90, 0, 0))
    bb = m.bounding_box()                      # land it: y at the bottom edge, z on the bed
    return m.translate((0, -H / 2.0 - bb[1], -bb[2]))


def faceplate(d):
    """Front plate: apertures, control bore, module pocket, spigot, screws."""
    o = derive(d)
    W, H, tf, b = o["W"], o["H"], o["tf"], o["b"]
    full = cs(rrect(W, H, o["r"]))
    outer = full ^ slab(o["yb"], H / 2 + 10)
    m = chamfered(outer, tf, cb=0.4, ct=0.3)

    # --- control bore + collar well
    cx, cy = 0.0, H / 2.0 - 0.705 * H
    m = m - cyl(b + 0.3, tf + 2, cx, cy, -1.0, seg=64)
    m = m - cyl(b + 3.0, 0.8, cx, cy, -0.1, seg=64)


    # --- screen: console recess + window + module pocket + retention clips
    gx = W / 2.0 - 0.075 * W
    gy = H / 2.0 - 0.075 * W - o["sh"] / 2.0        # console centre in Y
    if o["grille"]:
        # grille field: 1.2 holes on 2.6 triangular pitch through the plate
        g0 = H / 2.0 - 0.075 * W                        # grille top edge
        pts = grille_pts(d, -o["sw"] / 2.0, g0, o["sw"], o["sh"])
        holes = [cyl(GRILLE_D, tf + 2.0, x, g0 - y, -1.0, seg=12) for x, y in pts]
        m = m - Manifold.batch_boolean(holes, OpType.Add)
        m = m - pr(cs(rrect(o["sw"], o["sh"], 0.8, 6, 0, g0 - o["sh"] / 2.0)),
                   tf - 2.0, tf - 2.0)              # 2.0 deep pocket behind
    else:
        m = m - pr(cs(rrect(o["sw"], o["sh"], 0.8, 6, 0, gy)), 0.7, -0.1)
        mw, mh = o["win"]
        m = m - pr(cs(rrect(mw, mh, 0.6, 6, 0, gy)), tf + 2.0, -1.0)
        mmw, mmh = o["mod"]
        m = m - pr(cs(rrect(mmw, mmh, 1.2, 6, 0, gy)), 1.0, tf - 1.0)

    # --- FIELD: 4 countersunk M3 from the front
    if d.screws == 4:
        for sx in (-0.115 * W, 0.115 * W):
            for sy in (0.10 * H, 0.86 * H):
                yy = H / 2.0 - sy
                m = m - cyl(3.4, tf + 2, sx, yy, -1.0, seg=24)
                m = m - cyl(6.2, 1.2, sx, yy, -0.1, seg=24)

    # --- spigot: 1.0 tall register ring that lands in the body cavity
    m = m + pr(ring_cs(offset(outer, -WALL - 0.3), 1.2), 1.0, tf)
    return m


def grille_pts(d, x0, y0, w, h):
    """1.2 holes on 2.6 triangular pitch, exactly as device.py spaces them."""
    p = d.g
    rh = p * math.sqrt(3) / 2.0
    pts = []
    nrow = int((h - p) // rh) + 1
    for r in range(nrow):
        y = y0 - p / 2 - r * rh
        if y < y0 - h + p / 2 - 0.01:
            break
        off = 0.0 if r % 2 == 0 else p / 2.0
        c = 0
        while True:
            x = x0 + p / 2.0 + off + c * p
            if x > x0 + w - p / 2.0 + 0.01:
                break
            pts.append((x, y))
            c += 1
    return pts


def cap(d):
    """Control cap.  Printed visible-face-down: the bed face is the silk face.

    From the bed up: the visible body (a frustum on HAIL, a knurled dial on T3
    and FIELD), then a flange 0.8 tall that lands on the face and is wider than
    the bore - so the cap cannot fall into the case - then the skirt that
    passes the bore, then the stem.  The switch's spring is the only retainer,
    which is why the cap pulls off with a fingernail: one part, three colours.
    """
    o = derive(d)
    b, disc, tf = o["b"], o["disc"], o["tf"]
    proud = 6.4 if disc else 2.4
    rim = b + 2.9                       # 0.05 inside the 3.0 collar shadow groove
    if disc:
        m = pr(cs(rrect(b, b, b / 2.0)), proud - 0.8)
        m = m - cyl(0.60 * b, 0.45, 0, 0, -0.1, seg=96)                # dish
        for i in range(24):                                            # knurl
            a = math.radians(i * 15.0 + 7.5)
            m = m - cyl(1.3, 4.6, (b / 2.0) * math.cos(a), (b / 2.0) * math.sin(a),
                        0.9, seg=10)
    else:
        top = 0.62 * b
        m = Manifold.cylinder(0.6, top / 2.0, b / 2.0, 64) + \
            pr(cs(rrect(b, b, b / 2.0)), proud - 1.4, 0.6)
        m = m - cyl(0.22 * b, 0.12, 0, 0, -0.1, seg=32)                # index dimple
    m = m + pr(cs(rrect(rim, rim, rim / 2.0)), 0.8, proud - 0.8)       # flange
    m = m + pr(cs(rrect(b, b, b / 2.0)), tf + 0.2, proud)              # through bore
    stem_d, stem_h = (8.0, 3.0) if disc else (4.0, 2.4)
    m = m + cyl(stem_d, stem_h, 0, 0, proud + tf - 0.2, seg=40)
    return m


def door(d):
    """Battery door: a lip that seats in the rebate, a plug that fills the hole.

    Printed outer face down.  The lip is 1.2 wider than the aperture on every
    side, so the door cannot fall in; the plug is 0.3 inside the aperture and
    presses the cells against the contacts.
    """
    o = derive(d)
    dw, dh = o["dw"], o["dh"]
    m = chamfered(cs(rrect(dw + 2.4, dh + 2.4, 1.7)), 0.6, cb=0.25, ct=0.0)
    m = m + pr(cs(rrect(dw - 0.3, dh - 0.3, 1.5)), 1.5, 0.6)
    # fingernail notch: centre 1.5 outside the edge, so the cut is a segment
    m = m - cyl(9.0, 3.0, 0, dh / 2.0 + 1.5, -0.1, seg=32)
    return m


BUILDERS = {"body": body, "band": band, "faceplate": faceplate,
            "cap": cap, "door": door}
PARTS = {"hail": ["body", "band", "faceplate", "cap", "door"],
         "t3": ["body", "band", "faceplate", "cap", "door"],
         "field": ["body", "band", "faceplate", "cap", "door"]}


# =============================================================================
# WRITERS
# =============================================================================
def write_stl(path, m, name):
    """Binary STL, millimetres, normals recomputed from the winding."""
    v, t = mesh_arrays(m)
    with open(path, "wb") as fh:
        fh.write(("chhk cookbook / %s / mm / print orientation z-up" % name)
                 .encode("ascii")[:80].ljust(80, b" "))
        fh.write(struct.pack("<I", len(t)))
        for (i, j, k) in t:
            a, b, c = v[i], v[j], v[k]
            ux, uy, uz = b[0] - a[0], b[1] - a[1], b[2] - a[2]
            wx, wy, wz = c[0] - a[0], c[1] - a[1], c[2] - a[2]
            nx, ny, nz = uy * wz - uz * wy, uz * wx - ux * wz, ux * wy - uy * wx
            L = math.sqrt(nx * nx + ny * ny + nz * nz) or 1.0
            fh.write(struct.pack("<12fH", nx / L, ny / L, nz / L,
                                 a[0], a[1], a[2], b[0], b[1], b[2],
                                 c[0], c[1], c[2], 0))
    return path


def write_3mf(path, items):
    """Core 3MF: one object per printed part, brand colours in basematerials."""
    ct = ('<?xml version="1.0" encoding="UTF-8"?>\n'
          '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
          '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
          '<Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>'
          '</Types>')
    rels = ('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Target="/3D/3dmodel.model" Id="rel0" '
            'Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>'
            '</Relationships>')
    mats = []
    idx = {}
    for it in items:
        if it["colour"] not in idx:
            idx[it["colour"]] = len(mats)
            mats.append(it["colour"])
    bm = "".join('<base name="%s" displaycolor="%sFF"/>' % (n, c)
                 for c, n in ((c, "chhk " + n) for n, c in
                              (("sand", SAND), ("loam", LOAM), ("spark", SPARK),
                               ("safety orange", SAFETY))))
    objs, build = [], []
    for i, it in enumerate(items):
        v, t = mesh_arrays(it["mesh"])
        oid = i + 2
        verts = "".join('<vertex x="%.4f" y="%.4f" z="%.4f"/>' % p for p in v)
        tris = "".join('<triangle v1="%d" v2="%d" v3="%d"/>' % tri for tri in t)
        objs.append('<object id="%d" type="model" name="%s-%s" pid="1" pindex="%d">'
                    '<mesh><vertices>%s</vertices><triangles>%s</triangles></mesh>'
                    '</object>' % (oid, it["sku"], it["part"], idx[it["colour"]],
                                   verts, tris))
        build.append('<item objectid="%d"/>' % oid)
    model = ('<?xml version="1.0" encoding="UTF-8"?>\n'
             '<model unit="millimeter" xml:lang="en-US" '
             'xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">'
             '<metadata name="Title">chhk cookbook - %s</metadata>'
             '<metadata name="Designer">chhk open hardware / CERN-OHL-S v2</metadata>'
             '<resources><basematerials id="1">%s</basematerials>%s</resources>'
             '<build>%s</build></model>'
             % (items[0]["sku"].upper(), bm, "".join(objs), "".join(build)))
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", ct)
        z.writestr("_rels/.rels", rels)
        z.writestr("3D/3dmodel.model", model)
    return path


# -----------------------------------------------------------------------------
# print settings + estimates
# -----------------------------------------------------------------------------
FILL = {"body": 0.55, "band": 0.95, "faceplate": 0.72, "cap": 0.82, "door": 0.78}

ORIENT = {
    "body": ("back face on the bed, rim up. The foot, the bay and the bores all "
             "print as vertical walls; the rim's 0.5 chamfer is the only slope."),
    "band": ("flat on the bed, ring axis vertical. Colour changes are layer "
             "changes here - that is why the band is a ring."),
    "faceplate": ("front face on the bed, inner face up. Every aperture is a "
                  "vertical bore; the console recess is a pocket in the first "
                  "0.7 mm. Textured plate gives the matte sand face."),
    "cap": ("visible face on the bed, stem up. The bed face is the face you "
            "look at and press; a textured PEI plate is the sand finish."),
    "door": ("outer face on the bed, plug up. 0.6 mm first layer, 1.4 mm plug "
             "standing on it."),
}

SWAPS = {
    "hail": [], "t3": [], "field": [],
}


def band_swaps(d):
    """Z heights where the band's colour changes (mm from the band's bottom)."""
    o = derive(d)
    k, dash = o["k"], o["dash_h"]
    if d.sku == "field":
        orange, loam = o["orange"], k - o["orange"] - dash
        z0 = o["orange"] + (k - o["orange"] - dash) / 2.0
        return [("loam", 0.0), ("safety orange", o["orange"]),
                ("loam", o["orange"] + 0.0),
                ("spark", z0), ("loam", z0 + dash)]
    z0 = (k - dash) / 2.0
    return [("loam", 0.0), ("spark", z0), ("loam", z0 + dash)]


def part_settings(d, part, vol_cm3):
    o = derive(d)
    ff = FILL[part]
    mass = vol_cm3 * PETG_DENSITY * ff
    layer = LAYER_FACE if part in ("faceplate", "cap", "door") else LAYER
    extruded_mm3 = mass / PETG_DENSITY * 1000.0
    hours = extruded_mm3 / (FLOW_MM3_S * 3600.0) * 1.70 + 0.08   # + travel, layers
    colour = {"body": SAND, "band": LOAM, "faceplate": SAND if d.sku != "field"
              else LOAM, "cap": SPARK if d.sku == "hail" else
              (SAFETY if d.sku == "field" else LOAM),
              "door": o["dcol"] if o["dcol"] != LOAM or d.sku != "hail" else LOAM}[part]
    s = {
        "file": "stl/%s-%s.stl" % (d.sku, part),
        "part": part,
        "colour_hex": colour,
        "colour_name": {SAND: "sand", LOAM: "loam", SPARK: "spark",
                        SAFETY: "safety orange"}[colour],
        "material": "PETG" + (" (matte)" if part in ("faceplate", "cap") else ""),
        "nozzle_mm": 0.4,
        "layer_mm": layer,
        "first_layer_mm": 0.2,
        "perimeters": 4,
        "wall_mm": WALL,
        "top_layers": 5 if part in ("faceplate", "cap", "door") else 4,
        "bottom_layers": 4,
        "infill": ("0% - the walls are the part" if part == "band"
                   else ("15% gyroid" if part == "body" else "25% gyroid")),
        "supports": False,
        "brim_mm": 0,
        "raft": False,
        "orientation": ORIENT[part],
        "temperature": {"nozzle_first": 245, "nozzle_other": 240,
                        "bed_first": 85, "bed_other": 80},
        "cooling": {"fan_min_pct": 30, "fan_max_pct": 60,
                    "disable_first_layers": 3},
        "retraction_mm": 0.8,
        "z_hop_mm": 0.4,
        "speed": {"perimeter": 45, "infill": 60, "travel": 180},
        "volume_cm3": round(vol_cm3, 2),
        "est_mass_g": round(mass, 1),
        "est_time_min": int(round(hours * 60)),
        "notes": [],
    }
    if part == "band":
        s["colour_swaps"] = [{"at_mm": round(z, 2), "to": c}
                             for c, z in band_swaps(d)[1:]]
        s["notes"].append("Print all bands of the family in one job: the swaps "
                          "are the same three heights.")
    if part == "body":
        s["notes"].append("Bay and foot print without support: every wall is "
                          "vertical in this orientation.")
        if d.sku == "field":
            s["notes"].append("Print the gasket groove at 0.16 mm layers or the "
                              "groove floor strings and the seal is cosmetic.")
    if part == "faceplate":
        if d.sku == "t3":
            s["brim_mm"] = 3
            s["notes"].append("380 x 1.2 holes: print this plate first as a "
                              "40 x 40 coupon; a grille failure is a whole-plate "
                              "reprint.")
        if d.sku != "field":
            s["notes"].append("Console recess is the first 0.7 mm: if you want "
                              "the loam console, swap after layer 4.")
    if part == "cap":
        s["notes"].append("Bed face is the visible face. Do not sand it.")
    return s


# -----------------------------------------------------------------------------
# SVG figures
# -----------------------------------------------------------------------------
def _el(tag, body="", **kw):
    a = " ".join('%s="%s"' % (k.replace("_", "-"), v) for k, v in kw.items()
                 if v is not None)
    return "<%s %s>%s</%s>" % (tag, a, body, tag) if body else "<%s %s/>" % (tag, a)


def _t(x, y, s, size=2.6, fill=LOAM, anchor="start", weight="400", family="mono",
       ls=0):
    fam = ("Menlo, SFMono-Regular, monospace" if family == "mono"
           else "Helvetica Neue, Helvetica, Arial, sans-serif")
    return ('<text x="%.2f" y="%.2f" font-family="%s" font-size="%.2f" fill="%s" '
            'text-anchor="%s" font-weight="%s" letter-spacing="%.2f">%s</text>'
            % (x, y, fam, size, fill, anchor, weight, ls,
               s.replace("&", "&amp;").replace("<", "&lt;")))


def _r(x, y, w, h, r, fill, stroke=None, sw=0.3, op=None):
    return ('<rect x="%.2f" y="%.2f" width="%.2f" height="%.2f" rx="%.2f" '
            'ry="%.2f" fill="%s"%s%s/>'
            % (x, y, w, h, r, r, fill,
               ' stroke="%s" stroke-width="%.2f"' % (stroke, sw) if stroke else "",
               ' opacity="%.2f"' % op if op else ""))


def _svg(w, h, body, title):
    return ('<svg xmlns="http://www.w3.org/2000/svg" width="%gmm" height="%gmm" '
            'viewBox="0 0 %g %g" role="img"><title>%s</title>'
            '<rect width="%g" height="%g" fill="#FAF8F5"/>%s</svg>'
            % (w, h, w, h, title, w, h, body))


def fig_parts(d, rows):
    """Every printed part of one SKU on one sheet, at 1:1."""
    o = derive(d)
    W, H = o["W"], o["H"]
    pad, gap = 14.0, 16.0
    cols = len(rows)
    total_w = pad * 2 + sum(r["bbox"][3] - r["bbox"][0] for r in rows) + gap * (cols - 1)
    total_h = 118.0
    s = [_t(pad, 12, "chhk %s  —  printed parts" % d.name, 6.0, weight="700",
            family="sans"),
         _t(pad, 18, "%g x %g x %g mm  ·  %d printed parts  ·  %.0f g  ·  %.1f h"
            % (W, H, o["D"], cols, sum(r["mass_g"] for r in rows),
               sum(r["time_min"] for r in rows) / 60.0), 2.6),
         _r(pad, 22, total_w - 2 * pad, 0.4, 0, LOAM)]
    x = pad
    for r in rows:
        w = r["bbox"][3] - r["bbox"][0]
        hh = r["bbox"][4] - r["bbox"][1]
        s.append('<g transform="translate(%.2f,%.2f)">%s</g>'
                 % (x - r["bbox"][0], 30 + (60 - hh) / 2.0 - r["bbox"][1],
                    r["view"]))
        s.append(_t(x + w / 2, 96, r["part"].upper(), 3.4, anchor="middle",
                    weight="700"))
        s.append(_t(x + w / 2, 101, "%g x %g x %g" % (r["bbox"][3] - r["bbox"][0],
                                                      r["bbox"][4] - r["bbox"][1],
                                                      r["bbox"][5] - r["bbox"][2]),
                    2.4, anchor="middle", fill="#63543F"))
        s.append(_t(x + w / 2, 105.5, "%.1f g   %d min" % (r["mass_g"], r["time_min"]),
                    2.4, anchor="middle"))
        s.append(_t(x + w / 2, 110, r["colour_name"], 2.4, anchor="middle",
                    fill=r["colour_hex"] if r["colour_hex"] != SAND else "#A08A6A"))
        x += w + gap
    s.append(_t(pad, 118, "PRINT ORIENTATION IS IN THE MESH: Z UP = THE PRINT "
                "AXIS, z=0 = THE BED.  NO SUPPORTS ANYWHERE.", 2.2, fill="#63543F"))
    k = min(1.0, 290.0 / total_w)
    inner = "".join(s)
    body = inner if k >= 0.999 else ('<g transform="scale(%.4f)">%s</g>' % (k, inner))
    return _svg(total_w * k, 122 * k, body, "chhk %s printed parts" % d.name)


def fig_exploded(d, rows):
    """Exploded section through the depth axis, depth exaggerated 3:1.

    x = depth (exaggerated so a 2.4 mm plate is visible), y = height at 1:1.
    Body (back) -> band -> faceplate -> cap, door below its aperture.  The
    exaggeration is stated on the sheet: heights are true, depths are not.
    """
    o = derive(d)
    W, H, D, hb, tf, k = o["W"], o["H"], o["D"], o["hb"], o["tf"], o["k"]
    proud = 6.4 if o["disc"] else 2.4
    cy = H / 2.0 - 0.705 * H
    SX, SY = 3.0, 1.0         # depth exaggeration, true height
    gap = 13.0
    items = [("body", hb, -H / 2.0, H, SAND, "#E2D1B6"),
             ("band", D, -H / 2.0 + k, k, LOAM, None),
             ("faceplate", tf, -H / 2.0 + k, H - k, SAND, None)]
    if any(r["part"] == "door" for r in rows):
        items.append(("door", 2.1, o["door_y"] - o["dh"] / 2.0, o["dh"], o["dcol"], None))
    width = 16.0 + sum(w * SX + gap for _, w, _, _, _, _ in items) + 4.0 + proud * SX
    sheet_w = max(width, 120.0)
    top = 26.0
    base = top + 4.0 + H + 12.0
    sheet_h = base + 34.0
    y2 = lambda y: base - (y + H / 2.0)          # model y (up) -> sheet y (down)
    s = [_t(12, 12, "chhk %s  —  the stack" % d.name, 5.4, weight="700", family="sans"),
         _t(12, 17.4, "depth x3 (stated), height 1:1. Left to right: back face to "
            "button face.", 2.4)]
    x = 14.0
    labels = []
    for (part, w, y0, h, col, tint) in items:
        s.append(_r(x, y2(y0 + h), w * SX, h, 0.5, col, LOAM, 0.4))
        if tint:
            s.append(_r(x, y2(-H / 2.0 + k), w * SX, k, 0.3, tint, LOAM, 0.2))
        if part == "band":
            s.append(_r(x + 0.5, y2(y0 + h) + h / 2 - 1.3, w * SX - 1.0, 2.6, 0.6, SPARK))
        if part == "faceplate":
            s.append(_r(x, y2(H / 2.0 - 0.075 * W), 1.4, o["sh"] * 0.5, 0.3, "#15110E"))
        row = [r for r in rows if r["part"] == part][0]
        labels.append((x + w * SX / 2.0, part, row["mass_g"]))
        x += w * SX + gap
    # cap, drawn proud of the face
    s.append(_r(x, y2(cy + o["b"] / 2.0), proud * SX, o["b"], 0.6,
                SPARK if d.sku == "hail" else (SAFETY if d.sku == "field" else LOAM),
                LOAM, 0.4))
    labels.append((x + proud * SX / 2.0, "cap", [r for r in rows if r["part"] == "cap"][0]["mass_g"]))
    n = 0
    for (lx, part, mass) in labels:
        n += 1
        s.append(_t(lx, base + 8.0, "%d %s" % (n, part.upper()), 2.8, anchor="middle"))
        s.append(_t(lx, base + 12.2, "%.1f g" % mass, 2.4, anchor="middle", fill="#63543F"))
    s.append(_t(12, sheet_h - 11, "BUTT JOINTS ONLY: faceplate on the body rim, "
                "band lapped over the foot, door in a 0.6 rebate.", 2.2,
                fill="#63543F"))
    s.append(_t(12, sheet_h - 6.6, "No thread is cut into plastic except the "
                "heat-set inserts. Depth is exaggerated; heights are true.", 2.2,
                fill="#63543F"))
    return _svg(sheet_w, sheet_h, "".join(s), "chhk %s exploded section" % d.name)


def fig_section(d):
    """Horizontal section at mid-height: walls, cavity, bosses, bay, gasket."""
    o = derive(d)
    W, H, D = o["W"], o["H"], o["D"]
    sc = 1.15
    sheet_w, sheet_h = W * sc + 60, H * sc + 40
    x0, y0 = 28.0, 24.0
    s = [_t(10, 14, "chhk %s  —  section at 0.5 D" % d.name, 5.0, weight="700",
            family="sans")]
    s.append(_r(x0, y0, W * sc, H * sc, o["r"] * sc, "#EFE3D0", LOAM, 0.5))
    s.append(_r(x0 + WALL * sc, y0 + WALL * sc, (W - 2 * WALL) * sc,
                (H - 2 * WALL) * sc, (o["r"] - WALL) * sc, "#FAF8F5", LOAM, 0.4))
    # bay
    s.append(_r(x0 + (W - o["dw"]) / 2 * sc, y0 + (H / 2 - o["door_y"]) * sc,
                o["dw"] * sc, o["dh"] * sc, 2, "#E2D1B6", LOAM, 0.5))
    s.append(_t(x0 + W / 2 * sc, y0 + (H / 2 - o["door_y"]) * sc + o["dh"] * sc / 2,
                "2 x AAA", 3.0, anchor="middle", fill=LOAM))
    s.append(_t(x0 + W * sc + 3, y0 + WALL * sc, "wall %.1f" % WALL, 2.6))
    s.append(_t(x0 + W * sc + 3, y0 + WALL * sc + 4, "= 4 x 0.4", 2.2, fill="#63543F"))
    s.append(_t(x0 + 2, y0 - 2, "%g" % W, 2.6))
    s.append(_t(x0 - 4, y0 + H * sc / 2, "%g" % H, 2.6, anchor="end"))
    s.append(_t(10, sheet_h - 6, "section scale 1:%.1f  ·  printed wall 1.6 = four "
                "0.4 perimeters, one nozzle width past the slicer's own wall",
                2.3, fill="#63543F"))
    return _svg(sheet_w, sheet_h, "".join(s), "chhk %s section" % d.name)


def fig_wiring():
    w, h = 168.0, 120.0
    s = [_t(10, 12, "chhk  —  the harness", 5.4, weight="700", family="sans"),
         _t(10, 17.5, "eight solder joints. One board. No connectors to buy.", 2.6)]
    # board
    s.append(_r(16, 34, 30, 44, 1.2, "#4E5A4E", LOAM, 0.4))
    s.append(_t(31, 40, "ESP32-C3", 2.6, anchor="middle", fill=SAND))
    s.append(_t(31, 43.4, "SuperMini", 2.4, anchor="middle", fill=SAND))
    pins = [("5V", 47), ("GND", 50.6), ("3V3", 54.2), ("GPIO8 SDA", 58.6),
            ("GPIO9 SCL", 62.2), ("GPIO3 PTT", 65.8), ("GPIO4 BUZ", 69.4),
            ("GPIO10 LED", 73.0), ("GPIO0 VBAT", 76.9)]
    for name, y in pins:
        s.append(_t(13.6, y, name, 2.2, anchor="end"))
        s.append(_r(45.4, y - 1.1, 1.4, 1.2, 0, SPARK))
    # modules
    mods = [(78, 34, 30, 16, "OLED 128x64", "SDA SCL 3V3 GND"),
            (78, 58, 22, 10, "switch", "PTT - GND"),
            (78, 74, 22, 10, "buzzer", "BUZ - GND"),
            (78, 90, 16, 8, "amber LED", "LED - 68R - GND")]
    for (x, y, ww, hh, nm, sub) in mods:
        s.append(_r(x, y, ww, hh, 1.0, "#EFE3D0", LOAM, 0.4))
        s.append(_t(x + ww / 2, y + hh / 2 + 0.6, nm, 2.6, anchor="middle"))
        s.append(_t(x + ww / 2, y + hh / 2 + 4.2, sub, 2.0, anchor="middle",
                    fill="#63543F"))
    s.append(_t(10, 112, "The OLED is I2C on 8/9. The switch pulls 3 to GND. The "
                "buzzer is a 5 V active part driven from 5V through a 2N7002.", 2.3,
                fill="#63543F"))
    s.append(_t(10, 116, "Leave 60 mm of slack on every lead: the harness folds "
                "once, into the channel beside the bay.", 2.3, fill="#63543F"))
    return _svg(w, h, "".join(s), "chhk harness")


def part_elev(d, part):
    """Schematic elevation of one printed part, at 1:1, y-down, origin at 0,0."""
    o = derive(d)
    W, H, k, tf = o["W"], o["H"], o["k"], o["tf"]
    out, w, h = [], W, H
    if part == "body":
        out.append(_r(0, 0, W, H, o["r"], SAND, LOAM, 0.35))
        out.append(_r(BAND_IN, 0, W - 2 * BAND_IN, k, o["r"] - BAND_IN, "#E2D1B6",
                      LOAM, 0.25))
        dy = H / 2.0 - o["door_y"] - o["dh"] / 2.0
        out.append(_r((W - o["dw"]) / 2, dy, o["dw"], o["dh"], 1.4, "#E2D1B6",
                      LOAM, 0.4))
        for i in range(3):
            out.append(_r(0.4, H / 2 + 0.44 * H - i * 3.2, 1.5, 2.2, 0.3, LOAM))
    elif part == "band":
        h = k
        out.append(_r(0, 0, W, k, o["r"], LOAM))
        out.append(_r(0.06 * W, k / 2 - o["dash_h"] / 2, 0.88 * W, o["dash_h"], 1.2,
                      SPARK))
    elif part == "faceplate":
        h = H - k
        out.append(_r(0, 0, W, h, o["r"], SAND if d.sku != "field" else LOAM,
                      LOAM, 0.35))
        cy = H / 2.0 - 0.705 * H - k
        out.append('<circle cx="%.2f" cy="%.2f" r="%.2f" fill="%s" stroke="%s" '
                   'stroke-width="0.3"/>'
                   % (W / 2, cy, o["b"] / 2 + 1.5, LOAM, LOAM))
        if o["grille"]:
            out.append(_r((W - o["sw"]) / 2, 0.075 * W, o["sw"], o["sh"], 0.8,
                          "#15110E"))
        else:
            out.append(_r((W - o["sw"]) / 2, 0.075 * W, o["sw"], o["sh"], 0.8,
                          "#15110E"))
            out.append(_r((W - o["win"][0]) / 2, 0.075 * W + (o["sh"] - o["win"][1]) / 2,
                          o["win"][0], o["win"][1], 0.5, "#0B0F0E"))
    elif part == "cap":
        b = o["b"]
        w = h = b + 2.9
        out.append('<circle cx="%.2f" cy="%.2f" r="%.2f" fill="%s" stroke="%s" '
                   'stroke-width="0.3"/>'
                   % (w / 2, h / 2, (b + 2.9) / 2, SPARK if d.sku == "hail" else
                      (SAFETY if d.sku == "field" else LOAM), LOAM))
        out.append(_r(w / 2 - 0.31 * b, h / 2 - 0.31 * b, 0.62 * b, 0.62 * b, 2.0,
                      SAND, LOAM, 0.2))
    else:
        w, h = o["dw"], o["dh"]
        out.append(_r(0, 0, w, h, 1.6, o["dcol"], LOAM, 0.35))
        out.append(_r(1.2, 1.2, w - 2.4, h - 2.4, 1.2, "none", SAND, 0.2))
    return w, h, "".join(out)


def main(only=None, check=False):
    for dd in (STL_DIR, TP_DIR, DIA_DIR):
        os.makedirs(dd, exist_ok=True)
    manifest = {"generated": "2026-12-08", "units": "mm", "wall_mm": WALL,
                "source": "study/device/device.py", "skus": {}, "audit": [],
                "license": {"hardware": "CERN-OHL-S-2.0",
                            "firmware": "GPL-3.0-only",
                            "docs": "CC-BY-SA-4.0"},
                "voice_kit": VOICE_KIT,
                "exporter": "export.py 1.1"}
    all_settings = {}
    for sku, d in SKUS.items():
        if only and sku != only:
            continue
        # tolerate 4-tuple BOM rows and 5-tuple rows (the redesign wave tags a
        # BOM group, e.g. VOICE KIT) — price/qty stay at the same indices.
        # device.py's total already includes the voice rows, so the "bought
        # parts" figure is the sum WITHOUT the tagged group and the "with
        # voice" figure adds the cookbook's pack price back exactly once.
        full_bom = [tuple(r) + ("",) * (5 - len(r)) for r in d.bom]
        bom_base = round(sum(float(p) * float(q) for _, q, p, _, g in full_bom
                             if g != "voice"), 2)
        d.bom = [tuple(r)[:4] for r in d.bom]
        o = derive(d)
        rows, items, settings = [], [], []
        for part in PARTS[sku]:
            m = BUILDERS[part](d)
            aud = audit_mesh(m, "%s-%s" % (sku, part))
            path = write_stl(os.path.join(STL_DIR, "%s-%s.stl" % (sku, part)), m, part)
            st = part_settings(d, part, aud["volume_cm3"])
            pv = part_elev(d, part)
            rows.append({"part": part, "mass_g": st["est_mass_g"],
                         "time_min": st["est_time_min"], "view": pv[2],
                         "bbox": aud["bbox_mm"], "colour_name": st["colour_name"],
                         "colour_hex": st["colour_hex"], "file": st["file"]})
            items.append({"sku": sku, "part": part, "mesh": m,
                          "colour": st["colour_hex"]})
            settings.append(st)
            manifest["audit"].append(aud)
        write_3mf(os.path.join(TP_DIR, "%s.3mf" % sku), items)
        sheet = fig_parts(d, rows)
        open(os.path.join(DIA_DIR, "parts-%s.svg" % sku), "w").write(sheet)
        open(os.path.join(DIA_DIR, "stack-%s.svg" % sku), "w").write(fig_exploded(d, rows))
        open(os.path.join(DIA_DIR, "section-%s.svg" % sku), "w").write(fig_section(d))
        all_settings[sku] = {"parts": settings}
        manifest["skus"][sku] = {
            "dims_mm": [o["W"], o["H"], o["D"]],
            "band_mm": o["k"],
            "faceplate_mm": o["tf"],
            "body_print_mm": o["hb"],
            "parts": [r["part"] for r in rows],
            "mass_g": round(sum(r["mass_g"] for r in rows), 1),
            "time_min": int(sum(r["time_min"] for r in rows)),
            "bom_usd": bom_base,
            "voice_kit_usd": VOICE_KIT_USD,
            "bom_usd_with_voice": round(bom_base + VOICE_KIT_USD, 2),
            "ceiling_usd": CEILING_USD,
            "bom_lines": len(d.bom) + 1,
            "rows": [{k: r[k] for k in ("part", "mass_g", "time_min", "bbox")}
                     for r in rows],
        }
    open(os.path.join(DIA_DIR, "harness.svg"), "w").write(fig_wiring())
    with open(os.path.join(HERE, "print-settings.json"), "w") as fh:
        json.dump({"generated": "2026-12-08",
                   "printer_assumptions": {
                       "nozzle_mm": 0.4, "bed": "220 x 220 or larger",
                       "surface": "textured PEI (the sand face is the plate face)",
                       "firmware": "PrusaSlicer 2.8 / Orca 2.2 class; any slicer "
                                   "that reads the mesh as it lies",
                       "flow_mm3_s": FLOW_MM3_S},
                   "voice_kit": VOICE_KIT,
                   "parts_by_sku": all_settings}, fh, indent=1)
    with open(os.path.join(HERE, "manifest.json"), "w") as fh:
        json.dump(manifest, fh, indent=1)

    bad = [a for a in manifest["audit"] if a["fails"]]
    print("=" * 78)
    for sku, s in manifest["skus"].items():
        print("%-6s %-22s %4d parts  %6.1f g  %5.1f h  $%5.2f"
              % (sku.upper(), "%gx%gx%g" % tuple(s["dims_mm"]), len(s["parts"]),
                 s["mass_g"], s["time_min"] / 60.0, s["bom_usd"]))
    for a in manifest["audit"]:
        b = a["bbox_mm"]
        print("  %-16s V%-6d E%-6d F%-6d chi %-4d genus %-2d vol %7.2f cm3  %s"
              % (a["part"], a["vertices"], a["edges"], a["faces"],
                 a["euler_characteristic"], a["genus"], a["volume_cm3"],
                 "OK" if not a["fails"] else "FAIL " + "; ".join(a["fails"])))
    print("=" * 78)
    print("wrote %d STL, %d 3MF, print-settings.json, manifest.json, %d SVG"
          % (len(manifest["audit"]), len(manifest["skus"]),
             len(manifest["skus"]) * 3 + 1))
    if bad:
        print("AUDIT FAILED for %d parts" % len(bad))
        return 1
    if check:
        return verify(manifest)
    return 0


def verify(manifest):
    """Independent checks: trimesh, 3MF structure, SVG bounds, doc numbers."""
    fails = 0
    try:
        import trimesh
        for a in manifest["audit"]:
            m = trimesh.load(os.path.join(HERE, "stl", a["part"] + ".stl"))
            dv = abs(m.volume / 1000.0 - a["volume_cm3"]) / max(a["volume_cm3"], 1e-9)
            ok = (m.is_watertight and m.is_winding_consistent and m.volume > 0
                  and dv < 0.005 and m.euler_number == a["euler_characteristic"])
            print("  trimesh %-16s watertight %-5s winding %-5s euler %4d dV %.4f%%  %s"
                  % (a["part"], m.is_watertight, m.is_winding_consistent,
                     m.euler_number, dv * 100, "OK" if ok else "FAIL"))
            fails += 0 if ok else 1
    except ImportError:
        print("  (trimesh not installed: external check skipped)")
    import xml.etree.ElementTree as ET
    for sku in manifest["skus"]:
        z = zipfile.ZipFile(os.path.join(TP_DIR, sku + ".3mf"))
        root = ET.fromstring(z.read("3D/3dmodel.model"))
        ns = {"m": "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"}
        objs = len(root.findall(".//m:object", ns))
        tris = len(root.findall(".//m:triangle", ns))
        want = len(manifest["skus"][sku]["parts"])
        print("  3mf %-6s objects %d/%d  triangles %d" % (sku, objs, want, tris))
        fails += 0 if objs == want and tris > 0 else 1
    import re
    for f in sorted(os.listdir(DIA_DIR)):
        if not f.endswith(".svg"):
            continue
        root = ET.parse(os.path.join(DIA_DIR, f)).getroot()
        W = float(re.findall(r"[\d.]+", root.get("width"))[0])
        Hh = float(re.findall(r"[\d.]+", root.get("height"))[0])
        out = [0]

        def walk(el, k):
            t = el.get("transform") or ""
            if t.startswith("scale("):
                k = k * float(t[6:].split(")")[0])
            if el.tag.split("}")[-1] == "rect":
                x, y, w, h = [float(el.get(q, 0)) * k for q in
                              ("x", "y", "width", "height")]
                if x < -0.01 or y < -0.01 or x + w > W + 0.01 or y + h > Hh + 0.01:
                    out[0] += 1
            for child in el:
                walk(child, k)

        walk(root, 1.0)
        out = out[0]
        print("  svg %-20s %5.1f x %5.1f mm  out-of-page rects %d" % (f, W, Hh, out))
        fails += 0 if out == 0 else 1
    return fails + trace_docs(manifest)


def trace_docs(manifest):
    """Every number a doc quotes must exist in the manifest. Fail loudly."""
    want = []
    readme = open(os.path.join(HERE, "README.md")).read()
    assembly = open(os.path.join(HERE, "ASSEMBLY.md")).read()
    voicekit = open(os.path.join(HERE, "VOICE-KIT.md")).read()
    for sku, s in manifest["skus"].items():
        want.append((readme, "$%.2f" % s["bom_usd"], "%s BOM total" % sku))
        want.append((readme, "%.1f g" % s["mass_g"], "%s printed mass" % sku))
        want.append((readme, "$%.2f" % s["bom_usd_with_voice"],
                     "%s BOM total with voice" % sku))
        want.append((assembly, "$%.2f" % s["bom_usd_with_voice"],
                     "%s sourced total with voice" % sku))
        for r in s["rows"]:
            want.append((assembly, "%.1f g" % r["mass_g"],
                         "%s-%s mass" % (sku, r["part"])))
    # the voice kit and the ceiling, stated once in the three docs that carry cost
    want.append((voicekit, "$%.2f" % VOICE_KIT_USD, "voice kit price"))
    want.append((readme, "$%d" % CEILING_USD, "device ceiling"))
    want.append((assembly, "$%d" % CEILING_USD, "device ceiling"))
    miss = [(where, what) for (where, what, _) in
            [(w, t, n) for (w, t, n) in want] if what not in where]
    for (w, t, n) in want:
        if t not in w:
            print("TRACE MISS: %s  (%s not in doc)" % (n, t))
    base_n = sum(2 + len(s["rows"]) for s in manifest["skus"].values())
    base_miss = sum(1 for (w, t, _) in want[:base_n] if t not in w)
    extra_n = len(want) - base_n
    print("doc trace: %d/%d numbers present (%d/%d base + %d voice/ceiling)"
          % (len(want) - len(miss), len(want), base_n - base_miss, base_n, extra_n))
    return 0 if not miss else 1


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default=None)
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    sys.exit(main(a.only, a.check))
