"""Shared drawing tools: everything on the page is made of round LED dots.

A row of neighbouring dots is one stroke with a "0 4" dash pattern and round
caps, which keeps even full animation frames small. No scripts or web fonts,
because GitHub removes both from README images.
"""

U = 4  # one dot cell, in SVG units
C = dict(
    bg0="#0b1d30", bg1="#040a13", off="#10263a", ink="#f2faff", mid="#9dc2d6",
    hot="#3ad4f7", warm="#ffb44a", ok="#6ff0a8", bad="#ff6678", deep="#1f6fb5",
)

# 5x7 letters, one 5-bit number per row
FONT = {
    k: [int(v[i:i + 2], 16) for i in range(0, 14, 2)] for k, v in {
        "A": "0E11111F111111", "B": "1E11111E11111E", "C": "0E11101010110E", "D": "1E11111111111E",
        "E": "1F10101E10101F", "F": "1F10101E101010", "G": "0E11101711110F", "H": "1111111F111111",
        "I": "0E04040404040E", "J": "0702020202120C", "K": "11121418141211", "L": "1010101010101F",
        "M": "111B1515111111", "N": "11111915131111", "O": "0E11111111110E", "P": "1E11111E101010",
        "Q": "0E11111115120D", "R": "1E11111E141211", "S": "0F10100E01011E", "T": "1F040404040404",
        "U": "1111111111110E", "V": "11111111110A04", "W": "1111111515150A", "X": "11110A040A1111",
        "Y": "1111110A040404", "Z": "1F01020408101F", "0": "0E11131519110E", "1": "040C040404040E",
        "2": "0E11010204081F", "3": "1F02040201110E", "4": "02060A121F0202", "5": "1F101E0101110E",
        "6": "0608101E11110E", "7": "1F010204080808", "8": "0E11110E11110E", "9": "0E11110F01020C",
        "-": "0000001F000000", "/": "00010204081000", "#": "0A0A1F0A1F0A0A", ".": "00000000000C0C",
        ",": "000000000C0408", ":": "000C0C000C0C00", "+": "0004041F040400", " ": "00000000000000",
        "(": "02040808080402", ")": "08040202020408", "[": "0E08080808080E", "]": "0E02020202020E",
        "_": "0000000000001F",
    }.items()
}


def width(t, s=1):
    return len(t) * 6 * s - s


def letters(t, x, y, s=1):
    out = []
    for i, ch in enumerate(t.upper()):
        for r, bits in enumerate(FONT[ch]):
            for c in range(5):
                if bits >> (4 - c) & 1:
                    out += [(x + (i * 6 + c) * s + a, y + r * s + b) for a in range(s) for b in range(s)]
    return out


def path(cells):
    """Turn dot cells into path data, joining neighbours into one dashed run."""
    d, run = [], None
    for y, x in sorted({(y, x) for x, y in cells}):
        if run and run[1] == y and run[0] + run[2] == x:
            run[2] += 1
        else:
            if run:
                d.append(run)
            run = [x, y, 1]
    if run:
        d.append(run)
    return "".join(f"M{x * U + 2} {y * U + 2}h{(n - 1) * U or ''}.1" for x, y, n in d)


def dots(cells, colour, extra=""):
    cells = list(cells)
    return f'<path d="{path(cells)}" stroke="{colour}"{extra}/>' if cells else ""


def say(t, x, y, colour, s=1, right=False, extra=""):
    return dots(letters(t, x - width(t, s) if right else x, y, s), colour, extra)


def box(x, y, w, h):
    return [(a, b) for a in range(x, x + w) for b in range(y, y + h)]


def frame(x, y, w, h):
    return [(a, b) for a, b in box(x, y, w, h) if a in (x, x + w - 1) or b in (y, y + h - 1)]


def panel(w, h, title, desc, body, css="", defs=""):
    W, H = w * U, h * U
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" role="img" aria-labelledby="t d">'
        f'<title id="t">{title}</title><desc id="d">{desc}</desc>'
        "<style>path{stroke-width:3.2;stroke-linecap:round;stroke-dasharray:0 4;fill:none}"
        f"{css}@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}</style>"
        f'<defs><linearGradient id="bg" x1="0" y1="0" x2=".35" y2="1"><stop stop-color="{C["bg0"]}"/>'
        f'<stop offset="1" stop-color="{C["bg1"]}"/></linearGradient>'
        '<pattern id="g" width="4" height="4" patternUnits="userSpaceOnUse">'
        f'<circle cx="2" cy="2" r="1.1" fill="{C["off"]}"/></pattern>{defs}</defs>'
        f'<rect width="{W}" height="{H}" rx="14" fill="url(#bg)"/>'
        f'<rect x="12" y="12" width="{W - 24}" height="{H - 24}" fill="url(#g)" opacity=".6"/>{body}</svg>\n'
    )
