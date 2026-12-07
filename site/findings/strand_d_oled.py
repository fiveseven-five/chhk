#!/usr/bin/env python3
"""CHHK 128x32 OLED content comp — final.
Rows 0-15 primary band / 16-23 reserved seam band / 24-28 Morse rail / 29-31 blank.
Morse unit = 2px so dot:dash:gap = 2:6:2 = ITU 1:3:1.
"""
SCREEN, GLOW = "#0B0F0E", "#0A6B5D"

def oled(px=8, count=3, seam=False):
    w, h = 128*px, 32*px
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 128 32" shape-rendering="crispEdges">',
         f'<rect width="128" height="32" fill="{SCREEN}"/>']
    if seam:  # yellow/blue bicolour split at row 16 (common on 0.91" modules)
        o.append(f'<rect y="0" width="128" height="16" fill="{GLOW}" opacity="0.08"/>')
        o.append(f'<rect y="16" width="128" height="1" fill="#1B4F8A" opacity="0.7"/>')
    # rows 0-15 : wordmark left, count right
    o.append(f'<g fill="{GLOW}" font-family="ui-monospace,Menlo,monospace">')
    o.append('<text x="3" y="15" font-size="18" font-weight="700" letter-spacing="0.6">CHHK</text>')
    o.append(f'<text x="125" y="14" font-size="9" letter-spacing="0.3" text-anchor="end">{count} NEW</text>')
    # status numeral only at 2x — never the word NEW at 1x (6px cap = 1px strokes)
    o.append('</g>')
    # rows 16-23: reserved band, absorbs the bicolour seam at row 16
    # rows 24-28 : Morse rail
    code = {'C': '-.-.', 'H': '....', 'K': '-.-'}
    x = 3
    for ch in "CHHK":
        for c in code[ch]:
            wd = 6 if c == '-' else 2
            o.append(f'<rect x="{x}" y="24" width="{wd}" height="4" fill="{GLOW}"/>')
            x += wd + 2
        x += 4
    o.append(f'<rect x="3" y="30" width="122" height="1" fill="{GLOW}" opacity="0.22"/>')
    o.append('</svg>')
    return "\n".join(o), x - 6

a, rail = oled(8, 3, False)
b, _ = oled(8, 3, True)
open("/Users/willpatterson/factory/projects/chhk-brand-sprint/study/strand-d-oled.svg", "w").write(a)
open("/Users/willpatterson/factory/projects/chhk-brand-sprint/study/strand-d-oled-bicolour.svg", "w").write(b)
print("rail ends at", rail, "of 125 · slack", 125 - rail)
