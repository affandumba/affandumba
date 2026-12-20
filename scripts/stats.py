"""The GitHub activity panel: three all-time numbers, each with its own chart.

Contributions: weekly bars for the last 12 weeks, the best week highlighted.
Commits: commits per weekday, the busiest day highlighted.
Pull requests: a ring of merged / in review / closed, GitHub's own colours.
"""

import datetime as dt
import math

from led import C, U, box, dots, letters, panel, say, width

W, H = 280, 140
LEFT, RIGHT = 8, 116          # left zone (number) and right zone (chart)
CHART_W = W - 8 - RIGHT
MERGED, OPEN = "#b48cff", C["ok"]  # GitHub: merged is purple, open is green

ICONS = {  # 7x7
    "grid": ["1101101", "1101101", "0000000", "1101101", "1101101", "0000000", "1101101"],
    "commit": ["0000000", "0011100", "0100010", "1100011", "0100010", "0011100", "0000000"],
    "pr": ["1110100", "1111110", "1110101", "0100001", "1110111", "1110111", "1110111"],
}


class Css:
    def __init__(self):
        self.rules, self.n = [], 0

    def anim(self, frames, timing):
        self.n += 1
        self.rules.append(f"@keyframes s{self.n}{{{frames}}}.s{self.n}{{animation:s{self.n} {timing}}}")
        return f"s{self.n}"


def icon(name, x, y, colour):
    return dots([(x + c, y + r) for r, row in enumerate(ICONS[name]) for c, b in enumerate(row) if b == "1"], colour)


def odometer(value, x, y, s, css, defs, delay, colour):
    """Digits that roll into place once, like a car's odometer."""
    text, out, row = str(value), "", 8 * s
    for j, ch in enumerate(text):
        d = int(ch)
        seq = list(range(10)) + list(range(d + 1))
        n = len(seq)
        cx = x + j * 6 * s
        cid = f"od{y}_{j}"
        defs.append(f'<clipPath id="{cid}"><rect x="{cx * U}" y="{y * U - 2}" width="{5 * s * U + 4}" height="{7 * s * U + 4}"/></clipPath>')
        col = "".join(dots(letters(str(v), cx, y - (n - 1 - i) * row, s), colour) for i, v in enumerate(seq))
        cls = css.anim(f"from{{transform:translateY({(n - 1) * row * U}px)}}to{{transform:none}}",
                       f"{1.5 + j * .3:.2f}s cubic-bezier(.15,.85,.25,1) {delay:.2f}s both")
        out += f'<g clip-path="url(#{cid})"><g class="{cls}">{col}</g></g>'
    return f'<g filter="url(#glow)">{out}</g>'


def bars(values, labels, y, accent, css, defs, delay):
    """Bars that grow from the baseline; the largest is highlighted with its value."""
    n = len(values)
    gap = 3 if n > 8 else 7
    bw = (CHART_W - gap * (n - 1)) // n
    x0 = RIGHT + (CHART_W - (bw * n + gap * (n - 1))) // 2
    base, tall = y + 25, 16
    top = max(values) or 1
    peak = values.index(top) if any(values) else -1
    cid = f"bc{y}"
    defs.append(f'<clipPath id="{cid}"><rect x="{x0 * U}" y="{y * U}" width="{CHART_W * U}" height="{(base - y) * U}"/></clipPath>')
    out = dots([(x, base) for x in range(x0, x0 + bw * n + gap * (n - 1), 2)], C["mid"], ' opacity=".35"')
    grown = ""
    for i in range(n):  # faint full-height tracks behind the bars
        out += dots(box(x0 + i * (bw + gap), base - tall, bw, tall), C["deep"], ' opacity=".22"')
    for i, v in enumerate(values):
        h = 0 if v == 0 else max(1, round(v / top * tall))
        if not h:
            continue
        bx = x0 + i * (bw + gap)
        hot = i == peak
        body = dots(box(bx, base - h + 1, bw, h - 1), C["warm"] if hot else accent, "" if hot else ' opacity=".8"')
        tip = dots(box(bx, base - h, bw, 1), C["ink"])
        cls = css.anim(f"from{{transform:translateY({h * U}px)}}to{{transform:none}}",
                       f".8s cubic-bezier(.2,.8,.3,1) {delay + i * .07:.2f}s both")
        grown += f'<g class="{cls}">{body}{tip}</g>'
    out += f'<g clip-path="url(#{cid})">{grown}</g>'
    if peak >= 0:
        label = str(top)
        px = x0 + peak * (bw + gap) + (bw - width(label)) // 2
        fade = css.anim("from{opacity:0}to{opacity:1}", f".4s {delay + n * .07 + .5:.2f}s both")
        out += say(label, px, base - tall - 9, C["warm"], extra=f' class="{fade}"')
    for i, lab in enumerate(labels):
        if lab:
            lx = x0 + i * (bw + gap) + (bw - width(lab)) // 2
            out += say(lab, max(RIGHT, min(lx, W - 8 - width(lab))), y + 28, C["warm"] if i == peak and len(labels) == n and all(labels) else C["mid"])
    return out


def ring(states, repos, y, css, delay):
    """A segmented ring: one segment per pull request (at most 30)."""
    total = sum(states.values())
    cx, cy, r_out, r_in = RIGHT + 16, y + 16, 15.6, 8.6
    order = [("merged", MERGED), ("open", OPEN), ("closed", C["bad"])]
    segs = min(total, 30) or 1
    colours = []
    for name, col in order:
        colours += [col] * round(states[name] / max(total, 1) * segs)
    colours = (colours + [C["mid"]] * segs)[:segs]
    cells = {}
    for a in range(-16, 17):
        for b in range(-16, 17):
            d = math.hypot(a, b)
            if not r_in <= d <= r_out:
                continue
            ang = (math.degrees(math.atan2(a, -b)) + 360) % 360  # clockwise from the top
            pos = ang / 360 * segs
            if total > 1 and (pos % 1 < .08 or pos % 1 > .92):
                continue  # the gap between segments
            cells.setdefault(int(pos) % segs, []).append((cx + a, cy + b))
    out = dots([(cx + a, cy + b) for a in range(-16, 17) for b in range(-16, 17) if r_in <= math.hypot(a, b) <= r_out], C["off"])
    for k in range(segs):
        cls = css.anim("from{opacity:0}to{opacity:1}", f".25s {delay + k * .06:.2f}s both")
        extra = f' class="{cls}"'
        if colours[k] == OPEN:
            blink = css.anim("0%,100%{opacity:1}50%{opacity:.25}", f"1.6s ease-in-out {delay + segs * .06 + .3:.2f}s infinite")
            extra = f' class="{blink}"'
        out += dots(cells.get(k, []), colours[k], extra)
    # legend
    lx, ly = RIGHT + 40, y + 3
    rows = [(states["merged"], "MERGED", MERGED), (states["open"], "IN REVIEW", OPEN), (states["closed"], "CLOSED", C["bad"])]
    rows = [r for r in rows if r[0]] or [(0, "NONE YET", C["mid"])]
    for i, (v, label, col) in enumerate(rows[:3]):
        yy = ly + i * 10
        out += dots(box(lx, yy + 1, 5, 5), col)
        out += say(str(v), lx + 9, yy, C["ink"]) + say(label, lx + 9 + width(str(v)) + 6, yy, col)
    out += say(f"TO {repos} REPOSITOR{'IES' if repos != 1 else 'Y'}", lx, ly + len(rows[:3]) * 10 + 2, C["mid"])
    return out


def stats(d):
    css, defs = Css(), []
    defs.append('<filter id="glow" x="-20%" y="-40%" width="140%" height="180%"><feGaussianBlur stdDeviation="3" result="b"/>'
                '<feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>')
    when = dt.date.fromisoformat(d["as_of"])
    body = say("GITHUB ACTIVITY, ALL TIME", 8, 6, C["hot"])
    body += say(f"AS OF {when:%b} {when.day}".upper(), W - 8, 6, C["mid"], right=True)
    body += dots([(x, 16) for x in range(8, W - 8, 2)], C["mid"], ' opacity=".3"')

    states = d["pr_states"]
    best = dt.date.fromisoformat(d["best_day"]["date"])
    rows = [
        ("grid", "CONTRIBUTIONS", d["contributions"], C["hot"]),
        ("commit", "COMMITS", d["commits"], C["ok"]),
        ("pr", "PULL REQUESTS", d["prs"], MERGED),
    ]
    for i, (ic, label, value, accent) in enumerate(rows):
        y = 21 + i * 40
        delay = .3 + i * .35
        body += icon(ic, LEFT, y + 1, accent) + say(label, LEFT + 11, y + 1, accent)
        body += odometer(value, LEFT, y + 12, 3, css, defs, delay, C["ink"])
        if i < 2:
            body += dots([(x, y + 37) for x in range(8, W - 8, 2)], C["mid"], ' opacity=".18"')
        if i == 0:
            body += bars(d["weeks"], ["12 WEEKS AGO"] + [""] * 10 + ["NOW"], y, accent, css, defs, delay + .4)
        elif i == 1:
            body += bars(d["commit_days"], ["MON", "TUE", "WED", "THU", "FRI", "SAT", "SUN"], y, accent, css, defs, delay + .4)
        else:
            body += ring(states, d["pr_repos"], y, css, delay + .4)
    # a soft beam that sweeps across the charts
    defs.append(f'<linearGradient id="beam" x1="0" x2="1"><stop stop-color="{C["hot"]}" stop-opacity="0"/>'
                f'<stop offset=".5" stop-color="{C["hot"]}" stop-opacity=".09"/><stop offset="1" stop-color="{C["hot"]}" stop-opacity="0"/></linearGradient>')
    sweep = css.anim(f"from{{transform:translateX(0)}}to{{transform:translateX({(CHART_W + 30) * U}px)}}", "5s linear 3s infinite")
    body += f'<rect class="{sweep}" x="{(RIGHT - 30) * U}" y="{20 * U}" width="{30 * U}" height="{(H - 24) * U}" fill="url(#beam)"/>'

    days = ["Mondays", "Tuesdays", "Wednesdays", "Thursdays", "Fridays", "Saturdays", "Sundays"]
    busiest = days[d["commit_days"].index(max(d["commit_days"]))]
    joined = dt.date.fromisoformat(d["joined"])
    desc = (f"All time, since {joined:%B %Y}: {d['contributions']} contributions, best day {d['best_day']['count']} on {best:%B} {best.day}, {best.year}; "
            f"{d['commits']} commits, most on {busiest}; {d['prs']} pull requests, {states['merged']} merged, "
            f"{states['open']} in review, {states['closed']} closed.")
    return panel(W, H, "GitHub activity", desc, body, "".join(css.rules), "".join(defs))
