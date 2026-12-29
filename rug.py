#!/usr/bin/env python3
"""Weaves a GitHub profile into shataranji rugs. Standard library only.

    rug.py            read GitHub, redraw everything and update README.md
    rug.py --sign     only add visitors who opened a "weave: <colour>" issue
    rug.py --reply    after the push, answer and close those issues

Settings come from config.json. Options given to the action win over it.
"""
import hashlib
import html
import json
import os
import pathlib
import random
import re
import sys
import unicodedata
import urllib.error
import urllib.request
from datetime import date, datetime
from zoneinfo import ZoneInfo

REPO = os.environ["GITHUB_REPOSITORY"]
LOGIN = REPO.split("/")[0]
ROOT = pathlib.Path(os.environ.get("GITHUB_WORKSPACE", "."))
OUT = ROOT / "rug"
STORE = OUT / "visitors.json"
REPLIES = pathlib.Path(os.environ.get("RUNNER_TEMP", "/tmp")) / "weave-replies.json"
BUNDLED = json.loads((pathlib.Path(__file__).resolve().parent / "icons.json").read_text())
GUIDE = "<!-- shataranji-guide -->"
SECTIONS = ["header", "about", "stack", "activity", "motif", "languages", "visitors"]

# Dyes
INDIGO, INDIGO2 = "#1f2c63", "#293a7d"
MADDER, MADDER2 = "#a8242f", "#b93640"
LEAF, LEAF2 = "#1c6158", "#267268"
PLUM, PLUM2 = "#5c2a5e", "#70386f"
IVORY, MUSTARD = "#f4ead5", "#e8a92f"
THEMES = {
    "light": {"ink": "#1f2328", "muted": "#59636e", "warp": "#b9ad94"},
    "dark": {"ink": "#f0f6fc", "muted": "#9198a1", "warp": "#8d836f"},
}
FONT = "-apple-system,BlinkMacSystemFont,'Segoe UI','Noto Sans',Helvetica,Arial,sans-serif"

W = 1200        # every wide image
FRINGE = 24     # loose warp threads at each end
RUG = W - 2 * FRINGE

# Nine rows tall, two threads per stroke
BIG = {
    "F": ["######", "######", "##....", "##....", "#####.", "#####.", "##....", "##....", "##...."],
    "A": [".#####.", "#######", "##...##", "##...##", "#######", "#######", "##...##", "##...##", "##...##"],
    "H": ["##...##", "##...##", "##...##", "##...##", "#######", "#######", "##...##", "##...##", "##...##"],
    "I": ["##"] * 9,
    "M": ["##....##", "###..###", "########", "########", "##.##.##", "##....##", "##....##", "##....##", "##....##"],
    "E": ["######", "######", "##....", "##....", "#####.", "#####.", "##....", "######", "######"],
    "D": ["######.", "#######", "##...##", "##...##", "##...##", "##...##", "##...##", "#######", "######."],
    "R": ["######.", "#######", "##...##", "##...##", "#######", "######.", "##.##..", "##..##.", "##...##"],
    "O": [".#####.", "#######", "##...##", "##...##", "##...##", "##...##", "##...##", "#######", ".#####."],
    "Z": ["#######", "#######", "....##.", "...##..", "..##...", ".##....", "##.....", "#######", "#######"],
    "B": ["######.", "#######", "##...##", "##...##", "######.", "#######", "##...##", "#######", "######."],
    "C": [".######", "#######", "##.....", "##.....", "##.....", "##.....", "##.....", "#######", ".######"],
    "G": [".######", "#######", "##.....", "##.....", "##.####", "##.####", "##...##", "#######", ".#####."],
    "J": [".....##", ".....##", ".....##", ".....##", ".....##", "##...##", "##...##", "#######", ".#####."],
    "K": ["##...##", "##..##.", "##.##..", "####...", "###....", "####...", "##.##..", "##..##.", "##...##"],
    "L": ["##....", "##....", "##....", "##....", "##....", "##....", "##....", "######", "######"],
    "N": ["##...##", "###..##", "####.##", "#######", "##.####", "##..###", "##...##", "##...##", "##...##"],
    "P": ["######.", "#######", "##...##", "##...##", "#######", "######.", "##.....", "##.....", "##....."],
    "Q": [".#####.", "#######", "##...##", "##...##", "##...##", "##.#.##", "##..###", "#######", ".####.#"],
    "S": [".######", "#######", "##.....", "##.....", "######.", ".######", ".....##", "#######", "######."],
    "T": ["########", "########", "...##...", "...##...", "...##...", "...##...", "...##...", "...##...", "...##..."],
    "U": ["##...##", "##...##", "##...##", "##...##", "##...##", "##...##", "##...##", "#######", ".#####."],
    "V": ["##...##", "##...##", "##...##", "##...##", "##...##", "##...##", ".##.##.", "..###..", "...#..."],
    "W": ["##....##", "##....##", "##....##", "##....##", "##.##.##", "########", "########", "###..###", "##....##"],
    "X": ["##...##", "##...##", ".##.##.", ".#####.", "..###..", ".#####.", ".##.##.", "##...##", "##...##"],
    "Y": ["##....##", "##....##", ".##..##.", "..####..", "...##...", "...##...", "...##...", "...##...", "...##..."],
    "0": [".#####.", "#######", "##..###", "##.####", "####.##", "###..##", "##...##", "#######", ".#####."],
    "1": ["..##..", ".###..", "####..", "..##..", "..##..", "..##..", "..##..", "######", "######"],
    "2": ["######.", "#######", ".....##", ".....##", ".######", "######.", "##.....", "#######", "#######"],
    "3": ["######.", "#######", ".....##", ".....##", ".#####.", ".....##", ".....##", "#######", "######."],
    "4": ["##...##", "##...##", "##...##", "##...##", "#######", "#######", ".....##", ".....##", ".....##"],
    "5": ["#######", "#######", "##.....", "######.", "#######", ".....##", ".....##", "#######", "######."],
    "6": [".#####.", "#######", "##.....", "##.....", "######.", "#######", "##...##", "#######", ".#####."],
    "7": ["#######", "#######", ".....##", "....##.", "...##..", "..##...", "..##...", "..##...", "..##..."],
    "8": [".#####.", "#######", "##...##", "##...##", ".#####.", "##...##", "##...##", "#######", ".#####."],
    "9": [".#####.", "#######", "##...##", "#######", ".######", ".....##", ".....##", "#######", ".#####."],
    "-": ["....", "....", "....", "....", "####", "####", "....", "....", "...."],
    ".": ["..", "..", "..", "..", "..", "..", "..", "##", "##"],
    "'": ["##", "##", "##", "..", "..", "..", "..", "..", ".."],
    "&": ["..###....", ".##.##...", ".##.##...", "..###....", ".####.##.", "##..####.", "##...##..", "#######..", ".####.##."],
    " ": ["..."] * 9,
}
SMALL = {
    "W": ["#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"],
    "E": ["#####", "#....", "#....", "####.", "#....", "#....", "#####"],
    "B": ["####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."],
    "D": ["####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."],
    "V": ["#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."],
    "L": ["#....", "#....", "#....", "#....", "#....", "#....", "#####"],
    "O": [".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "P": ["####.", "#...#", "#...#", "####.", "#....", "#....", "#...."],
    "R": ["####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"],
    "F": ["#####", "#....", "#....", "####.", "#....", "#....", "#...."],
    "&": [".##...", "#..#..", "#..#..", ".##...", "#..#.#", "#...#.", ".###.#"],
    "A": [".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "C": [".####", "#....", "#....", "#....", "#....", "#....", ".####"],
    "G": [".####", "#....", "#....", "#.###", "#...#", "#...#", ".###."],
    "H": ["#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "I": ["###", ".#.", ".#.", ".#.", ".#.", ".#.", "###"],
    "J": ["....#", "....#", "....#", "....#", "#...#", "#...#", ".###."],
    "K": ["#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"],
    "M": ["#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"],
    "N": ["#...#", "##..#", "##..#", "#.#.#", "#..##", "#..##", "#...#"],
    "Q": [".###.", "#...#", "#...#", "#...#", "#.#.#", "#..#.", ".##.#"],
    "S": [".####", "#....", "#....", ".###.", "....#", "....#", "####."],
    "T": ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."],
    "U": ["#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "X": ["#...#", "#...#", ".#.#.", "..#..", ".#.#.", "#...#", "#...#"],
    "Y": ["#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."],
    "Z": ["#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"],
    "0": [".###.", "#...#", "#..##", "#.#.#", "##..#", "#...#", ".###."],
    "1": [".#.", "##.", ".#.", ".#.", ".#.", ".#.", "###"],
    "2": ["####.", "....#", "....#", ".###.", "#....", "#....", "#####"],
    "3": ["####.", "....#", "....#", ".###.", "....#", "....#", "####."],
    "4": ["#...#", "#...#", "#...#", "#####", "....#", "....#", "....#"],
    "5": ["#####", "#....", "#....", "####.", "....#", "....#", "####."],
    "6": [".###.", "#....", "#....", "####.", "#...#", "#...#", ".###."],
    "7": ["#####", "....#", "...#.", "..#..", "..#..", "..#..", "..#.."],
    "8": [".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###."],
    "9": [".###.", "#...#", "#...#", ".####", "....#", "....#", ".###."],
    "-": ["....", "....", "....", "####", "....", "....", "...."],
    ".": [".", ".", ".", ".", ".", ".", "#"],
    ",": ["..", "..", "..", "..", "..", ".#", "#."],
    "/": ["....#", "....#", "...#.", "..#..", ".#...", "#....", "#...."],
    "+": [".....", "..#..", "..#..", "#####", "..#..", "..#..", "....."],
    "|": ["#", "#", "#", "#", "#", "#", "#"],
    "'": ["#", "#", ".", ".", ".", ".", "."],
    "@": [".###.", "#...#", "#.###", "#.#.#", "#.###", "#....", ".####"],
    "#": [".#.#.", ".#.#.", "#####", ".#.#.", "#####", ".#.#.", ".#.#."],
    " ": ["..."] * 7,
}


class Cloth:
    """A grid of coloured threads, emitted as one path per colour."""

    def __init__(self, cols, rows, ground):
        self.cols, self.rows = cols, rows
        self.cells = [[ground] * cols for _ in range(rows)]

    def set(self, x, y, colour):
        if 0 <= x < self.cols and 0 <= y < self.rows:
            self.cells[y][x] = colour

    def box(self, x, y, w, h, colour):
        for j in range(y, y + h):
            for i in range(x, x + w):
                self.set(i, j, colour)

    def diamond(self, cx, cy, r, colour):
        for j in range(-r, r + 1):
            self.box(cx - (r - abs(j)), cy + j, 2 * (r - abs(j)) + 1, 1, colour)

    def write(self, text, x, y, font, colour):
        for ch in text:
            glyph = font[ch]
            for j, row in enumerate(glyph):
                for i, bit in enumerate(row):
                    if bit == "#":
                        self.set(x + i, y + j, colour)
            x += len(glyph[0]) + 1
        return x - 1

    def svg(self, size, ox=0, oy=0):
        paths = {}
        for y, row in enumerate(self.cells):
            x = 0
            while x < self.cols:
                end = x
                while end < self.cols and row[end] == row[x]:
                    end += 1
                paths.setdefault(row[x], []).append(
                    f"M{ox + x * size} {oy + y * size}h{(end - x) * size}v{size}h-{(end - x) * size}z")
                x = end
        return "".join(f'<path fill="{c}" d="{"".join(p)}"/>' for c, p in paths.items())


def weave_pattern():
    """Ribs that make flat colour read as weft-faced cloth."""
    return ('<pattern id="weave" width="8" height="8" patternUnits="userSpaceOnUse">'
            '<path d="M0 3.5h8M0 7.5h8" stroke="#000" stroke-opacity=".17"/>'
            '<path d="M0 .5h8M0 4.5h8" stroke="#fff" stroke-opacity=".08"/>'
            '<path d="M1.5 0v4M5.5 4v4" stroke="#000" stroke-opacity=".12"/></pattern>')


def fringe(y, h, colour):
    d = "".join(f"M{FRINGE} {y + i}h-{18 + i * 7 % 5}M{W - FRINGE} {y + i}h{18 + i * 5 % 6}"
                for i in range(4, h, 8))
    return f'<path d="{d}" stroke="{colour}" stroke-width="2.5" stroke-linecap="round"/>'


def document(width, height, title, body, style="", defs=""):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" '
            f'height="{height}" role="img" aria-label="{title}"><title>{title}</title>'
            f"<style>text{{font-family:{FONT}}}{style}</style><defs>{weave_pattern()}{defs}</defs>{body}</svg>\n")


def text(x, y, content, size, fill, weight=400, anchor="start"):
    return (f'<text x="{x:g}" y="{y:g}" font-size="{size}" font-weight="{weight}" fill="{fill}" '
            f'text-anchor="{anchor}">{content}</text>')


ALIASES = {"css": "css3", "html": "html5", "aws": "amazonaws", "kafka": "apachekafka", "tailwind": "tailwindcss",
           "vscode": "visualstudiocode", "nodejs": "nodedotjs", "node": "nodedotjs", "nextjs": "nextdotjs",
           "vue": "vuedotjs", "vuejs": "vuedotjs", "nuxt": "nuxtdotjs", "golang": "go", "postgres": "postgresql",
           "k8s": "kubernetes", "azure": "microsoftazure", "gcp": "googlecloud", "java": "openjdk", "rails": "rubyonrails", "materialui": "mui", "expressjs": "express",
           "threejs": "threedotjs", "portfolio": "googlechrome", "website": "googlechrome",
           "blog": "googlechrome", "email": "gmail", "twitter": "x", "socketio": "socketdotio"}


def icon(tool, x, y, size, fill):
    """A tool's logo from Simple Icons, or its initials when there is none."""
    slug = unicodedata.normalize("NFKD", tool.lower()).replace("+", "plus").replace("#", "sharp").replace("&", "and")
    plain = re.sub(r"[^a-z0-9]", "", slug)
    slug = ALIASES.get(plain) or re.sub(r"[^a-z0-9]", "", slug.replace(".", "dot"))
    if slug not in BUNDLED:
        BUNDLED[slug] = None
        for version in ("11.0.0", "16.42.0"):       # older releases keep logos that newer ones dropped
            url = f"https://cdn.jsdelivr.net/npm/simple-icons@{version}/icons/{slug}.svg"
            try:
                with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "profile-readme"}),
                                            timeout=20) as response:
                    found = re.search(r'<path d="([MmLlHhVvCcSsQqTtAaZzeE0-9.,\s-]+)"', response.read().decode())
            except (urllib.error.URLError, TimeoutError):
                continue
            if found:
                BUNDLED[slug] = found[1]
                break
        else:
            print(f"::warning::No logo found for {json.dumps(tool)}, so its tile shows initials.")
    if BUNDLED[slug]:
        return f'<path transform="translate({x:g} {y:g}) scale({size / 24:g})" fill="{fill}" d="{BUNDLED[slug]}"/>'
    words = re.findall(r"\w+", tool) or ["?"]
    initials = "".join(w[0] for w in words[:2]) if len(words) > 1 else words[0][:2]
    return text(x + size / 2, y + size * .78, html.escape(initials), round(size * .8), fill, 700, "middle")


def border(cloth, top):
    """A stripe and a row of peaks along one long edge."""
    y = (lambda n: n) if top else (lambda n: cloth.rows - 1 - n)
    for n, colour in enumerate([MADDER, MADDER, IVORY, MADDER, MADDER, MADDER, MADDER, IVORY]):
        cloth.box(0, y(n), cloth.cols, 1, colour)
    for x in range(cloth.cols):
        peak = 3 - abs(x % 8 - 3.5) + .5
        for n in range(int(peak)):
            cloth.set(x, y(6 - n), MUSTARD)


def width(words, font):
    return sum(len(font[c][0]) + 1 for c in words) - 1


def wrap(words, font, room):
    """Break a line at spaces, and inside a word only when it is wider than the rug."""
    lines = []
    for word in words.split():
        if lines and width(f"{lines[-1]} {word}", font) <= room:
            lines[-1] += f" {word}"
            continue
        while width(word, font) > room:
            cut = next(n for n in range(len(word), 0, -1) if width(word[:n], font) <= room)
            lines.append(word[:cut])
            word = word[cut:]
        lines.append(word)
    return lines


def letters(value, font):
    """Upper case, without accents, keeping only what the font can weave."""
    value = unicodedata.normalize("NFKD", value).upper()
    return " ".join("".join(c if c in font else " " if c.isspace() else "" for c in value).split())


def header(theme, name, role):
    title = letters(name, BIG)
    if not re.search(r"[A-Z0-9]", title):       # for example a name in Bangla script
        title = letters(LOGIN, BIG)
    job = letters(role, SMALL)
    left, medal = 8, True
    if max(width(w, BIG) for w in title.split()) > 94:
        medal = False                           # a long word needs the whole rug
    names = wrap(title, BIG, 94 if medal else 126)[:3]
    jobs = wrap(job, SMALL, 100 if medal else 126)[:3]
    content = 12 * len(names) - 3 + (4 if jobs else 0) + 10 * len(jobs) - (3 if jobs else 0)
    size, cols, rows = 8, RUG // 8, max(48, content + 24)
    h = rows * size
    rug = Cloth(cols, rows, INDIGO)
    y = (rows - content) // 2
    for line in names:
        end = rug.write(line, left, y, BIG, IVORY)
        y += 12
    spots = range(end + 7, 100 if medal else 132, 9)
    if len(names) > 1 and len(spots) > 1:       # fill a short last line with small diamonds
        for i, cx in enumerate(spots):
            rug.diamond(cx, y - 8, 3, MADDER2 if i % 2 else INDIGO2)
            rug.diamond(cx, y - 8, 1, MUSTARD)
    y += 1
    for line in jobs:
        rug.write(line, left, y, SMALL, MUSTARD)
        y += 10
    if medal:
        for r, colour in [(14, MADDER), (12, IVORY), (11, LEAF), (8, MUSTARD), (7, MADDER), (5, IVORY),
                          (4, INDIGO), (2, MUSTARD)]:
            rug.diamond(123, rows // 2, r, colour)
    border(rug, True)
    border(rug, False)
    for x in (0, cols - 3):
        rug.box(x, 0, 3, rows, MADDER)
    rug.box(3, 0, 1, rows, IVORY)
    rug.box(cols - 4, 0, 1, rows, IVORY)

    warp = "".join(f"M{FRINGE} {y}h{RUG}" for y in range(4, h, 8))
    body = (fringe(0, h, theme["warp"])
            + f'<path d="{warp}" stroke="{theme["warp"]}" stroke-width="1.5" stroke-opacity=".55"/>'
            + f'<g clip-path="url(#woven)">{rug.svg(size, FRINGE)}'
            + f'<rect x="{FRINGE}" width="{RUG}" height="{h}" fill="url(#weave)"/></g>'
            + f'<rect class="reed" width="6" height="{h}" rx="3" fill="{MUSTARD}" opacity="0"/>')
    # The finished rug is the base state, so it still shows where animation is off.
    style = ("@keyframes weave{from{transform:scaleX(.02)}}"
             f"@keyframes reed{{from{{transform:translateX({FRINGE}px);opacity:1}}95%{{opacity:1}}"
             f"to{{transform:translateX({W - FRINGE}px);opacity:0}}}}"
             ".cut{animation:weave 2.8s linear .3s 1 backwards}"
             ".reed{animation:reed 2.8s linear .3s 1 backwards}"
             "@media(prefers-reduced-motion:reduce){.cut,.reed{animation:none}}")
    defs = f'<clipPath id="woven"><rect class="cut" width="{W}" height="{h}"/></clipPath>'
    return document(W, h, html.escape(f"{name}, {role}" if role else name), body, style, defs)


def year(theme, data):
    scale = ["#18224f", "#34509c", "#6386cb", "#a9c0e6", IVORY]
    weeks = data["weeks"]
    active = sorted(d["contributionCount"] for w in weeks for d in w["contributionDays"] if d["contributionCount"])
    cuts = [active[len(active) * q // 4] for q in (1, 2, 3)] if active else [1, 2, 3]

    def level(n):
        return 0 if n == 0 else 1 + sum(n >= c for c in cuts)

    size, top, edge = 20, 48, 42
    h = 7 * size + 2 * edge
    x0 = (W - len(weeks) * size) // 2
    rug = Cloth(RUG // 8, h // 8, INDIGO)
    for y, colour in [(0, MADDER), (1, MADDER), (2, IVORY), (3, MADDER)]:
        rug.box(0, y, rug.cols, 1, colour)
        rug.box(0, rug.rows - 1 - y, rug.cols, 1, colour)
    for x in (0, rug.cols - 2):
        rug.box(x, 0, 2, rug.rows, MADDER)
    body = fringe(top, h, theme["warp"])
    body += f'<clipPath id="edge"><rect x="{FRINGE}" y="{top}" width="{RUG}" height="{h}"/></clipPath>'
    body += f'<g clip-path="url(#edge)">{rug.svg(8, FRINGE, top)}</g>'
    months, last, last_x = "", None, -99
    for i, week in enumerate(weeks):
        for d in week["contributionDays"]:
            body += (f'<rect x="{x0 + i * size + 1}" y="{top + edge + d["weekday"] * size + 1}" width="18" '
                     f'height="18" fill="{scale[level(d["contributionCount"])]}"/>')
        first = date.fromisoformat(week["contributionDays"][0]["date"])
        if first.month != last:
            # A partial first month would collide with the next label.
            if i - last_x >= 3 and i < len(weeks) - 1 and (i or first.day <= 14):
                months += text(x0 + i * size, top + h + 28, first.strftime("%b"), 19, theme["muted"])
                last_x = i
            last = first.month
    body += f'<rect x="{FRINGE}" y="{top}" width="{RUG}" height="{h}" fill="url(#weave)"/>' + months

    body += text(FRINGE, 27, f'{data["contributions"]:,} contributions in the past year, one square per day',
                 23, theme["ink"], 600)
    key = W - FRINGE - 60 - 5 * 24
    body += text(key - 10, 26, "Quiet", 19, theme["muted"], anchor="end")
    for i, colour in enumerate(scale):
        body += f'<rect x="{key + i * 24}" y="9" width="21" height="21" fill="{colour}"/>'
    body += text(W - FRINGE, 26, "Busy", 19, theme["muted"], anchor="end")

    def days(n):
        return f"{n:,} day" + ("" if n == 1 else "s")

    current, longest = data["streaks"]
    stats = [(f'{data["total"]:,}', "Total contributions", f'{data["since"]:%b %Y} to present'),
             (days(current[0]), "Current streak", span(current)),
             (days(longest[0]), "Longest streak", span(longest)),
             (f'{data["stars"]:,}', "Stars earned", "Across public repos")]
    for i, (number, label, note) in enumerate(stats):
        x = FRINGE + i * RUG / 4
        body += text(x, top + h + 98, number, 46, theme["ink"], 700)
        body += text(x, top + h + 132, label, 23, theme["ink"], 600)
        body += text(x, top + h + 160, note, 20, theme["muted"])
    return document(W, top + h + 172, "Contribution calendar, streaks and totals", body)


def span(streak):
    length, start, end = streak
    if not length:
        return "Starts with the next commit"
    first = f"{start:%b} {start.day}" + (f", {start.year}" if start.year != end.year else "")
    return f"{first} to {end:%b} {end.day}, {end.year}"


def languages(theme, data):
    """Commits per language as woven bars: one measure, so one colour."""
    ranked = sorted(data["languages"].items(), key=lambda item: (-item[1], item[0]))[:6]
    total = sum(data["languages"].values())
    row, top, left, room = 46, 58, 224, 750
    body = text(FRINGE, 27, f'Commits to public repos since {data["since"].year}, by each repo\'s main language',
                23, theme["ink"], 600)
    for i, (name, count) in enumerate(ranked):
        y, w = top + i * row, max(8, round(room * count / ranked[0][1] / 8) * 8)
        body += text(left - 16, y + 23, html.escape(name), 21, theme["ink"], 400, "end")
        body += f'<rect x="{left}" y="{y}" width="{w}" height="32" fill="{MADDER2}"/>'
        if w >= 40:
            body += f'<path d="M{left + w - 16} {y}h8v32h-8z" fill="{MUSTARD}"/>'
        body += f'<rect x="{left}" y="{y}" width="{w}" height="32" fill="url(#weave)"/>'
        body += text(left + w + 14, y + 23, f"{count:,} ({count / total:.0%})", 21, theme["muted"])
    return document(W, top + len(ranked) * row, "Top languages by commits", body)


def richness(count):
    """0 for a rest day, then 1 to 5."""
    return sum(count >= least for least in (1, 5, 10, 20, 40))


def day_motif(day, count):
    """A 31 x 31 thread pattern. The date picks the design, the activity decides how rich it is."""
    pick = random.Random(f"{day.isoformat()}:{count}")
    level, mid = richness(count), 15
    ground, *dyes = pick.choice([
        (INDIGO, MADDER, MUSTARD, IVORY, LEAF2), (MADDER, INDIGO, IVORY, MUSTARD, LEAF),
        (LEAF, MADDER, IVORY, MUSTARD, INDIGO), ("#5c2a5e", MUSTARD, IVORY, "#d08bb0", INDIGO)])
    cloth = Cloth(31, 31, ground)

    def bands(reach, widths):
        """Colour and texture for each step out from a centre."""
        steps, last = [], None
        while len(steps) <= reach:
            colour = pick.choice([d for d in dyes if d != last])
            texture = pick.choice(["plain", "plain", "steps", "teeth"]) if level > 1 else "plain"
            steps += [(colour, last or ground, texture)] * pick.choice(widths)
            last = colour
        return steps[:reach + 1]

    def paint(step, along):
        colour, under, texture = step
        gap = (texture == "steps" and along % 4 > 1) or (texture == "teeth" and along % 3 == 0)
        return under if gap else colour

    if level == 0:
        for y in range(31):
            for x in range(31):
                if abs(x - mid) + abs(y - mid) in (0, 6):
                    cloth.set(x, y, dyes[0])
        return cloth
    reach = [0, 6, 9, 12, 15, 15][level]
    widths = [(3, 4), (3, 4), (2, 3), (2, 3), (1, 2, 3), (1, 2)][level]
    centre = bands(reach, widths)
    corner = bands([0, 0, 0, 4, 8, 11][level], widths)
    for y in range(31):
        for x in range(31):
            ax, ay = abs(x - mid), abs(y - mid)
            out, inward = ax + ay, 2 * mid - ax - ay
            if out <= reach:
                cloth.set(x, y, paint(centre[out], abs(ax - ay)))
            elif level >= 3 and inward < len(corner):
                cloth.set(x, y, paint(corner[inward], abs(ax - ay)))
            elif level >= 2 and out == reach + 2 and ax % 2 == 0:
                cloth.set(x, y, dyes[1])
    return cloth


def motif(theme, data):
    days = [d for w in data["weeks"] for d in w["contributionDays"]]
    days = [(date.fromisoformat(d["date"]), d["contributionCount"]) for d in days]
    *before, (day, count) = days[-7:]        # today leads, counted so far

    def amount(n):
        return "Rest day" if n == 0 else f"{n:,} contribution" + ("" if n == 1 else "s")

    frame = Cloth(37, 37, MADDER)
    frame.box(1, 1, 35, 35, IVORY)
    frame.box(2, 2, 33, 33, MADDER)
    big = 37 * 8
    body = (fringe(0, big, theme["warp"]).replace(f"M{W - FRINGE} ", f"M{FRINGE + big} ")
            + frame.svg(8, FRINGE) + day_motif(day, count).svg(8, FRINGE + 24, 24)
            + f'<rect x="{FRINGE}" width="{big}" height="{big}" fill="url(#weave)"/>')
    left = FRINGE + big + 56
    body += text(left, 40, f"{day:%A}, {day:%B} {day.day}", 34, theme["ink"], 700)
    body += text(left, 74, f"{amount(count)} so far" if count else "No contributions yet", 23, theme["muted"])
    pitch = (W - FRINGE - left - 124) / 5
    for i, (past, n) in enumerate(before):
        x = round(left + i * pitch)
        body += f'<g transform="translate({x} 112)">{day_motif(past, n).svg(4)}'
        body += '<rect width="124" height="124" fill="url(#weave)"/></g>'
        body += text(x, 264, f"{past:%a}, {past:%b} {past.day}", 19, theme["ink"], 600)
        body += text(x, 288, "Rest day" if n == 0 else f"{n:,}", 19, theme["muted"])
    return document(W, big, "Motif of the day", body)


def stack(theme, groups):
    """Up to three groups side by side; more groups start a new rug below."""
    dyes = [(MADDER, MADDER2), (INDIGO, INDIGO2), (LEAF, LEAF2), (PLUM, PLUM2)]
    size, th, label_h, body, y0 = 8, 16, 44, "", 0
    for first in range(0, len(groups), 3):
        band = groups[first:first + 3]
        across = {1: 9, 2: 4, 3: 3}[len(band)]          # tiles per row in one group
        tw = RUG // size // (across * len(band))
        deep = max(-(-len(tools) // across) for _, tools in band)
        rug, top, marks = Cloth(RUG // size, deep * th + 4, IVORY), y0 + label_h, ""
        for g, (label, tools) in enumerate(band):
            dark, light = dyes[(first + g) % len(dyes)]
            left = g * across * tw
            marks += text(FRINGE + left * size, y0 + 27, html.escape(label), 23, theme["ink"], 600)
            rug.box(left, 0, across * tw, 1, dark)
            rug.box(left, rug.rows - 1, across * tw, 1, dark)
            for i in range(deep * across):
                x, y = left + i % across * tw, 2 + i // across * th
                odd = (i % across + i // across) % 2
                ground, edge = (dark, light) if odd else (light, dark)
                rug.box(x, y, tw, th, ground)
                for n in range(3):                      # stepped corners meet as diamonds between tiles
                    for cy in (y + n, y + th - 1 - n):
                        rug.box(x, cy, 3 - n, 1, edge)
                        rug.box(x + tw - 3 + n, cy, 3 - n, 1, edge)
                if i >= len(tools):
                    if not odd:
                        middle = x + tw // 2 - 1
                        for reach, colour in [(6, MUSTARD), (5, dark), (3, IVORY), (2, light)]:
                            for n in range(reach):
                                for cy in (y + 8 - reach + n, y + 7 + reach - n):
                                    rug.box(middle - n, cy, 2 * n + 2, 1, colour)
                    continue
                cx, cy = FRINGE + (x + tw / 2) * size, top + y * size
                name = tools[i] if len(tools[i]) <= 12 else tools[i][:11] + "…"
                marks += icon(tools[i], cx - 24, cy + 24, 48, IVORY)
                marks += text(cx, cy + 101, html.escape(name), 18 if len(name) < 11 else 15, IVORY, 600, "middle")
        h = rug.rows * size
        body += (fringe(top, h, theme["warp"]) + rug.svg(size, FRINGE, top)
                 + f'<rect x="{FRINGE}" y="{top}" width="{RUG}" height="{h}" fill="url(#weave)"/>' + marks)
        y0 = top + h + 28
    return document(W, y0 - 28, "Tech stack", body)


def button(label):
    # Wide enough for the label, in whole threads.
    w, h = max(120, (100 + round(len(label) * 8.8)) // 4 * 4), 48
    cloth = Cloth(w // 4, h // 4, INDIGO)
    for x in (0, cloth.cols - 2):
        cloth.box(x, 0, 2, cloth.rows, MADDER)
    cloth.box(2, 0, 1, cloth.rows, MUSTARD)
    cloth.box(cloth.cols - 3, 0, 1, cloth.rows, MUSTARD)
    body = (cloth.svg(4) + f'<rect width="{w}" height="{h}" fill="url(#weave)"/>'
            + icon(label, 32, 14, 20, IVORY) + text(64, 30, html.escape(label), 17, IVORY, 600))
    return document(w, h, html.escape(label), body)


def graphql(query, **variables):
    request = urllib.request.Request(
        "https://api.github.com/graphql",
        json.dumps({"query": query, "variables": {"login": LOGIN, **variables}}).encode(),
        {"Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}", "User-Agent": "profile-readme"})
    with urllib.request.urlopen(request, timeout=30) as response:
        result = json.load(response)
    if result.get("errors"):
        raise SystemExit(f"GitHub API error: {result['errors']}")
    return result["data"]["user"]


def find_streaks(days, today):
    """(length, first day, last day) of the current and the longest streak."""
    longest = run = (0, None, None)
    for day in sorted(d for d in days if d <= today):
        if days[day]:
            run = (run[0] + 1, run[1] or day, day)
            if run[0] > longest[0]:
                longest = run
        elif day != today:      # today still has time to count
            run = (0, None, None)
    return run, longest


def fetch(zone):
    # GitHub ends the calendar on the UTC date, which can be a day off from the owner's.
    today = datetime.now(zone).date()
    user = graphql("""query($login:String!,$to:DateTime!){user(login:$login){createdAt name
      contributionsCollection(to:$to){contributionYears contributionCalendar{totalContributions
        weeks{contributionDays{date weekday contributionCount}}}}}}""", to=f"{today}T23:59:59Z")
    recent = user["contributionsCollection"]["contributionCalendar"]

    days, by_language = {}, {}
    for y in user["contributionsCollection"]["contributionYears"]:
        year_data = graphql("""query($login:String!,$from:DateTime!,$to:DateTime!){user(login:$login){
          contributionsCollection(from:$from,to:$to){
            contributionCalendar{weeks{contributionDays{date contributionCount}}}
            commitContributionsByRepository(maxRepositories:100){
              contributions{totalCount} repository{name isPrivate primaryLanguage{name}}}}}}""",
                            **{"from": f"{y}-01-01T00:00:00Z", "to": f"{y}-12-31T23:59:59Z"},
                            )["contributionsCollection"]
        for week in year_data["contributionCalendar"]["weeks"]:
            for d in week["contributionDays"]:
                days[date.fromisoformat(d["date"])] = d["contributionCount"]
        for entry in year_data["commitContributionsByRepository"]:
            language = entry["repository"]["primaryLanguage"]
            mine = entry["repository"]["name"].lower() == LOGIN.lower()      # the profile repo itself says little
            if language and not mine and not entry["repository"]["isPrivate"]:
                name = language["name"]
                by_language[name] = by_language.get(name, 0) + entry["contributions"]["totalCount"]

    stars, after = 0, None
    while True:
        repos = graphql("""query($login:String!,$after:String){user(login:$login){
          repositories(first:100,after:$after,ownerAffiliations:OWNER,privacy:PUBLIC){
            pageInfo{hasNextPage endCursor} nodes{stargazerCount}}}}""", after=after)["repositories"]
        stars += sum(r["stargazerCount"] for r in repos["nodes"])
        if not repos["pageInfo"]["hasNextPage"]:
            break
        after = repos["pageInfo"]["endCursor"]
    return {"name": user["name"] or LOGIN, "weeks": recent["weeks"], "contributions": recent["totalContributions"], "stars": stars,
            "total": sum(n for d, n in days.items() if d <= today), "streaks": find_streaks(days, today),
            "since": date.fromisoformat(user["createdAt"][:10]), "languages": by_language}


TITLE = re.compile(r"\s*weave:\s*(.{0,40}?)\s*$", re.I)

# ground, two motif colours, lettering
DYES = {
    "red": (MADDER, IVORY, MUSTARD, IVORY),
    "blue": (INDIGO, IVORY, "#6386cb", IVORY),
    "green": (LEAF, IVORY, MUSTARD, IVORY),
    "yellow": (MUSTARD, INDIGO, MADDER, "#1b2450"),
    "purple": ("#5c2a5e", IVORY, "#d08bb0", IVORY),
    "white": (IVORY, MADDER, INDIGO, "#1b2450"),
}
PER_ROW, TILE_W, TILE_H, SIZE = 8, 18, 16, 8     # a tile is 18 x 16 threads
SHOWN = 48                                       # the newest six rows; everyone is still counted


def signature(cloth, x, y, name, first, second):
    """A mirrored pattern that belongs to one username."""
    bits = int.from_bytes(hashlib.sha256(name.lower().encode()).digest(), "big")
    for j in range(5):
        for i in range(6):
            pick, bits = bits & 3, bits >> 2
            # A solid centre keeps sparse patterns from looking empty.
            colour = first if (i == 5 and j == 4) or pick == 1 else second if pick == 2 else None
            if colour:
                for cx in (x + i, x + 11 - i):
                    for cy in (y + j, y + 9 - j):
                        cloth.set(cx, cy, colour)


def draw(visitors, theme):
    top, pad = 48, 2
    shown = visitors[-SHOWN:]
    # Always leave at least one bare spot for the next visitor.
    rows = min(len(shown) // PER_ROW + 1, SHOWN // PER_ROW)
    h = (rows * TILE_H + 2 * pad) * SIZE
    cols = RUG // SIZE
    count = f"{len(visitors):,} visitor{'' if len(visitors) == 1 else 's'} woven in so far"
    body = text(FRINGE, 27, count if visitors else "Be the first to sign this rug", 23, theme["ink"], 600)
    if len(visitors) > SHOWN:
        body += text(W - FRINGE, 26, f"Showing the newest {SHOWN}", 19, theme["muted"], anchor="end")
    body += fringe(top, h, theme["warp"])
    warp = "".join(f"M{FRINGE} {y}h{RUG}" for y in range(top + 4, top + h, 8))
    body += f'<path d="{warp}" stroke="{theme["warp"]}" stroke-width="1.5" stroke-opacity=".55"/>'

    rug = Cloth(cols, h // SIZE, None)
    for y in (0, rug.rows - 1):
        rug.box(0, y, cols, 1, MADDER)
    for y in (1, rug.rows - 2):
        rug.box(0, y, cols, 1, IVORY)
    names = ""
    for n, visitor in enumerate(shown):
        ground, first, second, ink = DYES[visitor["colour"]]
        x, y = n % PER_ROW * TILE_W, pad + n // PER_ROW * TILE_H
        rug.box(x, y, TILE_W, TILE_H, ground)
        signature(rug, x + 3, y + 1, visitor["name"], first, second)
        name = visitor["name"]
        name = name if len(name) <= 13 else name[:12] + "…"
        names += text(FRINGE + (x + TILE_W / 2) * SIZE, top + (y + TILE_H) * SIZE - 14, name, 17, ink, 600, "middle")
    if len(shown) < rows * PER_ROW:
        x, y = len(shown) % PER_ROW * TILE_W, pad + len(shown) // PER_ROW * TILE_H
        cx, cy = FRINGE + (x + TILE_W / 2) * SIZE, top + (y + TILE_H / 2) * SIZE
        body += (f'<rect x="{cx - 64:g}" y="{cy - 56:g}" width="128" height="112" fill="{theme["paper"]}" '
                 f'stroke="{theme["muted"]}" stroke-width="2" stroke-dasharray="7 6"/>')
        body += text(cx, cy - 2, "Your tile", 19, theme["ink"], 600, "middle")
        body += text(cx, cy + 22, "goes here", 19, theme["ink"], 600, "middle")
    # Weave texture only where there is cloth.
    cloth = "".join(f"M{FRINGE + n % PER_ROW * TILE_W * SIZE} {top + (pad + n // PER_ROW * TILE_H) * SIZE}"
                    f"h{TILE_W * SIZE}v{TILE_H * SIZE}h-{TILE_W * SIZE}z" for n in range(len(shown)))
    cloth += "".join(f"M{FRINGE} {y}h{RUG}v{pad * SIZE}h-{RUG}z" for y in (top, top + h - pad * SIZE))
    body += rug.svg(SIZE, FRINGE, top) + f'<path d="{cloth}" fill="url(#weave)"/>' + names
    return document(W, top + h, "Rug woven by visitors", body)


def swatch(name):
    """A colour button. The empty strip below keeps wrapped rows apart on phones."""
    ground, first, second, ink = DYES[name]
    cloth = Cloth(27, 11, ground)
    for x in (0, 26):
        cloth.box(x, 0, 1, 11, first)
    for x in (1, 25):
        cloth.box(x, 0, 1, 11, second)
    body = (f'{cloth.svg(4)}<rect width="108" height="44" fill="url(#weave)"/>'
            f'<rect x=".5" y=".5" width="107" height="43" fill="none" stroke="#8d836f"/>'
            + text(54, 28, name.capitalize(), 17, ink, 600, "middle"))
    return document(108, 52, f"Weave a {name} tile", body)


def draw_visitors(visitors):
    for name, theme in THEMES.items():
        theme = {**theme, "paper": {"light": "#ffffff", "dark": "#0d1117"}[name]}
        (OUT / f"visitors-{name}.svg").write_text(draw(visitors, theme))
    for name in DYES:
        (OUT / f"dye-{name}.svg").write_text(swatch(name))


def apply(issues, visitors):
    """Add or recolour one tile per user. Returns the replies to post."""
    replies = []
    for issue in issues:
        match = TITLE.match(issue["title"])
        if not match or "pull_request" in issue:
            continue
        name, colour = issue["user"]["login"], match[1].lower()
        reply = {"number": issue["number"], "ok": colour in DYES}
        if not reply["ok"]:
            reply["body"] = ("That colour isn't on the loom yet. Please open a new issue titled `weave: ` plus one of: "
                             + ", ".join(DYES) + ".")
        else:
            mine = next((v for v in visitors if v["name"].lower() == name.lower()), None)
            if mine:
                mine["colour"] = colour
                reply["body"] = f"Your tile is now {colour}. Thanks for coming back!"
            else:
                visitors.append({"name": name, "colour": colour})
                reply["body"] = f"Your {colour} tile is woven in. You are visitor number {len(visitors):,}. Thank you!"
            reply["body"] += f"\n\nSee it on [the rug](https://github.com/{LOGIN}). It can take a few minutes to show up."
        replies.append(reply)
    return replies


def api(method, path, payload=None):
    request = urllib.request.Request(
        f"https://api.github.com/repos/{REPO}/{path}", json.dumps(payload).encode() if payload else None,
        {"Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}", "Accept": "application/vnd.github+json",
         "User-Agent": "profile-readme"}, method=method)
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)


def picture(name, alt):
    return (f'<picture>\n  <source media="(prefers-color-scheme: dark)" srcset="rug/{name}-dark.svg" />\n'
            f'  <img src="rug/{name}-light.svg" width="100%" alt="{html.escape(alt)}" />\n</picture>')


def link_file(label):
    return "link-" + (re.sub(r"[^a-z0-9]+", "-", label.lower()).strip("-") or "site") + ".svg"


def blocks(settings):
    """The README markdown for each section."""
    links = "\n".join(f'  <a href="{html.escape(url)}"><img src="rug/{link_file(label)}" height="34" '
                      f'alt="{html.escape(label)}" /></a>' for label, url in settings["links"])
    about = [settings["about"]] if settings["about"] else []
    about += [f"<p>\n{links}\n</p>"] if links else []
    dyes = "\n".join(
        f'  <a href="https://github.com/{REPO}/issues/new?title=weave%3A%20{dye}&amp;body=Just%20press%20Create.%20'
        f'Your%20tile%20will%20be%20woven%20in%20automatically."><img src="rug/dye-{dye}.svg" height="40" '
        f'alt="Weave a {dye} tile" /></a>' for dye in DYES)
    tools = ". ".join(f"{label}: {', '.join(names)}" for label, names in settings["stack"])
    return {
        "header": picture("header", f"{settings['name']}, {settings['role']}, woven into a rug"
                          if settings["role"] else f"{settings['name']}, woven into a rug"),
        "about": "\n\n".join(about),
        "stack": "## Tech stack\n\n" + picture("stack", tools),
        "activity": "## GitHub activity\n\n" + picture(
            "year", "Contribution calendar for the past year, with total contributions, streaks and stars"),
        "motif": "### Motif of the day\n\nA new pattern is drawn every day from my GitHub activity. "
                 "The busier the day, the richer the pattern.\n\n"
                 + picture("motif", "A woven pattern drawn from today's GitHub activity so far"),
        "languages": "### Top languages by commit\n\n" + picture(
            "languages", "Bar chart of my top languages by number of commits"),
        "visitors": "## Sign my rug\n\nVisiting? Leave your mark! Choose a colour below, then press **Create** on the "
                    f"next page. A tile with your GitHub username will be added to this rug.\n\n<p>\n{dyes}\n</p>\n\n"
                    + picture("visitors", "A rug with one tile for each visitor who added a colour"),
    }


def update_readme(content, chosen):
    """Refresh each section between its own markers and leave everything else in the README alone."""
    path = ROOT / "README.md"
    readme = path.read_text() if path.exists() else ""
    if GUIDE in readme:         # a fresh clone still has the template's own guide
        readme = ""
    for name in SECTIONS:
        start, end = f"<!-- rug:{name} -->", f"<!-- /rug:{name} -->"
        block = f"{start}\n{content[name]}\n{end}" if name in chosen else ""
        found = re.compile(re.escape(start) + ".*?" + re.escape(end) + ("" if block else r"\n*"), re.S)
        if found.search(readme):
            readme = found.sub(lambda _: block, readme, count=1)
        elif block and name == "header":
            readme = f"{block}\n\n{readme.lstrip()}"
        elif block:
            readme = f"{readme.rstrip()}\n\n{block}\n"
    path.write_text(readme)


def fail(message):
    print(f"::error::{message}")
    raise SystemExit(1)


def read_config():
    path = ROOT / "config.json"
    if not path.exists():
        return {}
    try:
        config = json.loads(path.read_text())
    except json.JSONDecodeError as error:
        fail(f"config.json has a typo near line {error.lineno}: {error.msg}. Look for a missing or extra comma or quote.")
    if not isinstance(config, dict):
        fail("config.json must start with { and end with }.")
    unknown = set(config) - {"name", "role", "about", "links", "stack", "sections", "timezone"}
    if unknown:
        print(f"::warning::config.json has options that do nothing: {', '.join(sorted(unknown))}")
    return config


def read_stack(config):
    lines = [line.strip() for line in os.environ.get("RUG_STACK", "").splitlines() if line.strip()]
    if not lines:
        stack = config.get("stack") or {}
        if not isinstance(stack, dict) or not all(isinstance(tools, list) for tools in stack.values()):
            fail('In config.json, write "stack" as { "Group name": ["Tool", "Tool"] }.')
        return [(label, [str(t) for t in tools]) for label, tools in stack.items() if tools]
    groups = []
    for line in lines:
        label, colon, tools = line.partition(":")
        names = [t.strip() for t in tools.split(",") if t.strip()]
        if not colon or not names:
            fail(f"Write each stack line as 'Group name: Tool, Tool'. This one isn't: {line}")
        groups.append((label.strip(), names))
    return groups


def read_links(config):
    links = []
    for label, url in (config.get("links") or {}).items():
        url = str(url).strip()
        if not url:
            continue
        if re.fullmatch(r"[^\s@/:]+@[^\s@/]+", url):
            url = f"mailto:{url}"
        elif not re.match(r"(https?://|mailto:)", url):
            url = f"https://{url}"
        links.append((label, url))
    return links


def read_zone(name):
    try:
        return ZoneInfo(name or "UTC")
    except (KeyError, ValueError, OSError):
        fail(f"Unknown timezone {name}. Write it like Asia/Dhaka or Europe/London.")


def read_settings():
    config = read_config()

    def option(key):
        return os.environ.get(f"RUG_{key.upper()}", "").strip() or str(config.get(key) or "").strip()

    about = config.get("about") or ""
    settings = {"name": option("name"), "role": option("role"), "stack": read_stack(config), "links": read_links(config),
                "zone": read_zone(option("timezone")),
                "about": "\n".join(about) if isinstance(about, list) else str(about).strip()}
    if settings["name"] == "Your Name":         # left as it came, so use the name on GitHub
        settings["name"] = ""
    chosen = os.environ.get("RUG_SECTIONS", "").strip() or config.get("sections") or SECTIONS
    if isinstance(chosen, str):
        chosen = [s for s in re.split(r"[\s,]+", chosen) if s]
    chosen = [str(s).lower() for s in chosen]
    unknown = [s for s in chosen if s not in SECTIONS]
    if unknown:
        fail(f"Unknown section {', '.join(unknown)}. Choose from: {', '.join(SECTIONS)}")
    empty = {"stack": not settings["stack"], "about": not (settings["about"] or settings["links"])}
    settings["sections"] = [s for s in chosen if not empty.get(s)]
    return settings


def main():
    if "--reply" in sys.argv:
        for reply in json.loads(REPLIES.read_text()) if REPLIES.exists() else []:
            api("POST", f"issues/{reply['number']}/comments", {"body": reply["body"]})
            api("PATCH", f"issues/{reply['number']}",
                {"state": "closed", "state_reason": "completed" if reply["ok"] else "not_planned"})
        return

    settings = read_settings()
    signing = "--sign" in sys.argv
    data = None if signing else fetch(settings["zone"])         # fail before touching any file
    OUT.mkdir(exist_ok=True)

    if "visitors" in settings["sections"]:
        visitors = json.loads(STORE.read_text()) if STORE.exists() else []
        # Every open issue, not just the newest, so none is lost when runs overlap.
        issues = api("GET", "issues?state=open&sort=created&direction=asc&per_page=100")
        REPLIES.write_text(json.dumps(apply(issues, visitors)))
        STORE.write_text(json.dumps(visitors, indent=1) + "\n")
        draw_visitors(visitors)
    if signing:
        return

    settings["name"] = settings["name"] or data["name"]
    if not data["languages"] and "languages" in settings["sections"]:
        settings["sections"].remove("languages")
    drawings = {"header": ("header", lambda t: header(t, settings["name"], settings["role"])),
                "stack": ("stack", lambda t: stack(t, settings["stack"])),
                "activity": ("year", lambda t: year(t, data)),
                "motif": ("motif", lambda t: motif(t, data)),
                "languages": ("languages", lambda t: languages(t, data))}
    for section, (filename, draw_section) in drawings.items():
        if section in settings["sections"]:
            for name, theme in THEMES.items():
                (OUT / f"{filename}-{name}.svg").write_text(draw_section(theme))
    if "about" in settings["sections"]:
        for label, _ in settings["links"]:
            (OUT / link_file(label)).write_text(button(label))
    update_readme(blocks(settings), settings["sections"])


if __name__ == "__main__":
    main()
