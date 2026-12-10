#!/usr/bin/env python3
"""Build website-v2/data/<sku>/bom-cart.json from cookbook/ASSEMBLY.md §1.

The tables in ASSEMBLY.md are the single source of truth for parts, quantities and
prices. This script parses them, attaches an Amazon *search* URL (part + spec
qualifiers) and a substitution search URL to every line, and writes one manifest
per SKU. Search URLs are used on purpose: they never rot. The documented upgrade
path is to swap search_url for a verified-ASIN cart-add URL once ASINs are
checked by hand (see "upgrade" in each manifest).

Run from the repo root:  python3 website-v2/data/build_bom_cart.py
"""

import json
import re
import unicodedata
from pathlib import Path
from urllib.parse import quote_plus

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
ASSEMBLY = ROOT / "cookbook" / "ASSEMBLY.md"

SKUS = [
    {
        "sku": "HAIL",
        "name": "Hail",
        "slug": "hail",
        "heading": "1.1",
        "difficulty": 2,
        "bench": "2 h 40",
        "print_time": "1 h 33",
        "print_mass_g": 19.8,
    },
    {
        "sku": "T3",
        "name": "T3 Node",
        "slug": "t3",
        "heading": "1.2",
        "difficulty": 3,
        "bench": "4 h 30",
        "print_time": "3 h 11",
        "print_mass_g": 48.2,
    },
    {
        "sku": "FIELD",
        "name": "Field",
        "slug": "field",
        "heading": "1.3",
        "difficulty": 4,
        "bench": "4 h 05",
        "print_time": "2 h 30",
        "print_mass_g": 36.0,
    },
]

# Amazon search queries, keyed by the part the assembly table names. Spec
# qualifiers are what make a search land on the right part in one click.
QUERIES = {
    "oled64": "0.96 inch 128x64 OLED I2C SSD1306 4 pin",
    "oled32": "0.91 inch 128x32 OLED I2C",
    "mcu": "ESP32-C3 SuperMini USB-C",
    "tact": "12mm tactile switch 6x6mm 20 pack",
    "arcade": "30mm arcade microswitch snap in",
    "buzzer": "3V active buzzer 12mm 10 pack",
    "aaa": "2x AAA battery holder with tabs",
    "inserts": "M3 heat set inserts M3x8 screws 100",
    "led": "5mm RGB LED 20 pack",
    "paracord": "2mm paracord 3m cord lock",
    "petg": "PETG filament 1.75mm",
    "petg_orange": "orange PETG filament 1.75mm",
    "voice": "MAX9814 MAX98357A 8 ohm speaker module",
    "oring": "2mm silicone O-ring cord",
    "magnets": "8x3mm neodymium disc magnets 20 pack",
}

SUBS = {
    "oled64": "1.3 inch SH1106 128x64 OLED I2C",
    "oled32": "0.96 inch 128x64 OLED I2C",
    "mcu": "ESP32-S3-Zero",
    "tact": "6mm tactile switch through hole",
    "arcade": "30mm snap in microswitch",
    "buzzer": "3V active buzzer 12mm",
    "aaa": "AAA battery PCB clips",
    "inserts": "M3x8 self tapping screws",
    "led": "5mm amber LED 20 pack",
    "paracord": "2mm reflective paracord",
    "petg": "PETG HF filament 1.75mm",
    "petg_orange": "orange PETG HF filament 1.75mm",
    "voice": "MAX4466 PAM8302 microphone amplifier",
    "oring": "2mm silicone cord by the metre",
    "magnets": "8x2mm neodymium disc magnets",
}


def key_for(part: str, sku: str) -> str:
    p = part.lower()
    if "oled" in p:
        return "oled32" if "128 × 32" in part else "oled64"
    if "esp32" in p:
        return "mcu"
    if "tactile" in p:
        return "tact"
    if "arcade" in p:
        return "arcade"
    if "buzzer" in p:
        return "buzzer"
    if "aaa" in p:
        return "aaa"
    if "insert" in p:
        return "inserts"
    if "rgb led" in p:
        return "led"
    if "paracord" in p:
        return "paracord"
    if "petg" in p:
        return "petg_orange" if sku == "FIELD" else "petg"
    if "voice kit" in p:
        return "voice"
    if "o-ring" in p:
        return "oring"
    if "neodymium" in p:
        return "magnets"
    raise SystemExit("no query key for part: " + part)


def clean(cell: str) -> str:
    cell = cell.replace("**", "").replace("`", "").strip()
    return re.sub(r"\s+", " ", cell)


def section(md: str, heading: str) -> str:
    start = md.index("### " + heading)
    nxt = md.find("\n### ", start + 4)
    return md[start: nxt if nxt != -1 else len(md)]


def parse_rows(block: str):
    rows = []
    for line in block.splitlines():
        if not line.strip().startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 7:
            continue
        if cells[0] in ("#", "---") or set(cells[0]) <= {"-", ":"}:
            continue
        if cells[1] == "part":
            continue
        if "total" in cells[1].lower():
            continue
        rows.append(cells)
    return rows


def money(text: str) -> float:
    return round(float(re.sub(r"[^0-9.]", "", text)), 2)


def main():
    md = ASSEMBLY.read_text(encoding="utf-8")
    index = {"generated_from": "cookbook/ASSEMBLY.md §1", "currency": "USD", "skus": []}

    for meta in SKUS:
        block = section(md, meta["heading"])
        total_match = re.search(r"—\s*\$([0-9.]+)", block.splitlines()[0])
        kit_total = float(total_match.group(1))

        lines = []
        for cells in parse_rows(block):
            n, part, qty, price, arrives, sub, delta = cells[:7]
            k = key_for(part, meta["sku"])
            q = QUERIES[k]
            sq = SUBS[k]
            lines.append({
                "n": int(n),
                "part": clean(part),
                "qty": int(re.sub(r"[^0-9]", "", qty) or 1),
                "price": money(price),
                "arrives": clean(arrives),
                "search_url": "https://www.amazon.com/s?k=" + quote_plus(q),
                "substitution": clean(sub),
                "substitution_url": "https://www.amazon.com/s?k=" + quote_plus(sq),
                "delta": clean(delta),
            })

        summed = round(sum(l["price"] for l in lines), 2)
        if abs(summed - kit_total) > 0.001:
            raise SystemExit(f"{meta['sku']}: lines sum to {summed}, table says {kit_total}")

        all_in = {"HAIL": 20.60, "T3": 23.20, "FIELD": 26.40}[meta["sku"]]
        manifest = {
            "sku": meta["sku"],
            "name": meta["name"],
            "slug": meta["slug"],
            "currency": "USD",
            "kit_total": kit_total,
            "all_in_total": all_in,
            "parts_count": len(lines),
            "difficulty": {"level": meta["difficulty"], "of": 5},
            "print_time": meta["print_time"],
            "print_mass_g": meta["print_mass_g"],
            "bench_time": meta["bench"],
            "source": f"cookbook/ASSEMBLY.md §{meta['heading']}",
            "upgrade": {
                "cart_url_template": "https://www.amazon.com/gp/aws/cart/add.html?ASIN.1={asin}&Quantity.1={qty}",
                "note": "Search links now: they never rot. Once every line has a verified ASIN (one manual pass), swap search_url for the cart-url template and add an 'Add all parts' action that opens the cart URLs in sequence.",
            },
            "lines": lines,
        }

        out = HERE / meta["slug"] / "bom-cart.json"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"{out.relative_to(ROOT)}  {len(lines)} lines  ${kit_total:.2f}")

        index["skus"].append({
            "sku": meta["sku"],
            "name": meta["name"],
            "file": f"{meta['slug']}/bom-cart.json",
            "kit_total": kit_total,
            "all_in_total": all_in,
            "parts_count": len(lines),
        })

    (HERE / "bom-cart.json").write_text(
        json.dumps(index, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print("data/bom-cart.json  index of 3 SKUs")


if __name__ == "__main__":
    main()
