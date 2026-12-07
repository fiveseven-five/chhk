#!/usr/bin/env python3
"""CHHK device v2 — screen-led handheld (operator-corrected 2026-12-07).

Operator feedback applied:
- voice is the differentiator, but the device must not READ as a voice device
- the screen leads the face; analog buttons ok; small microphone
- smaller + handheld; sits on a desk next to other tools

Hierarchy: SCREEN > BUTTON > edge-speaker slots > mic holes. No face grille.
Generative: every dimension derives from the parameter dict below.
"""
import math, json, sys

# ---- parameters (the 6 + constants) ----
P = dict(
    W=52.0,          # body width mm
    H=88.0,          # body height mm (portrait, compact handheld)
    D=15.0,          # depth mm
    b=18.0,          # PTT button diameter
    screen_px=(128, 64),   # module pixels (upgraded from 128x32 so screen can lead)
    led_d=3.0,       # LED in button rim
)
P["scr_w"] = 34.0          # 128x64 0.96in module active+board 26.7x19... use PCB 30x22
P["scr_h"] = 26.0
P["r"] = 4.0               # corner radius = 7.7%W (handheld-friendly)
P["hair"] = 0.22
P["wall"] = 1.6
P["clear"] = 0.3

INK, PAPER, TEAL, AMBER = "#1A1A1A", "#FAF8F5", "#0A6B5D", "#FFB020"
FACE, SIDE, TOP, BOT = "#E2D9C4", "#B7A98B", "#F7F2E6", "#9C8E71"
SCREEN_BG = "#0B0F0E"

def svg_front():
    W,H,D,b = P["W"],P["H"],P["D"],P["b"]
    r,hair = P["r"],P["hair"]
    sw,sh = P["scr_w"],P["scr_h"]
    # face layout (portrait, y down from top)
    scr_x = (W - sw)/2
    scr_y = 11.0
    btn_cx, btn_cy = W/2, scr_y + sh + 7 + b/2
    # pixel grid on screen (128x64 -> 8px cells for the boot state: wordmark + rail)
    px = []
    cw = sw/128
    def rect_px(x0,y0,w,h,color=TEAL):
        px.append(f'<rect x="{scr_x+x0*cw:.2f}" y="{scr_y+y0*(sh/64):.2f}" width="{w*cw:.2f}" height="{h*(sh/64):.2f}" fill="{color}"/>')
    # wordmark CHHK at 2x rows 0-15 (5x7 font subset, hand-set on the 8x16 block grid)
    # simple blocky CHHK glyphs on a 4x7 grid per char, scaled 2x:
    glyphs = {
        "C": ["01110","10001","10000","10000","10000","10001","01110"],
        "H": ["10001","10001","10001","11111","10001","10001","10001"],
        "K": ["10001","10010","10100","11000","10100","10010","10001"],
    }
    gx = 8
    for ch in "CHHK":
        g = glyphs[ch]
        for yy,row in enumerate(g):
            for xx,c in enumerate(row):
                if c == "1":
                    rect_px(gx+xx*2, 2+yy*2, 2, 2)
        gx += 11
    # morse rail rows 56-63: CHHK = 43 units, 2px per unit => 86px < 128
    morse = [1,0,1,1,1,0,1, 0,0,0, 1,1,1,1,0,0,0,0,0,0, 0,0,0, 1,1,1,1,0,0,0,0,0,0, 0,0,0, 1,0,1,1,1,0,1]
    x = 2
    for u in morse:
        if u: rect_px(x, 58, 1 if True else 0, 6)
        x += 2
    body = []
    body.append(f'<rect x="0" y="0" width="{W}" height="{H}" rx="{r}" fill="{FACE}" stroke="{INK}" stroke-width="{hair*9:.2f}"/>')
    # screen recess: bezel lip 0.6mm
    body.append(f'<rect x="{scr_x-1.2:.2f}" y="{scr_y-1.2:.2f}" width="{sw+2.4:.2f}" height="{sh+2.4:.2f}" rx="1.5" fill="{SCREEN_BG}"/>')
    body.append(f'<rect x="{scr_x:.2f}" y="{scr_y:.2f}" width="{sw:.2f}" height="{sh:.2f}" fill="{SCREEN_BG}"/>')
    body.extend(px)
    # glow: screen is the darkest mass; add 3-layer glow
    body.append(f'<rect x="{scr_x:.2f}" y="{scr_y:.2f}" width="{sw:.2f}" height="{sh:.2f}" fill="none" stroke="{TEAL}" stroke-opacity="0.18" stroke-width="6"/>')
    # PTT button: the only control, below screen
    body.append(f'<circle cx="{btn_cx:.2f}" cy="{btn_cy:.2f}" r="{b/2:.2f}" fill="{FACE}" stroke="{INK}" stroke-width="{hair*9:.2f}"/>')
    body.append(f'<circle cx="{btn_cx:.2f}" cy="{btn_cy:.2f}" r="{b/2-1.5:.2f}" fill="none" stroke="{INK}" stroke-opacity="0.25" stroke-width="0.8"/>')
    # concentric rings on cap (0.4mm grooves from strand E)
    for rr in (b/2-3.5, b/2-5.5):
        body.append(f'<circle cx="{btn_cx:.2f}" cy="{btn_cy:.2f}" r="{rr:.2f}" fill="none" stroke="{INK}" stroke-opacity="0.18" stroke-width="0.5"/>')
    # amber waiting dot INSIDE button rim (strand E rule: LED in rim)
    body.append(f'<circle cx="{btn_cx + b/2*math.cos(math.radians(-38)):.2f}" cy="{btn_cy + b/2*math.sin(math.radians(-38)):.2f}" r="{P["led_d"]/2:.2f}" fill="{AMBER}" stroke="{INK}" stroke-opacity="0.4" stroke-width="0.3"/>')
    # speaker: 3 slots on the BOTTOM edge (voice demoted, not gone)
    for i in range(3):
        x0 = W/2 - 9 + i*7
        body.append(f'<rect x="{x0:.2f}" y="{H-4.5:.2f}" width="1.6" height="2.2" rx="0.8" fill="{INK}" fill-opacity="0.55"/>')
    # mic: 2 holes bottom-right corner, tiny
    body.append(f'<circle cx="{W-7:.2f}" cy="{H-4.0:.2f}" r="0.8" fill="{INK}" fill-opacity="0.6"/>')
    body.append(f'<circle cx="{W-4.5:.2f}" cy="{H-4.0:.2f}" r="0.8" fill="{INK}" fill-opacity="0.6"/>')
    # status footer: engraved mono labels fill the lower band (design, not clutter)
    body.append(f'<text x="{W/2-14:.2f}" y="{H-14:.2f}" font-family="Menlo,monospace" font-size="2.6" fill="{INK}" fill-opacity="0.55" text-anchor="middle">CHHK NODE</text>')
    body.append(f'<text x="{W/2+14:.2f}" y="{H-14:.2f}" font-family="Menlo,monospace" font-size="2.6" fill="{INK}" fill-opacity="0.55" text-anchor="middle">MESH MAIL</text>')
    # battery door seam: hairline U on the lower face
    body.append(f'<path d="M {6} {H-24} L {6} {H-7} Q {6} {H-5.5} {7.5} {H-5.5} L {W-7.5} {H-5.5} Q {W-6} {H-5.5} {W-6} {H-7} L {W-6} {H-24}" fill="none" stroke="{INK}" stroke-opacity="0.28" stroke-width="0.35"/>')
    # lanyard eye top-left corner
    body.append(f'<circle cx="7.5" cy="7.5" r="2.5" fill="none" stroke="{INK}" stroke-width="{hair*9:.2f}"/>')
    body.append(f'<circle cx="7.5" cy="7.5" r="1.6" fill="{PAPER}"/>')
    return body

scale = 9  # px per mm
parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{P["W"]*scale+330}" height="{P["H"]*scale+60}" viewBox="-60 -30 {P["W"]*scale+330} {P["H"]*scale+60}">',
         f'<rect x="-60" y="-30" width="{P["W"]*scale+330}" height="{P["H"]*scale+60}" fill="{PAPER}"/>']
g = [f'<g transform="scale({scale})">'] + svg_front() + ["</g>"]
# title block
tx, ty = P["W"]*scale + 40, 40
parts.append(f'<g font-family="Menlo,monospace" fill="{INK}">')
for i,line in enumerate([
    "CHHK NODE v2 - SCREEN-LED HANDHELD",
    f"BODY {P['W']:.0f} x {P['H']:.0f} x {P['D']:.0f} mm",
    f"SCREEN 128x64 ({P['scr_w']}x{P['scr_h']} mm) = {(P['scr_w']*P['scr_h'])/(P['W']*P['H'])*100:.0f}% of face",
    f"BUTTON d{P['b']:.0f} = {P['b']/P['W']*100:.0f}%W  (MIL thumb zone)",
    "SPEAKER: 3 edge slots | MIC: 2 holes",
    "HIERARCHY: screen > button > voice",
]):
    parts.append(f'<text x="{tx}" y="{ty+i*26}" font-size="15">{line}</text>')
parts.append("</g>")
parts += g
parts.append("</svg>")
open("/Users/willpatterson/chhk/site/findings/strand-d-device-v2.svg","w").write("".join(parts))
print("v2 render written")
