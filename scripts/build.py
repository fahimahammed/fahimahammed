#!/usr/bin/env python3
"""Draws the woven SVGs used in README.md. Standard library only.

    GITHUB_TOKEN=$(gh auth token) python3 scripts/build.py [all|motif|rest]

"motif" draws only the motif of the day, "rest" draws everything else.
"""
import json
import os
import pathlib
import random
import sys
import urllib.request
from datetime import date, datetime
from zoneinfo import ZoneInfo

LOGIN = "fahimahammed"
ZONE = ZoneInfo("Asia/Dhaka")     # decides which day is today
ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "assets"
ICONS = json.loads((ROOT / "scripts/icons.json").read_text())

# Dyes
INDIGO, INDIGO2 = "#1f2c63", "#293a7d"
MADDER, MADDER2 = "#a8242f", "#b93640"
LEAF, LEAF2 = "#1c6158", "#267268"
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


def icon(name, x, y, size, fill):
    return f'<path transform="translate({x:g} {y:g}) scale({size / 24:g})" fill="{fill}" d="{ICONS[name]}"/>'


def border(cloth, top):
    """A stripe and a row of peaks along one long edge."""
    y = (lambda n: n) if top else (lambda n: cloth.rows - 1 - n)
    for n, colour in enumerate([MADDER, MADDER, IVORY, MADDER, MADDER, MADDER, MADDER, IVORY]):
        cloth.box(0, y(n), cloth.cols, 1, colour)
    for x in range(cloth.cols):
        peak = 3 - abs(x % 8 - 3.5) + .5
        for n in range(int(peak)):
            cloth.set(x, y(6 - n), MUSTARD)


def header(theme):
    size, cols, rows = 8, RUG // 8, 56
    h = rows * size
    rug = Cloth(cols, rows, INDIGO)
    left, top = 8, 12
    right = rug.write("FAHIM AHAMMED", left, top, BIG, IVORY)
    end = rug.write("FIROZ", left, top + 12, BIG, IVORY)
    for i, cx in enumerate(range(end + 7, right - 2, 9)):
        rug.diamond(cx, top + 16, 3, MADDER2 if i % 2 else INDIGO2)
        rug.diamond(cx, top + 16, 1, MUSTARD)
    rug.write("WEB DEVELOPER & FDE", left, top + 25, SMALL, MUSTARD)
    for r, colour in [(14, MADDER), (12, IVORY), (11, LEAF), (8, MUSTARD), (7, MADDER), (5, IVORY),
                      (4, INDIGO), (2, MUSTARD)]:
        rug.diamond(123, 27, r, colour)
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
    return document(W, h, "Fahim Ahammed Firoz, Web Developer &amp; FDE", body, style, defs)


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
        body += text(left - 16, y + 23, name, 21, theme["ink"], 400, "end")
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


def updated(theme):
    """The footer: when the profile was last redrawn."""
    now = datetime.now(ZONE)
    stamp = f"Last updated {now:%b} {now.day}, {now.year} at {now:%I:%M %p} (Dhaka time)"
    return document(W, 40, stamp, text(W / 2, 27, stamp, 20, theme["muted"], anchor="middle"))


STACK = [
    ("Languages, frontend and AI", MADDER, MADDER2, [
        ("typescript", "TypeScript"), ("javascript", "JavaScript"), ("python", "Python"),
        ("html5", "HTML"), ("css3", "CSS"), ("react", "React"),
        ("nextdotjs", "Next.js"), ("tailwindcss", "Tailwind"), ("redux", "Redux"),
        ("agno", "Agno"), None, ("openrouter", "OpenRouter")]),
    ("Backend, data and APIs", INDIGO, INDIGO2, [
        ("nodedotjs", "Node.js"), ("express", "Express"), ("prisma", "Prisma"),
        ("graphql", "GraphQL"), ("postgresql", "PostgreSQL"), ("mongodb", "MongoDB"),
        ("mongoose", "Mongoose"), ("redis", "Redis"), ("bullmq", "BullMQ"),
        ("rabbitmq", "RabbitMQ"), None, ("apachekafka", "Kafka")]),
    ("Cloud, monitoring and tooling", LEAF, LEAF2, [
        ("docker", "Docker"), ("kubernetes", "Kubernetes"), ("amazonaws", "AWS"),
        ("nginx", "Nginx"), ("linux", "Linux"), ("jenkins", "Jenkins"),
        ("prometheus", "Prometheus"), ("grafana", "Grafana"), ("git", "Git"),
        ("github", "GitHub"), ("postman", "Postman"), ("visualstudiocode", "VS Code")]),
]


def stack(theme):
    size, tw, th, top = 8, 16, 16, 44     # tiles are 16 x 16 threads
    rug = Cloth(RUG // size, 4 * th + 4, IVORY)
    marks = ""
    for g, (label, dark, light, tools) in enumerate(STACK):
        marks += text(FRINGE + g * 3 * tw * size, 27, label, 23, theme["ink"], 600)
        rug.box(g * 3 * tw, 0, 3 * tw, 1, dark)
        rug.box(g * 3 * tw, rug.rows - 1, 3 * tw, 1, dark)
        for i, tool in enumerate(tools):
            x, y = (g * 3 + i % 3) * tw, 2 + i // 3 * th
            ground, motif = (dark, light) if i % 2 else (light, dark)
            rug.box(x, y, tw, th, ground)
            for n in range(3):            # stepped corners meet as diamonds between tiles
                for cy in (y + n, y + th - 1 - n):
                    rug.box(x, cy, 3 - n, 1, motif)
                    rug.box(x + tw - 3 + n, cy, 3 - n, 1, motif)
            if tool is None:
                for reach, colour in [(6, MUSTARD), (5, MADDER), (3, IVORY), (2, INDIGO)]:
                    for n in range(reach):
                        for cy in (y + 8 - reach + n, y + 7 + reach - n):
                            rug.box(x + 7 - n, cy, 2 * n + 2, 1, colour)
                continue
            cx, cy = FRINGE + (x + tw / 2) * size, top + y * size
            marks += icon(tool[0], cx - 24, cy + 24, 48, IVORY)
            marks += text(cx, cy + 101, tool[1], 18, IVORY, 600, "middle")
    h = rug.rows * size
    body = (fringe(top, h, theme["warp"]) + rug.svg(size, FRINGE, top)
            + f'<rect x="{FRINGE}" y="{top}" width="{RUG}" height="{h}" fill="url(#weave)"/>' + marks)
    return document(W, top + h, "Tech stack", body)


def button(label, name, w):
    h = 48
    cloth = Cloth(w // 4, h // 4, INDIGO)
    for x in (0, cloth.cols - 2):
        cloth.box(x, 0, 2, cloth.rows, MADDER)
    cloth.box(2, 0, 1, cloth.rows, MUSTARD)
    cloth.box(cloth.cols - 3, 0, 1, cloth.rows, MUSTARD)
    body = (cloth.svg(4) + f'<rect width="{w}" height="{h}" fill="url(#weave)"/>'
            + icon(name, 32, 14, 20, IVORY) + text(64, 30, label, 17, IVORY, 600))
    return document(w, h, label, body)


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


def fetch():
    # GitHub ends the calendar on the UTC date, which is still yesterday at midnight in Dhaka.
    today = datetime.now(ZONE).date()
    user = graphql("""query($login:String!,$to:DateTime!){user(login:$login){createdAt
      contributionsCollection(to:$to){contributionYears contributionCalendar{totalContributions
        weeks{contributionDays{date weekday contributionCount}}}}}}""", to=f"{today}T23:59:59Z")
    recent = user["contributionsCollection"]["contributionCalendar"]

    days, by_language = {}, {}
    for y in user["contributionsCollection"]["contributionYears"]:
        year_data = graphql("""query($login:String!,$from:DateTime!,$to:DateTime!){user(login:$login){
          contributionsCollection(from:$from,to:$to){
            contributionCalendar{weeks{contributionDays{date contributionCount}}}
            commitContributionsByRepository(maxRepositories:100){
              contributions{totalCount} repository{isPrivate primaryLanguage{name}}}}}}""",
                            **{"from": f"{y}-01-01T00:00:00Z", "to": f"{y}-12-31T23:59:59Z"},
                            )["contributionsCollection"]
        for week in year_data["contributionCalendar"]["weeks"]:
            for d in week["contributionDays"]:
                days[date.fromisoformat(d["date"])] = d["contributionCount"]
        for entry in year_data["commitContributionsByRepository"]:
            language = entry["repository"]["primaryLanguage"]
            if language and not entry["repository"]["isPrivate"]:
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
    return {"weeks": recent["weeks"], "contributions": recent["totalContributions"], "stars": stars,
            "total": sum(n for d, n in days.items() if d <= today), "streaks": find_streaks(days, today),
            "since": date.fromisoformat(user["createdAt"][:10]), "languages": by_language}


def main():
    part = sys.argv[1] if len(sys.argv) > 1 else "all"
    if part not in ("all", "motif", "rest"):
        raise SystemExit(f"Unknown part: {part}")
    data = fetch()      # fail before touching any file
    OUT.mkdir(exist_ok=True)
    if part != "rest":
        for name, theme in THEMES.items():
            (OUT / f"motif-{name}.svg").write_text(motif(theme, data))
    if part == "motif":
        return
    for name, theme in THEMES.items():
        (OUT / f"header-{name}.svg").write_text(header(theme))
        (OUT / f"year-{name}.svg").write_text(year(theme, data))
        (OUT / f"languages-{name}.svg").write_text(languages(theme, data))
        (OUT / f"stack-{name}.svg").write_text(stack(theme))
        (OUT / f"updated-{name}.svg").write_text(updated(theme))
    for label, name, w in [("Portfolio", "googlechrome", 168), ("LinkedIn", "linkedin", 164),
                           ("Email", "gmail", 140)]:
        (OUT / f"link-{label.lower()}.svg").write_text(button(label, name, w))


if __name__ == "__main__":
    main()
