#!/usr/bin/env python3
"""CHHK device render — rule verification bed (strand D).
Proper perspective camera so every edge, ellipse and hole shares one projection.
Geometry in millimetres. Palette locked to brand tokens.
"""
import math

PAPER, INK, TEAL, AMBER = "#FAF8F5", "#1A1A1A", "#0A6B5D", "#FFB020"
SH_BASE, SH_LIGHT, SH_DARK, SH_EDGE = "#E9E4DA", "#F5F1E9", "#D3CCBE", "#BFB7A6"
SCREEN, GLOW = "#0B0F0E", "#0A6B5D"

W, H, D = 62.0, 36.0, 16.0
R = 2.0            # corner radius, 3.2% of W
HAIR = 0.22        # 0.35% of W
YAW, PITCH = 32.0, 18.0
DIST = 210.0       # mm from camera to origin
FOV_F = 520.0

cy, sy = math.cos(math.radians(YAW)), math.sin(math.radians(YAW))
cp, sp = math.cos(math.radians(PITCH)), math.sin(math.radians(PITCH))

def proj(p):
    x, y, z = p
    x, z = x*cy - z*sy, x*sy + z*cy
    y, z = y*cp - z*sp, y*sp + z*cp
    y += 4.0                      # aim slightly below centre
    d = DIST - z
    return (FOV_F*x/d, FOV_F*y/d)

def path(pts, close=True):
    s = " ".join(f"{x:.1f},{y:.1f}" for x, y in (proj(p) for p in pts))
    return f"M{s}Z" if close else f"M{s}"

def face(pts, fill, op=1, stroke=INK, sw=HAIR, extra=""):
    return (f'<path d="{path(pts)}" fill="{fill}" fill-opacity="{op}" '
            f'stroke="{stroke}" stroke-width="{sw*9:.2f}" stroke-linejoin="round" {extra}/>')

def rrect(w, h, z, r=R, seg=8):
    """rounded rect in plane z, returned as mm points (front face plane z=D/2)."""
    pts = []
    corners = [( w/2-r, -h/2+r, 180), ( w/2-r,  h/2-r, 270), (-w/2+r,  h/2-r, 0), (-w/2+r, -h/2+r, 90)]
    for cx, cyy, a0 in corners:
        for i in range(seg+1):
            a = math.radians(a0 + 90*i/seg)
            pts.append((cx + r*math.cos(a), cyy + r*math.sin(a), z))
    return pts

def ellipse3(cx, cyy, rx, ry, z, seg=40):
    return [(cx + rx*math.cos(2*math.pi*i/seg), cyy + ry*math.sin(2*math.pi*i/seg), z) for i in range(seg)]

def rect3(x0, y0, x1, y1, z):
    return [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)]

def oled(px=8, count=3):
    """128x32 panel. Morse unit = 2 px. Returns (svg, rail_end_px)."""
    w, h = 128*px, 32*px
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 128 32" shape-rendering="crispEdges">',
         f'<rect width="128" height="32" fill="{SCREEN}"/>',
         f'<g fill="{GLOW}" font-family="ui-monospace,Menlo,monospace">',
         '<text x="4" y="13" font-size="13.5" font-weight="700" letter-spacing="0.4">CHHK</text>',
         f'<text x="124" y="12" font-size="9" letter-spacing="0.3" text-anchor="end">{count} NEW</text>',
         '</g>',
         f'<rect x="4" y="19" width="120" height="1" fill="{GLOW}" opacity="0.4"/>']
    code = {'C': '-.-.', 'H': '....', 'K': '-.-'}
    x = 4
    for ch in "CHHK":
        for i, c in enumerate(code[ch]):
            wd = 6 if c == '-' else 2
            o.append(f'<rect x="{x}" y="24" width="{wd}" height="4" fill="{GLOW}"/>')
            x += wd + 2
        x += 4
    o.append('</svg>')
    return "\n".join(o), x - 2

def build():
    g = []
    # contact shadow on the paper
    g.append(f'<ellipse cx="0" cy="0" rx="430" ry="86" fill="{INK}" opacity="0.055"/>')
    g.append(f'<ellipse cx="0" cy="0" rx="300" ry="52" fill="{INK}" opacity="0.05"/>')

    zf, zb = D/2, -D/2
    # ---- far/back first: top face, right cheek
    right = [( W/2, -H/2, zf), ( W/2, -H/2, zb), ( W/2, H/2, zb), ( W/2, H/2, zf)]
    g.append(face(right, SH_DARK))
    top = [( -W/2, -H/2, zf), ( W/2, -H/2, zf), ( W/2, -H/2, zb), ( -W/2, -H/2, zb)]
    g.append(face(top, SH_LIGHT))
    # inner corner seam: darker line where top meets front (AO)
    g.append(f'<path d="{path([(-W/2,-H/2,zf),(W/2,-H/2,zf)], False)}" stroke="{SH_EDGE}" stroke-width="1.6" fill="none" opacity="0.65"/>')

    # antenna nub, sits on top face, front-left
    nub = [(6, -H/2, 3), (13, -H/2, 3), (13, -H/2-11, 3), (6, -H/2-11, 3)]
    nub_side = [(13, -H/2, 3), (13, -H/2, 9), (13, -H/2-11, 9), (13, -H/2-11, 3)]
    g.append(face(nub_side, SH_DARK))
    g.append(face(nub, SH_LIGHT))

    # ---- front face
    g.append(face(rrect(W, H, zf), SH_BASE, 1, INK, HAIR))
    # top highlight strip inside face
    g.append(f'<path d="{path(rect3(-W/2+1.2, -H/2+0.9, W/2-1.2, -H/2+1.7, zf))}" fill="{SH_LIGHT}" opacity="0.85"/>')

    # OLED recess: outer bezel then glass
    g.append(face(rect3(-25, -12, 1, -3, zf), "#2A2C29", 1, INK, HAIR))
    g.append(face(rect3(-24.4, -11.4, 0.4, -3.6, zf), SCREEN, 1, GLOW, 0.5))
    # emissive content band on glass (2 screen rows worth)
    g.append(face(rect3(-23.4, -10.4, -12.6, -6.2, zf), GLOW, 0.95, GLOW, 0))
    g.append(face(rect3(-11.0, -9.6, -1.4, -7.4, zf), GLOW, 0.62, GLOW, 0))
    # glass reflection: one raking highlight across the screen
    g.append(face([(-24.4, -11.4, zf), (-14.0, -11.4, zf), (-19.5, -3.6, zf), (-24.4, -3.6, zf)], "#FFFFFF", 0.07, "none", 0))

    # LED lens 3mm at x=+21, y=-7.5
    g.append(face(ellipse3(21, -7.5, 2.0, 2.0, zf), "#3A3B38", 1, INK, HAIR))
    g.append(face(ellipse3(21, -7.5, 1.5, 1.5, zf), AMBER, 0.9, "none", 0))
    g.append(face(ellipse3(20.55, -7.95, 0.6, 0.6, zf), "#FFF6E2", 0.85, "none", 0))

    # speaker grill 5x3 @ 2.6mm pitch, 1.4mm holes, lower right
    for i in range(5):
        for j in range(3):
            g.append(face(ellipse3(14 + i*2.6, 3 + j*2.6, 0.7, 0.7, zf), "#8C8577", 1, INK, 0.06))

    # micro-label, 2.2mm caps, above grill
    g.append(f'<text x="0" y="0" font-family="ui-monospace,monospace" font-size="0" fill="{INK}"/>')
    lx, ly = proj((-24.6, 9.6, zf))
    g.append(f'<text x="{lx:.1f}" y="{ly:.1f}" font-family="ui-monospace,Menlo,monospace" font-size="1.9" letter-spacing="0.35" fill="{INK}" opacity="0.5" transform="translate(0,0)">MESH MAIL · ESP32-C3</text>')

    # side PTT button on right cheek (y 12..20, z 4..10)
    btn = [( W/2, 12, 4), ( W/2, 12, 10), ( W/2, 20, 10), ( W/2, 20, 4)]
    g.append(face(btn, "#FBF7EE", 1, INK, HAIR))
    btn_side = [( W/2, 12, 10), ( W/2+2.2, 12, 10), ( W/2+2.2, 20, 10), ( W/2, 20, 10)]
    g.append(face(btn_side, SH_LIGHT, 1, INK, HAIR*0.8))
    return "\n".join(g)

body = build()
svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="820" viewBox="0 0 1200 820">'
       f'<rect width="1200" height="820" fill="{PAPER}"/>'
       f'<g transform="translate(600,430) scale(9)">{body}</g>'
       f'<text x="44" y="792" font-family="ui-monospace,monospace" font-size="11" fill="{INK}" opacity="0.45">'
       f'CHHK / 62×36×16mm · yaw {YAW:.0f}° pitch {PITCH:.0f}° · 3 shell tones · 1 accent</text>'
       f'</svg>')
base = "/Users/willpatterson/factory/projects/chhk-brand-sprint/study/"
open(base + "strand-d-device.svg", "w").write(svg)
panel, rail = oled(8, 3)
open(base + "strand-d-oled.svg", "w").write(panel)
print("rail end px", rail, "| usable 120 | units 43 -> 86px")
