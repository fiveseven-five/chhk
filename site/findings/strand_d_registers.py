#!/usr/bin/env python3
"""Strand D — register test v3. mm-space output, per-panel viewBox, no crop.
A front ortho · B 30/30 iso · C 3/4 perspective (mild, 4% convergence).
"""
import math

PAPER, INK, TEAL, AMBER = "#FAF8F5", "#1A1A1A", "#0A6B5D", "#FFB020"
BASE, LIGHT, DARK = "#E2D9C4", "#F7F2E6", "#B7A98B"
SCREEN, GLOW = "#0B0F0E", "#0A6B5D"
W, H, D = 62.0, 36.0, 16.0
R, HAIR = 2.0, 1.6          # hairline in mm-units of the panel space


def make_proj(kind):
    if kind == "front":
        return lambda p: (p[0], p[1])
    if kind == "iso":
        c, s = math.cos(math.radians(30)), math.sin(math.radians(30))
        return lambda p: ((p[0] - p[2]) * c, (p[0] + p[2]) * s + p[1])
    yaw, pit, dist = math.radians(30), math.radians(15), 200.0
    cy, sy, cp, sp = math.cos(yaw), math.sin(yaw), math.cos(pit), math.sin(pit)
    def persp(p):
        x, y, z = p
        x, z = x*cy - z*sy, x*sy + z*cy
        y, z = y*cp - z*sp, y*sp + z*cp
        dd = dist - z
        return (dist*x/dd, dist*(y+1.5)/dd)
    return persp


def rrect(w, h, z, r=R, seg=8):
    pts = []
    for cx, cyy, a0 in [(w/2-r, -h/2+r, 180), (w/2-r, h/2-r, 270),
                        (-w/2+r, h/2-r, 0), (-w/2+r, -h/2+r, 90)]:
        for i in range(seg+1):
            a = math.radians(a0 + 90*i/seg)
            pts.append((cx + r*math.cos(a), cyy + r*math.sin(a), z))
    return pts


def ell(cx, cyy, rx, ry, z, seg=44):
    return [(cx + rx*math.cos(2*math.pi*i/seg), cyy + ry*math.sin(2*math.pi*i/seg), z)
            for i in range(seg)]


def rect3(x0, y0, x1, y1, z):
    return [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)]


def build(kind, gid, show_shadow=True):
    P = make_proj(kind)
    g = []

    def d(pts):
        return " ".join(f"{x:.2f},{y:.2f}" for x, y in (P(p) for p in pts))

    def f(pts, fill, op=1.0, stroke=INK, sw=HAIR):
        return (f'<path d="M{d(pts)}Z" fill="{fill}" fill-opacity="{op}" stroke="{stroke}" '
                f'stroke-width="{sw}" stroke-linejoin="round"/>')

    zf, zb = D/2, -D/2
    if show_shadow:
        # contact shadow projected from the object's own footprint, then blurred
        fp = rrect(W+3, H+3, 0, r=R+1.5, seg=10)
        fp = [(x, H/2+1.1, z) for (x, y, z) in fp]
        g.append(f'<path d="M{d(fp)}Z" fill="{INK}" opacity="0.16" filter="url(#{gid}bl)"/>')
        g.append(f'<path d="M{d([(x, H/2+0.35, z) for (x,y,z) in rrect(W-4, H-4, 0, r=R, seg=10)])}Z" fill="{INK}" opacity="0.22" filter="url(#{gid}bl)"/>')

    if kind != "front":
        g.append(f'<path d="M{d(rect3(-W/2,-H/2,W/2,-H/2,zf)[0:2] + [(W/2,-H/2,zb),(-W/2,-H/2,zb)])}Z" '
                 f'fill="url(#{gid}t)" stroke="{INK}" stroke-width="{HAIR}" stroke-linejoin="round"/>')
        g.append(f'<path d="M{d([(W/2,-H/2,zf),(W/2,-H/2,zb),(W/2,H/2,zb),(W/2,H/2,zf)])}Z" '
                 f'fill="url(#{gid}s)" stroke="{INK}" stroke-width="{HAIR}" stroke-linejoin="round"/>')
        g.append(f([(13,-H/2,3),(13,-H/2,9),(13,-H/2-11,9),(13,-H/2-11,3)], DARK, 1, INK, HAIR))
        g.append(f([(6,-H/2,3),(13,-H/2,3),(13,-H/2-11,3),(6,-H/2-11,3)], "url(#" + gid + "n)", 1, INK, HAIR))

    g.append(f'<path d="M{d(rrect(W,H,zf))}Z" fill="url(#{gid}f)" stroke="{INK}" stroke-width="{HAIR}" stroke-linejoin="round"/>')
    # bezel + recess + glass
    g.append(f(rect3(-25.8,-12.8,1.8,-2.7,zf), "#F4EEE0", 1, INK, HAIR*0.85))
    g.append(f(rect3(-25.2,-12.2,1.2,-3.3,zf), "#6B6D62", 1, "none", 0))
    g.append(f(rect3(-24.7,-11.7,0.7,-3.8,zf), SCREEN, 1, "none", 0))
    g.append(f'<path d="M{d(rect3(-24.7,-11.7,0.7,-3.8,zf))}Z" fill="url(#{gid}g)"/>')
    g.append(f(rect3(-23.7,-10.7,-12.9,-7.2,zf), GLOW, 0.95, "none", 0))
    g.append(f(rect3(-11.2,-10.1,-2.4,-8.3,zf), GLOW, 0.55, "none", 0))
    for bx, bw in [(-23.7,1.3),(-22.3,4.0),(-18.1,1.3),(-16.7,4.0),(-12.4,4.0)]:
        g.append(f(rect3(bx,-6.4,bx+bw,-5.4,zf), GLOW, 0.85, "none", 0))
    g.append(f(rect3(-24.7,-11.7,0.7,-10.4,zf), "#000000", 0.5, "none", 0))
    g.append(f(rect3(-24.7,-11.7,-23.5,-3.8,zf), "#000000", 0.35, "none", 0))
    # LED
    for rr, oo in ((5.2, 0.09), (3.7, 0.15)):
        g.append(f'<path d="M{d(ell(21,-7.5,rr,rr,zf))}Z" fill="{AMBER}" opacity="{oo}" filter="url(#{gid}bl)"/>')
    g.append(f(ell(21,-7.5,2.15,2.15,zf), "#33352F", 1, INK, HAIR))
    g.append(f(ell(21,-7.5,1.6,1.6,zf), AMBER, 0.95, "none", 0))
    g.append(f(ell(20.55,-7.9,0.5,0.5,zf), "#FFF9EA", 0.95, "none", 0))
    for i in range(5):
        for j in range(3):
            g.append(f(ell(14+i*2.6, 3.4+j*2.6, 0.74, 0.74, zf), "#8E8677", 1, INK, 0.9))
    if kind != "front":
        g.append(f([(W/2,12,4),(W/2,12,10),(W/2,20,10),(W/2,20,4)], "#FCF8EC", 1, INK, HAIR))
    # label set in the FACE plane: derive angle + foreshortening from the face edge
    a = P((-23.8, 9.0, zf)); b = P((-8.0, 9.0, zf))
    ang = math.degrees(math.atan2(b[1]-a[1], b[0]-a[0]))
    k = math.hypot(b[0]-a[0], b[1]-a[1]) / 15.8
    g.append(f'<g transform="translate({a[0]:.2f},{a[1]:.2f}) rotate({ang:.2f}) scale({k:.3f},1)">'
             f'<text x="0" y="0" font-family="ui-monospace,Menlo,monospace" font-size="1.9" '
             f'letter-spacing="0.28" fill="{INK}" opacity="0.45">MESH MAIL · ESP32-C3</text></g>')
    return "".join(g)


def grad(i, gs, ge):
    return (f'<linearGradient id="{i}f" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{gs}"/>'
            f'<stop offset="0.6" stop-color="{ge}"/><stop offset="1" stop-color="{ge}"/></linearGradient>')


names = {"front": "A · FRONT ELEVATION", "iso": "B · 30/30 ISOMETRIC", "persp": "C · 3/4 PERSPECTIVE"}
panels, px = [], 24
for k, gid in (("front", "A"), ("iso", "B"), ("persp", "C")):
    defs = (f'<defs>{grad(gid, LIGHT, BASE)}'
            f'<linearGradient id="{gid}s" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#C9BE9F"/><stop offset="1" stop-color="{DARK}"/></linearGradient>'
            f'<linearGradient id="{gid}t" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#FBF8EE"/><stop offset="1" stop-color="{BASE}"/></linearGradient>'
            f'<linearGradient id="{gid}n" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#FBF8EE"/><stop offset="1" stop-color="{BASE}"/></linearGradient>'
            f'<linearGradient id="{gid}g" x1="0" y1="0" x2="0.7" y2="1"><stop offset="0" stop-color="#22403A"/><stop offset="0.45" stop-color="{SCREEN}"/><stop offset="1" stop-color="#050807"/></linearGradient>'
            f'<filter id="{gid}bl" x="-40%" y="-120%" width="180%" height="340%"><feGaussianBlur stdDeviation="1.1"/></filter></defs>')
    panels.append(f'<svg x="{px}" y="46" width="428" height="470" viewBox="-45 -38 90 58" preserveAspectRatio="xMidYMid meet">'
                  f'{defs}{build(k, gid)}</svg>'
                  f'<text x="{px+214}" y="548" text-anchor="middle" font-family="ui-monospace,monospace" font-size="12" '
                  f'letter-spacing="1.8" fill="{INK}" opacity="0.55">{names[k]}</text>')
    px += 442

svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="1360" height="600" viewBox="0 0 1360 600">'
       f'<rect width="1360" height="600" fill="{PAPER}"/>{"".join(panels)}'
       f'<text x="26" y="582" font-family="ui-monospace,monospace" font-size="10.5" fill="{INK}" opacity="0.42">'
       f'CHHK 62×36×16mm · one geometry, three registers · face tones ΔL* 14/18 · one gradient per face · no textures · strand D</text></svg>')
open("/Users/willpatterson/factory/projects/chhk-brand-sprint/study/strand-d-registers.svg", "w").write(svg)
print("ok")
