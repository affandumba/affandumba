"""Draw hero.svg: a big name beside a spinning LED Earth with packets in flight.

Usage: python globe.py land.json font.ttf output.svg
land.json is Natural Earth's ne_110m_land.geojson (public domain).
Only needed once; the result has no live numbers in it.
"""

import json
import math
import pathlib
import sys

from PIL import Image, ImageDraw, ImageFont

from led import C, U, dots, path, panel, say

W, H = 280, 128
CX, CY, R = 222, 64, 51
FRAMES, SECONDS, TILT = 80, 14, math.radians(18)

CITIES = {
    "sf": (37.8, -122.4), "ash": (39, -77.5), "sao": (-23.5, -46.6), "lon": (51.5, 0), "fra": (50.1, 8.7),
    "jnb": (-26.2, 28), "dxb": (25.2, 55.3), "bom": (19, 72.9), "sin": (1.35, 103.8), "tyo": (35.7, 139.7), "syd": (-33.9, 151.2),
}
ROUTES = [("sf", "ash"), ("ash", "lon"), ("ash", "sao"), ("fra", "jnb"), ("fra", "bom"), ("dxb", "sin"),
          ("bom", "sin"), ("sin", "tyo"), ("sin", "syd"), ("tyo", "sf")]


def land_mask(src):
    k = 4
    img = Image.new("1", (360 * k, 180 * k))
    draw = ImageDraw.Draw(img)
    for f in json.loads(pathlib.Path(src).read_text(encoding="utf-8"))["features"]:
        g = f["geometry"]
        for poly in [g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]:
            for i, ring in enumerate(poly):
                draw.polygon([((x + 180) * k, (90 - y) * k) for x, y in ring], fill=0 if i else 1)
    px = img.load()
    return lambda lat, lon: px[int((math.degrees(lon) + 180) % 360 * k) % (360 * k), min(int((90 - math.degrees(lat)) * k), 180 * k - 1)]


def vec(lat, lon):
    lat, lon = math.radians(lat), math.radians(lon)
    return math.cos(lat) * math.sin(lon), math.sin(lat), math.cos(lat) * math.cos(lon)


def view(p, spin):
    """World point -> screen: spin about the axis, then tilt towards us."""
    x, y, z = p
    x, z = x * math.cos(spin) + z * math.sin(spin), z * math.cos(spin) - x * math.sin(spin)
    return x, y * math.cos(TILT) - z * math.sin(TILT), y * math.sin(TILT) + z * math.cos(TILT)


def arc(a, b, n=90):
    a, b = vec(*CITIES[a]), vec(*CITIES[b])
    om = math.acos(max(-1, min(1, sum(i * j for i, j in zip(a, b)))))
    lift = .10 + .16 * om / math.pi * 2
    for i in range(n + 1):
        t = i / n
        k = 1 + lift * math.sin(math.pi * t)
        yield tuple(k * (math.sin((1 - t) * om) * p + math.sin(t * om) * q) / math.sin(om) for p, q in zip(a, b))


def cell(p):
    return round(CX + p[0] * R), round(CY - p[1] * R)


def shown(p):
    return p[2] > 0 or math.hypot(p[0], p[1]) > 1.01


def name_cells(text, font_file, height, x, y):
    font = ImageFont.truetype(font_file, 200)
    size = 200 * height / (font.getbbox("H")[3] - font.getbbox("H")[1])
    s = 6
    font = ImageFont.truetype(font_file, round(size * s))
    l, t, r, b = font.getbbox(text)
    img = Image.new("L", (r - l + s, b - t + s))
    ImageDraw.Draw(img).text((-l, -t), text, font=font, fill=255)
    w, h = img.width // s, img.height // s
    small = img.resize((w, h), Image.BOX).load()
    return [(x + i, y + j) for i in range(w) for j in range(h) if small[i, j] > 118], w


def main(src, font_file, out):
    is_land = land_mask(src)
    disc = []
    for x in range(-R, R + 1):
        for y in range(-R, R + 1):
            if x * x + y * y <= (R - .4) ** 2:
                px, py = x / R, -y / R
                pz = math.sqrt(max(0, 1 - px * px - py * py))
                disc.append((CX + x, CY + y, px, py * math.cos(TILT) + pz * math.sin(TILT), pz * math.cos(TILT) - py * math.sin(TILT)))
    arcs = [list(arc(*r)) for r in ROUTES]
    frames = []
    for f in range(FRAMES):
        spin = math.tau * f / FRAMES - math.radians(20)
        land = []
        for cx, cy, x, y, z in disc:
            if is_land(math.asin(max(-1, min(1, y))), math.atan2(x, z) - spin):
                land.append((cx, cy))
        wires, packets = set(), set()
        for n, points in enumerate(arcs):
            seen = [view(p, spin) for p in points]
            wires |= {cell(p) for p in seen[::3] if shown(p)}
            head = ((f * 3 / FRAMES + n * .37) % 1) * 1.35
            for i, p in enumerate(seen):
                if 0 <= head - i / 90 < .22 and shown(p):
                    packets.add(cell(p))
        hubs = {cell(p) for p in (view(vec(*c), spin) for c in CITIES.values()) if p[2] > .05}
        hubs |= {(x + a, y + b) for x, y in hubs for a, b in ((1, 0), (0, 1), (1, 1))}
        frames.append(
            f'<g class="f{" f0" if not f else ""}" style="animation-delay:{f * SECONDS / FRAMES - SECONDS:.3f}s">'
            f'<path class="l" d="{path(land)}"/><path class="w" d="{path(wires - packets)}"/>'
            f'<path class="h" d="{path(hubs - packets)}"/><path class="p" d="{path(packets)}"/></g>')

    first, w1 = name_cells("Affan", font_file, 30, 13, 16)
    second, w2 = name_cells("Dumba", font_file, 30, 13, 55)
    css = (
        f".f{{visibility:hidden;animation:f {SECONDS}s step-end infinite}}.f0{{visibility:visible}}"
        f"@keyframes f{{0%{{visibility:visible}}{100 / FRAMES + .02:.3f}%,100%{{visibility:hidden}}}}"
        f".l{{stroke:url(#ld)}}.w{{stroke:{C['warm']};opacity:.38}}.h{{stroke:{C['ink']}}}.p{{stroke:{C['warm']}}}"
        "@keyframes gl{0%,55%{transform:translateX(-420px)}85%,100%{transform:translateX(760px)}}.gl{animation:gl 7s ease-in-out infinite}"
        "@keyframes tw{50%{opacity:.15}}.tw{animation:tw 3.4s ease-in-out infinite}"
    )
    gx, gy, gr = CX * U + 2, CY * U + 2, R * U
    defs = (
        f'<linearGradient id="nm" gradientUnits="userSpaceOnUse" x1="0" y1="56" x2="0" y2="356"><stop stop-color="#fff"/>'
        f'<stop offset=".5" stop-color="#d5f3ff"/><stop offset="1" stop-color="{C["hot"]}"/></linearGradient>'
        f'<linearGradient id="ld" gradientUnits="userSpaceOnUse" x1="{gx - gr}" y1="{gy - gr}" x2="{gx + gr}" y2="{gy + gr}">'
        f'<stop offset=".1" stop-color="#b9f4ff"/><stop offset=".45" stop-color="{C["hot"]}"/><stop offset=".95" stop-color="{C["deep"]}"/></linearGradient>'
        f'<radialGradient id="hl" gradientUnits="userSpaceOnUse" cx="{gx}" cy="{gy}" r="{gr * 1.35:.0f}">'
        f'<stop offset=".70" stop-color="{C["hot"]}" stop-opacity=".34"/><stop offset=".80" stop-color="{C["hot"]}" stop-opacity=".12"/><stop offset="1" stop-color="{C["hot"]}" stop-opacity="0"/></radialGradient>'
        '<radialGradient id="sea" cx=".34" cy=".28" r=".85"><stop stop-color="#12436b"/><stop offset=".55" stop-color="#0a2440"/><stop offset="1" stop-color="#040c18"/></radialGradient>'
        '<radialGradient id="sh" cx=".36" cy=".32" r=".74"><stop offset=".45" stop-color="#040a13" stop-opacity="0"/><stop offset="1" stop-color="#040a13" stop-opacity=".78"/></radialGradient>'
        '<linearGradient id="sw"><stop stop-color="#fff" stop-opacity="0"/><stop offset=".5" stop-color="#fff"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>'
        '<filter id="bl" x="-10%" y="-20%" width="120%" height="140%"><feGaussianBlur stdDeviation="9"/></filter>'
        f'<clipPath id="cut"><circle cx="{gx}" cy="{gy}" r="{gr}"/></clipPath>'
    )
    name = path(first + second)
    defs += f'<mask id="mk" maskUnits="userSpaceOnUse" x="0" y="0" width="{W * U}" height="{H * U}"><path d="{name}" stroke="#fff"/></mask>'
    stars = [((i * 73 + 29) % 268 + 6, (i * 41 + 17) % 116 + 6) for i in range(46)]
    taken = set(first + second)
    stars = [s for s in stars if math.hypot(s[0] - CX, s[1] - CY) > R + 12 and not (s[0] < 172 and 10 < s[1] < 118) and s not in taken]
    body = (
        "".join(dots([s], C["mid"], f' class="tw" style="animation-delay:-{i * .7 % 3.4:.1f}s"') for i, s in enumerate(stars))
        + f'<circle cx="{gx}" cy="{gy}" r="{gr * 1.35:.0f}" fill="url(#hl)"/><circle cx="{gx}" cy="{gy}" r="{gr + 1}" fill="url(#sea)"/>'
        + "".join(frames)
        + f'<circle cx="{gx}" cy="{gy}" r="{gr + 1}" fill="url(#sh)"/>'
        + f'<path d="{name}" stroke="{C["hot"]}" filter="url(#bl)" opacity=".5"/><path d="{name}" stroke="url(#nm)"/>'
        + f'<g mask="url(#mk)"><rect class="gl" x="0" y="0" width="300" height="{H * U}" fill="url(#sw)" style="transform:translateX(-420px)"/></g>'
        + say("NETWORKING + SYSTEMS", 14, 97, C["hot"]) + say("CS STUDENT, PES UNIVERSITY", 14, 109, C["mid"])
    )
    pathlib.Path(out).write_text(
        panel(W, H, "Affan Dumba: networking and systems, CS student at PES University",
              "A spinning Earth made of LED dots, with data packets flying between cities.", body, css, defs), encoding="utf-8")
    print("name widths", w1, w2, "size KB", pathlib.Path(out).stat().st_size // 1024)


if __name__ == "__main__":
    main(*sys.argv[1:])
