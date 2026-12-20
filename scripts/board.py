"""Draw the open source panel and the stats panel from fetch.py's JSON.

Usage: python board.py data.json output_folder [README.md]
"""

import datetime as dt
import json
import pathlib
import sys
import textwrap
from xml.sax.saxutils import escape

from stats import stats
from led import C, U, box, dots, panel, say, width

W = 280
STAR = [(2, 0), (2, 1), (0, 2), (1, 2), (2, 2), (3, 2), (4, 2), (1, 3), (2, 3), (3, 3), (1, 4), (3, 4), (0, 5), (4, 5)]


def short(n):
    return f"{n / 1000:.1f}K".replace(".0K", "K") if n >= 1000 else str(n)


def day(iso):
    d = dt.date.fromisoformat(iso)
    return f"{d:%b} {d.day}".upper()


def ring(cx, cy, full):
    return [(cx + a, cy + b) for a in range(-5, 6) for b in range(-5, 6) if (0 if full else 17) <= a * a + b * b <= 29]


class Css:
    def __init__(self):
        self.rules, self.n = [], 0

    def anim(self, frames, timing):
        self.n += 1
        self.rules.append(f"@keyframes k{self.n}{{{frames}}}.k{self.n}{{animation:k{self.n} {timing}}}")
        return f"k{self.n}"


def pr_slide(pr, css, defs, idx):
    """One pull request: repo, number, title, size of the change and its progress."""
    merged = pr["status"] == "MERGED"
    repo = pr["repo"].split("/")[1].upper()
    s = 3 if width(repo, 3) <= 150 else 2
    num = f"#{pr['number']}"
    out = say(repo, 8, 17, C["ink"], s)
    out += say(num, W - 8, 17, C["warm"] if not merged else C["ok"], 3, right=True)
    meta_y = 17 + 7 * s + 5
    out += dots([(8 + x, meta_y + y) for x, y in STAR], C["warm"])
    owner, lang = pr["repo"].split("/")[0].upper(), pr["language"].upper()
    meta = f"{short(pr['stars'])} STARS" + (f"   {lang}" if lang else "") + (f"   {owner}" if owner != lang else "")
    out += say(meta, 16, meta_y, C["mid"])
    # title, typed out line by line
    title = "".join(ch for ch in pr["title"].upper() if ch in " ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-/#.,:+()[]_")
    lines = textwrap.wrap(title, 43)[:2]
    for i, line in enumerate(lines):
        y = meta_y + 12 + i * 10
        cid = f"ty{idx}{i}"
        n = len(line)
        cls = css.anim(f"from{{transform:translateX(-{width(line) * U + 8}px)}}to{{transform:none}}",
                       f"{n * .045:.2f}s steps({n}) {0.4 + i * n * .045:.2f}s both")
        defs.append(f'<clipPath id="{cid}"><rect class="{cls}" x="{8 * U}" y="{y * U - 4}" width="{width(line) * U + 8}" height="{7 * U + 8}"/></clipPath>')
        out += f'<g clip-path="url(#{cid})">' + say(line, 8, y, C["ink"]) + "</g>"
    # size of the change, like GitHub's diffstat
    y = meta_y + 12 + 2 * 10 + 6
    add, dele = f"+{pr['additions']}", f"-{pr['deletions']}"
    x = 8
    out += say(add, x, y, C["ok"])
    x += width(add) + 6
    out += say(dele, x, y, C["bad"])
    x += width(dele) + 6
    total = max(pr["additions"] + pr["deletions"], 1)
    green = round(5 * pr["additions"] / total)
    for k in range(5):
        out += dots(box(x + k * 6, y + 1, 5, 5), C["ok"] if k < green else C["bad"])
    x += 30 + 6
    files = f"{pr['files']} FILE{'S' if pr['files'] != 1 else ''}"
    out += say(files, x, y, C["mid"])
    # progress: opened -> review -> merged
    py = y + 19
    xs = (13, W // 2, W - 13)
    trail = [(x, py) for x in range(xs[0] + 6, xs[1] - 5, 2)]
    out += dots(trail, C["ok"])
    out += dots([(x, py) for x in range(xs[1] + 6, xs[2] - 5, 2)], C["ok"] if merged else C["mid"], "" if merged else ' opacity=".45"')
    if not merged:
        cls = css.anim(f"from{{transform:none}}to{{transform:translateX({(xs[1] - xs[0] - 12) * U}px)}}",
                       f"2.2s steps({xs[1] - xs[0] - 12}) infinite")
        out += dots(box(xs[0] + 6, py - 1, 3, 3), C["ink"], f' class="{cls}"')
        blink = css.anim("50%{opacity:.25}", "1.6s ease-in-out infinite")
    out += dots(ring(xs[0], py, True), C["ok"])
    out += dots(ring(xs[1], py, True), C["ok"] if merged else C["warm"], "" if merged else f' class="{blink}"')
    out += dots(ring(xs[2], py, merged), C["ok"] if merged else C["mid"])
    ly = py + 9
    out += say(f"OPENED {day(pr['opened'])}", 8, ly, C["ok"])
    review = "REVIEWED" if merged else "IN REVIEW"
    out += say(review, xs[1] - width(review) // 2, ly, C["ok"] if merged else C["warm"])
    out += say(f"MERGED {day(pr['merged'])}" if merged else "MERGED", W - 8, ly, C["ok"] if merged else C["mid"], right=True)
    return out, ly + 7 + 8


def opensource(d):
    prs = d["open_source"]
    css, defs = Css(), []
    head = say("OPEN SOURCE CONTRIBUTIONS", 8, 6, C["hot"])
    slides = []
    height = 60
    for i, pr in enumerate(prs):
        body, h = pr_slide(pr, css, defs, i)
        slides.append(body)
        height = max(height, h)
    if not prs:
        slides = [say("FIRST PULL REQUEST COMING SOON", 8, 24, C["mid"])]
    n = len(slides)
    if n > 1:
        hold = 7
        total = n * hold
        head += say(f"{n} PULL REQUESTS", W - 8, 6, C["mid"], right=True)
        cls = css.anim(f"0%{{visibility:visible}}{100 / n:.3f}%,100%{{visibility:hidden}}", f"{total}s step-end infinite")
        body = "".join(f'<g class="{cls}" style="animation-delay:{i * hold - total}s"{"" if i == 0 else " visibility=\"hidden\""}>{s}</g>'
                       for i, s in enumerate(slides))
    else:
        body = slides[0]
    desc = "; ".join(f"{p['repo']} pull request #{p['number']}: {p['title']} ({'merged' if p['status'] == 'MERGED' else 'in review'})" for p in prs)
    scan = css.anim(f"0%{{transform:translateY(0)}}100%{{transform:translateY({height * U}px)}}", "6s linear infinite")
    defs.append(f'<linearGradient id="sc" x1="0" y1="0" x2="0" y2="1"><stop stop-color="{C["hot"]}" stop-opacity="0"/>'
                f'<stop offset="1" stop-color="{C["hot"]}" stop-opacity=".07"/></linearGradient>')
    glow = f'<rect class="{scan}" x="0" y="-60" width="{W * U}" height="60" fill="url(#sc)"/>'
    return panel(W, height, "Open source contributions", escape(desc or "No open source pull requests yet"),
                 glow + head + body, "".join(css.rules), "".join(defs))


def readme(d, folder):
    """The profile README: three images; the open source one links to the latest pull request."""
    oss = d["open_source"]
    link = oss[0]["url"] if oss else f"https://github.com/{d['login']}?tab=repositories"
    alt = ("Open source contributions: " + "; ".join(f"{p['repo']} #{p['number']}, {p['title']}" for p in oss)) if oss else "Open source contributions"
    return (
        '<div align="center">\n\n'
        f'<img src="{folder}/hero.svg" width="100%" alt="Affan Dumba. Networking and systems. CS student at PES University.">\n\n'
        f'<a href="{link}"><img src="{folder}/opensource.svg" width="100%" alt="{escape(alt, {chr(34): "&quot;"})}"></a>\n\n'
        f'<img src="{folder}/stats.svg" width="100%" alt="All-time GitHub activity: {d["contributions"]} contributions, '
        f'{d["commits"]} commits, {d["prs"]} pull requests.">\n\n'
        '<sub>Drawn from live GitHub data and updated every day. <a href="scripts">How it is made</a>.</sub>\n\n'
        "</div>\n"
    )


def main(src, out, readme_path=None):
    d = json.loads(pathlib.Path(src).read_text(encoding="utf-8"))
    out = pathlib.Path(out)
    out.mkdir(parents=True, exist_ok=True)
    for name, svg in {"opensource": opensource(d), "stats": stats(d)}.items():
        (out / f"{name}.svg").write_text(svg, encoding="utf-8", newline="\n")
        print(name, len(svg) // 1024, "KB")
    if readme_path:
        pathlib.Path(readme_path).write_text(readme(d, out.as_posix()), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main(*sys.argv[1:])
